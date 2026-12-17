"""衍生欄:品牌。別名放在 brands.csv(別名,品牌),可自行新增。"""
import re
from pathlib import Path

import pandas as pd

BRANDS_CSV = Path(__file__).with_name("brands.csv")
TAG_WORDS = ("福利品", "宅配免運", "免運", "現貨", "新品", "限時", "熱銷", "特價", "優惠", "領券",
             "搶購", "預購", "整新", "展示", "出清", "公司貨", "原廠", "組合", "加贈", "贈")
GENERIC_WORDS = ("筆電", "電腦", "保護", "支架", "收納", "防震", "內袋", "配件", "背包", "行動電源", "充電", "耳機")
HEAD_CHARS = 24
_PATTERNS = None


def _load_patterns():
    global _PATTERNS
    if _PATTERNS is None:
        rows = pd.read_csv(BRANDS_CSV, encoding="utf-8-sig")
        pats = []
        for alias, brand in zip(rows["別名"], rows["品牌"]):
            alias = str(alias).strip()
            if alias.isascii():
                rx = re.compile(rf"(?<![A-Za-z0-9]){re.escape(alias)}(?![A-Za-z0-9])", re.I)
            else:
                rx = re.compile(re.escape(alias), re.I)
            pats.append((rx, str(brand).strip(), len(alias)))
        _PATTERNS = pats
    return _PATTERNS


def brand_info(name):
    """回傳 (品牌, 是否為字典內的已知品牌)。先在名稱開頭比對品牌字典(跳過「適用 Apple」這類配件說明);沒中再取第一個像品牌的詞。"""
    s = str(name).strip()
    head = s[:HEAD_CHARS]
    best = None
    for rx, brand, n in _load_patterns():
        for m in rx.finditer(head):
            if re.search(r"(適用|相容|適配|for|fit|compatible with)[\s:：]*$", head[:m.start()], re.I):
                continue
            key = (m.start(), -n)
            if best is None or key < best[0]:
                best = (key, brand)
            break
    if best:
        return best[1], True
    for p in re.split(r"[\u3010\u3011\[\]()\uff08\uff09/\s,\uff0c\u3001+\uff0b]+", s):
        p = p.strip()
        if len(p) < 2 or p[0].isdigit() or not re.search(r"[A-Za-z\u4e00-\u9fff]", p):
            continue
        if any(w in p for w in TAG_WORDS) or any(w in p for w in GENERIC_WORDS):
            continue
        if sum(ch.isdigit() for ch in p) / len(p) >= 0.25:      # 型號(BR-2、V12)不是品牌
            continue
        if re.fullmatch(r"[\u4e00-\u9fff\d吋]+", p) and len(p) > 5:      # 整段中文描述,不是品牌
            continue
        return p.upper()[:20], False
    return "其他", True


def brand_of(name):
    return brand_info(name)[0]


def add_brand(df, name_col, min_count=3):
    """新增「品牌」欄。字典內的品牌一律保留;字典外、出現不到 min_count 筆的併入「其他」,避免清單過長。"""
    df = df.copy()
    info = df[name_col].map(brand_info)
    brands = info.map(lambda t: t[0])
    known = info.map(lambda t: t[1])
    counts = brands.value_counts()
    small = set(counts[counts < min_count].index)
    brands = brands.where(~(brands.isin(small) & ~known), "其他")
    if "品牌" in df.columns:
        df = df.drop(columns=["品牌"])
    df.insert(df.columns.get_loc(name_col) + 1, "品牌", brands)
    return df
