import streamlit as st
import akshare as ak
import pandas as pd
import numpy as np
import plotly.graph_objects as go

st.set_page_config(page_title="主力雷达·懒加载版", layout="wide", initial_sidebar_state="collapsed")

# ================= 暗黑UI =================
st.markdown("""
<style>
    .stApp { background-color: #080b10; color: #d1d5db; }
    header { visibility: hidden; }
    .block-container { padding-top: 0.5rem; padding-bottom: 2rem; max-width: 100%; padding-left: 10px; padding-right: 10px;}
    .card { background-color: #111827; border-radius: 12px; padding: 14px; margin-bottom: 12px; border: 1px solid #1f2937;}
    .card-title { font-size: 15px; font-weight: bold; color: #f3f4f6; margin-bottom: 8px;}
    .text-red { color: #f87171 !important; }
    .text-green { color: #34d399 !important; }
    .text-blue { color: #60a5fa !important; }
</style>
""", unsafe_allow_html=True)

st.markdown("## 📡 主力雷达 · 量化终端")
st.caption("秒开懒加载模式：点击按钮才请求数据，避免海外服务器被国内接口拖死。")

# ================= 数据函数（全部按需+缓存） =================
@st.cache_data(ttl=600)
def get_industry_flow():
    # 只用同花顺，东财在海外极易卡死
    try:
        df = ak.stock_fund_flow_industry_ths(symbol="即时")
        if df is not None and not df.empty:
            df = df.rename(columns={"行业":"板块", "行业-涨跌幅":"涨幅", "净额":"资金", "领涨股":"龙头"})
            df["涨幅"] = pd.to_numeric(df["涨幅"], errors="coerce")
            df["资金"] = pd.to_numeric(df["资金"], errors="coerce")
            return df.sort_values("资金", ascending=False).head(15)
    except Exception as e:
        return pd.DataFrame()
    return pd.DataFrame()

@st.cache_data(ttl=600)
def get_sector_constituents(sector_name):
    try:
        df = ak.stock_board_industry_cons_ths(symbol=sector_name)
        if df is None or df.empty:
            return pd.DataFrame()
        code_col = "股票代码" if "股票代码" in df.columns else ("代码" if "代码" in df.columns else df.columns[0])
        name_col = "股票简称" if "股票简称" in df.columns else ("名称" if "名称" in df.columns else code_col)
        out = pd.DataFrame({
            "代码": df[code_col].astype(str).str[-6:].str.zfill(6),
            "名称": df[name_col].astype(str)
        })
        return out
    except Exception:
        return pd.DataFrame()

@st.cache_data(ttl=600)
def get_stock_hist(code, days=80):
    try:
        end = pd.Timestamp.today().strftime("%Y%m%d")
        start = (pd.Timestamp.today() - pd.Timedelta(days=days*2)).strftime("%Y%m%d")
        df = ak.stock_zh_a_hist(symbol=code, period="daily", start_date=start, end_date=end, adjust="qfq")
        if df is None or df.empty:
            return pd.DataFrame()
        df = df.rename(columns={
            "日期":"date","开盘":"open","收盘":"close","最高":"high","最低":"low",
            "成交量":"volume","成交额":"amount","换手率":"turnover","涨跌幅":"pct"
        })
        df["date"] = pd.to_datetime(df["date"])
        for c in ["open","close","high","low","volume","amount","turnover","pct"]:
            if c in df.columns:
                df[c] = pd.to_numeric(df[c], errors="coerce")
        return df.sort_values("date").reset_index(drop=True)
    except Exception:
        return pd.DataFrame()

# ================= Tab 1：行业热点与龙头 =================
tab1, tab2, tab3 = st.tabs(["🔥 行业热点与龙头", "🎯 板块个股筛选", "📈 因子回测"])

with tab1:
    if st.button("🔥 加载今日行业资金流 Top15", use_container_width=True):
        with st.spinner("正在请求同花顺行业资金..."):
            df_sec = get_industry_flow()
            if df_sec.empty:
                st.error("行业接口暂不可用或被限流，请稍后重试。")
            else:
                for _, row in df_sec.iterrows():
                    cls = "text-red" if row["涨幅"] >= 0 else "text-green"
                    fund = f"{row['资金']:.1f}亿" if pd.notna(row["资金"]) else "-"
                    st.markdown(f"""
                    <div class="card">
                        <div style="display:flex; justify-content:space-between;">
                            <b>{row['板块']}</b>
                            <span class="{cls}">{row['涨幅']:.2f}%</span>
                        </div>
                        <div style="font-size:12px;color:#9ca3af;margin-top:5px;">
                            龙头：{row['龙头']} ｜ 主力净流入：<span class="text-blue">{fund}</span>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
    else:
        st.markdown("<div class='card'>点击上方按钮加载行业资金排名（不自动请求，防止卡死）。</div>", unsafe_allow_html=True)

# ================= Tab 2：板块个股筛选 =================
with tab2:
    st.markdown("<div class='card-title'>同源闭环：选中行业 → 拉取该行业成分股</div>", unsafe_allow_html=True)
    sector_input = st.text_input("输入同花顺行业名称（例如：建筑装饰、电力、汽车整车）", value="建筑装饰")
    if st.button("🎯 拉取该行业成分股", use_container_width=True):
        with st.spinner(f"正在拉取【{sector_input}】成分股..."):
            cons = get_sector_constituents(sector_input)
            if cons.empty:
                st.warning("未拉到成分股，可能行业名称不一致或接口限流。")
            else:
                st.success(f"共 {len(cons)} 只，展示前100只：")
                st.dataframe(cons.head(100), use_container_width=True, hide_index=True)
    else:
        st.markdown("<div class='card'>输入行业名称并点击按钮，才拉取该行业成分股（保证与同花顺分类同源）。</div>", unsafe_allow_html=True)

# ================= Tab 3：单股/小样本因子回测 =================
with tab3:
    st.markdown("<div class='card-title'>轻量因子验证（单股历史日线，不批量拖死）</div>", unsafe_allow_html=True)
    code = st.text_input("输入股票代码（6位）", value="600000")
    if st.button("📈 拉取日线并计算量比/均线", use_container_width=True):
        with st.spinner("拉取单只股票历史日线..."):
            hist = get_stock_hist(code, days=60)
            if hist.empty:
                st.warning("无历史数据。")
            else:
                hist["MA5_VOL"] = hist["volume"].rolling(5, min_periods=1).mean()
                hist["MA20_VOL"] = hist["volume"].rolling(20, min_periods=1).mean()
                hist["量比"] = hist["volume"] / hist["MA5_VOL"]
                last = hist.iloc[-1]
                st.markdown(f"""
                <div class="card">
                    <div>最新收盘：<b>{last['close']}</b>，涨跌幅：<b>{last['pct']}%</b></div>
                    <div>今日量 / 5日均量：<b class="text-blue">{last['量比']:.2f}</b></div>
                </div>
                """, unsafe_allow_html=True)
                st.dataframe(hist.tail(10)[["date","close","volume","MA5_VOL","MA20_VOL","量比"]], use_container_width=True, hide_index=True)
    else:
        st.markdown("<div class='card'>输入股票代码，点击按钮后才拉取该股日线。</div>", unsafe_allow_html=True)
