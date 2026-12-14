import streamlit as st
import akshare as ak
import pandas as pd
from datetime import datetime, timedelta

st.set_page_config(page_title="热点龙头扫描", layout="wide")
st.title("🔥 热点板块 & 启动期个股扫描")
st.caption("当前版本：双源自动切换 + 个股指标过滤")

# ================= 核心逻辑：板块资金流 =================
@st.cache_data(ttl=300)
def get_sector_data():
    try:
        df = ak.stock_fund_flow_sector_rank_em(sector_type="行业资金流")
        if df is not None and not df.empty:
            return df, "东方财富 (实时)"
    except Exception:
        pass 
        
    try:
        df = ak.stock_fund_flow_industry_ths(symbol="即时")
        if df is not None and not df.empty:
            return df, "同花顺 (备用)"
    except Exception:
        pass
        
    return pd.DataFrame(), "所有数据源获取失败"

def standardize_data(df, source_name):
    if df.empty: return df
    rename_map = {}
    if "东财" in source_name:
        rename_map = {"名称": "板块名称", "今日涨跌幅": "涨跌幅", "主力净流入-净额": "主力净流入", "主力净流入最大股": "领涨股"}
    elif "同花顺" in source_name:
        rename_map = {"行业": "板块名称", "行业-涨跌幅": "涨跌幅", "净额": "主力净流入", "领涨股": "领涨股"}
        
    for k, v in rename_map.items():
        if k in df.columns: df = df.rename(columns={k: v})
            
    if "主力净流入" in df.columns: df["主力净流入"] = pd.to_numeric(df["主力净流入"], errors="coerce")
    if "涨跌幅" in df.columns: df["涨跌幅"] = pd.to_numeric(df["涨跌幅"], errors="coerce")
    return df

# ================= 核心逻辑：个股获取 =================
@st.cache_data(ttl=300)
def get_stocks_in_sector(sector_name, is_ths=False):
    try:
        if is_ths:
            # 同花顺行业成分股
            df = ak.stock_board_industry_cons_ths(symbol=sector_name)
        else:
            # 东财行业成分股
            df = ak.stock_board_industry_cons_em(symbol=sector_name)
        return df
    except Exception as e:
        return pd.DataFrame()

@st.cache_data(ttl=300)
def get_realtime_spot():
    try:
        # 获取全市场实时行情（包含量比、换手率等）
        return ak.stock_zh_a_spot_em()
    except Exception:
        return pd.DataFrame()

# ================= 界面展示 =================
with st.sidebar:
    st.header("参数设置")
    if st.button("🔄 强制刷新数据"):
        st.cache_data.clear()
        st.rerun()

st.header("📊 行业板块资金流排名")

with st.spinner("正在连接行情服务器..."):
    df_raw, source_used = get_sector_data()

if df_raw.empty:
    st.error(f"🚨 {source_used}。请稍后再试。")
    st.stop()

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
    st.stop()

# ================= 个股筛选模块 =================
st.divider()
st.header("🎯 板块内启动期个股")

selected_sector = st.selectbox("👇 请选择上方一个热点板块，查看成分股：", df_show["板块名称"].tolist())

if selected_sector:
    with st.spinner(f"正在获取【{selected_sector}】成分股及行情数据..."):
        is_ths = "同花顺" in source_used
        df_stocks = get_stocks_in_sector(selected_sector, is_ths=is_ths)
        df_spot = get_realtime_spot()
        
    if df_stocks.empty:
        st.info(f"暂无 {selected_sector} 的成分股数据。")
    elif df_spot.empty:
        st.warning("行情服务器压力大，暂无法获取个股量比/换手等数据。")
    else:
        # 提取成分股代码
        code_col = "代码" if "代码" in df_stocks.columns else "股票代码"
        codes = df_stocks[code_col].tolist()
        
        # 从全市场行情中筛选出该板块的个股
        df_merge = df_spot[df_spot["代码"].isin(codes)].copy()
        
        if df_merge.empty:
            st.info("未匹配到实时行情数据。")
        else:
            # 执行你的过滤逻辑
            mask = pd.Series(True, index=df_merge.index)
            
            # 1. 量比 > 1.5
            if "量比" in df_merge.columns:
                mask &= pd.to_numeric(df_merge["量比"], errors="coerce") > 1.5
            
            # 2. 涨幅 2%-7%（排除涨停和未启动）
            if "涨跌幅" in df_merge.columns:
                pct = pd.to_numeric(df_merge["涨跌幅"], errors="coerce")
                mask &= (pct >= 2) & (pct <= 7)
                
            # 3. 换手率 3%-15%
            if "换手率" in df_merge.columns:
                turn = pd.to_numeric(df_merge["换手率"], errors="coerce")
                mask &= (turn >= 3) & (turn <= 15)
                
            # 4. 排除ST
            mask &= ~df_merge["名称"].str.contains("ST", na=False)
            
            df_filtered = df_merge[mask].copy()
            
            if len(df_filtered) == 0:
                st.info(f"【{selected_sector}】今天没有完全符合“启动条件”（量比>1.5、涨幅2-7%、换手3-15%）的个股。可能都已涨停或未放量。")
            else:
                # 排序和格式化
                df_filtered = df_filtered.sort_values("涨跌幅", ascending=False)
                
                # 标注PE
                pe_col = next((c for c in df_filtered.columns if "市盈率" in c), None)
                if pe_col:
                    df_filtered["备注"] = df_filtered[pe_col].apply(
                        lambda x: "亏损" if pd.to_numeric(x, errors="coerce") < 0 else ""
                    )
                else:
                    df_filtered["备注"] = ""
                    
                show_cols = ["代码", "名称", "涨跌幅", "量比", "换手率", "备注"]
                show_cols = [c for c in show_cols if c in df_filtered.columns]
                
                st.dataframe(
                    df_filtered[show_cols],
                    use_container_width=True, 
                    hide_index=True
                )
                st.caption(f"共筛出 {len(df_filtered)} 只。条件：量比>1.5、涨幅2%-7%、换手3%-15%、非ST。")
