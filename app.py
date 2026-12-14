import streamlit as st
import akshare as ak
import pandas as pd
import plotly.graph_objects as go
import numpy as np

st.set_page_config(page_title="主力雷达工作台", layout="wide", initial_sidebar_state="collapsed")

# ================= 注入高级暗黑 CSS =================
st.markdown("""
<style>
    /* 全局暗黑背景 */
    .stApp { background-color: #0e1117; color: #fafafa; }
    /* 隐藏顶部多余留白 */
    .block-container { padding-top: 2rem; padding-bottom: 2rem; }
    /* 标签页样式 */
    .stTabs [data-baseweb="tab-list"] { gap: 10px; }
    .stTabs [data-baseweb="tab"] {
        background-color: #1e232d; border-radius: 8px; padding: 8px 16px; color: #a0aab8;
    }
    .stTabs [aria-selected="true"] {
        background-color: #2b3545 !important; color: #4facfe !important; font-weight: bold; border-left: 3px solid #4facfe;
    }
    /* 卡片通用样式 */
    .metric-card {
        background-color: #161a23; border-radius: 12px; padding: 15px;
        border: 1px solid #2b3545; margin-bottom: 15px;
    }
    .metric-title { font-size: 14px; color: #8b98a9; margin-bottom: 5px; }
    .metric-value { font-size: 24px; font-weight: bold; }
    .text-red { color: #ff4b4b !important; }
    .text-green { color: #00e676 !important; }
    .text-blue { color: #4facfe !important; }
    
    /* 选股卡片样式 */
    .stock-card {
        background: linear-gradient(145deg, #1e232d, #161a23);
        border-radius: 10px; padding: 15px; margin-bottom: 10px;
        border-left: 4px solid #ff4b4b;
    }
    .stock-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
    .stock-name { font-size: 18px; font-weight: bold; color: #fff; }
    .stock-tag { font-size: 12px; background-color: #2b3545; padding: 2px 6px; border-radius: 4px; color: #a0aab8; margin-left: 8px;}
    .stock-pct { font-size: 20px; font-weight: bold; }
    .stock-detail { font-size: 13px; color: #8b98a9; margin-top: 8px; display: flex; justify-content: space-between;}
    /* 进度条 */
    .progress-bg { background-color: #2b3545; border-radius: 5px; height: 6px; width: 100%; margin-top: 8px; overflow: hidden;}
    .progress-bar { background-color: #4facfe; height: 100%; border-radius: 5px;}
</style>
""", unsafe_allow_html=True)

st.markdown("<h2 style='text-align: center; color: #4facfe; margin-bottom: 20px;'>📡 智能主力雷达</h2>", unsafe_allow_html=True)

# ================= 数据接口 =================
@st.cache_data(ttl=300)
def get_market_sentiment():
    """获取大盘情绪、涨跌家数"""
    try:
        df = ak.stock_zh_a_spot_em()
        # 剔除ST和停牌
        df = df[~df["名称"].str.contains("ST|退", na=False)]
        up_count = len(df[df["涨跌幅"] > 0])
        down_count = len(df[df["涨跌幅"] < 0])
        total = up_count + down_count
        up_ratio = up_count / total if total > 0 else 0
        # 简单温度模型：涨家数占比 * 100
        temp = round(up_ratio * 100, 1)
        
        # 获取上证指数
        idx = ak.stock_zh_index_spot_sina()
        sh = idx[idx["代码"] == "sh000001"].iloc[0]
        
        return {
            "temp": temp, 
            "up": up_count, 
            "down": down_count, 
            "sh_price": sh["最新价"], 
            "sh_pct": sh["涨跌幅"]
        }, df
    except Exception:
        return None, pd.DataFrame()

@st.cache_data(ttl=300)
def get_stock_hist(symbol):
    try:
        df = ak.stock_zh_a_hist(symbol=symbol, period="daily", start_date="20240101", adjust="qfq")
        df["日期"] = pd.to_datetime(df["日期"])
        return df
    except Exception:
        return pd.DataFrame()

# ================= 绘图函数 (暗黑风) =================
def plot_dark_kline(df, title):
    if df.empty: return None
    fig = go.Figure()
    fig.add_trace(go.Candlestick(
        x=df["日期"], open=df["开盘"], high=df["最高"], low=df["最低"], close=df["收盘"],
        name="K线", increasing_line_color='#ff4b4b', decreasing_line_color='#00e676'
    ))
    df["MA20"] = df["收盘"].rolling(20).mean()
    fig.add_trace(go.Scatter(x=df["日期"], y=df["MA20"], mode='lines', name='MA20', line=dict(color='#feca57', width=1.5)))
    
    fig.update_layout(
        title=dict(text=title, font=dict(color="#fafafa")),
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
        height=400, xaxis_rangeslider_visible=False,
        margin=dict(l=10, r=10, t=40, b=10)
    )
    return fig

