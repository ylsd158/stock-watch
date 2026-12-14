import streamlit as st
import akshare as ak
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

st.set_page_config(page_title="主力雷达工作台", layout="wide", initial_sidebar_state="collapsed")

# ================= 终极黑化 CSS =================
st.markdown("""
<style>
    .stApp { background-color: #0e1117; color: #fafafa; }
    header { visibility: hidden; }
    .block-container { padding-top: 1rem; padding-bottom: 2rem; max-width: 95%; }
    
    .metric-card { background-color: #161a23; border-radius: 12px; padding: 15px; border: 1px solid #2b3545; margin-bottom: 15px; }
    .metric-title { font-size: 14px; color: #8b98a9; margin-bottom: 5px; }
    .metric-value { font-size: 22px; font-weight: bold; }
    .text-red { color: #ff4b4b !important; }
    .text-green { color: #00e676 !important; }
    .text-blue { color: #4facfe !important; }
    .text-gray { color: #8b98a9 !important; }
    
    .data-card { background: linear-gradient(145deg, #1e232d, #161a23); border-radius: 10px; padding: 12px 15px; margin-bottom: 5px; border-left: 4px solid #4facfe; }
    .data-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 5px; }
    .data-name { font-size: 16px; font-weight: bold; color: #fff; }
    .data-tag { font-size: 12px; background-color: #2b3545; padding: 2px 6px; border-radius: 4px; color: #8b98a9; margin-left: 8px;}
    .data-pct { font-size: 16px; font-weight: bold; }
    .data-detail { font-size: 13px; color: #8b98a9; display: flex; justify-content: space-between; margin-top: 6px;}
    .progress-bg { background-color: #2b3545; border-radius: 5px; height: 6px; width: 100%; margin-top: 8px; overflow: hidden;}
    .progress-bar { background-color: #4facfe; height: 100%; border-radius: 5px;}
    
    /* 优化全宽按钮，解决手机端挤压问题 */
    div.stButton > button { 
        background: #1e232d; border: 1px solid #2b3545; color: #4facfe; 
        width: 100%; border-radius: 8px; margin-bottom: 15px; transition: all 0.3s;
    }
    div.stButton > button:hover { background: #2b3545; color: #fff; border-color: #4facfe; }
</style>
""", unsafe_allow_html=True)

st.markdown("<h2 style='text-align: center; color: #4facfe; margin-bottom: 10px;'>📡 智能主力雷达</h2>", unsafe_allow_html=True)

# ================= 数据接口 =================
@st.cache_data(ttl=300)
def get_market_sentiment():
    try:
        df_act = ak.stock_market_activity_legu()
        data = dict(zip(df_act['item'], df_act['value']))
        up_count = int(data.get('上涨', 0))
        down_count = int(data.get('下跌', 0))
        total = up_count + down_count
        temp = round((up_count / total) * 100, 1) if total > 0 else 0
        
        indices = {"上证": "-", "深成": "-", "创业": "-", "科创": "-"}
        market_fund = "-"
        
        # 尝试获取指数 (东财优先，新浪兜底)
        try:
            df_idx = ak.stock_zh_index_spot_em()
            target_codes = {"000001": "上证", "399001": "深成", "399006": "创业", "000688": "科创"}
            for code, name in target_codes.items():
                row = df_idx[df_idx["代码"] == code]
                if not row.empty:
                    pct = row.iloc[0]["涨跌幅"]
                    color = "text-red" if pct > 0 else "text-green"
                    indices[name] = f"<span class='{color}'>{pct}%</span>"
        except:
            try:
                df_idx = ak.stock_zh_index_spot_sina()
                target_sina = {"sh000001": "上证", "sz399001": "深成", "sz399006": "创业", "sh000688": "科创"}
                for code, name in target_sina.items():
                    row = df_idx[df_idx["代码"] == code]
                    if not row.empty:
                        pct = row.iloc[0]["涨跌幅"]
                        color = "text-red" if pct > 0 else "text-green"
                        indices[name] = f"<span class='{color}'>{pct}%</span>"
            except: pass
            
        # 尝试获取大盘主力资金
        try:
            df_fund = ak.stock_market_fund_flow()
            if not df_fund.empty:
                market_fund = df_fund.iloc[-1]["主力净流入-净额"]
                market_fund = f"{float(market_fund)/1e8:.1f} 亿"
        except: pass
            
        return {"temp": temp, "up": up_count, "down": down_count, "indices": indices, "mkt_fund": market_fund}
    except Exception:
        return None

