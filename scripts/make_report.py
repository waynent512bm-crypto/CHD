"""由原始資料產生互動式描述性統計 HTML 報告(只用標準庫)。

用法: python scripts/make_report.py
每次執行都另存新版 report/framingham_描述統計_vN.html,不覆蓋舊版;不寫入 data/raw/。
"""
import csv, datetime, hashlib, io, json, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "framingham.csv"
EXPECTED = "2c0e57dc0361b420becf1facec0a054af06c420eae0ae2faf0fdc8591fadb018"

# 欄名, 中文, 型態(num/cat), 類別標籤
COLS = [
    ("male", "性別", "cat", {"0": "女(推論)", "1": "男(推論)"}),
    ("age", "年齡(歲)", "num", None),
    ("education", "教育程度", "cat", {"1": "高中肄業", "2": "高中/GED", "3": "大學肄業/職校", "4": "大學"}),
    ("currentSmoker", "目前吸菸", "cat", {"0": "否", "1": "是"}),
    ("cigsPerDay", "每日吸菸支數", "num", None),
    ("BPMeds", "使用降血壓藥", "cat", {"0": "否", "1": "是"}),
    ("prevalentStroke", "已有中風", "cat", {"0": "否", "1": "是"}),
    ("prevalentHyp", "已有高血壓", "cat", {"0": "否", "1": "是"}),
    ("diabetes", "糖尿病", "cat", {"0": "否", "1": "是"}),
    ("totChol", "總膽固醇(mg/dL)", "num", None),
    ("sysBP", "收縮壓(mmHg)", "num", None),
    ("diaBP", "舒張壓(mmHg)", "num", None),
    ("BMI", "BMI(kg/m²)", "num", None),
    ("heartRate", "心率(次/分)", "num", None),
    ("glucose", "血糖(mg/dL)", "num", None),
]
# 檢視門檻(本報告自訂,欄位定義檔未提供): 低於下限或高於上限即標記
LIMITS = {
    "age": (20, 100), "cigsPerDay": (0, 60), "totChol": (100, 450), "sysBP": (80, 250),
    "diaBP": (40, 140), "BMI": (15, 50), "heartRate": (40, 130), "glucose": (50, 300),
}
# 欄位之間的檢查: 名稱, 類別, 條件, 說明
CHECKS = [
    ("自述不吸菸,但每日支數 > 0", "矛盾", lambda d: d["currentSmoker"] == 0 and d["cigsPerDay"] > 0, ""),
    ("自述吸菸,但每日支數 = 0", "矛盾", lambda d: d["currentSmoker"] == 1 and d["cigsPerDay"] == 0, ""),
    ("收縮壓 ≤ 舒張壓", "矛盾", lambda d: d["sysBP"] <= d["diaBP"], ""),
    ("使用降血壓藥,但高血壓 = 否", "矛盾", lambda d: d["BPMeds"] == 1 and d["prevalentHyp"] == 0, ""),
    ("高血壓 = 否,但收縮壓 ≥140 或舒張壓 ≥90", "需查證",
     lambda d: d["prevalentHyp"] == 0 and (d["sysBP"] >= 140 or d["diaBP"] >= 90),
     "140/90 為常用臨床切點;定義檔未給本資料的判定條件,單次量測偏高不一定是錯"),
    ("高血壓 = 是,但血壓 <140/90 且未用藥", "需查證",
     lambda d: d["prevalentHyp"] == 1 and d["sysBP"] < 140 and d["diaBP"] < 90 and d["BPMeds"] == 0,
     "可能依其他次量測或病史判定"),
    ("糖尿病 = 否,但血糖 ≥126", "需查證", lambda d: d["diabetes"] == 0 and d["glucose"] >= 126,
     "126 是空腹切點;本資料未說明是否空腹"),
    ("糖尿病 = 是,但血糖 <100", "需查證", lambda d: d["diabetes"] == 1 and d["glucose"] < 100,
     "可能是治療後控制良好"),
]


def num(v):
    return None if v in ("", "NA") else float(v)


def check(cond, d):
    try:
        return bool(cond(d))
    except TypeError:  # 任一欄缺失就無法判定
        return False


