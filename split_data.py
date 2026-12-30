"""分層切出 20% test set(固定亂數種子)。只需執行一次;檔案已存在就停止。"""
from pathlib import Path
import pandas as pd
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parent
df = pd.read_csv(ROOT / "QC" / "framingham_clean_v1.csv")
train, test = train_test_split(df, test_size=0.2, stratify=df["TenYearCHD"], random_state=2026)
for name, part in (("train", train), ("test", test)):
    with (ROOT / "data" / "processed" / f"{name}.csv").open("x", newline="", encoding="utf-8") as f:
        part.sort_index().to_csv(f, index_label="row_id", lineterminator="\n")
    print(name, len(part), int(part["TenYearCHD"].sum()), f"{part['TenYearCHD'].mean():.4f}")
