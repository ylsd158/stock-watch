import streamlit as st
import akshare as ak
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from datetime import datetime, timedelta

st.set_page_config(page_title="主力雷达·量化终端", layout="wide", initial_sidebar_state="collapsed")

# ================= 暗黑UI（保留顶部菜单，不再隐藏header） =================
st.markdown("""
<style>
    .stApp { background-color: #080b10; color: #d1d5db; }
    .block-container { padding-top: 2.5rem; padding-bottom: 2rem; max-width: 100%; padding-left: 10px; padding-right: 10px;}
    .card { background-color: #111827; border-radius: 12px; padding: 14px; margin-bottom: 12px; border: 1px solid #1f2937;}
    .text-red { color: #f87171 !important; }
    .text-green { color: #34d399 !important; }
    .text-blue { color: #60a5fa !important; }
    .text-yellow { color: #fbbf24 !important; }
</style>
""", unsafe_allow_html=True)

st.markdown("## 📡 主力雷达 · 量化终端")
st.caption("秒开懒加载 ｜ 行业资金：同花顺 ｜ 成分股：同花顺同源 ｜ 日线：多源兜底")

# 页面内自带刷新按钮，不再依赖右上角菜单
if st.button("🔄 清除缓存并刷新"):
    st.cache_data.clear()
    st.rerun()

# ================= 1. 行业资金流（已验证稳定：同花顺） =================
@st.cache_data(ttl=600)
def get_industry_flow():
    try:
        df = ak.stock_fund_flow_industry_ths(symbol="即时")
        if df is not None and not df.empty:
            df = df.rename(columns={"行业":"板块", "行业-涨跌幅":"涨幅", "净额":"资金", "领涨股":"龙头"})
            df["涨幅"] = pd.to_numeric(df["涨幅"], errors="coerce")
            df["资金"] = pd.to_numeric(df["资金"], errors="coerce")
            return df.sort_values("资金", ascending=False).head(15), ""
    except Exception as e:
        return pd.DataFrame(), str(e)
    return pd.DataFrame(), "返回为空"

# ================= 2. 同花顺同源成分股（严格闭环） =================
@st.cache_data(ttl=600)
def get_ths_constituents(sector_name):
    try:
        df = ak.stock_board_industry_cons_ths(symbol=sector_name)
        if df is not None and not df.empty:
            code_col = "股票代码" if "股票代码" in df.columns else ("代码" if "代码" in df.columns else df.columns[0])
            name_col = "股票简称" if "股票简称" in df.columns else ("名称" if "名称" in df.columns else code_col)
            out = pd.DataFrame({
                "代码": df[code_col].astype(str).str[-6:].str.zfill(6),
                "名称": df[name_col].astype(str)
            })
            # 保留涨跌幅等如果有
            for c in ["涨跌幅", "最新价"]:
                if c in df.columns:
                    out[c] = pd.to_numeric(df[c], errors="coerce")
            return out, ""
        return pd.DataFrame(), "同花顺成分股返回为空"
    except Exception as e:
        return pd.DataFrame(), str(e)

# ================= 3. 个股日线多源兜底 =================
@st.cache_data(ttl=600)
def get_stock_hist_multi(code, days=90):
    end = datetime.today().strftime("%Y%m%d")
    start = (datetime.today() - timedelta(days=days*2)).strftime("%Y%m%d")

    # 1) 腾讯日线（海外通常最稳）
    prefixes = ["sh", "sz"] if code.startswith(("6","9","5")) else ["sz", "sh"]
    for p in prefixes:
        try:
            df = ak.stock_zh_a_hist_tx(symbol=f"{p}{code}", start_date=start, end_date=end, adjust="qfq")
            if df is not None and not df.empty:
                df = df.rename(columns={"date":"date","open":"open","close":"close","high":"high","low":"low","amount":"volume"})
                df["date"] = pd.to_datetime(df["date"])
                for c in ["open","close","high","low","volume"]:
                    if c in df.columns: df[c] = pd.to_numeric(df[c], errors="coerce")
                return df.sort_values("date").reset_index(drop=True), f"腾讯({p})"
        except Exception:
            pass

    # 2) 东财日线兜底
    try:
        df = ak.stock_zh_a_hist(symbol=code, period="daily", start_date=start, end_date=end, adjust="qfq")
        if df is not None and not df.empty:
            df = df.rename(columns={"日期":"date","开盘":"open","收盘":"close","最高":"high","最低":"low","成交量":"volume","成交额":"amount","涨跌幅":"pct"})
            df["date"] = pd.to_datetime(df["date"])
            return df.sort_values("date").reset_index(drop=True), "东财"
    except Exception:
        pass

    return pd.DataFrame(), "全部失败"

