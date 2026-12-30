"""清理 Framingham 原始資料,另存新版本到 QC/(只用標準庫)。

用法: python scripts/clean_data.py
讀 data/raw/framingham.csv(唯讀);不插補、不刪列;版本號自動遞增,不覆蓋舊檔。
"""
import csv, datetime, hashlib, io, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "framingham.csv"
EXPECTED = "2c0e57dc0361b420becf1facec0a054af06c420eae0ae2faf0fdc8591fadb018"
QC = ROOT / "QC"

# 改為缺值的規則: 欄名, 條件, 理由
RULES = [
    ("totChol", lambda v: v >= 600,
     "600 與 696 mg/dL 和次高值 464 之間有明顯斷層,資料本身無法查證是量測值或登錄錯誤;判為高度可疑"),
]
# 超出檢視門檻但保留: 欄名, 下限, 上限, 保留理由(門檻與描述統計報告相同)
KEEP = {
    "cigsPerDay": (0, 60, "每日 70 支屬極重度吸菸,並非不可能"),
    "totChol": (100, 450, "453、464 與分布尾端連續(410–439 之後),可能是真實的高膽固醇"),
    "sysBP": (80, 250, "295 與同列舒張壓 135、高血壓=是 一致,符合嚴重高血壓"),
    "diaBP": (40, 140, "142.5 與同列收縮壓 243、高血壓=是 一致"),
    "BMI": (15, 50, "51.3、56.8 屬重度肥胖,臨床上可能"),
    "heartRate": (40, 130, "140、143 次/分可見於心搏過速"),
    "glucose": (50, 300, "高值 9 筆的 diabetes 皆為 1;低值 40–48 可能是低血糖,且不知是否空腹"),
}
COUNTS_NOTE = [  # 欄位間檢查: 名稱, 條件, 處置理由
    ("不吸菸但支數 > 0", lambda d: d["currentSmoker"] == 0 and d["cigsPerDay"] > 0, "無此情形"),
    ("吸菸但支數 = 0", lambda d: d["currentSmoker"] == 1 and d["cigsPerDay"] == 0, "無此情形"),
    ("收縮壓 ≤ 舒張壓", lambda d: d["sysBP"] <= d["diaBP"], "無此情形"),
    ("用降血壓藥但高血壓 = 否", lambda d: d["BPMeds"] == 1 and d["prevalentHyp"] == 0, "無此情形"),
    ("高血壓 = 否但血壓 ≥140/90", lambda d: d["prevalentHyp"] == 0 and (d["sysBP"] >= 140 or d["diaBP"] >= 90),
     "保留:定義檔未給高血壓判定條件,單次量測偏高不代表標記錯誤"),
    ("高血壓 = 是但血壓 <140/90 且未用藥",
     lambda d: d["prevalentHyp"] == 1 and d["sysBP"] < 140 and d["diaBP"] < 90 and d["BPMeds"] == 0,
     "保留:可能依其他次量測或病史判定"),
    ("糖尿病 = 否但血糖 ≥126", lambda d: d["diabetes"] == 0 and d["glucose"] >= 126, "保留:不知是否空腹血糖"),
    ("糖尿病 = 是但血糖 <100", lambda d: d["diabetes"] == 1 and d["glucose"] < 100, "保留:可能是治療後控制良好"),
]


def num(v):
    return None if v in ("", "NA") else float(v)


def holds(f, d):
    try:
        return bool(f(d))
    except TypeError:  # 相關欄位缺失,無法判定
        return False


def write_new(path, header, rows, encoding="utf-8", eol="\n"):
    with path.open("x", encoding=encoding, newline="") as f:
        w = csv.writer(f, lineterminator=eol)
        w.writerow(header)
        w.writerows(rows)


raw = RAW.read_bytes()
if hashlib.sha256(raw).hexdigest() != EXPECTED:
    raise SystemExit("原始資料 SHA-256 與 CLAUDE.md 記錄不符,停止")
eol = "\r\n" if b"\r\n" in raw else "\n"
header, *before = list(csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline="")))
after = [row[:] for row in before]

changes, kept = [], []
for i, row in enumerate(after):
    for col, cond, why in RULES:
        j = header.index(col)
        v = num(row[j])
        if v is not None and cond(v):
            changes.append((i + 1, i + 2, col, row[j], "NA", why))
            row[j] = "NA"
    for col, (lo, hi, why) in KEEP.items():
        v = num(row[header.index(col)])
        if v is not None and not lo <= v <= hi:
            kept.append((i + 1, i + 2, col, row[header.index(col)], f"{lo}–{hi}", why))

