import streamlit as st
import akshare as ak
import pandas as pd

st.set_page_config(page_title="热点龙头扫描", layout="wide")
st.title("🔥 热点板块 & 启动期个股扫描")
st.caption("当前数据源：同花顺。交易时段建议使用此源，避开东方财富限流。")

@st.cache_data(ttl=300)
def get_sector_flow_ths():
    try:
        # 使用同花顺的行业资金流接口
        df = ak.stock_fund_flow_industry(symbol="即时")
        return df
    except Exception as e:
        st.error(f"🚨 获取同花顺数据失败，具体报错：{e}")
        return pd.DataFrame()

with st.sidebar:
    st.header("参数设置")
    if st.button("🔄 强制刷新数据"):
        st.cache_data.clear()
        st.rerun()
    st.caption("提示：同花顺接口相对稳定，若依然无数据请稍后再试。")

st.header("📊 行业板块资金流排名")

df_flow = get_sector_flow_ths()

if df_flow.empty:
    st.warning("数据获取中，请稍后刷新...")
else:
    # 同花顺接口的列名适配（通常包含：行业、行业-涨跌幅、净额、领涨股）
    # 我们按“净额”从大到小排序，取前20名
    # 注意：同花顺的“净额”单位可能是元，也可能是万元，看具体返回
    try:
        # 尝试将“净额”转为数字排序
        df_flow['净额'] = pd.to_numeric(df_flow['净额'], errors='coerce')
        df_show = df_flow.sort_values("净额", ascending=False).head(20).copy()
        
        # 展示数据
        st.dataframe(
            df_show[["行业", "行业-涨跌幅", "净额", "领涨股", "领涨股-涨跌幅"]],
            use_container_width=True, 
            hide_index=True
        )
        
        # 板块内个股（同花顺的行业成分股接口不太稳定，第一版先展示板块整体）
        st.info("💡 提示：由于同花顺免费接口限制，当前版本优先展示行业资金流排名。你可以在东方财富不拥挤的时间段（如下午收盘后）切换回东方财富源查看具体的个股筛选。")
        
    except KeyError as e:
        st.error(f"数据列名不匹配，可能同花顺接口又变了。报错：{e}")
        st.write("当前获取到的数据列名：", df_flow.columns.tolist())
        st.dataframe(df_flow.head(10))

st.divider()
st.caption("⚠️ 本工具仅辅助识别资金流向，不构成投资建议。")
