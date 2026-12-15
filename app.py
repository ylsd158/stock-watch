import streamlit as st
import akshare as ak
import pandas as pd
from datetime import datetime, timedelta

st.set_page_config(page_title="主力雷达·打通闭环版", layout="wide", initial_sidebar_state="collapsed")

st.markdown("""
<style>
    .stApp { background-color: #080b10; color: #d1d5db; }
    header { visibility: hidden; }
    .block-container { padding-top: 0.5rem; max-width: 100%; padding-left: 10px; padding-right: 10px;}
    .card { background-color: #111827; border-radius: 12px; padding: 14px; margin-bottom: 12px; border: 1px solid #1f2937;}
    .text-red { color: #f87171 !important; }
    .text-green { color: #34d399 !important; }
    .text-blue { color: #60a5fa !important; }
</style>
""", unsafe_allow_html=True)

st.markdown("## 📡 主力雷达 · 量化终端")
st.caption("行业资金已通 → 正在打通成分股与个股日线闭环")

@st.cache_data(ttl=600)
def get_industry_flow():
    try:
        df = ak.stock_fund_flow_industry_ths(symbol="即时")
        if df is not None and not df.empty:
            df = df.rename(columns={"行业":"板块", "行业-涨跌幅":"涨幅", "净额":"资金", "领涨股":"龙头"})
            df["涨幅"] = pd.to_numeric(df["涨幅"], errors="coerce")
            df["资金"] = pd.to_numeric(df["资金"], errors="coerce")
            return df.sort_values("资金", ascending=False).head(15)
    except Exception:
        pass
    return pd.DataFrame()

@st.cache_data(ttl=600)
def get_sector_constituents(sector_name):
    """修复1：使用东财板块成分接口（无需JS加密），兼容同花顺板块名"""
    try:
        df = ak.stock_board_industry_cons_em(symbol=sector_name)
        if df is not None and not df.empty:
            code_col = "代码" if "代码" in df.columns else df.columns[0]
            name_col = "名称" if "名称" in df.columns else code_col
            return pd.DataFrame({
                "代码": df[code_col].astype(str).str.zfill(6).str[-6:],
                "名称": df[name_col].astype(str)
            })
    except Exception:
        pass
    return pd.DataFrame()

@st.cache_data(ttl=600)
def get_stock_hist(code, days=80):
    """修复2：弃用更名后的 stock_zh_a_hist，改用新浪/腾讯直连"""
    end = datetime.today().strftime("%Y%m%d")
    start = (datetime.today() - timedelta(days=days*2)).strftime("%Y%m%d")

    # 方案A：新浪日线（海外稳定）
    for prefix in ["sh", "sz"]:
        try:
            df = ak.stock_zh_a_hist_sina(symbol=f"{prefix}{code}", start_date=start, end_date=end, adjust="qfq")
            if df is not None and not df.empty:
                return df.rename(columns={
                    "date":"date","open":"open","close":"close","high":"high","low":"low",
                    "volume":"volume","amount":"amount"
                }).assign(date=lambda d: pd.to_datetime(d["date"])).sort_values("date").reset_index(drop=True)
        except Exception:
            continue

    # 方案B：腾讯日线兜底
    for prefix in ["sh", "sz"]:
        try:
            df = ak.stock_zh_a_hist_tx(symbol=f"{prefix}{code}", start_date=start, end_date=end, adjust="qfq")
            if df is not None and not df.empty:
                return df.rename(columns={
                    "date":"date","open":"open","close":"close","high":"high","low":"low",
                    "amount":"volume"
                }).assign(date=lambda d: pd.to_datetime(d["date"])).sort_values("date").reset_index(drop=True)
        except Exception:
            continue

    return pd.DataFrame()

tab1, tab2, tab3 = st.tabs(["🔥 行业热点", "🎯 成分股与量价", "📈 因子验证"])

with tab1:
    if st.button("🔥 加载今日行业资金流 Top15", use_container_width=True):
        df_sec = get_industry_flow()
        if df_sec.empty:
            st.error("行业接口暂不可用，请稍后重试。")
        else:
            st.session_state["sectors"] = df_sec
            for _, row in df_sec.iterrows():
                cls = "text-red" if row["涨幅"] >= 0 else "text-green"
                fund = f"{row['资金']:.1f}亿" if pd.notna(row["资金"]) else "-"
                st.markdown(f"""
                <div class="card">
                    <div style="display:flex; justify-content:space-between;"><b>{row['板块']}</b><span class="{cls}">{row['涨幅']:.2f}%</span></div>
                    <div style="font-size:12px;color:#9ca3af;">龙头：{row['龙头']} ｜ 主力净流入：<span class="text-blue">{fund}</span></div>
                </div>
                """, unsafe_allow_html=True)

with tab2:
    sectors = st.session_state.get("sectors")
    if sectors is None or sectors.empty:
        st.info("请先在【行业热点】标签点击加载行业资金流。")
    else:
        sel_sec = st.selectbox("选择热点行业", sectors["板块"].tolist())
        if st.button("🎯 拉取该行业成分股", use_container_width=True):
            with st.spinner(f"正在获取【{sel_sec}】成分股..."):
                cons = get_sector_constituents(sel_sec)
            if cons.empty:
                st.warning("该行业东财接口未匹配到，可能名称有差异，可改选其他行业或更新映射表。")
            else:
                st.success(f"共 {len(cons)} 只成分股，展示前50只：")
                st.dataframe(cons.head(50), use_container_width=True, hide_index=True)

        st.markdown("---")
        code = st.text_input("个股日线验证（6位代码）", value="600000")
        if st.button("📈 拉取该股日线并计算量比", use_container_width=True):
            with st.spinner("正在拉取历史日线..."):
                hist = get_stock_hist(code, days=60)
            if hist.empty:
                st.warning("未能获取该股历史日线（可能新浪/腾讯均限流）。")
            else:
                hist["MA5_VOL"] = hist["volume"].rolling(5, min_periods=1).mean()
                hist["量比"] = hist["volume"] / hist["MA5_VOL"]
                last = hist.iloc[-1]
                st.markdown(f"""
                <div class="card">
                    <div>最新收盘：<b>{last['close']}</b> ｜ 最新量比：<b class="text-blue">{last['量比']:.2f}</b></div>
                </div>
                """, unsafe_allow_html=True)
                st.dataframe(hist.tail(10), use_container_width=True, hide_index=True)

with tab3:
    st.markdown("因子验证模块将在个股日线打通后继续接入。")