QC.mkdir(exist_ok=True)
ver = 1 + max([int(m[1]) for p in QC.iterdir() if (m := re.search(r"_v(\d+)\.\w+$", p.name))], default=0)
clean = QC / f"framingham_clean_v{ver}.csv"
write_new(clean, header, after, eol=eol)
write_new(QC / f"逐格修改明細_v{ver}.csv", ["資料列", "檔案行號", "欄名", "原值", "新值", "理由"], changes, "utf-8-sig")
write_new(QC / f"保留的可疑值_v{ver}.csv", ["資料列", "檔案行號", "欄名", "值", "檢視門檻", "保留理由"], kept, "utf-8-sig")

complete = lambda rows: sum(all(v not in ("", "NA") for v in r) for r in rows)
missing = lambda rows, j: sum(r[j] in ("", "NA") for r in rows)
chd = header.index("TenYearCHD")


def profile(rows):
    full = [r for r in rows if all(v not in ("", "NA") for v in r)]
    n1 = sum(r[chd] == "1" for r in full)
    return f"{len(full):,} 列,CHD=1 有 {n1} 列({n1 / len(full):.1%})"


nums = [{k: num(v) for k, v in zip(header, r)} for r in before]
now = datetime.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %z")
md = [
    f"# 資料修改紀錄 v{ver}", "",
    f"- 產生時間:{now}",
    "- 程式:`scripts/clean_data.py`",
    f"- 輸入:`data/raw/framingham.csv`(唯讀,SHA-256 `{EXPECTED}`)",
    f"- 輸出:`QC/{clean.name}`(SHA-256 `{hashlib.sha256(clean.read_bytes()).hexdigest()}`)",
    f"- 明細:`QC/逐格修改明細_v{ver}.csv`(改動 {len(changes)} 格)、`QC/保留的可疑值_v{ver}.csv`({len(kept)} 格)", "",
    "## 原則", "",
    "1. 只有高度可疑且無法查證的值才改為缺值(`NA`);僅僅「極端」不改。",
    "2. 不插補、不刪列。插補若要做,應在建模時只用訓練資料估計,避免資料洩漏。",
    "3. 原有的 `NA` 維持原樣。", "",
    "## 改為缺值", "", "| 欄名 | 資料列 | 原值 | 理由 |", "|---|---|---|---|",
    *[f"| {c} | {r} | {old} | {why} |" for r, _, c, old, _, why in changes], "",
    "這是判斷而非確定的錯誤:家族性高膽固醇血症等情況可能出現這種數值。若要保留,移除 `RULES` 的 totChol 規則後重跑。", "",
    "## 超出檢視門檻但保留", "",
    "檢視門檻為本專案自訂,欄位定義檔未提供合理範圍。", "",
    "| 欄名 | 門檻 | 保留格數 | 理由 |", "|---|---|---|---|",
    *[f"| {c} | {lo}–{hi} | {sum(k[2] == c for k in kept)} | {why} |" for c, (lo, hi, why) in KEEP.items()], "",
    "## 欄位之間的檢查(清理前)", "", "| 檢查 | 列數 | 處置 |", "|---|---|---|",
    *[f"| {n} | {sum(holds(f, d) for d in nums)} | {why} |" for n, f, why in COUNTS_NOTE], "",
    "## 原有缺值(保留)", "", "| 欄名 | 清理前 | 清理後 |", "|---|---|---|",
    *[f"| {c} | {missing(before, j)} | {missing(after, j)} |" for j, c in enumerate(header) if missing(after, j)], "",
    "缺值代表沒有紀錄,原始檔沒有可還原的資訊;`cigsPerDay` 缺值者皆自述吸菸,不可補 0。", "",
    "## 清理前後完整列數", "", "| | 總列數 | 完整列 | 含缺值列 |", "|---|---|---|---|",
    *[f"| {t} | {len(r):,} | {complete(r):,} | {len(r) - complete(r):,} |" for t, r in (("清理前", before), ("清理後", after))], "",
    f"- 清理前的完整列:{profile(before)}",
    f"- 清理後的完整列:{profile(after)}",
    f"- 清理後若不使用 `glucose` 欄,完整列為 {complete([[v for h, v in zip(header, r) if h != 'glucose'] for r in after]):,} 列。",
]
with (QC / f"資料修改紀錄_v{ver}.md").open("x", encoding="utf-8") as f:
    f.write("\n".join(md) + "\n")
# 不帶版本號的固定檔名(繳交用),內容為最新版
(QC / "資料修改紀錄.md").write_text("\n".join(md) + "\n", encoding="utf-8")

sys.stdout.reconfigure(encoding="utf-8")
print("\n".join(md))
