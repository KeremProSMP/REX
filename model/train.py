
import json
import random
from pathlib import Path

import torch
import torch.nn as nn
from torch.nn import functional as F

# Sabit rastgelelik
random.seed(42)
torch.manual_seed(42)

# Klasorler
ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "data" / "train.txt"
OUTPUT_DIR = ROOT / "artifacts"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

# Egitim ayarlari
BATCH_SIZE = 16
BLOCK_SIZE = 96
MAX_STEPS = 500
LEARNING_RATE = 0.001
EVAL_INTERVAL = 100

EMBED_DIM = 64
NUM_HEADS = 4
NUM_LAYERS = 2
DROPOUT = 0.1

print("================================")
print("       REX AI EGITIMI")
print("================================")
print("Cihaz:", DEVICE)

# Egitim verisini oku
if not DATA_FILE.exists():
    raise FileNotFoundError("data/train.txt bulunamadi!")

text = DATA_FILE.read_text(encoding="utf-8")

if len(text) < BLOCK_SIZE * 2:
    raise ValueError(
        "Egitim verisi cok kisa! data/train.txt dosyasina daha fazla metin ekle."
    )

# Karakter tabanli tokenizer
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

if len(train_data) <= BLOCK_SIZE + 1:
    raise ValueError("Egitim verisi yetersiz!")

def get_batch(data):
    max_start = len(data) - BLOCK_SIZE - 1
    starts = torch.randint(
        0,
        max_start + 1,
        (BATCH_SIZE,)
    )

    x = torch.stack([
        data[i:i + BLOCK_SIZE] for i in starts
    ])

    y = torch.stack([
        data[i + 1:i + BLOCK_SIZE + 1] for i in starts
    ])

    return x.to(DEVICE), y.to(DEVICE)


# Dikkat mekanizmasi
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

        weights = F.softmax(scores, dim=-1)
        weights = self.dropout(weights)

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


# Bilgi isleme katmani
class FeedForward(nn.Module):
    def __init__(self):
        super().__init__()

        self.net = nn.Sequential(
            nn.Linear(EMBED_DIM, EMBED_DIM * 4),
            nn.ReLU(),
            nn.Linear(EMBED_DIM * 4, EMBED_DIM),
            nn.Dropout(DROPOUT)
        )

    def forward(self, x):
        return self.net(x)


# Transformer blogu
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


# REX modeli
class REXTransformer(nn.Module):
    def __init__(self):
        super().__init__()

        self.token_embedding = nn.Embedding(
            vocab_size,
            EMBED_DIM
        )

        self.position_embedding = nn.Embedding(
            BLOCK_SIZE,
            EMBED_DIM
        )

        self.blocks = nn.Sequential(
            *[Block() for _ in range(NUM_LAYERS)]
        )

        self.final_norm = nn.LayerNorm(EMBED_DIM)
        self.output = nn.Linear(EMBED_DIM, vocab_size)

    def forward(self, idx, targets=None):
        _, length = idx.shape

        positions = torch.arange(
            length,
            device=idx.device
        )

        x = (
            self.token_embedding(idx)
            + self.position_embedding(positions)
        )

        x = self.blocks(x)
        x = self.final_norm(x)

        logits = self.output(x)
        loss = None

        if targets is not None:
            loss = F.cross_entropy(
                logits.reshape(-1, vocab_size),
                targets.reshape(-1)
            )

        return logits, loss

    @torch.no_grad()
    def generate(self, idx, max_new_tokens=200):
        self.eval()

        for _ in range(max_new_tokens):
            idx_crop = idx[:, -BLOCK_SIZE:]

            logits, _ = self(idx_crop)
            logits = logits[:, -1, :]

            probabilities = F.softmax(logits, dim=-1)

            next_token = torch.multinomial(
                probabilities,
                num_samples=1
            )

            idx = torch.cat(
                (idx, next_token),
                dim=1
            )

        self.train()
        return idx


# Modeli olustur
model = REXTransformer().to(DEVICE)

optimizer = torch.optim.AdamW(
    model.parameters(),
    lr=LEARNING_RATE
)

print("Karakter sayisi:", vocab_size)
print(
    "Parametre sayisi:",
    sum(p.numel() for p in model.parameters())
)


def estimate_loss():
    model.eval()
    results = {}

    for name, data in [
        ("train", train_data),
        ("val", val_data)
    ]:
        if len(data) <= BLOCK_SIZE + 1:
            results[name] = float("nan")
            continue

        losses = []

        for _ in range(5):
            x, y = get_batch(data)
            _, loss = model(x, y)
            losses.append(loss.item())

        results[name] = sum(losses) / len(losses)

    model.train()
    return results


# EGITIM DONGUSU
for step in range(MAX_STEPS):

    if step % EVAL_INTERVAL == 0:
        losses = estimate_loss()

        print(
            f"Adim {step}: "
            f"egitim={losses['train']:.4f}, "
            f"dogrulama={losses['val']:.4f}"
        )

    x, y = get_batch(train_data)

    _, loss = model(x, y)

    optimizer.zero_grad(set_to_none=True)
    loss.backward()
    optimizer.step()


print("REX egitimi tamamlandi!")

# Ornek metin uret
model.eval()

start = torch.zeros(
    (1, 1),
    dtype=torch.long,
    device=DEVICE
)

sample = model.generate(
    start,
    max_new_tokens=300
)

generated = "".join(
    itos[int(i)]
    for i in sample[0].cpu()
)

print("\nREX ORNEK CIKTISI:\n")
print(generated)

# Modeli kaydet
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
            "num_layers": NUM_LAYERS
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

print("\nREX model dosyasi kaydedildi!")
print("Model: artifacts/rex-tiny-transformer.pt")
