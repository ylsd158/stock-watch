import streamlit as st
import akshare as ak
import pandas as pd
from datetime import datetime, timedelta

st.set_page_config(page_title="热点龙头扫描", layout="wide")
st.title("🔥 热点板块 & 启动期个股扫描")

@st.cache_data(ttl=600) # 缓存时间延长到10分钟，减少请求
def get_sector_flow(indicator="今日", sector_type="行业资金流"):
    try:
        return ak.stock_fund_flow_sector_rank_em(indicator=indicator, sector_type=sector_type)
    except Exception as e:
        st.error(f"🚨 东方财富限流，请等待15分钟后再试。具体报错：{e}")
        return pd.DataFrame()

@st.cache_data(ttl=600)
def get_sector_stocks(sector_name):
    try:
        return ak.stock_fund_flow_sector_summary_em(symbol=sector_name, indicator="今日")
    except Exception as e:
        st.error(f"🚨 获取个股失败：{e}")
        return pd.DataFrame()

with st.sidebar:
    st.header("参数设置")
    sector_type = st.selectbox("板块类型", ["行业资金流", "概念资金流"])
    indicator = st.selectbox("资金流周期", ["今日", "5日", "10日"])
    st.caption("提示：东方财富接口有严格限流，请勿频繁刷新。")

st.header("📊 热点板块排名")
df_flow = get_sector_flow(indicator, sector_type)

selected_sector = None
if df_flow.empty:
    st.warning("等待数据或接口限流中...")
else:
    df_show = df_flow.sort_values("主力净流入-净额", ascending=False).head(20).copy()
    df_show["位置"] = df_show["今日涨跌幅"].apply(lambda x: "⚠️" if x > 5 else "")
    
    st.dataframe(
        df_show[["名称", "今日涨跌幅", "主力净流入-净额", "主力净流入最大股", "位置"]],
        use_container_width=True, hide_index=True
    )
    selected_sector = st.selectbox("选择板块查看个股", df_show["名称"].tolist())

st.header("🎯 板块内启动期个股（资金流选股）")
if selected_sector:
    df_stocks = get_sector_stocks(selected_sector)
    
    if df_stocks.empty:
        st.info(f"暂无 {selected_sector} 的个股数据，请稍后重试")
    else:
        # 寻找主力净流入列
        amt_col = None
        for c in df_stocks.columns:
            if "主力净流入" in c and "净额" in c:
                amt_col = c
                break
                
        if amt_col:
            # 简单过滤：只留资金净流入为正的
            df_filtered = df_stocks[pd.to_numeric(df_stocks[amt_col], errors="coerce") > 0].copy()
            df_filtered = df_filtered.sort_values(amt_col, ascending=False)
            
            show_cols = ["代码", "名称", "今日涨跌幅", amt_col]
            show_cols = [c for c in show_cols if c in df_filtered.columns]
            
            st.dataframe(
                df_filtered[show_cols].head(30),
                use_container_width=True, hide_index=True
            )
            st.caption(f"共筛出 {len(df_filtered)} 只资金净流入的个股，展示前30。")
        else:
            st.warning("未识别到资金净额列")

st.divider()
st.caption("⚠️ 本工具仅辅助识别资金流向，数据来自AkShare免费接口。")
