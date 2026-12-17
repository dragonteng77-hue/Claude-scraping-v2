"""網址辨識:先做共通檢查,再逐一詢問各轉接器。"""
from urllib.parse import urlparse


def detect(url, adapters):
    """key 可能是 None / invalid / blocked / unsupported,或某個轉接器的 key。"""
    url = (url or "").strip()
    if not url:
        return {"key": None}
    if "://" not in url:
        url = "https://" + url
    p = urlparse(url)
    host = (p.hostname or "").lower()
    if p.scheme not in ("http", "https") or "." not in host:
        return {"key": "invalid"}
    if "shopee" in host:
        return {"key": "blocked", "label": "蝦皮"}
    for a in adapters:
        info = a.match(url)
        if info is not None:
            return {"key": a.key, "label": a.label, "status": a.status, "url": url, **info}
    return {"key": "unsupported", "label": host, "url": url}