@st.cache_data(ttl=300)
def get_global_system_data():
    try:
        df_today = ak.stock_fund_flow_sector_rank_em(sector_type="行业资金流", indicator="今日")
        if df_today is not None and not df_today.empty:
            try:
                df_5d = ak.stock_fund_flow_sector_rank_em(sector_type="行业资金流", indicator="5日")
                df_10d = ak.stock_fund_flow_sector_rank_em(sector_type="行业资金流", indicator="10日")
                
                df_today = df_today[["名称", "今日涨跌幅", "今日主力净流入-净额", "今日主力净流入最大股"]]
                df_5d = df_5d[["名称", "5日主力净流入-净额"]]
                df_10d = df_10d[["名称", "10日主力净流入-净额"]]
                
                df_merged = pd.merge(df_today, df_5d, on="名称", how="left")
                df_merged = pd.merge(df_merged, df_10d, on="名称", how="left")
                return df_merged, "em"
            except:
                return df_today, "em"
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
        df["MA5_VOL"] = df["成交量"].rolling(5).mean()
        df["MA10_VOL"] = df["成交量"].rolling(10).mean()
        df["MA20_VOL"] = df["成交量"].rolling(20).mean()
        return df
    except Exception: return pd.DataFrame()

def plot_dark_kline(df, title):
    if df.empty: return None
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.03, row_heights=[0.7, 0.3])

    fig.add_trace(go.Candlestick(x=df["日期"], open=df["开盘"], high=df["最高"], low=df["最低"], close=df["收盘"], 
                                 name="K线", increasing_line_color='#ff4b4b', decreasing_line_color='#00e676'), row=1, col=1)
    df["MA20"] = df["收盘"].rolling(20).mean()
    fig.add_trace(go.Scatter(x=df["日期"], y=df["MA20"], mode='lines', name='MA20', line=dict(color='#feca57', width=1.5)), row=1, col=1)

    colors = ['#ff4b4b' if row['收盘'] > row['开盘'] else '#00e676' for index, row in df.iterrows()]
    fig.add_trace(go.Bar(x=df["日期"], y=df["成交量"], name="成交量", marker_color=colors), row=2, col=1)
    
    fig.add_trace(go.Scatter(x=df["日期"], y=df["MA5_VOL"], mode='lines', name='5日', line=dict(color='#4facfe', width=1)), row=2, col=1)
    fig.add_trace(go.Scatter(x=df["日期"], y=df["MA10_VOL"], mode='lines', name='10日', line=dict(color='#feca57', width=1)), row=2, col=1)
    fig.add_trace(go.Scatter(x=df["日期"], y=df["MA20_VOL"], mode='lines', name='20日', line=dict(color='#ff4b4b', width=1, dash='dot')), row=2, col=1)

    fig.update_layout(template="plotly_dark", paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                      height=400, xaxis_rangeslider_visible=False, margin=dict(l=10, r=10, t=20, b=10), showlegend=False)
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(showgrid=True, gridcolor='#2b3545')
    return fig

# ================= 主体逻辑 =================
with st.spinner("雷达扫描中..."):
    sentiment = get_market_sentiment()
    df_flow, current_source = get_global_system_data()

# 1. 顶部大盘面板
if sentiment:
    idx = sentiment['indices']
    st.markdown(f"""
    <div class="metric-card">
        <div style="display: flex; justify-content: space-between; text-align: center; margin-bottom: 15px;">
            <div><div class="metric-title">上证</div><div class="metric-value">{idx.get('上证', '-')}</div></div>
            <div><div class="metric-title">深成</div><div class="metric-value">{idx.get('深成', '-')}</div></div>
            <div><div class="metric-title">创业板</div><div class="metric-value">{idx.get('创业', '-')}</div></div>
            <div><div class="metric-title">科创50</div><div class="metric-value">{idx.get('科创', '-')}</div></div>
        </div>
        <div style="display: flex; justify-content: space-between; align-items: center; border-top: 1px solid #2b3545; padding-top: 10px;">
            <div><div class="metric-title">大盘温度</div><div class="metric-value text-blue">{sentiment['temp']}</div></div>
            <div><div class="metric-title">涨跌家数</div><div class="metric-value"><span class="text-red">{sentiment['up']}</span> <span style="color:#8b98a9;">/</span> <span class="text-green">{sentiment['down']}</span></div></div>
            <div><div class="metric-title">大盘主力资金</div><div class="metric-value text-red">{sentiment.get('mkt_fund', '-')}</div></div>
        </div>
        <div class="progress-bg" style="margin-top: 10px;"><div class="progress-bar" style="width: {sentiment['temp']}%; background: linear-gradient(90deg, #00e676, #4facfe, #ff4b4b);"></div></div>
    </div>
    """, unsafe_allow_html=True)

# 2. 行业与个股联动区
if df_flow.empty:
    st.markdown("<div class='data-card'><span style='color:#ff4b4b;'>🚨 行业资金流接口暂时失效，请稍后刷新。</span></div>", unsafe_allow_html=True)
