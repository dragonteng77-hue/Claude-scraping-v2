"""MOMO 購物網轉接器。用一般請求,不做瀏覽器偽裝;被網站擋下時會說明原因並建議改用「上傳 CSV」。
狀態:尚未在真實網站驗證(API 網址、送出內容與回應位置取自使用者提供的 app_1.py)。"""
import re
import time
from datetime import datetime
from urllib.parse import urlparse

import pandas as pd
import requests

from core.adapter import Adapter
from core.net import HEADERS as BASE_HEADERS
from core.schema import InputSpec, ScrapeResult

API_URL = "https://apisearch.momoshop.com.tw/momoSearchCloud/moec/textSearch"
HOME_URL = "https://www.momoshop.com.tw/"
HEADERS = {**BASE_HEADERS,
           "Accept": "application/json, text/plain, */*",
           "Accept-Language": "zh-TW,zh;q=0.9,en;q=0.8",
           "Content-Type": "application/json;charset=UTF-8",
           "Origin": "https://www.momoshop.com.tw", "Referer": "https://www.momoshop.com.tw/"}
BLOCKED_HINT = ("MOMO 沒有接受這次請求,可能是網站會擋非瀏覽器的連線。"
                "建議改在自己的電腦用原本的腳本抓取,再從左側選「上傳 CSV」來分析。")


def build_payload(keyword, page):
    return {"host": "momoshop", "flag": "searchEngine",
            "data": {"searchValue": keyword, "searchType": "1", "cateLevel": "-1", "curPage": str(page),
                     "priceS": "0", "priceE": "9999999", "showType": "chessboardType", "isFuzzy": "0",
                     "rtnCateDatainfo": {"cateCode": "", "cateLv": "-1", "keyword": keyword, "curPage": str(page),
                                         "historyDoPush": "false", "timestamp": int(time.time() * 1000)},
                     "flag": 2018, "serviceCode": "MT01", "addressSearchData": {}}}


class Momo(Adapter):
    key = "momo"
    label = "MOMO 購物網"
    status = "unverified"

    def match(self, url):
        return {} if (urlparse(url).hostname or "").endswith("momoshop.com.tw") else None

    def inputs(self, site):
        return [InputSpec("keyword", "商品名稱", placeholder="例如:行動電源"),
                InputSpec("pages", "最多抓幾頁", kind="int", default=3, min=1, max=10)]

    def fetch(self, site, values):
        keyword = (values.get("keyword") or "").strip()
        if not keyword:
            raise RuntimeError("請輸入商品名稱。")
        rows, notes = [], []
        s = requests.Session()
        try:
            s.get(HOME_URL, headers=HEADERS, timeout=15)          # 取得 cookie(一般瀏覽行為)
        except requests.RequestException as e:
            notes.append(f"取得首頁 cookie 失敗:{e}")
        for page in range(1, int(values.get("pages", 3)) + 1):
            try:
                r = s.post(API_URL, headers=HEADERS, json=build_payload(keyword, page), timeout=20)
            except requests.RequestException as e:
                notes.append(f"第 {page} 頁連線失敗:{e}")
                continue
            if r.status_code != 200:
                notes.append(f"第 {page} 頁 HTTP {r.status_code}")
                if r.status_code in (401, 403, 429):
                    break
                continue
            try:
                goods = r.json().get("rtnSearchData", {}).get("goodsInfoList", [])
            except ValueError:
                notes.append(f"第 {page} 頁回應不是 JSON")
                break
            if not goods:
                notes.append(f"第 {page} 頁沒有資料,停止抓取")
                break
            for g in goods:
                code = g.get("goodsCode")
                rows.append({"頁數": page, "商品名稱": g.get("goodsName", ""), "價格": g.get("goodsPrice", ""),
                             "商品連結": f"https://www.momoshop.com.tw/goods/GoodsDetail.jsp?i_code={code}" if code else ""})
            time.sleep(1)
        df = pd.DataFrame(rows, columns=["頁數", "商品名稱", "價格", "商品連結"])
        if not df.empty:
            df["價格"] = df["價格"].astype(str).str.replace(r"[^\d]", "", regex=True)
            df = df[df["價格"] != ""].copy()
            df["價格"] = df["價格"].astype(int)
            df = df.drop_duplicates(subset=["商品名稱", "價格"]).reset_index(drop=True)
        if df.empty:
            raise RuntimeError(BLOCKED_HINT + (" 詳細:" + ";".join(notes[:3]) if notes else ""))
        roles = {"商品名稱": "name", "價格": "value"}
        if (df["商品連結"] != "").any():
            roles["商品連結"] = "url"
        return ScrapeResult(label=self.label, title=keyword, tables={"商品": df}, primary="商品",
                            roles={"商品": roles}, notes=notes,
                            meta={"source": self.label, "keyword": keyword, "slug": "momo", "brand": True,
                                  "fetched_at": f"{datetime.now():%Y-%m-%d %H:%M}"})