def table(head, rows):
    h = "".join(f"<th>{x}</th>" for x in head)
    b = "".join("<tr>" + "".join(f"<td>{x}</td>" for x in r) + "</tr>" for r in rows)
    return f'<div class="scroll"><table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>'


raw = RAW.read_bytes()
sha = hashlib.sha256(raw).hexdigest()
if sha != EXPECTED:
    raise SystemExit(f"原始資料 SHA-256 與 CLAUDE.md 記錄不符: {sha}")
text = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline="")))
data = [{k: num(v) for k, v in r.items()} for r in text]
N = len(data)
y = [int(d["TenYearCHD"]) for d in data]
n1 = sum(y)

blank = sum(v == "" for r in text for v in r.values())
na = sum(v == "NA" for r in text for v in r.values())
any_missing = sum(any(v is None for v in d.values()) for d in data)
dups = N - len({tuple(r.values()) for r in text})

pct = lambda a, b: f"{a / b:.1%}" if b else "—"
miss_rows, range_rows = [], []
for c, zh, kind, labels in COLS + [("TenYearCHD", "10 年冠心病", "cat", {"0": "否", "1": "是"})]:
    m = [i for i, d in enumerate(data) if d[c] is None]
    miss_rows.append((c, zh, len(m), pct(len(m), N), f"{pct(sum(y[i] for i in m), len(m))}({sum(y[i] for i in m)}/{len(m)})" if m else "—"))
    present = [d[c] for d in data if d[c] is not None]
    if labels:
        bad = sum(str(int(v)) not in labels or v != int(v) for v in present)
        range_rows.append((c, "只能是 " + "/".join(labels), bad, "—", "—", bad))
    else:
        lo, hi = LIMITS[c]
        low, high = sum(v < lo for v in present), sum(v > hi for v in present)
        neg = sum(v < 0 if c == "cigsPerDay" else v <= 0 for v in present)
        range_rows.append((c, f"{lo} – {hi}", neg, low, high, low + high))

check_rows = [(name, kind, sum(check(f, d) for d in data), note or "—") for name, kind, f, note in CHECKS]

now = datetime.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %z")
git = lambda *a: subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, encoding="utf-8").stdout.strip()
data_commit = git("log", "-1", "--format=%h", "--", "data/raw/framingham.csv") or "未知"

out_dir = ROOT / "report"
out_dir.mkdir(exist_ok=True)
ver = 1 + max([int(m[1]) for p in out_dir.glob("*.html") if (m := re.search(r"_v(\d+)\.html$", p.name))], default=0)
out = out_dir / f"framingham_描述統計_v{ver}.html"

payload = {
    "cols": [{"id": c, "zh": zh, "kind": k, "labels": l, "lim": LIMITS.get(c)} for c, zh, k, l in COLS],
    "y": y,
    "v": {c: [d[c] for d in data] for c, *_ in COLS},
}
parts = {
    "VER": f"v{ver}", "NOW": now, "SHA": sha, "COMMIT": data_commit, "N": f"{N:,}", "NCOL": str(len(text[0])),
    "N1": f"{n1:,}", "P1": pct(n1, N), "N0": f"{N - n1:,}", "P0": pct(N - n1, N),
    "NA": f"{na:,}", "BLANK": str(blank), "ANY": f"{any_missing:,}", "PANY": pct(any_missing, N), "DUP": str(dups),
    "MISS": table(["欄名", "中文", "缺失筆數", "缺失比例", "缺失者的 CHD 比例"], miss_rows),
    "RANGE": table(["欄名", "檢視門檻 / 合法值", "不可能值(≤0 或非法代碼)", "低於下限", "高於上限", "合計標記"], range_rows),
    "CHECK": table(["檢查", "類別", "筆數", "說明"], check_rows),
    "DATA": json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
}
page = (ROOT / "scripts" / "report_template.html").read_text(encoding="utf-8")
for k, v in parts.items():
    page = page.replace("{{" + k + "}}", v)
with out.open("x", encoding="utf-8") as f:
    f.write(page)
sys.stdout.reconfigure(encoding="utf-8")
print(out)
for r in miss_rows:
    print("miss", r)
for r in range_rows:
    print("range", r)
for r in check_rows:
    print("check", r[:3])
print("na", na, "blank", blank, "any_missing", any_missing, "dups", dups)
