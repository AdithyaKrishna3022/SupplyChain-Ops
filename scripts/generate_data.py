"""Generate every synthetic dataset into data/. Deterministic for a given --seed."""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from scops.datagen import generate_all  # noqa: E402

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", default=str(ROOT / "data"))
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(exist_ok=True)
    for name, df in generate_all(args.seed).items():
        df.to_csv(out / f"{name}.csv", index=False)
        print(f"{name:22s} {len(df):>8,} rows")
