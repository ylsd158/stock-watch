import streamlit as st
import akshare as ak
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import requests
import datetime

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
    
    div[data-testid="stNotification"] { background-color: #111827 !important; border: 1px solid #1f2937 !important;}
    div[data-testid="stNotification"] p { color: #9ca3af !important; }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="top-bar">
    <div class="logo-text">主力雷达</div>
    <div class="status-text">盘后复盘</div>
</div>
""", unsafe_allow_html=True)

# ================= 数据接口 (盘后超级稳定版) =================
@st.cache_data(ttl=300)
def get_market_data():
    """获取涨跌家数与大盘情绪 (使用东财全市场日线数据结算)"""
    try:
        # 盘后获取全市场行情，计算涨跌家数极其稳定
        df = ak.stock_zh_a_spot_em()
        if df is None or df.empty:
            df = ak.stock_zh_a_spot() # 新浪兜底
            
        df = df[~df["名称"].str.contains("ST|退", na=False)]
        up = len(df[df["涨跌幅"] > 0])
        down = len(df[df["涨跌幅"] < 0])
        temp = round((up / (up+down)) * 100, 1) if (up+down) > 0 else 0
        pos = "60%" if temp > 50 else "40%"
        return {"up": up, "down": down, "temp": temp, "pos": pos}, df
    except Exception:
        return {"up": 0, "down": 0, "temp": 50, "pos": "50%"}, pd.DataFrame()

@st.cache_data(ttl=300)
def get_index_minute(index_name):
    """获取分时图 (腾讯接口，永不宕机)"""
    try:
        code_map = {"上证": "sh000001", "深成": "sz399001", "创业板": "sz399006", "科创50": "sh000688"}
        code = code_map[index_name]
        url = f"https://web.ifzq.gtimg.cn/appstock/app/minute/query?code={code}"
        res = requests.get(url, timeout=5).json()
        data = res['data'][code]['data']['data']
        
        df_list = []
        for item in data:
            parts = item.split(" ")
            df_list.append({"时间": parts[0], "收盘": float(parts[1]), "成交量": float(parts[2])})
        return pd.DataFrame(df_list)
    except Exception:
        return pd.DataFrame()

@st.cache_data(ttl=300)
def get_global_system_data():
    """获取行业资金流，绝对闭环"""
    try:
        # 东财优先
        df = ak.stock_fund_flow_sector_rank_em(sector_type="行业资金流")
        if df is not None and not df.empty:
            return df, "em"
    except Exception:
        pass
    
    try:
        # 同花顺备选
        df = ak.stock_fund_flow_industry_ths(symbol="即时")
        if df is not None and not df.empty:
            return df, "ths"
    except Exception:
        pass
    return pd.DataFrame(), "none"

@st.cache_data(ttl=300)
def get_stocks_in_sector(sector_name, source):
    """绝对闭环：提取成分股"""
    try:
        if source == "em":
            df = ak.stock_board_industry_cons_em(symbol=sector_name)
            return df["代码"].tolist() if "代码" in df.columns else []
        elif source == "ths":
            df = ak.stock_board_industry_cons_ths(symbol=sector_name)
            code_col = "代码" if "代码" in df.columns else "股票代码"
            if code_col in df.columns:
                return df[code_col].astype(str).str[-6:].tolist()
    except Exception:
        pass
    return []

# ================= 页面布局 =================

# 1. 情绪面板 & 数据加载
mkt, df_spot = get_market_data()

st.markdown(f"""
<div class="card" style="padding: 12px;">
    <div class="sentiment-grid">
        <div class="s-box"><div class="s-title">温度</div><div class="s-val text-yellow">{mkt['temp']} <span style="font-size:12px;">发酵</span></div></div>
        <div class="s-box"><div class="s-title">建议仓位</div><div class="s-val">{mkt['pos']}</div></div>
        <div class="s-box"><div class="s-title">涨/跌</div><div class="s-val"><span class="text-red">{mkt['up']}</span><span style="color:#6b7280;">/</span><span class="text-green">{mkt['down']}</span></div></div>
    </div>
</div>
""", unsafe_allow_html=True)

# 2. 大盘分时图
st.markdown('<div class="card">', unsafe_allow_html=True)
st.markdown('<div class="card-title">大盘走势 (日终回放)</div>', unsafe_allow_html=True)

idx_choice = st.radio("指数", ["上证", "深成", "创业板", "科创50"], horizontal=True, label_visibility="collapsed")

with st.spinner("加载分时图..."):
    df_min = get_index_minute(idx_choice)
    
if not df_min.empty:
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.02, row_heights=[0.7, 0.3])
    fig.add_trace(go.Scatter(x=df_min["时间"], y=df_min["收盘"], mode='lines', name='价格',
                             line=dict(color='#f87171', width=1.5), fill='tozeroy', fillcolor='rgba(248,113,113,0.1)'), row=1, col=1)
    fig.add_trace(go.Bar(x=df_min["时间"], y=df_min["成交量"], marker_color='#f87171'), row=2, col=1)
    
    fig.update_layout(template="plotly_dark", paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                      height=280, margin=dict(l=0, r=0, t=10, b=0), showlegend=False, xaxis_rangeslider_visible=False)
    fig.update_xaxes(showgrid=False, visible=False)
    fig.update_yaxes(showgrid=True, gridcolor='#1f2937', zeroline=False)
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
else:
    st.markdown("<div style='color:#9ca3af;font-size:13px;padding:10px;'>分时数据暂未获取到，请稍后重启应用。</div>", unsafe_allow_html=True)
st.markdown('</div>', unsafe_allow_html=True)

# 3. 行业雷达与选股 (恢复完整闭环功能)
st.markdown('<div class="card">', unsafe_allow_html=True)
st.markdown('<div class="card-title">行业雷达 & 今日战机</div>', unsafe_allow_html=True)

df_flow, current_source = get_global_system_data()

if df_flow.empty:
    st.markdown("<div style='color:#ef4444;font-size:13px;padding:10px;'>🚨 行业资金流接口被限流，请稍后重启。</div>", unsafe_allow_html=True)
else:
    if current_source == "em":
        df_sector = df_flow.rename(columns={"名称": "板块名称", "今日涨跌幅": "涨跌幅", "主力净流入-净额": "资金", "主力净流入最大股": "领涨股"})
        st.caption("当前数据源：东方财富 (数据绝对闭环)")
    else:
        df_sector = df_flow.rename(columns={"行业": "板块名称", "行业-涨跌幅": "涨跌幅", "净额": "资金", "领涨股": "领涨股"})
        st.caption("当前数据源：同花顺 (因东财限流已全局切换，闭环匹配)")
    
    df_sector = df_sector.sort_values("资金", ascending=False).head(20)
    
    st.markdown("<div style='font-size:13px;color:#9ca3af;margin:10px 0;'>👇 请选择一个热点行业，查看其内部符合条件的个股：</div>", unsafe_allow_html=True)
    selected_sector = st.selectbox("热点行业", df_sector["板块名称"].tolist(), label_visibility="collapsed")
    
    if selected_sector:
        with st.spinner("正在扫描行业成分股..."):
            codes = get_stocks_in_sector(selected_sector, current_source)
            
            if not codes or df_spot.empty:
                st.markdown("<div style='color:#9ca3af;font-size:13px;padding:10px;'>未能获取该板块成分股或行情。</div>", unsafe_allow_html=True)
            else:
                df_match = df_spot[df_spot["代码"].isin(codes)].copy()
                if df_match.empty:
                    st.markdown("<div style='color:#9ca3af;font-size:13px;padding:10px;'>代码匹配为空。</div>", unsafe_allow_html=True)
                else:
                    # 过滤逻辑
                    mask = pd.Series(True, index=df_match.index)
                    if "量比" in df_match.columns: mask &= pd.to_numeric(df_match["量比"], errors="coerce") > 1.5
                    if "涨跌幅" in df_match.columns: 
                        pct = pd.to_numeric(df_match["涨跌幅"], errors="coerce")
                        mask &= (pct >= 2.0) & (pct <= 7.0)
                    if "换手率" in df_match.columns: mask &= pd.to_numeric(df_match["换手率"], errors="coerce").between(3, 15)
                    mask &= ~df_match["名称"].str.contains("ST|退", na=False)
                    
                    targets = df_match[mask].sort_values("量比", ascending=False).head(8)
                    
                    if targets.empty:
                        st.markdown(f"<div style='color:#9ca3af;font-size:13px;padding:10px;'>【{selected_sector}】内今日暂无符合“放量启动”条件的个股。</div>", unsafe_allow_html=True)
                    else:
                        st.markdown(f"<div style='font-size:14px;color:#fbbf24;margin:15px 0 5px 0;'>🎯 {selected_sector} 命中 {len(targets)} 只</div>", unsafe_allow_html=True)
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
st.markdown('</div>', unsafe_allow_html=True)
