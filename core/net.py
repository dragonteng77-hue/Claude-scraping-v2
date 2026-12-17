"""網路工具:重試、安全下載(擋內網、限制大小)。不含任何網站細節。"""
import io
import ipaddress
import socket
import time
from urllib.parse import urljoin, urlparse

import requests

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; personal-study-scraper/1.0)"}
MAX_BYTES = 20 * 1024 * 1024


class SSLProblem(RuntimeError):
    """網站憑證驗證失敗(可由使用者決定是否略過)。"""


def is_public_host(host):
    """只允許公開網站,擋掉本機、內網、保留位址。"""
    try:
        infos = socket.getaddrinfo(host, None)
    except socket.gaierror:
        return False
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if (ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved
                or ip.is_multicast or ip.is_unspecified):
            return False
    return True


def get(url, params=None, retries=3, headers=None):
    """GET 並重試;全部失敗丟 RuntimeError(錯誤不會被快取)。"""
    last = None
    for i in range(retries):
        try:
            r = requests.get(url, params=params, headers=headers or HEADERS, timeout=15)
            r.raise_for_status()
            return r
        except requests.RequestException as e:
            last = e
            time.sleep(2 ** i)
    raise RuntimeError(str(last))


def safe_download(url, verify=True, max_redirects=3):
    """下載使用者貼的任意網址:逐次檢查轉址、只允許公開網站、限制大小。"""
    cur = url
    for _ in range(max_redirects + 1):
        p = urlparse(cur)
        if p.scheme not in ("http", "https") or not p.hostname or not is_public_host(p.hostname):
            raise RuntimeError("這個網址不是公開網站,基於安全考量不會抓取。請改貼公開的資料網址。")
        try:
            r = requests.get(cur, headers=HEADERS, timeout=20, stream=True,
                             allow_redirects=False, verify=verify)
        except requests.exceptions.SSLError as e:
            raise SSLProblem("網站的 SSL 憑證驗證失敗。若確定是可信任的政府網站,可勾選「略過 SSL 憑證檢查」後重試。") from e
        except requests.RequestException as e:
            raise RuntimeError(str(e)) from e
        if r.status_code in (301, 302, 303, 307, 308):
            cur = urljoin(cur, r.headers.get("Location", ""))
            r.close()
            continue
        try:
            r.raise_for_status()
        except requests.RequestException as e:
            raise RuntimeError(str(e)) from e
        buf, size = io.BytesIO(), 0
        for chunk in r.iter_content(65536):
            size += len(chunk)
            if size > MAX_BYTES:
                raise RuntimeError("檔案超過 20 MB,請改用較小的資料集。")
            buf.write(chunk)
        return buf.getvalue()
    raise RuntimeError("網址轉址次數過多,請確認網址是否正確。")
