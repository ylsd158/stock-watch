import streamlit as st
import akshare as ak
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

st.set_page_config(page_title="主力雷达", layout="wide", initial_sidebar_state="collapsed")

# ================= 顶级极客暗黑 CSS =================
st.markdown("""
<style>
    .stApp { background-color: #080b10; color: #d1d5db; }
    header { visibility: hidden; }
    .block-container { padding-top: 0.5rem; padding-bottom: 2rem; max-width: 100%; padding-left: 10px; padding-right: 10px;}
    
    .top-bar { display: flex; justify-content: space-between; align-items: center; padding: 10px 0; border-bottom: 1px solid #1f2937; margin-bottom: 15px;}
    .logo-text { font-size: 20px; font-weight: 900; color: #fff; letter-spacing: 2px;}
    .status-text { font-size: 12px; color: #ef4444; border: 1px solid #ef4444; padding: 2px 8px; border-radius: 4px;}
    
    .card { background-color: #111827; border-radius: 12px; padding: 15px; margin-bottom: 15px; border: 1px solid #1f2937; box-shadow: 0 4px 6px rgba(0,0,0,0.3);}
    .card-title { font-size: 16px; font-weight: bold; color: #f3f4f6; margin-bottom: 10px; display: flex; justify-content: space-between;}
    
    .sentiment-grid { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 10px; margin-bottom: 10px;}
    .s-box { background: #1f2937; padding: 10px; border-radius: 8px; text-align: center;}
    .s-title { font-size: 12px; color: #9ca3af; margin-bottom: 5px;}
    .s-val { font-size: 18px; font-weight: bold; color: #fff;}
    .text-red { color: #f87171 !important; }
    .text-green { color: #34d399 !important; }
    .text-yellow { color: #fbbf24 !important; }
    
    .stock-item { border-bottom: 1px solid #1f2937; padding: 12px 0; }
    .stock-item:last-child { border-bottom: none; }
    .stock-row1 { display: flex; justify-content: space-between; align-items: baseline;}
    .stock-idx { color: #6b7280; font-size: 14px; margin-right: 8px; font-weight: bold;}
    .stock-name { font-size: 16px; font-weight: bold; color: #f3f4f6; margin-right: 8px;}
    .stock-code { font-size: 12px; color: #9ca3af; background: #1f2937; padding: 2px 6px; border-radius: 4px;}
    .stock-tag { font-size: 11px; color: #fbbf24; background: rgba(251,191,36,0.1); padding: 2px 6px; border-radius: 4px; margin-left: 5px;}
    .stock-pct { font-size: 20px; font-weight: bold; color: #f87171; }
    
    .stock-row2 { display: flex; justify-content: space-between; font-size: 12px; color: #9ca3af; margin-top: 8px;}
    .stock-row3 { margin-top: 5px; display: flex; align-items: center; justify-content: space-between;}
    .progress-bg { background-color: #1f2937; border-radius: 4px; height: 6px; width: 60%; overflow: hidden;}
    .progress-bar { background: linear-gradient(90deg, #10b981, #fbbf24, #ef4444); height: 100%; border-radius: 4px;}
    
    div[role="radiogroup"] { gap: 10px; flex-direction: row; }
    div[role="radiogroup"] label { background: #1f2937; padding: 5px 12px; border-radius: 20px; color: #9ca3af; font-size: 13px;}
    div[role="radiogroup"] label[data-checked="true"] { background: #374151; color: #fff; border: 1px solid #4b5563;}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="top-bar">
    <div class="logo-text">主力雷达</div>
    <div class="status-text">行情 监控中</div>
</div>
""", unsafe_allow_html=True)

# ================= 数据接口 =================
@st.cache_data(ttl=60)
def get_market_data():
    try:
        df_act = ak.stock_market_activity_legu()
        data = dict(zip(df_act['item'], df_act['value']))
        up, down = int(data.get('上涨', 0)), int(data.get('下跌', 0))
        temp = round((up / (up+down)) * 100, 1) if (up+down) > 0 else 0
        pos = "60%" if temp > 50 else "40%"
        return {"up": up, "down": down, "temp": temp, "pos": pos}
    except:
        return {"up": 0, "down": 0, "temp": 50, "pos": "50%"}

@st.cache_data(ttl=60)
def get_index_minute(symbol="sh000001"):
    """改用新浪分时接口，完美兼容科创50"""
    try:
        # 新浪的分钟数据接口
        df = ak.stock_zh_a_minute(symbol=symbol, period="1")
        # 统一列名
        df = df.rename(columns={"day": "时间", "open": "开盘", "high": "最高", "low": "最低", "close": "收盘", "volume": "成交量"})
        df["时间"] = pd.to_datetime(df["时间"])
        return df
    except:
        return pd.DataFrame()

@st.cache_data(ttl=300)
def get_realtime_spot():
    try:
        return ak.stock_zh_a_spot_em()
    except:
        return pd.DataFrame()

# ================= 页面布局 =================

# 1. 情绪面板
mkt = get_market_data()
st.markdown(f"""
<div class="card" style="padding: 12px;">
    <div class="sentiment-grid">
        <div class="s-box"><div class="s-title">温度</div><div class="s-val text-yellow">{mkt['temp']} <span style="font-size:12px;">发酵</span></div></div>
        <div class="s-box"><div class="s-title">建议仓位</div><div class="s-val">{mkt['pos']}</div></div>
        <div class="s-box"><div class="s-title">涨/跌</div><div class="s-val"><span class="text-red">{mkt['up']}</span><span style="color:#6b7280;">/</span><span class="text-green">{mkt['down']}</span></div></div>
    </div>
</div>
""", unsafe_allow_html=True)

