import streamlit as st
import akshare as ak
import pandas as pd
import plotly.graph_objects as go

st.set_page_config(page_title="主力雷达工作台", layout="wide", initial_sidebar_state="collapsed")

# ================= 终极黑化 CSS =================
st.markdown("""
<style>
    .stApp { background-color: #0e1117; color: #fafafa; }
    header { visibility: hidden; }
    .block-container { padding-top: 1rem; padding-bottom: 2rem; max-width: 95%; }
    
    /* Tabs深色化 */
    .stTabs [data-baseweb="tab-list"] { gap: 10px; }
    .stTabs [data-baseweb="tab"] { background-color: #1e232d; border-radius: 8px; padding: 8px 16px; color: #8b98a9; }
    .stTabs [aria-selected="true"] { background-color: #2b3545 !important; color: #4facfe !important; font-weight: bold; border-left: 3px solid #4facfe; }
    
    /* 顶部情绪卡片 */
    .metric-card { background-color: #161a23; border-radius: 12px; padding: 15px; border: 1px solid #2b3545; margin-bottom: 15px; }
    .metric-title { font-size: 14px; color: #8b98a9; margin-bottom: 5px; }
    .metric-value { font-size: 24px; font-weight: bold; }
    .text-red { color: #ff4b4b !important; }
    .text-green { color: #00e676 !important; }
    .text-blue { color: #4facfe !important; }
    
    /* 行业与个股通用卡片 */
    .data-card { background: linear-gradient(145deg, #1e232d, #161a23); border-radius: 10px; padding: 12px 15px; margin-bottom: 8px; border-left: 4px solid #ff4b4b; }
    .data-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 5px; }
    .data-name { font-size: 16px; font-weight: bold; color: #fff; }
    .data-tag { font-size: 12px; background-color: #2b3545; padding: 2px 6px; border-radius: 4px; color: #8b98a9; margin-left: 8px;}
    .data-pct { font-size: 16px; font-weight: bold; }
    .data-detail { font-size: 13px; color: #8b98a9; display: flex; justify-content: space-between;}
    .progress-bg { background-color: #2b3545; border-radius: 5px; height: 6px; width: 100%; margin-top: 8px; overflow: hidden;}
    .progress-bar { background-color: #4facfe; height: 100%; border-radius: 5px;}

    /* 下拉框黑化 */
    .stSelectbox div[data-baseweb="select"] > div { background-color: #1e232d !important; color: #fafafa !important; border: 1px solid #2b3545 !important; }
</style>
""", unsafe_allow_html=True)

st.markdown("<h2 style='text-align: center; color: #4facfe; margin-bottom: 10px;'>📡 智能主力雷达</h2>", unsafe_allow_html=True)

# ================= 数据接口 =================
@st.cache_data(ttl=300)
def get_market_sentiment():
    try:
        df = ak.stock_market_activity_legu()
        data = dict(zip(df['item'], df['value']))
        up_count = int(data.get('上涨', 0))
        down_count = int(data.get('下跌', 0))
        total = up_count + down_count
        temp = round((up_count / total) * 100, 1) if total > 0 else 0
        
        sh_price, sh_pct = "-", "-"
        try:
            idx = ak.stock_zh_index_spot_em()
            sh = idx[idx["代码"] == "000001"].iloc[0]
            sh_price, sh_pct = sh["最新价"], sh["涨跌幅"]
        except:
            try:
                idx = ak.stock_zh_index_spot_sina()
                sh = idx[idx["代码"] == "sh000001"].iloc[0]
                sh_price, sh_pct = sh["最新价"], sh["涨跌幅"]
            except: pass
        
        return {"temp": temp, "up": up_count, "down": down_count, "sh_price": sh_price, "sh_pct": sh_pct}
    except Exception:
        return None

@st.cache_data(ttl=300)
def get_global_system_data():
    try:
        df = ak.stock_fund_flow_sector_rank_em(sector_type="行业资金流")
        if df is not None and not df.empty: return df, "em"
    except Exception: pass
    try:
        df = ak.stock_fund_flow_industry_ths(symbol="即时")
        if df is not None and not df.empty: return df, "ths"
    except Exception: pass
    return pd.DataFrame(), "none"

