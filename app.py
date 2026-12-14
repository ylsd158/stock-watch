import streamlit as st
import akshare as ak
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime, timedelta

st.set_page_config(page_title="智能盯盘工作台", layout="wide")
st.title("📈 智能盯盘与操作工作台")
st.caption("当前版本：多源降级 | 点击联动 | 盘面/行业/个股全维度透视")

# ================= 缓存工具函数 =================
@st.cache_data(ttl=300)
def get_index_spot():
    """获取大盘指数实时行情"""
    try:
        df = ak.stock_zh_index_spot_em(symbol="上证系列指数")
        # 提取上证、深证、创业板等核心指数
        keys = ["000001", "399001", "399006"]
        return df[df["代码"].isin(keys)]
    except Exception:
        return pd.DataFrame()

@st.cache_data(ttl=300)
def get_index_minute(code="000001"):
    """获取大盘指数分时数据"""
    try:
        df = ak.index_zh_a_hist_min_em(symbol=code, period="1")
        return df
    except Exception:
        return pd.DataFrame()

@st.cache_data(ttl=300)
def get_sector_data():
    """双源获取板块资金流"""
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
def get_realtime_spot():
    try:
        return ak.stock_zh_a_spot_em()
    except Exception:
        return pd.DataFrame()

@st.cache_data(ttl=300)
def get_stock_hist(symbol):
    """获取个股/指数的K线数据（日线）"""
    try:
        df = ak.stock_zh_a_hist(symbol=symbol, period="daily", start_date="20240101", adjust="qfq")
        df["日期"] = pd.to_datetime(df["日期"])
        return df
    except Exception:
        return pd.DataFrame()

@st.cache_data(ttl=300)
def get_stock_detail(symbol):
    """获取个股详情与新闻"""
    try:
        # 基本信息
        info = ak.stock_individual_info_em(symbol=symbol)
        info_dict = dict(zip(info["item"], info["value"]))
        
        # 新闻（极易限流，加try）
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
    """使用 Plotly 绘制 K 线和量能图"""
    if df.empty: return None
    
    fig = go.Figure()
    # 添加 K 线
    fig.add_trace(go.Candlestick(
        x=df["日期"], open=df["开盘"], high=df["最高"], low=df["最低"], close=df["收盘"],
        name="K线", increasing_line_color='red', decreasing_line_color='green'
    ))
    
    # 添加 MA20 均线
    df["MA20"] = df["收盘"].rolling(20).mean()
    fig.add_trace(go.Scatter(x=df["日期"], y=df["MA20"], mode='lines', name='MA20', line=dict(color='orange', width=1.5)))
    
    fig.update_layout(
        title=title,
        height=450,
        xaxis_rangeslider_visible=False,
        margin=dict(l=10, r=10, t=40, b=10)
    )
    return fig

# ================= 界面布局 =================
# 侧边栏
with st.sidebar:
    st.header("参数设置")
    if st.button("🔄 强制刷新数据"):
        st.cache_data.clear()
        st.rerun()
    st.info("提示：点击下方不同的标签页，可以切换大盘、行业和个股视角。")

# 核心主界面：采用标签页形式，解决一直下滑的问题
tab1, tab2, tab3 = st.tabs(["📊 大盘走势", "🔥 行业资金与K线", "🎯 个股选股与透视"])

# ================= 模块一：大盘走势 =================
with tab1:
    st.subheader("大盘实时行情")
    df_idx = get_index_spot()
    
    if not df_idx.empty:
        # 用三列并排显示三大指数
        cols = st.columns(3)
        for i, (_, row) in enumerate(df_idx.iterrows()):
            with cols[i]:
                pct = row["涨跌幅"]
                color = "red" if pct > 0 else "green"
                st.markdown(f"### {row['名称']} `{row['最新价']}`")
                st.markdown(f"<span style='color:{color}; font-size:18px;'>{pct}%</span>", unsafe_allow_html=True)
        
        st.divider()
        st.subheader("上证指数分时图 (000001)")
        df_min = get_index_minute("000001")
        if not df_min.empty:
            fig_min = go.Figure()
            fig_min.add_trace(go.Scatter(x=df_min["时间"], y=df_min["收盘"], mode='lines', name='指数', line=dict(color='blue')))
            fig_min.update_layout(height=300, margin=dict(l=10, r=10, t=10, b=10), xaxis_rangeslider_visible=False)
            st.plotly_chart(fig_min, use_container_width=True)
    else:
        st.warning("大盘数据获取失败，请稍后重试。")