# 2. 大盘走势图
st.markdown('<div class="card">', unsafe_allow_html=True)
st.markdown('<div class="card-title">大盘走势</div>', unsafe_allow_html=True)

idx_choice = st.radio("指数", ["上证", "深成", "创业板", "科创50"], horizontal=True, label_visibility="collapsed")
# 这里必须带上 sh/sz 前缀给新浪接口
idx_map = {"上证": "sh000001", "深成": "sz399001", "创业板": "sz399006", "科创50": "sh000688"}
code = idx_map[idx_choice]

with st.spinner("加载分时图..."):
    df_min = get_index_minute(code)
    
if not df_min.empty:
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.02, row_heights=[0.7, 0.3])
    
    # 价格线
    fig.add_trace(go.Scatter(x=df_min["时间"], y=df_min["收盘"], mode='lines', name='价格',
                             line=dict(color='#f87171', width=1.5), fill='tozeroy', fillcolor='rgba(248,113,113,0.1)'), row=1, col=1)
    
    # 成交量
    colors = ['#f87171' if row['收盘'] >= row['开盘'] else '#34d399' for _, row in df_min.iterrows()]
    fig.add_trace(go.Bar(x=df_min["时间"], y=df_min["成交量"], marker_color=colors), row=2, col=1)
    
    fig.update_layout(template="plotly_dark", paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                      height=280, margin=dict(l=0, r=0, t=10, b=0), showlegend=False, xaxis_rangeslider_visible=False)
    fig.update_xaxes(showgrid=False, visible=False)
    fig.update_yaxes(showgrid=True, gridcolor='#1f2937', zeroline=False)
    
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
    
    last_close = df_min.iloc[-1]["收盘"]
    pct = (last_close - df_min.iloc[0]["开盘"]) / df_min.iloc[0]["开盘"] * 100
    st.markdown(f"""
    <div style="display: flex; justify-content: space-between; font-size: 12px; color: #9ca3af; margin-top: -10px;">
        <span>{idx_choice}指数 <span class="text-red">{last_close:.2f}</span> {pct:+.2f}%</span>
        <span>最高 {df_min['最高'].max():.2f} 最低 {df_min['最低'].min():.2f}</span>
    </div>
    """, unsafe_allow_html=True)
else:
    st.info("分时数据暂未获取到（非交易时段或接口延迟）")
st.markdown('</div>', unsafe_allow_html=True)

# 3. 今日战机 (新增板块过滤)
st.markdown('<div class="card">', unsafe_allow_html=True)
st.markdown('<div class="card-title">今日战机 <span style="font-size:12px;color:#6b7280;font-weight:normal;">自动扫描命中</span></div>', unsafe_allow_html=True)

# 板块范围选择
market_range = st.radio("筛选范围", ["全市场", "科创50", "创业板", "主板"], horizontal=True, label_visibility="collapsed")

df_spot = get_realtime_spot()
if not df_spot.empty:
    mask = pd.Series(True, index=df_spot.index)
    
    # 按代码前缀过滤板块
    if market_range == "科创50":
        mask &= df_spot["代码"].str.startswith("688")
    elif market_range == "创业板":
        mask &= df_spot["代码"].str.startswith("300")
    elif market_range == "主板":
        mask &= df_spot["代码"].str.startswith(("60", "00"))

    # 技术指标过滤
    if "量比" in df_spot.columns: mask &= pd.to_numeric(df_spot["量比"], errors="coerce") > 1.5
    if "涨跌幅" in df_spot.columns: 
        pct = pd.to_numeric(df_spot["涨跌幅"], errors="coerce")
        mask &= (pct >= 2.0) & (pct <= 7.0)
    if "换手率" in df_spot.columns: mask &= pd.to_numeric(df_spot["换手率"], errors="coerce").between(3, 15)
    mask &= ~df_spot["名称"].str.contains("ST|退", na=False)
    
    targets = df_spot[mask].sort_values("量比", ascending=False).head(6)
    
    if targets.empty:
        st.write(f"当前 {market_range} 暂无符合爆发条件的标的。")
    else:
        for i, (_, row) in enumerate(targets.iterrows()):
            bar_width = min(float(row["量比"]) / 5.0 * 100, 100)
            fund = row.get("成交额", 0) / 1e8
            
            st.markdown(f"""
            <div class="stock-item">
                <div class="stock-row1">
                    <div>
                        <span class="stock-idx">{i+1}</span>
                        <span class="stock-name">{row['名称']}</span>
                        <span class="stock-code">{row['代码']}</span>
                        <span class="stock-tag">放量启动</span>
                    </div>
                    <div class="stock-pct">+{row['涨跌幅']:.2f}%</div>
                </div>
                <div class="stock-row2">
                    <span>量比 <span style="color:#60a5fa">{row['量比']:.1f}</span></span>
                    <span>换手 {row['换手率']:.1f}%</span>
                    <span>成交额 {fund:.1f}亿</span>
                </div>
                <div class="stock-row3">
                    <div class="progress-bg"><div class="progress-bar" style="width: {bar_width}%;"></div></div>
                    <span style="font-size:11px;color:#6b7280;">{row['成交量']/10000:.0f}万手</span>
                </div>
            </div>
            """, unsafe_allow_html=True)
else:
    st.write("行情数据拉取失败，无法筛选。")
st.markdown('</div>', unsafe_allow_html=True)
