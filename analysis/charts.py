"""圖表。group_figures 對任何「分組欄 + 數值欄」都適用。"""
from urllib.parse import urlparse

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from ui.theme import THEME, style


def make_bands(s):
    s = pd.to_numeric(s, errors="coerce")
    edges = sorted(set(s.quantile([0, .25, .5, .75, 1]).round(0)))
    if len(edges) < 2:
        return pd.Series(["全部"] * len(s), index=s.index)
    labels = [f"{edges[i]:,.0f}–{edges[i + 1]:,.0f}" for i in range(len(edges) - 1)]
    return pd.cut(s, bins=edges, labels=labels, include_lowest=True).astype(str)


def top_groups(series, top=8, keep=()):
    keep_set = set(series.value_counts().head(top).index) | set(keep)
    return series.where(series.isin(keep_set), "其他")


def group_figures(df, value_col, group_col=None, unit="", hover=None, log=False, pie_base=None, selected=None):
    """回傳 dict:pie / line / sun / box(沒有分組欄時只有 line)。"""
    figs = {}
    d = df.dropna(subset=[value_col]).copy()

    ranked = d.sort_values(value_col).reset_index(drop=True)
    ranked["排名"] = ranked.index + 1
    line = px.line(ranked, x="排名", y=value_col, markers=len(ranked) <= 200, hover_name=hover,
                   color_discrete_sequence=[THEME["accent"]])
    mean = d[value_col].mean()
    line.add_hline(y=mean, line_dash="dash", line_color=THEME["primary"],
                   annotation_text=f"平均 {mean:,.2f}{unit}", annotation_font_color=THEME["primary"])
    line.update_layout(xaxis_title=f"{value_col}排名(由低到高)", yaxis_title=f"{value_col}{unit}")
    if log and (ranked[value_col] > 0).all():
        line.update_yaxes(type="log")
    figs["line"] = style(line, f"{value_col}由低到高曲線" + ("(對數座標)" if log else ""))
    if not group_col:
        return figs

    base = (pie_base if pie_base is not None else df).dropna(subset=[group_col])
    g = top_groups(base[group_col].astype(str), 10, keep=selected or ())
    counts = g.value_counts()
    pull = [0.12 if (selected and lab in selected) else 0 for lab in counts.index]
    pie = go.Figure(go.Pie(labels=list(counts.index), values=list(counts.values), hole=0.45,
                           sort=False, textinfo="label+percent", pull=pull))
    sub = "(凸出者為已選)" if selected else ""
    figs["pie"] = style(pie, f"{group_col}筆數占比{sub}")

    d["_g"] = top_groups(d[group_col].astype(str), 8)
    d["區間"] = make_bands(d[value_col])
    sun = px.sunburst(d, path=["_g", "區間"])
    sun.update_traces(textinfo="label+value", insidetextorientation="radial")
    figs["sun"] = style(sun, f"{group_col} → {value_col}區間(圓圈內為筆數)")

    box = px.box(d, x="_g", y=value_col, color="_g", hover_name=hover,
                 points="all" if len(d) <= 300 else "outliers")
    box.update_layout(showlegend=False, xaxis_title=group_col, yaxis_title=f"{value_col}{unit}")
    if log and (d[value_col] > 0).all():
        box.update_yaxes(type="log")
    figs["box"] = style(box, f"各{group_col}的{value_col}分布")
    return figs


# ------------------------- Wikipedia 專用 -------------------------
def ref_domain(u):
    if not isinstance(u, str) or not u:
        return "無外部連結"
    host = urlparse(u).netloc.lower()
    host = host[4:] if host.startswith("www.") else host
    return host or "無外部連結"


def add_year(tl):
    tl = tl.copy()
    text = tl["日期"].fillna("") + " " + tl["說明"].fillna("")
    tl["年份"] = pd.to_numeric(text.str.extract(r"(\d{4})年")[0], errors="coerce")
    return tl


def heading_sunburst(heads):
    ids, labels, parents, stack = [], [], [], []
    for i, row in heads.reset_index(drop=True).iterrows():
        lvl = int(row["層級"][1])
        while stack and stack[-1][0] >= lvl:
            stack.pop()
        parents.append(stack[-1][1] if stack else "")
        ids.append(str(i))
        labels.append(row["標題"])
        stack.append((lvl, str(i)))
    fig = go.Figure(go.Sunburst(ids=ids, labels=labels, parents=parents, values=[1] * len(ids),
                                insidetextorientation="radial"))
    return style(fig, "條目章節結構(內圈為大章節)", height=520)


def wiki_figures(heads, tl, refs):
    figs = {}
    dom = refs["第一個連結"].map(ref_domain).value_counts()
    if len(dom) > 8:
        dom = pd.concat([dom.head(8), pd.Series({"其他": dom.iloc[8:].sum()})])
    pie = go.Figure(go.Pie(labels=list(dom.index), values=list(dom.values), hole=0.45, sort=False,
                           textinfo="label+percent"))
    figs["pie"] = style(pie, "參考文獻的來源網域占比")
    tl = add_year(tl).dropna(subset=["年份"])
    if not tl.empty:
        per_year = tl.groupby("年份").size().reset_index(name="事件數")
        line = px.line(per_year, x="年份", y="事件數", markers=True, color_discrete_sequence=[THEME["accent"]])
        line.update_xaxes(dtick=1 if per_year["年份"].nunique() < 15 else None)
        line.update_layout(xaxis_title="年份", yaxis_title="事件數(筆)")
        figs["line"] = style(line, "時間線:每年事件數")
    if not heads.empty:
        figs["sun"] = heading_sunburst(heads)
    return figs
