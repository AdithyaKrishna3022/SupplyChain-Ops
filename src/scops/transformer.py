"""A small Transformer-encoder forecaster for weekly SKU demand (PyTorch, CPU-friendly).

Design, kept deliberately small so it trains in minutes on a laptop:
- Global model over all SKUs. Each series is scaled by its context mean so candy and lipstick share weights.
- Input per week: scaled units, promo days, week-of-year sin/cos. Plus a learned SKU-category embedding.
- Encoder over the context window -> pooled -> direct multi-horizon head that outputs quantiles.
- Pinball (quantile) loss, so the model gives P10/P50/P90 for safety stock, not just a point.
"""
from __future__ import annotations

import math

import numpy as np
import torch
from torch import nn

QUANTILES = (0.1, 0.5, 0.9)


def make_windows(units: np.ndarray, promo: np.ndarray, weekofyear: np.ndarray, cat_ids: np.ndarray,
                 context: int = 26, horizon: int = 8, stride: int = 2):
    """units/promo: (n_series, T). Returns tensors for every window that fits."""
    X, Y, C, S = [], [], [], []
    n, T = units.shape
    woy = 2 * math.pi * weekofyear / 52.0
    for i in range(n):
        for t in range(context, T - horizon + 1, stride):
            ctx = units[i, t - context:t]
            scale = max(ctx.mean(), 1e-3)
            feats = np.stack([ctx / scale, promo[i, t - context:t] / 7.0,
                              np.sin(woy[t - context:t]), np.cos(woy[t - context:t])], axis=1)
            X.append(feats)
            Y.append(units[i, t:t + horizon] / scale)
            C.append(cat_ids[i])
            S.append(scale)
    return (torch.tensor(np.array(X), dtype=torch.float32), torch.tensor(np.array(Y), dtype=torch.float32),
            torch.tensor(C, dtype=torch.long), torch.tensor(S, dtype=torch.float32))


class DemandTransformer(nn.Module):
    def __init__(self, n_features=4, n_cats=32, d_model=32, n_heads=4, n_layers=2, context=26, horizon=8,
                 dropout=0.1, quantiles=QUANTILES):
        super().__init__()
        self.horizon, self.quantiles = horizon, quantiles
        self.inp = nn.Linear(n_features, d_model)
        self.pos = nn.Parameter(torch.randn(1, context, d_model) * 0.02)
        self.cat = nn.Embedding(n_cats, d_model)
        layer = nn.TransformerEncoderLayer(d_model, n_heads, dim_feedforward=4 * d_model, dropout=dropout, batch_first=True)
        self.encoder = nn.TransformerEncoder(layer, n_layers)
        self.head = nn.Sequential(nn.Linear(2 * d_model, d_model), nn.GELU(), nn.Linear(d_model, horizon * len(quantiles)))

    def forward(self, x, cat):
        h = self.inp(x) + self.pos + self.cat(cat).unsqueeze(1)
        h = self.encoder(h)
        pooled = torch.cat([h[:, -1], h.mean(1)], dim=-1)  # last step + average: recent level and pattern
        return self.head(pooled).view(-1, self.horizon, len(self.quantiles))


def pinball_loss(pred, y, quantiles=QUANTILES):
    losses = []
    for k, q in enumerate(quantiles):
        e = y - pred[..., k]
        losses.append(torch.maximum(q * e, (q - 1) * e))
    return torch.stack(losses).mean()


def train(model, X, Y, C, epochs=15, lr=2e-3, batch=256, weight_decay=1e-4, val_frac=0.15, seed=0, verbose=True):
    """Adam + cosine LR + early stopping on a time-ordered validation tail. Returns the training history."""
    torch.manual_seed(seed)
    n_val = int(len(X) * val_frac)
    idx = torch.randperm(len(X) - n_val)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=weight_decay)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    best, best_state, hist = float("inf"), None, []
    Xv, Yv, Cv = X[-n_val:], Y[-n_val:], C[-n_val:]
    for ep in range(epochs):
        model.train()
        tot = 0.0
        for b in range(0, len(idx), batch):
            j = idx[b:b + batch]
            opt.zero_grad()
            loss = pinball_loss(model(X[j], C[j]), Y[j])
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            tot += loss.item() * len(j)
        sched.step()
        model.eval()
        with torch.no_grad():
            vl = pinball_loss(model(Xv, Cv), Yv).item()
        hist.append({"epoch": ep + 1, "train_loss": tot / len(idx), "val_loss": vl})
        if verbose:
            print(f"epoch {ep + 1:2d}  train {tot / len(idx):.4f}  val {vl:.4f}")
        if vl < best:
            best, best_state = vl, {k: v.clone() for k, v in model.state_dict().items()}
    model.load_state_dict(best_state)
    return hist


@torch.no_grad()
def predict(model, X, C, scale):
    model.eval()
    return (model(X, C) * scale.view(-1, 1, 1)).clamp(min=0).numpy()


def dynamic_quantize(model):
    """Post-training int8 quantisation of Linear layers: smaller and faster on CPU, usually at tiny accuracy cost."""
    torch.backends.mha.set_fastpath_enabled(False)  # the fused encoder fast path can't read quantised weights
    if torch.backends.quantized.engine == "none":  # Apple Silicon ships no default engine; x86 uses fbgemm/x86
        engines = torch.backends.quantized.supported_engines
        torch.backends.quantized.engine = next(e for e in ("qnnpack", "x86", "fbgemm") if e in engines)
    return torch.ao.quantization.quantize_dynamic(model, {nn.Linear}, dtype=torch.qint8)


def n_params(model) -> int:
    return sum(p.numel() for p in model.parameters())
