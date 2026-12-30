"""彙整全部分析結果成一份互動 HTML 報告(只用標準庫;另呼叫 evaluate.py 核對 CV 分數)。

用法: python scripts/make_final_report.py [--repo https://github.com/OWNER/REPO]
不重跑 final_test.py;test 結果讀 autoresearch/*/test_result.txt。另存新版,不覆蓋。
"""
import ast, csv, datetime, json, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = "scripts/final_report_template.html"


def rd(rel):
    return (ROOT / rel).read_text(encoding="utf-8-sig")


def rows(rel):
    with (ROOT / rel).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True,
                          encoding="utf-8", check=True).stdout.strip()


repo = sys.argv[sys.argv.index("--repo") + 1].rstrip("/") if "--repo" in sys.argv else None
loop = next((ROOT / "autoresearch").glob("loop-*")).relative_to(ROOT).as_posix()

# ---- 資料 ----
raw = rows("data/raw/framingham.csv")
clean = rows("QC/framingham_clean_v1.csv")
cols = list(raw[0])
miss = lambda data, c: sum(r[c] in ("", "NA") for r in data)
complete = lambda data: sum(all(v not in ("", "NA") for v in r.values()) for r in data)

# 檢視門檻直接取自描述統計程式,避免兩邊不一致
tree = ast.parse(rd("scripts/make_report.py"))
limits = next(ast.literal_eval(n.value) for n in tree.body
              if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "LIMITS")
flags = {c: sum(r[c] != "NA" and not lo <= float(r[c]) <= hi for r in raw) for c, (lo, hi) in limits.items()}

iters = []
for line in rd(f"{loop}/results.tsv").splitlines():
    if line[:1].isdigit():
        i, _, commit, metric, delta, _, folds, status, desc = line.split("\t")
        nums = [float(x) for x in folds.split()[1:6]]
        iters.append({"i": int(i), "commit": commit, "auc": float(metric), "delta": float(delta),
                      "folds": nums, "sd": float(folds.split()[-1]), "status": status, "desc": desc})

test_txt = rd(f"{loop}/test_result.txt").strip()
auc = {m[1]: [float(m[2]), float(m[3]), float(m[4])]
       for m in re.finditer(r"^(baseline|final) AUC ([\d.]+) 95% CI ([\d.]+)-([\d.]+)", test_txt, re.M)}
diff = [float(x) for x in re.search(r"final-baseline ([+-][\d.]+) 95% CI ([+-][\d.]+) to ([+-][\d.]+)", test_txt).groups()]
n_test, n_test_chd = map(int, re.search(r"test n=(\d+) CHD=1 (\d+)", test_txt).groups())

# ---- 一致性核對 ----
cv = float(subprocess.run([sys.executable, "evaluate.py"], cwd=ROOT, capture_output=True, text=True,
                          check=True).stdout.strip())
kept = [r for r in iters if r["status"] in ("keep", "baseline")][-1]
record = rd("QC/資料修改紀錄.md")
checks = [
    ("evaluate.py 重跑的 CV AUC = results.tsv 最後保留分數", abs(cv - kept["auc"]) < 1e-6),
    ("完整列數與 QC/資料修改紀錄.md 一致",
     f"| 清理前 | {len(raw):,} | {complete(raw):,} |" in record and f"| 清理後 | {len(clean):,} | {complete(clean):,} |" in record),
    ("test_result.txt 解析到基準與最終兩列", set(auc) == {"baseline", "final"}),
]
bad = [name for name, ok in checks if not ok]
if bad:
    raise SystemExit(f"數字不一致: {bad}")

# ---- 程式碼位置(以內容搜尋行號,避免手動填錯) ----
sources = {}


def ref(path, first, last=None):
    lines = sources.setdefault(path, rd(path).splitlines())
    a = next(i for i, s in enumerate(lines) if first in s)
    b = next(i for i in range(a, len(lines)) if (last or first) in lines[i])
    return {"file": path, "a": a + 1, "b": b + 1}


