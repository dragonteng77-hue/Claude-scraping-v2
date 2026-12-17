"""外觀:顏色只在這裡改(石墨灰)。"""
import streamlit as st

THEME = {"primary": "#334155", "accent": "#0284C7", "bg": "#F1F5F9", "card": "#FFFFFF",
         "text": "#0F172A", "muted": "#64748B", "grid": "#E2E8F0"}
COLORWAY = ["#0284C7", "#334155", "#F59E0B", "#7C3AED", "#DB2777", "#EA580C", "#64748B", "#0EA5E9"]
FONT = '"Microsoft JhengHei","PingFang TC","Noto Sans TC",sans-serif'


def style(fig, title, height=400):
    fig.update_layout(title=dict(text=title, x=0.02), height=height, paper_bgcolor=THEME["card"],
                      plot_bgcolor=THEME["card"], font=dict(color=THEME["text"], family=FONT),
                      colorway=COLORWAY, margin=dict(l=20, r=20, t=60, b=20))
    fig.update_xaxes(gridcolor=THEME["grid"], zerolinecolor=THEME["grid"])
    fig.update_yaxes(gridcolor=THEME["grid"], zerolinecolor=THEME["grid"])
    return fig


def show_chart(fig, key):
    try:
        st.plotly_chart(fig, width="stretch", key=key)
    except TypeError:
        st.plotly_chart(fig, use_container_width=True, key=key)


def show_table(df, key, column_config=None):
    try:
        st.dataframe(df, hide_index=True, column_config=column_config, width="stretch", key=key)
    except TypeError:
        st.dataframe(df, hide_index=True, column_config=column_config, use_container_width=True)


def csv_bytes(df):
    return df.to_csv(index=False).encode("utf-8-sig")


def metrics(items):
    for col, (label, value) in zip(st.columns(len(items)), items):
        col.metric(label, value)