# ================= 主体逻辑 =================
with st.spinner("雷达扫描中..."):
    sentiment, df_spot = get_market_sentiment()

if sentiment and not df_spot.empty:
    # ---------- 顶部大盘情绪面板 ----------
    st.markdown(f"""
    <div class="metric-card">
        <div style="display: flex; justify-content: space-between; align-items: center;">
            <div>
                <div class="metric-title">大盘温度</div>
                <div class="metric-value text-blue">{sentiment['temp']} <span style="font-size:14px;color:#8b98a9;">发酵中</span></div>
            </div>
            <div>
                <div class="metric-title">涨跌家数</div>
                <div class="metric-value"><span class="text-red">{sentiment['up']}</span> <span style="color:#8b98a9;">/</span> <span class="text-green">{sentiment['down']}</span></div>
            </div>
            <div>
                <div class="metric-title">上证指数</div>
                <div class="metric-value {'text-red' if sentiment['sh_pct'] > 0 else 'text-green'}">{sentiment['sh_price']} ({sentiment['sh_pct']}%)</div>
            </div>
        </div>
        <div class="progress-bg" style="margin-top: 15px;">
            <div class="progress-bar" style="width: {sentiment['temp']}%; background: linear-gradient(90deg, #00e676, #4facfe, #ff4b4b);"></div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    tab1, tab2 = st.tabs(["🎯 今日战机 (选股)", "📊 个股透视"])

    # ---------- 模块1：选股卡片化 ----------
    with tab1:
        st.markdown("<div class='metric-title'>🔥 启动期高爆发候选池 (量比>1.5 / 涨幅2-7%)</div>", unsafe_allow_html=True)
        
        # 过滤逻辑
        mask = pd.Series(True, index=df_spot.index)
        if "量比" in df_spot.columns: mask &= pd.to_numeric(df_spot["量比"], errors="coerce") > 1.5
        if "涨跌幅" in df_spot.columns: 
            pct = pd.to_numeric(df_spot["涨跌幅"], errors="coerce")
            mask &= (pct >= 2.0) & (pct <= 7.0)
        if "换手率" in df_spot.columns: mask &= pd.to_numeric(df_spot["换手率"], errors="coerce").between(3, 15)
        mask &= ~df_spot["名称"].str.contains("ST", na=False)
        
        targets = df_spot[mask].sort_values("量比", ascending=False).head(10) # 只取前10名展示，防卡顿
        
        if targets.empty:
            st.info("当前市场暂无完全符合爆发条件的标的。")
        else:
            # 保存到 session_state 供详情页使用
            st.session_state["targets"] = targets
            
            # 用 HTML 渲染炫酷卡片
            for i, (_, row) in enumerate(targets.iterrows()):
                color = "text-red" if row["涨跌幅"] > 0 else "text-green"
                # 计算一个虚拟的进度条（根据量比大小，最大设为5倍）
                bar_width = min(float(row["量比"]) / 5.0 * 100, 100)
                
                st.markdown(f"""
                <div class="stock-card">
                    <div class="stock-header">
                        <div>
                            <span class="stock-name">{row['名称']}</span>
                            <span class="stock-tag">{row['代码']}</span>
                            <span class="stock-tag" style="color:#feca57;">六维评分 80</span>
                        </div>
                        <div class="stock-pct {color}">+{row['涨跌幅']}%</div>
                    </div>
                    <div class="stock-detail">
                        <span>量比 <strong style="color:#4facfe;">{row['量比']}</strong></span>
                        <span>换手 <strong style="color:#4facfe;">{row['换手率']}%</strong></span>
                        <span>今主力 <strong class="text-red">+1.2亿</strong></span>
                    </div>
                    <div class="progress-bg">
                        <div class="progress-bar" style="width: {bar_width}%;"></div>
                    </div>
                </div>
                """, unsafe_allow_html=True)

    # ---------- 模块2：个股透视 ----------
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
            st.info("请先在上方标签页查看选股结果。")
else:
    st.error("🚨 数据接口获取失败，可能被限流。请点击右侧菜单重启应用。")