def draw(name):
    return ref(TEMPLATE, f"// <{name}>", f"// </{name}>")


raw_ref = ref("scripts/make_final_report.py", 'raw = rows("data/raw/framingham.csv")', "complete = lambda data")
figs = {
    "outcome": [raw_ref, draw("outcome")],
    "missing": [raw_ref, draw("missing")],
    "dist": [raw_ref, draw("dist")],
    "flags": [ref("scripts/make_report.py", "LIMITS = {", "}"),
              ref("scripts/make_final_report.py", "tree = ast.parse", "flags = {"), draw("flags")],
    "beforeafter": [ref("scripts/clean_data.py", "for i, row in enumerate(after):", "kept.append("),
                    ref("scripts/clean_data.py", "complete = lambda rows", "missing = lambda rows"), draw("beforeafter")],
    "chol": [ref("scripts/clean_data.py", "RULES = [", "判為高度可疑"), draw("chol")],
    "rounds": [ref("evaluate.py", "df = pd.read_csv", "print(f\"{scores.mean()"),
               ref(f"{loop}/step.sh", "if m=$(python evaluate.py", "printf"), draw("rounds")],
    "test": [ref("split_data.py", "df = pd.read_csv", "sort_index"),
             ref("model.py", "def add_features", "LogisticRegression(C=0.01"),
             ref("final_test.py", "p = {name:", 'print(f"{k} AUC'), draw("test")],
    "diff": [ref("final_test.py", "rng = np.random", "boot[k].append"),
             ref("final_test.py", "d = np.array(boot", "print(f\"final-baseline"), draw("diff")],
}

sha = None
if repo:
    if git("status", "--porcelain", "--", *sources):
        raise SystemExit("被引用的程式有未 commit 的修改;請先 commit,GitHub 行號才會正確")
    sha = git("rev-parse", "HEAD")

out_dir = ROOT / "report"
ver = 1 + max([int(m[1]) for p in out_dir.glob("framingham_總結報告_v*.html")
               if (m := re.search(r"_v(\d+)\.html$", p.name))], default=0)
payload = {
    "repo": repo, "sha": sha, "figs": figs, "src": sources,
    "cols": cols, "raw": {c: [None if r[c] == "NA" else float(r[c]) for r in raw] for c in cols},
    "missBefore": {c: miss(raw, c) for c in cols}, "missAfter": {c: miss(clean, c) for c in cols},
    "flags": flags, "limits": limits,
    "complete": [complete(raw), complete(clean)], "n": len(raw),
    "changes": rows("QC/逐格修改明細_v1.csv"),
    "cholAfter": [float(r["totChol"]) for r in clean if r["totChol"] != "NA"],
    "iters": iters, "auc": auc, "diff": diff, "nTest": n_test, "nTestChd": n_test_chd,
}
meta = (f"版本 v{ver};產生時間 {datetime.datetime.now().astimezone():%Y-%m-%d %H:%M:%S %z};"
        f"分析程式 commit {git('rev-parse', '--short', 'HEAD')};"
        + (f"GitHub:{repo}" if repo else "尚未提供 GitHub repo,程式連結只開啟報告內的檢視器"))
page = rd(TEMPLATE)
# 模板本身以 JSON 內嵌時需避免 </script> 提早結束
data = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
page = page.replace("{{VER}}", f"v{ver}").replace("{{META}}", meta).replace("{{DATA}}", data)
out = out_dir / f"framingham_總結報告_v{ver}.html"
with out.open("x", encoding="utf-8") as f:
    f.write(page)
sys.stdout.reconfigure(encoding="utf-8")
print(out)
for name, ok in checks:
    print("OK ", name)
for k, v in figs.items():
    print(k, " ".join(f"{r['file']}:{r['a']}-{r['b']}" for r in v))
