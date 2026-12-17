"""政府開放資料 / 任何公開 CSV 網址轉接器。"""
from datetime import datetime

from analysis.profile import filter_keyword, infer_roles, read_csv_bytes
from core import net
from core.adapter import Adapter
from core.schema import InputSpec, ScrapeResult


class OpenDataCSV(Adapter):
    key = "csv"
    label = "開放資料 CSV"

    def match(self, url):
        low = url.lower()
        return {} if (".csv" in low or "format=csv" in low) else None

    def inputs(self, site):
        return [InputSpec("keyword", "篩選關鍵字(選填)", help="只保留任一欄位含這個字的資料列。"),
                InputSpec("skip_ssl", "略過 SSL 憑證檢查", kind="checkbox", default=False,
                          help="只在可信任的政府網站、且遇到憑證錯誤時才勾選。")]

    def fetch(self, site, values):
        keyword = (values.get("keyword") or "").strip()
        raw = net.safe_download(site["url"], verify=not values.get("skip_ssl"))
        df = filter_keyword(read_csv_bytes(raw), keyword).reset_index(drop=True)
        if df.empty:
            raise RuntimeError(f"沒有任何資料列包含「{keyword}」。請換個關鍵字,或留空看全部資料。")
        return ScrapeResult(label=self.label, title=site["url"], tables={"資料": df}, primary="資料",
                            roles={"資料": infer_roles(df)},
                            meta={"source": site["url"], "keyword": keyword, "slug": "opendata",
                                  "fetched_at": f"{datetime.now():%Y-%m-%d %H:%M}"})
