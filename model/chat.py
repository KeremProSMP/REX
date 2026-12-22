
import sys
from pathlib import Path

import torch
import torch.nn as nn
from torch.nn import functional as F

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

BLOCK_SIZE = 192
EMBED_DIM = 96
NUM_HEADS = 4
NUM_LAYERS = 3
DROPOUT = 0.1


def get_app_root():
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent

    bundle_dir = getattr(sys, "_MEIPASS", None)
    if bundle_dir:
        return Path(bundle_dir).resolve()

    return Path(__file__).resolve().parent.parent


def find_model_file():
    candidates = [
        get_app_root() / "artifacts" / "rex-tiny-transformer.pt",
        Path(sys.executable).resolve().parent / "artifacts" / "rex-tiny-transformer.pt",
        Path(__file__).resolve().parent.parent / "artifacts" / "rex-tiny-transformer.pt",
    ]

    checked = []
    for candidate in candidates:
        candidate = candidate.resolve()
        if candidate not in checked:
            checked.append(candidate)
        if candidate.is_file():
            return candidate

    locations = "\n".join(str(path) for path in checked)
    raise FileNotFoundError(
        "REX model dosyasi bulunamadi.\nKontrol edilen konumlar:\n" + locations
    )


def normalize_text(text):
    replacements = {
        "ç": "c", "Ç": "C", "ğ": "g", "Ğ": "G",
        "ı": "i", "İ": "I", "ö": "o", "Ö": "O",
        "ş": "s", "Ş": "S", "ü": "u", "Ü": "U"
    }

    for old, new in replacements.items():
        text = text.replace(old, new)

    return text.strip()


class Head(nn.Module):
    def __init__(self, head_size):
        super().__init__()
        self.key = nn.Linear(EMBED_DIM, head_size, bias=False)
        self.query = nn.Linear(EMBED_DIM, head_size, bias=False)
        self.value = nn.Linear(EMBED_DIM, head_size, bias=False)

        self.register_buffer(
            "mask",
            torch.tril(torch.ones(BLOCK_SIZE, BLOCK_SIZE))
        )
        self.dropout = nn.Dropout(DROPOUT)

    def forward(self, x):
        _, length, _ = x.shape
        k = self.key(x)
        q = self.query(x)
        v = self.value(x)

        scores = (q @ k.transpose(-2, -1)) * (k.shape[-1] ** -0.5)
        scores = scores.masked_fill(
            self.mask[:length, :length] == 0,
            float("-inf")
        )

        weights = self.dropout(F.softmax(scores, dim=-1))
        return weights @ v


class MultiHeadAttention(nn.Module):
    def __init__(self):
        super().__init__()
        head_size = EMBED_DIM // NUM_HEADS
        self.heads = nn.ModuleList([
            Head(head_size) for _ in range(NUM_HEADS)
        ])
        self.projection = nn.Linear(EMBED_DIM, EMBED_DIM)
        self.dropout = nn.Dropout(DROPOUT)

    def forward(self, x):
        result = torch.cat([head(x) for head in self.heads], dim=-1)
        return self.dropout(self.projection(result))


class FeedForward(nn.Module):
    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(EMBED_DIM, EMBED_DIM * 4),
            nn.GELU(),
            nn.Linear(EMBED_DIM * 4, EMBED_DIM),
            nn.Dropout(DROPOUT)
        )

    def forward(self, x):
        return self.net(x)


class Block(nn.Module):
    def __init__(self):
        super().__init__()
        self.attention = MultiHeadAttention()
        self.feed_forward = FeedForward()
        self.norm1 = nn.LayerNorm(EMBED_DIM)
        self.norm2 = nn.LayerNorm(EMBED_DIM)

    def forward(self, x):
        x = x + self.attention(self.norm1(x))
        return x + self.feed_forward(self.norm2(x))


class REXTransformer(nn.Module):
    def __init__(self, vocab_size):
        super().__init__()
        self.token_embedding = nn.Embedding(vocab_size, EMBED_DIM)
        self.position_embedding = nn.Embedding(BLOCK_SIZE, EMBED_DIM)
        self.blocks = nn.Sequential(
            *[Block() for _ in range(NUM_LAYERS)]
        )
        self.final_norm = nn.LayerNorm(EMBED_DIM)
        self.output = nn.Linear(EMBED_DIM, vocab_size)

    def forward(self, idx):
        _, length = idx.shape
        positions = torch.arange(length, device=idx.device)
        x = self.token_embedding(idx) + self.position_embedding(positions)
        x = self.blocks(x)
        return self.output(self.final_norm(x))

    @torch.no_grad()
    def generate(self, idx, max_new_tokens=120, stop_token_id=None):
        self.eval()

        for _ in range(max_new_tokens):
            cropped = idx[:, -BLOCK_SIZE:]
            logits = self(cropped)[:, -1, :] / 0.8

            top_values, _ = torch.topk(
                logits,
                min(20, logits.shape[-1])
            )
            threshold = top_values[:, [-1]]
            logits[logits < threshold] = float("-inf")

            probabilities = F.softmax(logits, dim=-1)
            next_token = torch.multinomial(probabilities, 1)
            idx = torch.cat((idx, next_token), dim=1)

            if stop_token_id is not None and next_token.item() == stop_token_id:
                break

        return idx


def load_rex():
    model_file = find_model_file()

    if model_file.stat().st_size < 1000:
        raise RuntimeError(f"Model dosyasi bozuk: {model_file}")

    try:
        checkpoint = torch.load(
            model_file,
            map_location=DEVICE,
            weights_only=True
        )
    except TypeError:
        checkpoint = torch.load(model_file, map_location=DEVICE)

    required = {"model_state_dict", "vocab_size", "stoi", "itos"}
    missing = required.difference(checkpoint.keys())

    if missing:
        raise RuntimeError(
            "Model dosyasinda eksik alanlar var: "
            + ", ".join(sorted(missing))
        )

    stoi = checkpoint["stoi"]
    itos = {int(k): v for k, v in checkpoint["itos"].items()}

    model = REXTransformer(int(checkpoint["vocab_size"])).to(DEVICE)
    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()

    print(f"REX modeli yuklendi: {model_file}")
    return model, stoi, itos


def generate_answer(model, stoi, itos, prompt):
    prompt = normalize_text(prompt)

    if not prompt:
        return "Bir mesaj yazmalisin."

    formatted_prompt = f"Kullanici: {prompt}\nREX:"

    if any(char not in stoi for char in formatted_prompt):
        return "Bu karakterlerden bazilarini henuz tanimiyorum."

    tokens = [stoi[char] for char in formatted_prompt]
    context = torch.tensor([tokens], dtype=torch.long, device=DEVICE)

    newline_id = stoi.get("\n")

    with torch.no_grad():
        output = model.generate(
            context,
            max_new_tokens=120,
            stop_token_id=newline_id
        )[0]

    answer = "".join(
        itos[int(token)]
        for token in output[len(tokens):].cpu()
    )

    answer = answer.split("\n")[0].strip()

    if not answer or len(set(answer)) <= 2:
        return "Bu soruya duzgun bir cevap uretemedim."

    return answer


def main():
    model, stoi, itos = load_rex()

    print("REX 2.2 hazir!")

    while True:
        prompt = input("\nSen: ").strip()

        if prompt.lower() == "/cikis":
            break

        print("REX:", generate_answer(model, stoi, itos, prompt))


if __name__ == "__main__":
    main()
