
import json
import random
import sys
from pathlib import Path

import torch
import torch.nn as nn
from torch.nn import functional as F

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

random.seed(42)
torch.manual_seed(42)

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "data" / "train.txt"
OUTPUT_DIR = ROOT / "artifacts"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

# REX 2.0 model ayarlari
BATCH_SIZE = 16
BLOCK_SIZE = 192
MAX_STEPS = 1500
LEARNING_RATE = 0.0003
EVAL_INTERVAL = 150

EMBED_DIM = 96
NUM_HEADS = 4
NUM_LAYERS = 3
DROPOUT = 0.1

print("=== REX 2.0 EGITIMI ===")
print("Cihaz:", DEVICE)

if not DATA_FILE.exists():
    raise FileNotFoundError("data/train.txt bulunamadi!")

text = DATA_FILE.read_text(encoding="utf-8")

if len(text) < BLOCK_SIZE * 3:
    raise ValueError(
        "Egitim verisi cok kisa. data/train.txt dosyasina "
        "daha fazla Turkce ornek ekle."
    )

chars = sorted(set(text))
vocab_size = len(chars)

stoi = {ch: i for i, ch in enumerate(chars)}
itos = {i: ch for ch, i in stoi.items()}

encoded = torch.tensor(
    [stoi[ch] for ch in text],
    dtype=torch.long
)

split = int(len(encoded) * 0.9)
train_data = encoded[:split]
val_data = encoded[split:]

if len(train_data) <= BLOCK_SIZE or len(val_data) <= BLOCK_SIZE:
    raise ValueError("Egitim veya dogrulama verisi yetersiz!")


def get_batch(data):
    starts = torch.randint(
        0,
        len(data) - BLOCK_SIZE - 1,
        (BATCH_SIZE,)
    )

    x = torch.stack([
        data[i:i + BLOCK_SIZE] for i in starts
    ])

    y = torch.stack([
        data[i + 1:i + BLOCK_SIZE + 1] for i in starts
    ])

    return x.to(DEVICE), y.to(DEVICE)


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
        x = x + self.feed_forward(self.norm2(x))
        return x


class REXTransformer(nn.Module):
    def __init__(self):
        super().__init__()

        self.token_embedding = nn.Embedding(vocab_size, EMBED_DIM)
        self.position_embedding = nn.Embedding(BLOCK_SIZE, EMBED_DIM)

        self.blocks = nn.Sequential(
            *[Block() for _ in range(NUM_LAYERS)]
        )

        self.final_norm = nn.LayerNorm(EMBED_DIM)
        self.output = nn.Linear(EMBED_DIM, vocab_size)

    def forward(self, idx, targets=None):
        _, length = idx.shape
        positions = torch.arange(length, device=idx.device)

        x = (
            self.token_embedding(idx)
            + self.position_embedding(positions)
        )

        x = self.blocks(x)
        logits = self.output(self.final_norm(x))

        loss = None
        if targets is not None:
            loss = F.cross_entropy(
                logits.reshape(-1, vocab_size),
                targets.reshape(-1)
            )

        return logits, loss

    @torch.no_grad()
    def generate(self, idx, max_new_tokens=150):
        self.eval()

        for _ in range(max_new_tokens):
            cropped = idx[:, -BLOCK_SIZE:]
            logits, _ = self(cropped)

            probabilities = F.softmax(
                logits[:, -1, :],
                dim=-1
            )

            next_token = torch.multinomial(probabilities, 1)
            idx = torch.cat((idx, next_token), dim=1)

        return idx


model = REXTransformer().to(DEVICE)

optimizer = torch.optim.AdamW(
    model.parameters(),
    lr=LEARNING_RATE,
    weight_decay=0.01
)

parameter_count = sum(
    p.numel() for p in model.parameters()
)

print("Karakter sayisi:", vocab_size)
print("Parametre sayisi:", parameter_count)


@torch.no_grad()
def estimate_loss():
    model.eval()
    results = {}

    for name, data in [
        ("egitim", train_data),
        ("dogrulama", val_data)
    ]:
        losses = []

        for _ in range(5):
            x, y = get_batch(data)
            _, loss = model(x, y)
            losses.append(loss.item())

        results[name] = sum(losses) / len(losses)

    model.train()
    return results


model.train()

for step in range(MAX_STEPS):
    if step % EVAL_INTERVAL == 0:
        losses = estimate_loss()
        print(
            f"Adim {step}/{MAX_STEPS} | "
            f"Egitim: {losses['egitim']:.4f} | "
            f"Dogrulama: {losses['dogrulama']:.4f}"
        )

    x, y = get_batch(train_data)

    _, loss = model(x, y)

    optimizer.zero_grad(set_to_none=True)
    loss.backward()

    torch.nn.utils.clip_grad_norm_(
        model.parameters(),
        max_norm=1.0
    )

    optimizer.step()

print("Egitim tamamlandi!")

model.eval()

torch.save(
    {
        "model_state_dict": model.state_dict(),
        "vocab_size": vocab_size,
        "stoi": stoi,
        "itos": itos,
        "config": {
            "block_size": BLOCK_SIZE,
            "embed_dim": EMBED_DIM,
            "num_heads": NUM_HEADS,
            "num_layers": NUM_LAYERS,
            "dropout": DROPOUT
        }
    },
    OUTPUT_DIR / "rex-tiny-transformer.pt"
)

with open(
    OUTPUT_DIR / "vocab.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(
        {"stoi": stoi, "itos": itos},
        file,
        ensure_ascii=False,
        indent=2
    )

print("Model kaydedildi: artifacts/rex-tiny-transformer.pt")
