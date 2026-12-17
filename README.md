# 通用爬蟲 app

貼網址(或上傳 CSV)→ 辨識網站 → 輸入名稱 → 抓取 → 自動篩選 / 摘要 / 圖表 → 下載 CSV

## 執行
```
pip install -r requirements.txt
streamlit run app.py
```

## 資料夾
```
app.py                 主檔:畫面(左側控制台 + 右側結果),不含任何網站細節
core/                  net.py 安全下載與重試 / schema.py 標準資料格式 / registry.py 網址辨識
scrapers/              一個網站一個檔:pchome.py、momo.py、wikipedia.py、opendata_csv.py
                       __init__.py 的 ADAPTERS 是「已啟用清單」
analysis/              profile.py 欄位判斷 / enrich.py 品牌 / brands.csv 品牌別名
                       filters.py 自動篩選 / charts.py 圖表 / pipeline.py 共同處理
ui/                    theme.py 顏色(石墨灰)/ views.py 結果畫面
```

## 新增一個網站
1. 在 `scrapers/` 新增檔案,繼承 `core.adapter.Adapter`,實作 `match`(辨識網址)、`inputs`(需要哪些輸入)、`fetch`(回傳 `ScrapeResult`)。
2. 在 `scrapers/__init__.py` 的 `ADAPTERS` 清單加上它。`app.py` 不用改。
3. `fetch` 失敗時丟 `RuntimeError`,訊息要讓使用者知道下一步。

## 停用一個網站
從 `scrapers/__init__.py` 的 `ADAPTERS` 拿掉即可。

## 品牌清單
`analysis/brands.csv` 兩欄:別名,品牌。例如「華碩,ASUS」。新增後重新啟動即可。
字典內的品牌一律保留;字典外的,出現不到 3 筆會併入「其他」。

## 部署到 Streamlit Cloud
- 只需要 `requirements.txt`。`requirements-local.txt` 是本機加強版(階段三才用)。
- 想限制使用者:在 App settings → Secrets 加上 `APP_PASSWORD = "你的密碼"`,就會要求輸入密碼。
- 兩次抓取之間至少間隔 8 秒(`app.py` 的 `COOLDOWN_SECONDS`)。
- 雲端不會保留 app 執行中產生的檔案;請下載 CSV 自行保存,日後可用「上傳 CSV」再分析。

## 關於 MOMO
MOMO 轉接器使用一般請求,不做瀏覽器偽裝,尚未在真實網站驗證。被擋時畫面會說明原因,
建議改在自己的電腦用原本的腳本抓取,再用「上傳 CSV」分析。