# ================= 模块二：行业资金与K线 =================
with tab2:
    st.subheader("行业板块资金流排名")
    with st.spinner("获取行业资金流..."):
        df_raw, source = get_sector_data()
        
    if df_raw.empty:
        st.error("行业资金流获取失败，可能接口被限流。")
    else:
        # 数据标准化
        rename_map = {"名称": "板块名称", "今日涨跌幅": "涨跌幅", "主力净流入-净额": "主力净流入", "主力净流入最大股": "领涨股"} if source == "em" else {"行业": "板块名称", "行业-涨跌幅": "涨跌幅", "净额": "主力净流入", "领涨股": "领涨股"}
        for k, v in rename_map.items():
            if k in df_raw.columns: df_raw = df_raw.rename(columns={k: v})
                
        if "主力净流入" in df_raw.columns: df_raw["主力净流入"] = pd.to_numeric(df_raw["主力净流入"], errors="coerce")
        df_show = df_raw.sort_values("主力净流入", ascending=False).head(20)
        
        st.dataframe(df_show[["板块名称", "涨跌幅", "主力净流入", "领涨股"]], use_container_width=True, hide_index=True)
        
        # 点击联动查看板块指数K线
        st.write("👇 **点击查看板块K线走势**")
        selected_sector = st.selectbox("选择行业板块", df_show["板块名称"].tolist(), label_visibility="collapsed")
        
        if selected_sector:
            with st.spinner("获取板块K线..."):
                # 获取板块行情代码(东财或同花顺)
                try:
                    # 这里简单映射：用板块名称去查指数，东财板块指数代码可以直接用板块名称查
                    # 由于AkShare接口限制，这里用领涨股来替代展示K线，以确保能跑通
                    st.info(f"展示【{selected_sector}】领涨股的K线作为参考（AkShare直接获取板块指数K线易受限）。")
                    leader = df_show[df_show["板块名称"] == selected_sector]["领涨股"].values[0]
                    
                    # 查领涨股的代码
                    df_spot = get_realtime_spot()
                    if not df_spot.empty:
                        code = df_spot[df_spot["名称"] == leader]["代码"].values[0]
                        df_k = get_stock_hist(code)
                        fig = plot_kline(df_k, f"{leader} ({code}) K线图")
                        if fig: st.plotly_chart(fig, use_container_width=True)
                except Exception as e:
                    st.warning(f"该板块K线加载失败：{e}")

# ================= 模块三：个股选股与透视 =================
with tab3:
    st.subheader("启动期个股筛选与操作")
    
    # 把行业获取放进来，保证下拉框可用
    with st.spinner("加载选股池..."):
        df_raw, source = get_sector_data()
        df_spot = get_realtime_spot()
        
    if df_raw.empty or df_spot.empty:
        st.warning("底层数据获取中，请稍后刷新。")
    else:
        # 构建选股条件
        col1, col2, col3 = st.columns(3)
        with col1: min_vol = st.number_input("量比 >", value=1.5, step=0.5)
        with col2: min_pct = st.number_input("最低涨幅%", value=2.0)
        with col3: max_pct = st.number_input("最高涨幅%", value=7.0)
        
        if st.button("🚀 一键筛选" + " " * 10):
            with st.spinner("筛选符合条件的个股..."):
                # 简易的全市场筛选逻辑
                mask = pd.Series(True, index=df_spot.index)
                if "量比" in df_spot.columns: mask &= pd.to_numeric(df_spot["量比"], errors="coerce") > min_vol
                if "涨跌幅" in df_spot.columns: 
                    pct = pd.to_numeric(df_spot["涨跌幅"], errors="coerce")
                    mask &= (pct >= min_pct) & (pct <= max_pct)
                if "换手率" in df_spot.columns: mask &= pd.to_numeric(df_spot["换手率"], errors="coerce").between(3, 15)
                mask &= ~df_spot["名称"].str.contains("ST", na=False)
                
                df_target = df_spot[mask].head(20)
                st.session_state["targets"] = df_target

        # 展示筛选结果与个股详情
        if "targets" in st.session_state and not st.session_state["targets"].empty:
            df_target = st.session_state["targets"]
            st.dataframe(df_target[["代码", "名称", "涨跌幅", "量比", "换手率"]], use_container_width=True, hide_index=True)
            
            st.divider()
            # 选中具体个股查看详情
            target_name = st.selectbox("👇 选择个股查看透视详情", df_target["名称"].tolist())
            target_code = df_target[df_target["名称"] == target_name]["代码"].values[0]
            
            # 展示K线
            df_hist = get_stock_hist(target_code)
            fig_k = plot_kline(df_hist, f"{target_name} ({target_code}) 日线K线")
            if fig_k: st.plotly_chart(fig_k, use_container_width=True)
            
            # 展示详情与新闻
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
            st.info("请点击上方【一键筛选】按钮，寻找今日启动个股。")

st.divider()
st.caption("⚠️ 本工具仅辅助识别资金流向与盘面结构，不构成投资建议。")
