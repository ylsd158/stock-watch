import streamlit as st
import akshare as ak
import pandas as pd
import time

st.set_page_config(page_title="热点板块扫描", layout="wide")
st.title("🔥 热点板块扫描 (双源自动切换版)")

# ================= 核心逻辑：多数据源自动降级 =================
@st.cache_data(ttl=300)
def get_sector_data():
    """按优先级获取板块数据：东财 -> 同花顺"""
    
    # 1. 优先尝试：东方财富 (最新接口)
    try:
        df = ak.stock_fund_flow_sector_rank_em(sector_type="行业资金流")
        if df is not None and not df.empty:
            return df, "东方财富 (实时)"
    except Exception:
        pass 
        
    # 2. 备用尝试：同花顺 (带有 _ths 后缀的正确接口)
    try:
        df = ak.stock_fund_flow_industry_ths(symbol="即时")
        if df is not None and not df.empty:
            return df, "同花顺 (备用)"
    except Exception:
        pass
        
    # 3. 极限备用：东方财富 (老版本接口兼容)
    try:
        df = ak.stock_sector_fund_flow_rank(indicator="今日", sector_type="行业资金流")
        if df is not None and not df.empty:
            return df, "东方财富 (老接口)"
    except Exception:
        pass

    return pd.DataFrame(), "所有数据源获取失败"

def standardize_data(df, source_name):
    if df.empty:
        return df
        
    rename_map = {}
    if "东财" in source_name:
        rename_map = {"名称": "板块名称", "今日涨跌幅": "涨跌幅", "主力净流入-净额": "主力净流入", "主力净流入最大股": "领涨股"}
    elif "同花顺" in source_name:
        rename_map = {"行业": "板块名称", "行业-涨跌幅": "涨跌幅", "净额": "主力净流入", "领涨股": "领涨股"}
        
    for k, v in rename_map.items():
        if k in df.columns:
            df = df.rename(columns={k: v})
            
    if "主力净流入" in df.columns:
        df["主力净流入"] = pd.to_numeric(df["主力净流入"], errors="coerce")
    if "涨跌幅" in df.columns:
        df["涨跌幅"] = pd.to_numeric(df["涨跌幅"], errors="coerce")
        
    return df

# ================= 界面展示 =================
with st.sidebar:
    st.header("参数设置")
    if st.button("🔄 强制刷新数据"):
        st.cache_data.clear()
        st.rerun()

st.header("📊 行业板块资金流排名")

with st.spinner("正在连接行情服务器，自动寻找最优数据源..."):
    df_raw, source_used = get_sector_data()

if df_raw.empty:
    st.error(f"🚨 {source_used}。交易高峰期服务器压力大，请稍后再试。")
else:
    if "东财" in source_used:
        st.success(f"✅ 当前使用数据源：**{source_used}**")
    else:
        st.warning(f"⚠️ 东方财富被限流，已自动切换至：**{source_used}**")
    
    df_show = standardize_data(df_raw, source_used)
    
    if "主力净流入" in df_show.columns:
        df_show = df_show.sort_values("主力净流入", ascending=False).head(20).copy()
        display_cols = ["板块名称", "涨跌幅", "主力净流入", "领涨股"]
        display_cols = [c for c in display_cols if c in df_show.columns]
        st.dataframe(df_show[display_cols], use_container_width=True, hide_index=True)
    else:
        st.dataframe(df_show.head(20), use_container_width=True)

st.divider()
