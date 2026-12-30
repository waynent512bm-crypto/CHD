# CLAUDE.md

## 專案

以 Framingham Heart Study 子集分析 10 年冠心病風險。
結果變項：`TenYearCHD`（1＝是、0＝否）。欄位定義見 `docs/framingham_欄位定義.md`。

## 規則：不改原始資料（必須遵守）

- `data/raw/` 內的檔案唯讀：不修改、不覆蓋、不改名、不刪除。
- 清理或轉換後的資料另存到 `data/processed/`，用程式（放在 `scripts/`）產生，保留可重現的步驟。
- 原始檔 `data/raw/framingham.csv` 的 SHA-256：
  `2c0e57dc0361b420becf1facec0a054af06c420eae0ae2faf0fdc8591fadb018`
  分析前可用 `sha256sum` 核對。
- 來源：https://raw.githubusercontent.com/GauravPadawe/Framingham-Heart-Study/43cda49873de043c4f155e7cde17d6be9a196d0a/framingham.csv

## 規則：留紀錄（必須遵守）

- 位置：`logs/YYYY-MM-DD.md`，每天一個檔案，同一天追加寫入。
- 開始工作前先讀最新的紀錄；結束或完成重要階段時追加一筆：

```
## HH:MM 任務標題
- 目標：
- 已完成：（修改/新增的檔案、指令與結果）
- 未完成 / 下一步：
- 備註：（決定、問題、待使用者確認事項）
```

- 寫事實，包含失敗與錯誤訊息。
- 不寫入密碼、金鑰等機密。

## 版本控制

- `.env` 與任何機密不可進版控；commit 前看一下 `git status`。
