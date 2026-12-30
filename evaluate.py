"""評分程式:train.csv 上的分層 5-fold CV AUC。寫好後不可修改;不讀 test.csv。

model.py 需提供 build_model(),回傳未訓練的 scikit-learn 分類器(有 predict_proba)。
前處理要放在 Pipeline 裡,才會只用各折的訓練部分估計。
stdout 只輸出平均 AUC;各折分數印到 stderr。
"""
import sys
from pathlib import Path
import pandas as pd
from sklearn.model_selection import StratifiedKFold, cross_val_score
from model import build_model

df = pd.read_csv(Path(__file__).resolve().parent / "data" / "processed" / "train.csv")
X, y = df.drop(columns=["row_id", "TenYearCHD"]), df["TenYearCHD"]
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
scores = cross_val_score(build_model(), X, y, cv=cv, scoring="roc_auc", error_score="raise")
print("folds " + " ".join(f"{s:.4f}" for s in scores) + f" sd {scores.std(ddof=1):.4f}", file=sys.stderr)
print(f"{scores.mean():.6f}")
