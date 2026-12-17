"""PChome 24h 轉接器。關鍵字搜尋(q 參數已實測可用)與專區模式(cateid)。"""
import html
import random
import re
import time
from datetime import datetime
from urllib.parse import urlparse

import pandas as pd

from core import net
from core.adapter import Adapter
from core.schema import InputSpec, ScrapeResult

API = "https://ecshweb.pchome.com.tw/search/v4.3/all/results"


class PChome(Adapter):
    key = "pchome"
    label = "PChome 24h"

    def match(self, url):
        p = urlparse(url)
        if not (p.hostname or "").endswith("pchome.com.tw"):
            return None
        m = re.search(r"/region/([A-Za-z0-9]+)", p.path)
        return {"cateid": m.group(1) if m else ""}

    def inputs(self, site):
        note = f"偵測到專區代號 {site['cateid']}:商品名稱留空時,抓取整個專區。" if site.get("cateid") else ""
        return [InputSpec("keyword", "商品名稱", placeholder="例如:行動電源", note=note),
                InputSpec("pages", "最多抓幾頁(每頁最多 100 筆)", kind="int", default=2, min=1, max=5)]

    def fetch(self, site, values):
        keyword = (values.get("keyword") or "").strip()
        cateid = site.get("cateid", "")
        if not keyword and not cateid:
            raise RuntimeError("請輸入商品名稱,或貼上含專區代號的網址(…/region/代號)。")
        base = {"pageCount": 100}
        if keyword:
            base["q"] = keyword
        else:
            base.update(cateid=cateid, sort="hot/dc")
        rows, page = [], 1
        while page <= int(values.get("pages", 2)):
            data = net.get(API, {**base, "page": page}).json()
            prods = data.get("Prods") or []
            if not prods:
                break
            for p in prods:
                rows.append({
                    "商品編號": p.get("Id"),
                    "商品名稱": " ".join((p.get("Name") or "").split()),
                    "價格": p.get("Price"), "原價": p.get("OriginPrice"),
                    "評分": p.get("ratingValue"), "評論數": p.get("reviewCount"),
                    "規格說明": " ".join(html.unescape(p.get("Describe") or "").split()),
                    "商品連結": f"https://24h.pchome.com.tw/prod/{p.get('Id')}",
                })
            if page >= data.get("TotalPage", 1):
                break
            page += 1
            time.sleep(random.uniform(1.0, 2.5))
        df = pd.DataFrame(rows)
        if df.empty:
            raise RuntimeError("沒有找到商品。請換個商品名稱,或確認專區代號。")
        for c in ["價格", "原價", "評分", "評論數"]:
            df[c] = pd.to_numeric(df[c], errors="coerce")
        df = df.dropna(subset=["價格"]).drop_duplicates("商品編號").reset_index(drop=True)
        roles = {"商品名稱": "name", "價格": "value", "商品連結": "url", "評分": "rating"}
        return ScrapeResult(label=self.label, title=keyword or f"專區 {cateid}", tables={"商品": df},
                            primary="商品", roles={"商品": roles},
                            meta={"source": self.label, "keyword": keyword or cateid, "slug": "pchome", "brand": True,
                                  "fetched_at": f"{datetime.now():%Y-%m-%d %H:%M}"})
