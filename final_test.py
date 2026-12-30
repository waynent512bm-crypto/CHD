"""autoresearch 結束後的一次性 test set 評估:基準模型 vs 最終模型。"""
import hashlib, subprocess, sys, types
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
from model import build_model

ROOT = Path(__file__).resolve().parent
BASELINE_COMMIT = "6bef6e6"
TEST_SHA = "1648d07656b084e67af08ee724d8c2bc40c5254e560d859ba284a63ad2d9b0d1"

raw = (ROOT / "data" / "processed" / "test.csv").read_bytes()
assert hashlib.sha256(raw).hexdigest() == TEST_SHA, "test.csv 已被更動"
base = types.ModuleType("baseline")
exec(subprocess.check_output(["git", "show", f"{BASELINE_COMMIT}:model.py"], cwd=ROOT).decode("utf-8"), base.__dict__)

load = lambda n: pd.read_csv(ROOT / "data" / "processed" / f"{n}.csv")
tr, te = load("train"), load("test")
Xtr, Xte = (d.drop(columns=["row_id", "TenYearCHD"]) for d in (tr, te))
ytr, yte = tr["TenYearCHD"], te["TenYearCHD"].to_numpy()
p = {name: build().fit(Xtr, ytr).predict_proba(Xte)[:, 1]
     for name, build in (("baseline", base.build_model), ("final", build_model))}

rng = np.random.default_rng(0)
boot = {k: [] for k in p}
for _ in range(2000):
    i = rng.integers(0, len(yte), len(yte))
    for k in p:
        boot[k].append(roc_auc_score(yte[i], p[k][i]))
sys.stdout.reconfigure(encoding="utf-8")
print(f"test n={len(yte)} CHD=1 {yte.sum()}")
for k in p:
    lo, hi = np.percentile(boot[k], [2.5, 97.5])
    print(f"{k} AUC {roc_auc_score(yte, p[k]):.4f} 95% CI {lo:.4f}-{hi:.4f}")
d = np.array(boot["final"]) - np.array(boot["baseline"])
lo, hi = np.percentile(d, [2.5, 97.5])
print(f"final-baseline {roc_auc_score(yte, p['final']) - roc_auc_score(yte, p['baseline']):+.4f} 95% CI {lo:+.4f} to {hi:+.4f}")
