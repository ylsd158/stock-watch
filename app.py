import streamlit as st
import akshare as ak
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime

st.set_page_config(page_title="智能盯盘工作台", layout="wide")
st.title("📈 智能盯盘与操作工作台")
st.caption("核心架构：大盘独立追踪 | 行业与个股数据绝对闭环")

# ================= 1. 大盘模块（新浪源） =================
@st.cache_data(ttl=300)
def get_index_spot_sina():
    try:
        df = ak.stock_zh_index_spot_sina()
        return df[df["代码"].isin(["sh000001", "sz399001", "sz399006"])]
    except Exception:
        return pd.DataFrame()

@st.cache_data(ttl=300)
def get_index_minute_sina(code="sh000001"):
    try:
        return ak.stock_zh_a_minute(symbol=code, period="1", adjust="")
    except Exception:
        return pd.DataFrame()

# ================= 2. 行业与个股模块（闭环控制） =================
@st.cache_data(ttl=300)
def get_global_system_data():
    try:
        df = ak.stock_fund_flow_sector_rank_em(sector_type="行业资金流")
        if df is not None and not df.empty:
            return df, "em"
    except Exception:
        pass
    
    try:
        df = ak.stock_fund_flow_industry_ths(symbol="即时")
        if df is not None and not df.empty:
            return df, "ths"
    except Exception:
        pass
    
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
            if code_col in df.columns:
                return df[code_col].astype(str).str[-6:].tolist()
    except Exception:
        pass
    return []

@st.cache_data(ttl=300)
def get_realtime_spot_em():
    try:
        return ak.stock_zh_a_spot_em()
    except Exception:
        return pd.DataFrame()

@st.cache_data(ttl=300)
def get_stock_hist(symbol):
    try:
        df = ak.stock_zh_a_hist(symbol=symbol, period="daily", start_date="20240101", adjust="qfq")
        df["日期"] = pd.to_datetime(df["日期"])
        return df
    except Exception:
        return pd.DataFrame()

@st.cache_data(ttl=300)
def get_stock_detail(symbol):
    try:
        info = ak.stock_individual_info_em(symbol=symbol)
        info_dict = dict(zip(info["item"], info["value"]))
        try:
            news = ak.stock_news_em(symbol=symbol)
            news = news[["发布时间", "新闻标题", "新闻内容"]].head(5)
        except:
            news = pd.DataFrame()
        return info_dict, news
    except Exception:
        return {}, pd.DataFrame()

# ================= 绘图工具 =================
def plot_kline(df, title):
    if df.empty: return None
    fig = go.Figure()
    fig.add_trace(go.Candlestick(
        x=df["日期"], open=df["开盘"], high=df["最高"], low=df["最低"], close=df["收盘"],
        name="K线", increasing_line_color='red', decreasing_line_color='green'
    ))
    df["MA20"] = df["收盘"].rolling(20).mean()
    fig.add_trace(go.Scatter(x=df["日期"], y=df["MA20"], mode='lines', name='MA20', line=dict(color='orange', width=1.5)))
    fig.update_layout(title=title, height=450, xaxis_rangeslider_visible=False, margin=dict(l=10, r=10, t=40, b=10))
    return fig

# ================= 界面布局 =================
with st.sidebar:
    st.header("系统状态")
    if st.button("🔄 强制刷新全站数据"):
        st.cache_data.clear()
        st.rerun()

df_flow_raw, current_source = get_global_system_data()

if current_source == "em":
    st.success("✅ 行业与个股核心数据源：【东方财富】 (主源可用，数据完全自洽)")
elif current_source == "ths":
    st.warning("⚠️ 东方财富限流，已全局切换至：【同花顺】 (分类与成分股已严格对齐)")
else:
    st.error("🚨 行业数据源全部失效，请稍后重试。")

tab1, tab2, tab3 = st.tabs(["📊 大盘走势", "🔥 行业资金与K线", "🎯 个股选股与透视"])

# ================= 模块一：大盘走势 =================
with tab1:
    st.subheader("大盘实时行情 (新浪源)")
    df_idx = get_index_spot_sina()
    if not df_idx.empty:
        cols = st.columns(3)
        for i, (_, row) in enumerate(df_idx.iterrows()):
            with cols[i]:
                name, price, pct = row.get("名称", "未知"), row.get("最新价", "0"), row.get("涨跌幅", 0)
                color = "red" if pct > 0 else "green"
                st.markdown(f"### {name} `{price}`")
                st.markdown(f"<span style='color:{color}; font-size:18px;'>{pct}%</span>", unsafe_allow_html=True)
        
        st.divider()
        st.subheader("上证指数分时图 (sh000001)")
        df_min = get_index_minute_sina()
        if not df_min.empty:
            x_col, y_col = ("day", "close") if "day" in df_min.columns else (df_min.columns[0], df_min.columns[1])
            fig = go.Figure(go.Scatter(x=df_min[x_col], y=df_min[y_col], mode='lines', line=dict(color='blue')))
            fig.update_layout(height=300, margin=dict(l=10, r=10, t=10, b=10), xaxis_rangeslider_visible=False)
            st.plotly_chart(fig, use_container_width=True)
    else:
        st.warning("新浪大盘接口获取失败。")

