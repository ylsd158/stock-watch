import streamlit as st
import akshare as ak
import pandas as pd
from datetime import datetime, timedelta

st.set_page_config(page_title="热点龙头扫描", layout="wide")
st.title("🔥 热点板块 & 启动期个股扫描")

@st.cache_data(ttl=300)
def get_sector_flow(indicator="今日", sector_type="行业资金流"):
    try:
        df = ak.stock_sector_fund_flow_rank(indicator=indicator, sector_type=sector_type)
        # 如果拉回来是空的，提示一下
        if df is None or df.empty:
            st.warning("接口请求成功，但返回了空数据（可能是周末没更新）")
        return df
    except Exception as e:
        # 把真实的报错信息打印到网页上！
        st.error(f"🚨 获取数据失败，具体报错：{e}")
        return pd.DataFrame()

with st.sidebar:
    st.header("参数设置")
    sector_type = st.selectbox("板块类型", ["行业资金流", "概念资金流"])
    indicator = st.selectbox("资金流周期", ["今日", "5日", "10日"])
    if st.button("🔄 强制刷新数据"):
        st.cache_data.clear()
        st.rerun()

st.header("📊 热点板块排名")

df_flow = get_sector_flow(indicator, sector_type)

if not df_flow.empty:
    df_show = df_flow.sort_values("主力净流入-净额", ascending=False).head(20).copy()
    st.dataframe(df_show, use_container_width=True, hide_index=True)
else:
    st.info("暂无数据，请查看上方报错信息。")
