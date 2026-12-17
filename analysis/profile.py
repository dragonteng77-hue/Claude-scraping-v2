"""欄位分析:判斷欄位類型與角色(名稱、數值、連結、評分、類別)。對任何表格都適用。"""
import io
import re

import pandas as pd

from core.schema import CATEGORY, NAME, RATING, URL, VALUE

VALUE_HINTS = ("價格", "售價", "金額", "price", "資本額", "amount", "cost", "費用", "價")
NAME_HINTS = ("商品名稱", "品名", "名稱", "name", "title", "標題")
URL_HINTS = ("連結", "網址", "url", "link")
RATING_HINTS = ("評分", "rating", "score")
PRODUCT_NAME_HINTS = ("商品", "品名", "product", "item", "goods")
PRODUCT_VALUE_HINTS = ("價", "price", "金額")


def read_csv_bytes(raw):
    for enc in ("utf-8-sig", "utf-8", "cp950", "big5hkscs"):
        try:
            df = pd.read_csv(io.BytesIO(raw), encoding=enc)
            break
        except (UnicodeDecodeError, pd.errors.ParserError):
            continue
    else:
        raise RuntimeError("無法判讀這個檔案的編碼或格式,請確認它是 CSV。")
    df = df.dropna(how="all")
    if df.empty:
        raise RuntimeError("檔案讀得到,但裡面沒有資料列。")
    return df.reset_index(drop=True)


def to_number(s):
    return pd.to_numeric(s.astype(str).str.replace(r"[,\s$]", "", regex=True), errors="coerce")


def is_numeric_col(s):
    if pd.api.types.is_bool_dtype(s):
        return False
    if pd.api.types.is_numeric_dtype(s):
        return s.nunique() > 1
    return to_number(s).notna().mean() > 0.6 and to_number(s).nunique() > 1


def _hit(col, hints):
    c = str(col).lower()
    return any(h in c for h in hints)


def infer_roles(df):
    """回傳 {欄位: 角色}。只放有把握的,其餘留給使用者在「欄位對應」修正。"""
    roles = {}
    numeric = [c for c in df.columns if is_numeric_col(df[c])]
    value = next((c for c in numeric if _hit(c, VALUE_HINTS)), None) or (numeric[0] if numeric else None)
    if value is not None:
        roles[value] = VALUE
    text_cols = [c for c in df.columns if c not in numeric]
    name = next((c for c in text_cols if _hit(c, NAME_HINTS)), None)
    if name is None:
        cand = [c for c in text_cols if df[c].astype(str).str.len().mean() > 8 and df[c].nunique() > 0.5 * len(df)]
        name = cand[0] if cand else None
    if name is not None:
        roles[name] = NAME
    for c in text_cols:
        if c in roles:
            continue
        if _hit(c, URL_HINTS) or df[c].astype(str).str.startswith("http").mean() > 0.8:
            roles[c] = URL
    for c in df.columns:
        if c not in roles and _hit(c, RATING_HINTS) and pd.api.types.is_numeric_dtype(df[c]):
            roles[c] = RATING
    for c in text_cols:
        if c in roles:
            continue
        n = df[c].nunique()
        if 2 <= n <= min(50, max(2, int(len(df) * 0.5))):
            roles[c] = CATEGORY
    return roles


def is_product_table(df, roles):
    name = next((c for c, r in roles.items() if r == NAME), None)
    value = next((c for c, r in roles.items() if r == VALUE), None)
    return bool(name and value and _hit(name, PRODUCT_NAME_HINTS) and _hit(value, PRODUCT_VALUE_HINTS))


def filter_keyword(df, keyword):
    if not keyword:
        return df
    mask = df.astype(str).apply(lambda c: c.str.contains(keyword, case=False, na=False, regex=False)).any(axis=1)
    return df[mask]
