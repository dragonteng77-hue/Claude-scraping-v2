"""通用爬蟲 app  方案 A:左側控制台 + 右側結果(石墨灰)
流程:貼網址(或上傳 CSV)→ 辨識網站 → 輸入 → 開始抓取 → 自動篩選 / 摘要 / 圖表 → 下載
執行:streamlit run app.py
"""
import hmac
import time

import streamlit as st

from analysis.pipeline import finalize, result_from_csv
from core.registry import detect
from scrapers import ADAPTER_MAP, ADAPTERS
from ui.views import render_result

COOLDOWN_SECONDS = 8          # 兩次抓取之間至少間隔幾秒(公開部署時保護目標網站與你的伺服器)

st.set_page_config(page_title="通用爬蟲", layout="wide")


def password_gate():
    """若在 Streamlit 的 Secrets 設定了 APP_PASSWORD,就要輸入密碼才能使用。"""
    try:
        expected = st.secrets.get("APP_PASSWORD")
    except Exception:
        expected = None
    if not expected or st.session_state.get("authed"):
        return
    pw = st.text_input("請輸入存取密碼", type="password")
    if pw and hmac.compare_digest(pw.encode(), str(expected).encode()):
        st.session_state["authed"] = True
        st.rerun()
    elif pw:
        st.error("密碼不正確。")
    st.stop()


@st.cache_data(ttl=600, show_spinner=False)
def run_fetch(adapter_key, site, values):
    """抓取並做共同處理。成功的結果快取 10 分鐘;錯誤不會被快取。"""
    return finalize(ADAPTER_MAP[adapter_key].fetch(site, values))


def render_inputs(adapter, site):
    values = {}
    for s in adapter.inputs(site):
        k = f"in_{adapter.key}_{s.key}"
        if s.kind == "int":
            values[s.key] = st.slider(s.label, s.min, s.max, s.default, key=k, help=s.help or None)
        elif s.kind == "checkbox":
            values[s.key] = st.checkbox(s.label, value=bool(s.default), key=k, help=s.help or None)
        else:
            values[s.key] = st.text_input(s.label, key=k, placeholder=s.placeholder, help=s.help or None)
        if s.note:
            st.caption(s.note)
    return values


def save_result(res):
    st.session_state["rid"] = st.session_state.get("rid", 0) + 1
    st.session_state["result"] = res
    st.session_state.pop("error", None)


password_gate()

with st.sidebar:
    st.header("控制台")
    mode = st.radio("資料來源", ["貼網址", "上傳 CSV"], horizontal=True, key="mode")
    ready, adapter, site, values, uploaded = False, None, {}, {}, None
    if mode == "貼網址":
        url = st.text_input("網址", key="url", placeholder="貼上要抓的網址,例如 https://24h.pchome.com.tw/")
        site = detect(url, ADAPTERS)
        key = site["key"]
        if key is None:
            st.caption("貼上網址後,會自動辨識是哪個網站。")
        elif key == "invalid":
            st.error("這不像是網址。請貼上以 http 或 https 開頭的完整網址。")
        elif key == "blocked":
            st.error("蝦皮有防機器人機制,不在這個 app 的範圍內。")
        elif key == "unsupported":
            names = "、".join(a.label for a in ADAPTERS)
            st.error(f"還不支援 {site['label']}。目前支援:{names};通用偵測會在階段二加入。")
        else:
            adapter = ADAPTER_MAP[key]
            st.info(f"已辨識:{adapter.label}")
            if adapter.status == "unverified":
                st.caption("此網站的轉接器還沒在真實網站驗證過;若失敗,畫面會說明原因。")
            values = render_inputs(adapter, site)
            ready = True
    else:
        uploaded = st.file_uploader("選擇 CSV 檔", type=["csv"], key="upload",
                                    help="可以上傳本 app 下載過的 CSV,或你自己用腳本抓的 CSV(例如 MOMO)。")
        ready = uploaded is not None
    go = st.button("開始抓取" if mode == "貼網址" else "載入檔案", type="primary", disabled=not ready, key="go")
    st.caption("請遵守目標網站的服務條款,並保持低頻率抓取。")

if go and ready:
    try:
        if mode == "上傳 CSV":
            save_result(result_from_csv(uploaded.getvalue(), uploaded.name))
        else:
            wait = COOLDOWN_SECONDS - (time.time() - st.session_state.get("last_fetch", 0))
            if wait > 0:
                raise RuntimeError(f"請稍候 {wait:.0f} 秒再抓取,避免對目標網站造成負擔。")
            st.session_state["last_fetch"] = time.time()
            with st.spinner("正在抓取資料,請稍候..."):
                save_result(run_fetch(adapter.key, site, values))
    except RuntimeError as e:
        st.session_state["error"] = f"操作失敗:{e}"

st.title("通用爬蟲")
if st.session_state.get("error"):
    st.error(st.session_state["error"] + " 請調整左側條件後再試一次。")
res = st.session_state.get("result")
if res is None:
    st.info("尚未取得資料。請在左側貼上網址(或上傳 CSV),再按按鈕。")
    st.markdown("**目前支援**:" + "、".join(a.label for a in ADAPTERS) + "、上傳 CSV。蝦皮因防機器人機制不支援。")
else:
    st.subheader(f"{res.label}:{res.title}")
    render_result(res, st.session_state["rid"])
