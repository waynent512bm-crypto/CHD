# Framingham Heart Study 欄位定義

適用 `framingham.csv`（4240 列、16 欄、有標題列）。
來源：https://pengdsci.github.io/datasets/FraminghamHeartStudy/FraminghamHeartStudy-description.pdf（1 頁）

| 欄 | 欄名 | 原文說明 | 中文 | 資料中的值（實測） | 缺失 |
|---|---|---|---|---|---|
| 1 | male | the gender of the observations (sex) | 性別 | 0 / 1 | 0 |
| 2 | age | Age at the time of medical examination in years | 檢查時年齡（歲） | 32–70 | 0 |
| 3 | education | Some high school (1), high school/GED (2), some college/vocational school (3), college (4) | 教育程度：1 高中肄業、2 高中或 GED、3 大學肄業或職業學校、4 大學 | 1–4 | 105 |
| 4 | currentSmoker | Current cigarette smoking at the time of examinations | 檢查時是否吸菸 | 0 / 1 | 0 |
| 5 | cigsPerDay | Number of cigarettes smoked each day | 每日吸菸支數 | 0–70 | 29 |
| 6 | BPMeds（PDF 寫作 BPmeds） | Use of Anti-hypertensive medication at exam | 是否使用降血壓藥 | 0 / 1 | 53 |
| 7 | prevalentStroke | Prevalent Stroke (0 = free of disease) | 是否已有中風（0＝無） | 0 / 1 | 0 |
| 8 | prevalentHyp | Prevalent Hypertensive. Subject was defined as hypertensive if treated | 是否已有高血壓 | 0 / 1 | 0 |
| 9 | diabetes | Diabetic according to criteria of first exam treated | 是否糖尿病 | 0 / 1 | 0 |
| 10 | totChol | Total cholesterol (mg/dL) | 總膽固醇 | 107–696 | 50 |
| 11 | sysBP | Systolic Blood Pressure (mmHg) | 收縮壓 | 83.5–295 | 0 |
| 12 | diaBP | Diastolic blood pressure (mmHg) | 舒張壓 | 48–142.5 | 0 |
| 13 | BMI | weight (kg)/height (m)^2 | 身體質量指數 | 15.54–56.8 | 19 |
| 14 | heartRate | Heart rate (beats/minute) | 心率（次/分） | 44–143 | 1 |
| 15 | glucose | Blood glucose level (mg/dL) | 血糖 | 40–394 | 388 |
| 16 | TenYearCHD | response variable: The 10 year risk of coronary heart disease (CHD) | 預測目標：10 年冠心病風險 | 0 / 1（0=3596、1=644） | 0 |

## 結果變項

`TenYearCHD`：10 年冠心病風險，1＝是（644 人，15.2%）、0＝否（3596 人，84.8%）。0/1 編碼由使用者指定，PDF 未寫。

## PDF 沒有交代清楚的地方

- `male`：未寫 0/1 的意義；依欄名推論 1＝男性。
- 除 `prevalentStroke` 外，二元欄位未寫編碼；1＝是為推論。
- `prevalentHyp`、`diabetes` 的判定條件敘述不完整（只提到 "treated"），未給血壓或血糖門檻。
- 未說明缺失值的表示方式、`glucose` 是否空腹。

值域與缺失筆數是由 CSV 計算，不是 PDF 的內容。
