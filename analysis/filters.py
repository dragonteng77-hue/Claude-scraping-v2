"""自動篩選:依欄位角色長出篩選元件。所有元件的 key 都帶 rid(每次抓取一個編號),換資料不會殘留舊值。"""
import re

import pandas as pd
import streamlit as st

from core.schema import CATEGORY, NAME, VALUE


def _col(roles, role):
    return next((c for c, r in roles.items() if r == role), None)


def _words(text):
    return [w.strip().lower() for w in re.split(r"[,,、]", text or "") if w.strip()]


def apply_filters(df, roles, rid):
    """回傳 (篩選後資料, 圓餅圖用的資料(尚未套用類別篩選), {類別欄: 已選值})。"""
    name_col, value_col = _col(roles, NAME), _col(roles, VALUE)
    cat_cols = sorted([c for c, r in roles.items() if r == CATEGORY and c in df.columns], key=lambda c: c != "品牌")[:3]
    out = df

    if name_col:
        c1, c2 = st.columns(2)
        inc = _words(c1.text_input("名稱必須包含(逗號分隔,任一即可)", key=f"{rid}_inc", placeholder="例如:筆電,NB"))
        exc = _words(c2.text_input("排除含這些字的資料(逗號分隔)", key=f"{rid}_exc", placeholder="例如:包,支架,鎖,套"))
        low = out[name_col].astype(str).str.lower()
        if inc:
            out = out[low.map(lambda s: any(k in s for k in inc))]
            low = out[name_col].astype(str).str.lower()
        if exc:
            out = out[~low.map(lambda s: any(k in s for k in exc))]

    if value_col:
        lo_all, hi_all = float(df[value_col].min()), float(df[value_col].max())
        if lo_all < hi_all:
            is_int = lo_all.is_integer() and hi_all.is_integer()
            fmt, step = ("%.0f", 1.0) if is_int else ("%.2f", max((hi_all - lo_all) / 100, 0.01))
            a, b = st.columns(2)
            lo = a.number_input(f"{value_col}下限", min_value=lo_all, max_value=hi_all, value=lo_all,
                                step=step, format=fmt, key=f"{rid}_lo")
            hi = b.number_input(f"{value_col}上限", min_value=lo_all, max_value=hi_all, value=hi_all,
                                step=step, format=fmt, key=f"{rid}_hi")
            out = out[out[value_col].between(lo, hi)]

    pie_base, picked_map = out, {}
    for col in cat_cols:
        counts = df[col].astype(str).value_counts()           # 選項固定取自完整資料,換篩選不會讓已選項消失
        picked = st.multiselect(f"{col}(不選 = 全部)", list(counts.index), key=f"{rid}_cat_{col}",
                                format_func=lambda v, c=counts: f"{v} ({c[v]})")
        if picked:
            out = out[out[col].astype(str).isin(picked)]
            picked_map[col] = picked
    return out, pie_base, picked_map