@st.cache_data(ttl=300)
def get_stocks_in_sector(sector_name, source):
    try:
        if source == "em":
            df = ak.stock_board_industry_cons_em(symbol=sector_name)
            return df["代码"].tolist() if "代码" in df.columns else []
        elif source == "ths":
            df = ak.stock_board_industry_cons_ths(symbol=sector_name)
            code_col = "代码" if "代码" in df.columns else "股票代码"
            if code_col in df.columns: return df[code_col].astype(str).str[-6:].tolist()
    except Exception: pass
    return []

@st.cache_data(ttl=300)
def get_realtime_spot_em():
    try: return ak.stock_zh_a_spot_em()
    except Exception: return pd.DataFrame()

@st.cache_data(ttl=300)
def get_stock_hist(symbol):
    try:
        df = ak.stock_zh_a_hist(symbol=symbol, period="daily", start_date="20240101", adjust="qfq")
        df["日期"] = pd.to_datetime(df["日期"])
        return df
    except Exception: return pd.DataFrame()

def plot_dark_kline(df, title):
    if df.empty: return None
    fig = go.Figure()
    fig.add_trace(go.Candlestick(x=df["日期"], open=df["开盘"], high=df["最高"], low=df["最低"], close=df["收盘"], name="K线", increasing_line_color='#ff4b4b', decreasing_line_color='#00e676'))
    df["MA20"] = df["收盘"].rolling(20).mean()
    fig.add_trace(go.Scatter(x=df["日期"], y=df["MA20"], mode='lines', name='MA20', line=dict(color='#feca57', width=1.5)))
    fig.update_layout(title=dict(text=title, font=dict(color="#fafafa")), template="plotly_dark", paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', height=400, xaxis_rangeslider_visible=False, margin=dict(l=10, r=10, t=40, b=10))
    return fig

# ================= 主体逻辑 =================
with st.spinner("雷达扫描中..."):
    sentiment = get_market_sentiment()
    df_flow, current_source = get_global_system_data()

# 顶部大盘情绪面板
if sentiment:
    try:
        sh_p = float(sentiment['sh_price'])
        sh_pct_val = float(sentiment['sh_pct'])
        sh_color = "text-red" if sh_pct_val > 0 else "text-green"
        sh_str = f"{sh_p:.2f} ({sh_pct_val:.2f}%)"
    except:
        sh_color = "text-blue"
        sh_str = f"{sentiment['sh_price']} ({sentiment['sh_pct']})"

    st.markdown(f"""
    <div class="metric-card">
        <div style="display: flex; justify-content: space-between; align-items: center;">
            <div><div class="metric-title">大盘温度</div><div class="metric-value text-blue">{sentiment['temp']} <span style="font-size:14px;color:#8b98a9;">发酵中</span></div></div>
            <div><div class="metric-title">涨跌家数</div><div class="metric-value"><span class="text-red">{sentiment['up']}</span> <span style="color:#8b98a9;">/</span> <span class="text-green">{sentiment['down']}</span></div></div>
            <div><div class="metric-title">上证指数</div><div class="metric-value {sh_color}">{sh_str}</div></div>
        </div>
        <div class="progress-bg" style="margin-top: 15px;"><div class="progress-bar" style="width: {sentiment['temp']}%; background: linear-gradient(90deg, #00e676, #4facfe, #ff4b4b);"></div></div>
    </div>
    """, unsafe_allow_html=True)

# ================= 标签页 (确保永远显示) =================
tab1, tab2 = st.tabs(["🎯 行业雷达与选股", "📊 个股K线透视"])

with tab1:
    if df_flow.empty:
        st.markdown("<div class='data-card' style='border-left: 3px solid #ff4b4b;'><span style='color:#ff4b4b;'>⚠️ 行业资金流接口暂时失效（限流或维护），请稍后刷新或重启。</span></div>", unsafe_allow_html=True)
    else:
        if current_source == "em": st.caption("当前数据源：东方财富 (绝对闭环)")
        else: st.caption("当前数据源：同花顺 (绝对闭环)")

        rename_map = {"名称": "板块名称", "今日涨跌幅": "涨跌幅", "主力净流入-净额": "主力净流入", "主力净流入最大股": "领涨股"} if current_source == "em" else {"行业": "板块名称", "行业-涨跌幅": "涨跌幅", "净额": "主力净流入", "领涨股": "领涨股"}
        df_sector = df_flow.rename(columns=rename_map)
        if "主力净流入" in df_sector.columns: df_sector["主力净流入"] = pd.to_numeric(df_sector["主力净流入"], errors="coerce")
        df_sector = df_sector.sort_values("主力净流入", ascending=False).head(20)

        st.markdown("<div class='metric-title' style='margin-top:10px;'>🔥 行业资金流排名 Top 10</div>", unsafe_allow_html=True)
        
        # 行业暗黑卡片
        for i, (_, row) in enumerate(df_sector.head(10).iterrows()):
            color = "text-red" if row['涨跌幅'] > 0 else "text-green"
            st.markdown(f"""
            <div class="data-card" style="border-left: 3px solid #4facfe; padding: 10px;">
                <div class="data-header">
                    <div><span class="data-name" style="font-size:15px;">{row['板块名称']}</span><span class="data-tag">领涨: {row['领涨股']}</span></div>
                    <div class="data-pct {color}" style="font-size:15px;">{row['涨跌幅']}%</div>
                </div>
                <div class="data-detail"><span>主力净流入</span><span class="text-blue">{row['主力净流入']} 亿</span></div>
            </div>
            """, unsafe_allow_html=True)
        
        st.divider()
        selected_sector = st.selectbox("👇 点击下拉框，选择热点行业进行选股", df_sector["板块名称"].tolist())
        
        if selected_sector:
            with st.spinner(f"正在从【{selected_sector}】中筛选..."):
                codes = get_stocks_in_sector(selected_sector, current_source)
                df_spot = get_realtime_spot_em()
                
                if not codes or df_spot.empty:
                    st.markdown("<div class='data-card'><span style='color:#8b98a9;'>未能获取该板块成分股或行情，可能受限于免费接口延迟。</span></div>", unsafe_allow_html=True)
                else:
                    df_match = df_spot[df_spot["代码"].isin(codes)].copy()
                    if df_match.empty: 
                        st.markdown("<div class='data-card'><span style='color:#8b98a9;'>代码匹配为空。</span></div>", unsafe_allow_html=True)
                    else:
                        mask = pd.Series(True, index=df_match.index)
                        if "量比" in df_match.columns: mask &= pd.to_numeric(df_match["量比"], errors="coerce") > 1.5
                        if "涨跌幅" in df_match.columns: 
                            pct = pd.to_numeric(df_match["涨跌幅"], errors="coerce")
                            mask &= (pct >= 2.0) & (pct <= 7.0)
                        if "换手率" in df_match.columns: mask &= pd.to_numeric(df_match["换手率"], errors="coerce").between(3, 15)
                        mask &= ~df_match["名称"].str.contains("ST", na=False)
                        
                        targets = df_match[mask].sort_values("量比", ascending=False).head(10)
                        if targets.empty: 
                            st.markdown(f"<div class='data-card'><span style='color:#8b98a9;'>【{selected_sector}】暂无符合放量启动条件的个股。</span></div>", unsafe_allow_html=True)
                        else:
                            st.session_state["targets"] = targets
                            for i, (_, row) in enumerate(targets.iterrows()):
                                color = "text-red" if row["涨跌幅"] > 0 else "text-green"
                                bar_width = min(float(row["量比"]) / 5.0 * 100, 100)
                                st.markdown(f"""
                                <div class="data-card">
                                    <div class="data-header">
                                        <div><span class="data-name">{row['名称']}</span><span class="data-tag">{row['代码']}</span><span class="data-tag" style="color:#4facfe;">{selected_sector}</span></div>
                                        <div class="data-pct {color}">+{row['涨跌幅']}%</div>
                                    </div>
                                    <div class="data-detail">
                                        <span>量比 <strong style="color:#4facfe;">{row['量比']}</strong></span>
                                        <span>换手 <strong style="color:#4facfe;">{row['换手率']}%</strong></span>
                                    </div>
                                    <div class="progress-bg"><div class="progress-bar" style="width: {bar_width}%;"></div></div>
                                </div>
                                """, unsafe_allow_html=True)

with tab2:
    if "targets" in st.session_state and not st.session_state["targets"].empty:
        targets = st.session_state["targets"]
        selected_name = st.selectbox("选择个股查看K线", targets["名称"].tolist())
        selected_row = targets[targets["名称"] == selected_name].iloc[0]
        with st.spinner("加载图表..."):
            df_hist = get_stock_hist(selected_row["代码"])
            fig = plot_dark_kline(df_hist, f"{selected_name} K线图")
            if fig: st.plotly_chart(fig, use_container_width=True)
    else:
        st.markdown("<div class='data-card'><span style='color:#8b98a9;'>请先在【行业雷达与选股】中筛选出个股。</span></div>", unsafe_allow_html=True)