# ================= 模块二：行业资金与K线 =================
with tab2:
    st.subheader("行业板块资金流排名")
    if df_flow_raw.empty:
        st.error("行业资金流获取失败。")
    else:
        rename_map = {"名称": "板块名称", "今日涨跌幅": "涨跌幅", "主力净流入-净额": "主力净流入", "主力净流入最大股": "领涨股"} if current_source == "em" else {"行业": "板块名称", "行业-涨跌幅": "涨跌幅", "净额": "主力净流入", "领涨股": "领涨股"}
        df_show = df_flow_raw.rename(columns=rename_map)
        if "主力净流入" in df_show.columns: 
            df_show["主力净流入"] = pd.to_numeric(df_show["主力净流入"], errors="coerce")
        
        df_show = df_show.sort_values("主力净流入", ascending=False).head(20)
        st.dataframe(df_show[["板块名称", "涨跌幅", "主力净流入", "领涨股"]], use_container_width=True, hide_index=True)
        
        st.write("👇 **点击查看领涨股 K线**")
        selected_sector = st.selectbox("选择行业", df_show["板块名称"].tolist(), label_visibility="collapsed")
        
        if selected_sector:
            with st.spinner("渲染K线..."):
                leader = df_show[df_show["板块名称"] == selected_sector]["领涨股"].values[0]
                df_spot = get_realtime_spot_em()
                if not df_spot.empty and leader in df_spot["名称"].values:
                    code = df_spot[df_spot["名称"] == leader]["代码"].values[0]
                    fig = plot_kline(get_stock_hist(code), f"{leader} ({code}) K线图")
                    if fig: st.plotly_chart(fig, use_container_width=True)

# ================= 模块三：个股选股与透视 =================
with tab3:
    st.subheader("启动期个股筛选与操作")
    df_spot = get_realtime_spot_em()
    
    if df_spot.empty:
        st.warning("行情数据未获取，请刷新。")
    else:
        col1, col2, col3 = st.columns(3)
        with col1: min_vol = st.number_input("量比 >", value=1.5, step=0.5)
        with col2: min_pct = st.number_input("最低涨幅%", value=2.0)
        with col3: max_pct = st.number_input("最高涨幅%", value=7.0)
        
        if st.button("🚀 一键筛选"):
            with st.spinner("筛选中..."):
                mask = pd.Series(True, index=df_spot.index)
                if "量比" in df_spot.columns: mask &= pd.to_numeric(df_spot["量比"], errors="coerce") > min_vol
                if "涨跌幅" in df_spot.columns: 
                    pct = pd.to_numeric(df_spot["涨跌幅"], errors="coerce")
                    mask &= (pct >= min_pct) & (pct <= max_pct)
                if "换手率" in df_spot.columns: mask &= pd.to_numeric(df_spot["换手率"], errors="coerce").between(3, 15)
                mask &= ~df_spot["名称"].str.contains("ST", na=False)
                
                st.session_state["targets"] = df_spot[mask].head(20)

        if "targets" in st.session_state and not st.session_state["targets"].empty:
            df_target = st.session_state["targets"]
            st.dataframe(df_target[["代码", "名称", "涨跌幅", "量比", "换手率"]], use_container_width=True, hide_index=True)
            
            st.divider()
            target_name = st.selectbox("👇 选择个股查看透视", df_target["名称"].tolist())
            target_code = df_target[df_target["名称"] == target_name]["代码"].values[0]
            
            fig = plot_kline(get_stock_hist(target_code), f"{target_name} ({target_code}) 日线K线")
            if fig: st.plotly_chart(fig, use_container_width=True)
            
            with st.expander(f"📰 {target_name} 详情与最新资讯", expanded=True):
                info_dict, news_df = get_stock_detail(target_code)
                c1, c2 = st.columns(2)
                with c1:
                    st.write(f"**总市值:** {info_dict.get('总市值', '未知')}")
                    st.write(f"**流通市值:** {info_dict.get('流通市值', '未知')}")
                with c2:
                    st.write(f"**市盈率:** {info_dict.get('市盈率-动态', '未知')}")
                    st.write(f"**市净率:** {info_dict.get('市净率', '未知')}")
                
                if not news_df.empty:
                    for _, row in news_df.iterrows():
                        st.info(f"**{row['发布时间']}** - {row['新闻标题']}")
                else:
                    st.caption("新闻接口可能限流，暂时无法获取。")
        else:
            st.info("请点击上方【一键筛选】按钮寻找机会。")

st.divider()
st.caption("⚠️ 本工具仅辅助识别资金流向与盘面结构，不构成投资建议。")
