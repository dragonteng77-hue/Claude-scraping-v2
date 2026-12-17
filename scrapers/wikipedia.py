"""維基百科條目轉接器:標題、時間線(選填章節)、參考文獻。"""
from datetime import datetime
from urllib.parse import quote, urlparse

import pandas as pd
from bs4 import BeautifulSoup

from core import net
from core.adapter import Adapter
from core.schema import InputSpec, ScrapeResult

LEVELS = {"h2": 2, "h3": 3, "h4": 4, "h5": 5, "h6": 6}


def clean_heading(h):
    for junk in h.select(".mw-editsection"):
        junk.decompose()
    headline = h.select_one(".mw-headline")
    hid = (headline.get("id") if headline else None) or h.get("id")
    return h.get_text(strip=True), hid


def get_content(soup):
    return soup.select_one("#mw-content-text .mw-parser-output") or soup


def block_of(h):
    p = h.parent
    return p if p is not None and "mw-heading" in (p.get("class") or []) else h


def heading_of(el):
    if el.name in LEVELS:
        return el
    if "mw-heading" in (el.get("class") or []):
        return el.find(list(LEVELS))
    return None


def parse_headings(soup):
    rows = []
    for h in get_content(soup).find_all(["h2", "h3", "h4"]):
        text, hid = clean_heading(h)
        rows.append({"層級": h.name, "標題": text, "錨點id": hid})
    return pd.DataFrame(rows, columns=["層級", "標題", "錨點id"])


def parse_timeline(soup, title):
    cols = ["區段", "日期", "說明"]
    if not title:
        return pd.DataFrame(columns=cols)
    found = next((h for h in get_content(soup).find_all(list(LEVELS)) if clean_heading(h)[0] == title), None)
    if found is None:
        return pd.DataFrame(columns=cols)
    level = LEVELS[found.name]
    rows, loose, sub = [], [], ""
    for el in block_of(found).find_next_siblings():
        nh = heading_of(el)
        if nh is not None:
            if LEVELS[nh.name] <= level:
                break
            sub = clean_heading(nh)[0]
            continue
        if el.name == "dl":
            date = ""
            for node in el.find_all(["dt", "dd"], recursive=False):
                text = " ".join(node.get_text(" ", strip=True).split())
                if node.name == "dt":
                    date = text
                else:
                    rows.append({"區段": sub, "日期": date, "說明": text})
        elif el.name in ("p", "ul", "ol"):
            text = " ".join(el.get_text(" ", strip=True).split())
            if text:
                loose.append({"區段": sub, "日期": "", "說明": text})
    return pd.DataFrame(rows or loose, columns=cols)


def parse_references(soup):
    rows = []
    for li in soup.select("ol.references > li"):
        links = [a["href"] for a in li.select("a.external") if a.get("href")]
        text = " ".join(li.get_text(" ", strip=True).split()).lstrip("^ ").strip()
        rows.append({"文字": text, "外部連結數": len(links), "第一個連結": links[0] if links else ""})
    return pd.DataFrame(rows, columns=["文字", "外部連結數", "第一個連結"])


class Wikipedia(Adapter):
    key = "wikipedia"
    label = "維基百科"

    def match(self, url):
        p = urlparse(url)
        host = (p.hostname or "").lower()
        if not host.endswith("wikipedia.org"):
            return None
        segs = [s for s in p.path.split("/") if s]
        return {"host": host, "scheme": p.scheme, "has_entry": len(segs) >= 2}

    def inputs(self, site):
        label = "條目名稱" + ("(網址已含條目,可不填)" if site.get("has_entry") else "")
        return [InputSpec("keyword", label, placeholder="例如:HTML"),
                InputSpec("chapter", "時間線章節名稱(選填)", placeholder="例如:版本時間線")]

    def target_url(self, site, keyword):
        if site.get("has_entry"):
            return site["url"]
        if not keyword:
            raise RuntimeError("這個網址只有維基百科首頁,請在「條目名稱」輸入要抓的條目,例如 HTML。")
        prefix = "zh-tw" if site["host"].startswith("zh.") else "wiki"
        return f"{site['scheme']}://{site['host']}/{prefix}/{quote(keyword.replace(' ', '_'), safe='()')}"

    def fetch(self, site, values):
        keyword, chapter = (values.get("keyword") or "").strip(), (values.get("chapter") or "").strip()
        url = self.target_url(site, keyword)
        r = net.get(url)
        r.encoding = "utf-8"
        soup = BeautifulSoup(r.text, "html.parser")
        tables = {"標題": parse_headings(soup), "時間線": parse_timeline(soup, chapter), "參考文獻": parse_references(soup)}
        return ScrapeResult(label=self.label, title=url, tables=tables, view="wikipedia",
                            meta={"source": self.label, "keyword": keyword, "chapter": chapter, "url": url,
                                  "fetched_at": f"{datetime.now():%Y-%m-%d %H:%M}"})