# ================= 页面 Tabs =================
tab1, tab2, tab3 = st.tabs(["🔥 行业热点", "🎯 成分股与个股", "📈 因子验证"])

# -------- Tab1 --------
with tab1:
    if st.button("🔥 加载今日行业资金流 Top15", use_container_width=True):
        with st.spinner("正在拉取同花顺行业资金..."):
            df_sec, err = get_industry_flow()
        if df_sec.empty:
            st.error(f"行业资金获取失败：{err}")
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
    else:
        st.markdown("<div class='card'>点击上方按钮加载行业资金排名。</div>", unsafe_allow_html=True)

# -------- Tab2 --------
with tab2:
    sectors = st.session_state.get("sectors")
    if sectors is None or sectors.empty:
        st.info("请先在【行业热点】点击加载行业资金流。")
    else:
        sel_sec = st.selectbox("选择热点行业（与同花顺同源）", sectors["板块"].tolist())
        if st.button("🎯 拉取该行业成分股（同花顺同源）", use_container_width=True):
            with st.spinner(f"正在拉取同花顺【{sel_sec}】成分股..."):
                cons, err = get_ths_constituents(sel_sec)
            if cons.empty:
                st.warning(f"同花顺成分股拉取失败：{err}")
            else:
                st.session_state["cons"] = cons
                st.session_state["cons_sec"] = sel_sec
                st.success(f"【{sel_sec}】共 {len(cons)} 只成分股：")
                st.dataframe(cons.head(80), use_container_width=True, hide_index=True)

        st.divider()
        code = st.text_input("单只个股日线验证（6位代码）", value="600000")
        if st.button("📈 拉取日线并绘制量价图", use_container_width=True):
            with st.spinner("正在拉取个股日线..."):
                hist, src = get_stock_hist_multi(code)
            if hist.empty:
                st.warning(f"日线获取失败：{src}")
            else:
                hist["MA5_VOL"] = hist["volume"].rolling(5, min_periods=1).mean()
                hist["MA20_VOL"] = hist["volume"].rolling(20, min_periods=1).mean()
                hist["量比"] = hist["volume"] / hist["MA5_VOL"]
                last = hist.iloc[-1]
                st.markdown(f"""
                <div class="card">
                    <div>数据源：<b class="text-blue">{src}</b> ｜ 最新收盘：<b>{last['close']}</b> ｜ 最新量比：<b class="text-yellow">{last['量比']:.2f}</b></div>
                </div>
                """, unsafe_allow_html=True)

                fig = go.Figure()
                fig.add_trace(go.Candlestick(x=hist["date"], open=hist["open"], high=hist["high"], low=hist["low"], close=hist["close"],
                                             increasing_line_color="#f87171", decreasing_line_color="#34d399", name="K线"))
                fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                                  height=320, margin=dict(l=10,r=10,t=20,b=10), xaxis_rangeslider_visible=False)
                st.plotly_chart(fig, use_container_width=True)

# -------- Tab3 --------
with tab3:
    st.markdown("<div class='card'>果仁式因子回测：等成分股和日线通道都稳定后，对选中的热点行业前20只成分股批量做 5日/10日 量能与资金验证。</div>", unsafe_allow_html=True)
