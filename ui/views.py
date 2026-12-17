"""結果畫面:一般表格(含自動篩選)與 Wikipedia 專用畫面。"""
from datetime import datetime

import pandas as pd
import streamlit as st

from analysis.charts import group_figures, wiki_figures
from analysis.filters import apply_filters
from core.schema import CATEGORY, NAME, RATING, URL, VALUE
from ui.theme import csv_bytes, metrics, show_chart, show_table


def _col(roles, role):
    return next((c for c, r in roles.items() if r == role), None)


def _remap(roles, columns, rid):
    """欄位對應:自動判斷的結果可以在這裡改。"""
    with st.expander("欄位對應(自動判斷,可修改)"):
        a, b = st.columns(2)
        none = "(無)"
        cur_name, cur_val = _col(roles, NAME), _col(roles, VALUE)
        pick_name = a.selectbox("名稱欄", [none] + list(columns), key=f"{rid}_map_name",
                                index=([none] + list(columns)).index(cur_name) if cur_name else 0)
        pick_val = b.selectbox("數值欄(要分析的數字)", [none] + list(columns), key=f"{rid}_map_val",
                               index=([none] + list(columns)).index(cur_val) if cur_val else 0)
    roles = {c: r for c, r in roles.items() if r not in (NAME, VALUE)}
    if pick_name != none:
        roles[pick_name] = NAME
    if pick_val != none:
        roles[pick_val] = VALUE
    return roles


def render_table_result(res, rid):
    df = res.tables[res.primary]
    roles = _remap(dict(res.roles.get(res.primary, {})), df.columns, rid)
    value_col, url_col = _col(roles, VALUE), _col(roles, URL)
    if value_col:
        df = df.copy()
        df[value_col] = pd.to_numeric(df[value_col].astype(str).str.replace(r"[,\s$]", "", regex=True), errors="coerce")
        df = df.dropna(subset=[value_col])
    st.info(f"已取得 {len(df):,} 筆資料、{len(df.columns)} 欄。")
    for n in res.notes:
        st.warning(n)

    with st.expander("篩選(選了之後,下方數字、圖表、資料表、下載都會跟著變)", expanded=True):
        view, pie_base, picked = apply_filters(df, roles, rid)
    if view.empty:
        st.warning("目前的篩選條件沒有符合的資料。請放寬條件。")
        return

    if value_col:
        metrics([("筆數", f"{len(view):,}"), ("平均", f"{view[value_col].mean():,.0f}"),
                 ("中位數", f"{view[value_col].median():,.0f}"), ("最低", f"{view[value_col].min():,.0f}"),
                 ("最高", f"{view[value_col].max():,.0f}")])
    else:
        metrics([("筆數", f"{len(view):,}"), ("欄位數", f"{len(view.columns)}")])

    st.subheader("圖表")
    if not value_col:
        st.warning("找不到可分析的數值欄位,所以沒有圖表。可以在上方「欄位對應」指定數值欄。")
    else:
        cats = sorted([c for c, r in roles.items() if r == CATEGORY and c in view.columns], key=lambda c: c != "品牌")
        group_col = None
        if cats:
            group_col = st.selectbox("圖表分組依據", cats, key=f"{rid}_group")
        else:
            st.caption("這份資料沒有適合分組的類別欄位,所以只顯示曲線。")
        ok_log = bool((view[value_col] > 0).all())
        log = st.checkbox(f"{value_col}用對數座標(差距很大時較容易閱讀)", key=f"{rid}_log", disabled=not ok_log,
                          help=None if ok_log else "資料中有 0 或負數,無法使用對數座標。")
        name_col = _col(roles, NAME)
        figs = group_figures(view, value_col, group_col, hover=name_col, log=log,
                             pie_base=pie_base, selected=picked.get(group_col))
        order = [k for k in ("pie", "line", "sun", "box") if k in figs]
        for i in range(0, len(order), 2):
            cols = st.columns(2)
            for c, k in zip(cols, order[i:i + 2]):
                with c:
                    show_chart(figs[k], f"{rid}_{k}")

    st.subheader("資料表")
    cfg = {url_col: st.column_config.LinkColumn(url_col, display_text="開啟")} if url_col else None
    show_table(view, f"{rid}_table", cfg)
    out = view.copy()
    for k, v in (("來源", res.meta.get("source", "")), ("關鍵字", res.meta.get("keyword", "")),
                 ("抓取時間", res.meta.get("fetched_at", ""))):
        if k not in out.columns:
            out[k] = v
    st.download_button("下載 CSV(篩選後)", csv_bytes(out), mime="text/csv", key=f"{rid}_dl",
                       file_name=f"{res.meta.get('slug', 'data')}_{datetime.now():%Y%m%d}.csv")


def render_wikipedia(res, rid):
    heads, tl, refs = res.tables["標題"], res.tables["時間線"], res.tables["參考文獻"]
    st.info(f"已抓取 {len(heads)} 個標題、{len(tl)} 筆時間線、{len(refs)} 筆參考文獻。")
    share = (refs["外部連結數"] > 0).mean() if len(refs) else 0
    metrics([("章節標題數", f"{len(heads):,}"), ("時間線事件數", f"{len(tl):,}"),
             ("參考文獻數", f"{len(refs):,}"), ("有外部連結的文獻", f"{share:.0%}")])
    if res.meta.get("chapter") and tl.empty:
        st.warning("找不到時間線資料:章節名稱可能不同。請到下方「標題」表確認章節名稱後重新抓取。")
    st.subheader("圖表")
    figs = wiki_figures(heads, tl, refs)
    a1, a2 = st.columns(2)
    with a1:
        show_chart(figs["pie"], f"{rid}_wpie")
    with a2:
        if "line" in figs:
            show_chart(figs["line"], f"{rid}_wline")
        else:
            st.info("沒有帶年份的時間線資料,所以沒有「每年事件數」圖。需要時,請在左側輸入時間線章節名稱。")
    if "sun" in figs:
        show_chart(figs["sun"], f"{rid}_wsun")
    st.subheader("資料表")
    t1, t2, t3 = st.tabs(["標題", "時間線", "參考文獻"])
    with t1:
        show_table(heads, f"{rid}_t1")
    with t2:
        show_table(tl, f"{rid}_t2")
    with t3:
        show_table(refs, f"{rid}_t3")
    d1, d2, d3 = st.columns(3)
    d1.download_button("下載標題 CSV", csv_bytes(heads), file_name="wiki_headings.csv", mime="text/csv", key=f"{rid}_d1")
    d2.download_button("下載時間線 CSV", csv_bytes(tl), file_name="wiki_timeline.csv", mime="text/csv", key=f"{rid}_d2")
    d3.download_button("下載參考文獻 CSV", csv_bytes(refs), file_name="wiki_references.csv", mime="text/csv", key=f"{rid}_d3")


def render_result(res, rid):
    if res.view == "wikipedia":
        render_wikipedia(res, rid)
    else:
        render_table_result(res, rid)
