
import torch
import torch.nn as nn
from torch.nn import functional as F
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
MODEL_FILE = BASE / "artifacts" / "rex-tiny-transformer.pt"

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

BLOCK_SIZE = 192
EMBED_DIM = 96
NUM_HEADS = 4
NUM_LAYERS = 3
DROPOUT = 0.1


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

        scores = q @ k.transpose(-2, -1)
        scores = scores * (k.shape[-1] ** -0.5)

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
        result = torch.cat(
            [head(x) for head in self.heads],
            dim=-1
        )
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

        x = (
            self.token_embedding(idx)
            + self.position_embedding(positions)
        )

        x = self.blocks(x)
        return self.output(self.final_norm(x))

    @torch.no_grad()
    def generate(self, idx, max_new_tokens=150):
        self.eval()

        for _ in range(max_new_tokens):
            cropped = idx[:, -BLOCK_SIZE:]
            logits = self(cropped)[:, -1, :]

            probabilities = F.softmax(logits, dim=-1)
            next_token = torch.multinomial(probabilities, 1)

            idx = torch.cat((idx, next_token), dim=1)

        return idx


def main():
    if not MODEL_FILE.exists():
        print("Model bulunamadi:", MODEL_FILE)
        return

    checkpoint = torch.load(
        MODEL_FILE,
        map_location=DEVICE,
        weights_only=True
    )

    stoi = checkpoint["stoi"]
    itos = {
        int(k): v
        for k, v in checkpoint["itos"].items()
    }

    model = REXTransformer(checkpoint["vocab_size"]).to(DEVICE)
    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()

    print("================================")
    print("             REX 2.0")
    print("================================")
    print("REX hazir. Cikmak icin /cikis yaz.")
    print("Cihaz:", DEVICE)

    while True:
        prompt = input("\nSen: ").strip()

        if prompt.lower() == "/cikis":
            print("REX kapatiliyor...")
            break

        if not prompt:
            continue

        tokens = [stoi[c] for c in prompt if c in stoi]

        if not tokens:
            print("REX: Bu karakterleri henuz bilmiyorum.")
            continue

        context = torch.tensor(
            [tokens],
            dtype=torch.long,
            device=DEVICE
        )

        with torch.no_grad():
            output = model.generate(
                context,
                max_new_tokens=150
            )[0]

        answer = "".join(
            itos[int(i)]
            for i in output[len(tokens):].cpu()
        )

        print("REX:", answer)


if __name__ == "__main__":
    main()
