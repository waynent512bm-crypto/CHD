# Framingham 10 年冠心病風險預測

用 Framingham Heart Study 子集的 15 個欄位預測 `TenYearCHD`(1=是、0=否)。

- **線上報告:https://waynent512bm-crypto.github.io/CHD/**
- GitHub:https://github.com/waynent512bm-crypto/CHD

## 資料來源

- 資料:[GauravPadawe/Framingham-Heart-Study](https://raw.githubusercontent.com/GauravPadawe/Framingham-Heart-Study/43cda49873de043c4f155e7cde17d6be9a196d0a/framingham.csv),4240 列、16 欄
- 欄位定義:[FraminghamHeartStudy-description.pdf](https://pengdsci.github.io/datasets/FraminghamHeartStudy/FraminghamHeartStudy-description.pdf),整理於 `docs/framingham_欄位定義.md`
- 原始檔 `data/raw/framingham.csv` 不修改

## 主要結果

| 模型 | CV AUC(train,5-fold) | Test AUC(95% CI) |
|---|---|---|
| 基準 logistic regression | 0.7305 | 0.7106(0.6593–0.7560) |
| 最終模型(autoresearch 8 輪後) | 0.7321 | 0.7124(0.6616–0.7580) |

- Test 差值 +0.0018(95% CI −0.0112 到 +0.0172)跨 0:**沒有證據顯示最終模型比基準好**。
- 遺漏值 645 格(`NA`);清理只把 `totChol` 600、696 改為缺值,完整列 3658 → 3657。
- 限制:清理與描述統計在切分前用全部資料做;只評估 AUC,未做校準與外部驗證。

## 報告位置

- 總結互動報告(四個階段、含程式位置):`report/framingham_總結報告_v*.html`(取版本號最大者)
- 描述統計:`report/framingham_描述統計_v2.html`
- 模型改進紀錄:`report/模型改進紀錄.md`
- 資料修改紀錄與逐格明細:`QC/`
- autoresearch 每輪紀錄:`autoresearch/loop-261231-0329/results.tsv`(實驗分支 `autoresearch/chd-model`)
- 執行紀錄:`logs/`

## 重跑指令

Python 3.12,在專案根目錄執行。

```
pip install -r requirements.txt
python scripts/make_report.py        # 描述統計報告(另存新版)
python scripts/clean_data.py         # 清理,QC/ 另存新版
python split_data.py                 # 切分;data/processed/ 已有檔案時會停止
python evaluate.py                   # 5-fold CV AUC,應為 0.732105
python final_test.py                 # 只用於核對 test 數字,不可據此改模型
python scripts/make_final_report.py  # 總結報告(另存新版)
```

`final_test.py` 需要完整的 git 歷史(讀取基準版本的 `model.py`)。