else:
    if current_source == "em": st.caption("数据源：东方财富 (多周期资金全显)")
    else: st.caption("数据源：同花顺 (仅今日资金)")

    if current_source == "em":
        df_sector = df_flow.copy()
        df_sector["板块名称"] = df_sector["名称"]
        df_sector["涨跌幅"] = df_sector["今日涨跌幅"]
        df_sector["今日资金"] = df_sector["今日主力净流入-净额"]
        df_sector["5日资金"] = df_sector.get("5日主力净流入-净额", None)
        df_sector["10日资金"] = df_sector.get("10日主力净流入-净额", None)
        df_sector["领涨股"] = df_sector["今日主力净流入最大股"]
    else:
        df_sector = df_flow.rename(columns={"行业": "板块名称", "行业-涨跌幅": "涨跌幅", "净额": "今日资金", "领涨股": "领涨股"})

    df_sector = df_sector.sort_values("今日资金", ascending=False).head(12)

    st.markdown("<div class='metric-title' style='margin-top:10px;'>🔥 行业资金多周期排名 Top 12</div>", unsafe_allow_html=True)
    
    for i, (_, row) in enumerate(df_sector.iterrows()):
        color = "text-red" if row['涨跌幅'] > 0 else "text-green"
        
        # 容错显示
        fund_today = f"{float(row['今日资金']):.1f}亿" if pd.notna(row['今日资金']) and row['今日资金'] != "-" else "-"
        
        fund_5d_str = ""
        if current_source == "em" and pd.notna(row.get('5日资金')):
            fund_5d_str = f"<span>5日: <span class='text-gray'>{float(row['5日资金']):.1f}亿</span></span>"
            
        fund_10d_str = ""
        if current_source == "em" and pd.notna(row.get('10日资金')):
            fund_10d_str = f"<span>10日: <span class='text-gray'>{float(row['10日资金']):.1f}亿</span></span>"

        st.markdown(f"""
        <div class="data-card">
            <div class="data-header">
                <div><span class="data-name" style="font-size:15px;">{row['板块名称']}</span><span class="data-tag">领涨: {row['领涨股']}</span></div>
                <div class="data-pct {color}" style="font-size:15px;">{row['涨跌幅']}%</div>
            </div>
            <div class="data-detail">
                <span>今日资金: <span class="text-blue">{fund_today}</span></span>
                {fund_5d_str} {fund_10d_str}
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        # 按钮独立占一行，完美适配手机
        if st.button(f"🎯 挖掘【{row['板块名称']}】潜力股", key=f"btn_{row['板块名称']}", use_container_width=True):
            st.session_state["selected_sector"] = row['板块名称']

    if "selected_sector" in st.session_state:
        sec = st.session_state["selected_sector"]
        st.divider()
        st.markdown(f"### 🎯 【{sec}】量价齐升个股")
        
        with st.spinner("筛选个股中..."):
            codes = get_stocks_in_sector(sec, current_source)
            df_spot = get_realtime_spot_em()
            
            if not codes or df_spot.empty:
                st.markdown("<div class='data-card'><span style='color:#8b98a9;'>未能获取该板块成分股或行情。</span></div>", unsafe_allow_html=True)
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
                        st.markdown(f"<div class='data-card'><span style='color:#8b98a9;'>该板块今日暂无符合放量启动条件的个股。</span></div>", unsafe_allow_html=True)
                    else:
                        for i, (_, row) in enumerate(targets.iterrows()):
                            color = "text-red" if row["涨跌幅"] > 0 else "text-green"
                            bar_width = min(float(row["量比"]) / 5.0 * 100, 100)
                            
                            st.markdown(f"""
                            <div class="data-card">
                                <div class="data-header">
                                    <div><span class="data-name">{row['名称']}</span><span class="data-tag">{row['代码']}</span></div>
                                    <div class="data-pct {color}">+{row['涨跌幅']}%</div>
                                </div>
                                <div class="data-detail">
                                    <span>量比 <strong style="color:#4facfe;">{row['量比']}</strong></span>
                                    <span>换手 <strong style="color:#4facfe;">{row['换手率']}%</strong></span>
                                </div>
                                <div class="progress-bg"><div class="progress-bar" style="width: {bar_width}%;"></div></div>
                            </div>
                            """, unsafe_allow_html=True)
                            
                            with st.expander(f"📊 查看 {row['名称']} 量价K线"):
                                df_hist = get_stock_hist(row["代码"])
                                if not df_hist.empty:
                                    curr_vol = df_hist.iloc[-1]["成交量"]
                                    ma5 = df_hist.iloc[-1]["MA5_VOL"]
                                    ma10 = df_hist.iloc[-1]["MA10_VOL"]
                                    ma20 = df_hist.iloc[-1]["MA20_VOL"]
                                    
                                    r5 = round(curr_vol/ma5, 2) if ma5 > 0 else 0
                                    r10 = round(curr_vol/ma10, 2) if ma10 > 0 else 0
                                    r20 = round(curr_vol/ma20, 2) if ma20 > 0 else 0
                                    
                                    st.markdown(f"**今日量能倍数**：对比5日均量 <span class='text-red'>{r5}x</span> | 对比10日均量 <span class='text-red'>{r10}x</span> | **对比20日均量** <span class='text-red'>{r20}x</span>", unsafe_allow_html=True)
                                    
                                    fig = plot_dark_kline(df_hist, "")
                                    if fig: st.plotly_chart(fig, use_container_width=True)
                                else:
                                    st.info("暂无历史K线数据")
