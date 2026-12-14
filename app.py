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
        return df
    except Exception as e:
        st.error(f"🚨 获取板块数据失败，具体报错：{e}")
        return pd.DataFrame()

@st.cache_data(ttl=300)
def get_zt_pool():
    today = datetime.now()
    for i in range(7):
        d = (today - timedelta(days=i)).strftime("%Y%m%d")
        try:
            df = ak.stock_zt_pool_em(date=d)
            if df is not None and len(df) > 0:
                return df
        except:
            continue
    return pd.DataFrame()

@st.cache_data(ttl=300)
def get_sector_stocks(sector_name):
    try:
        return ak.stock_fund_flow_sector_summary_em(symbol=sector_name, indicator="今日")
    except:
        return pd.DataFrame()

@st.cache_data(ttl=300)
def get_spot():
    try:
        return ak.stock_zh_a_spot_em()
    except:
        return pd.DataFrame()

with st.sidebar:
    st.header("参数设置")
    sector_type = st.selectbox("板块类型", ["行业资金流", "概念资金流"])
    indicator = st.selectbox("资金流周期", ["今日", "5日", "10日"])
    if st.button("🔄 强制刷新数据"):
        st.cache_data.clear()
        st.rerun()
    st.caption("数据缓存5分钟。如遇空白，等待后刷新。")

st.header("📊 热点板块排名")
df_flow = get_sector_flow(indicator, sector_type)
df_zt = get_zt_pool()
df_spot = get_spot()

selected_sector = None
if df_flow.empty:
    st.warning("板块数据暂未获取到，请稍后刷新")
else:
    zt_by_industry = {}
    zt_by_concept = {}
    if not df_zt.empty and "所属行业" in df_zt.columns:
        zt_by_industry = df_zt["所属行业"].value_counts().to_dict()
    if not df_zt.empty and "所属概念" in df_zt.columns:
        for concepts in df_zt["所属概念"].dropna():
            for c in str(concepts).split(";"):
                c = c.strip()
                if c:
                    zt_by_concept[c] = zt_by_concept.get(c, 0) + 1
    df_show = df_flow.sort_values("主力净流入-净额", ascending=False).head(20).copy()
    df_show["涨停家数"] = df_show["名称"].apply(
        lambda x: zt_by_industry.get(x, 0) if sector_type == "行业资金流" else zt_by_concept.get(x, 0)
    )

    def find_leader(row):
        name = row["名称"]
        if df_zt.empty:
            return "-", "-"
        if sector_type == "行业资金流" and "所属行业" in df_zt.columns:
            subset = df_zt[df_zt["所属行业"] == name]
        elif sector_type == "概念资金流" and "所属概念" in df_zt.columns:
            subset = df_zt[df_zt["所属概念"].str.contains(name, na=False)]
        else:
            return "-", "-"
        if len(subset) == 0:
            return "无明确龙头", "-"
        if "连板数" in subset.columns:
            subset = subset.sort_values("连板数", ascending=False)
            top = subset.iloc[0]
            return f"{top['名称']}({int(top['连板数'])}板)", "✅" if int(top["连板数"]) >= 2 else "⚠️"
        return subset.iloc[0]["名称"], "✅"

    leaders = df_show.apply(find_leader, axis=1, result_type="expand")
    df_show["龙头候选"] = leaders[0]
    df_show["龙头状态"] = leaders[1]
    df_show["位置"] = df_show["今日涨跌幅"].apply(lambda x: "⚠️" if x > 5 else "")
    st.dataframe(
        df_show[["名称", "今日涨跌幅", "主力净流入-净额", "涨停家数", "龙头候选", "龙头状态", "位置"]],
        use_container_width=True, hide_index=True
    )
    selected_sector = st.selectbox("选择板块查看个股", df_show["名称"].tolist())

st.header("🎯 板块内启动期个股（非涨停追高）")
if selected_sector:
    df_stocks = get_sector_stocks(selected_sector)
    if df_stocks.empty:
        st.info(f"暂无 {selected_sector} 的个股资金流数据，接口可能临时波动")
    elif df_spot.empty:
        st.info("行情数据暂未获取，无法计算量比和换手")
    else:
        spot_cols = ["代码", "名称", "最新价", "涨跌幅", "量比", "换手率", "市盈率-动态", "市净率"]
        available = [c for c in spot_cols if c in df_spot.columns]
        df_merge = df_stocks.merge(df_spot[available], on="代码", how="left", suffixes=("", "_spot"))
        amt_col = None
        for c in df_merge.columns:
            if "主力净流入" in c and "净额" in c:
                amt_col = c
                break
        pct_col = "涨跌幅" if "涨跌幅" in df_merge.columns else None
        if amt_col:
            mask = pd.Series(True, index=df_merge.index)
            if "量比" in df_merge.columns:
                mask &= pd.to_numeric(df_merge["量比"], errors="coerce") > 1.5
            if pct_col:
                pct = pd.to_numeric(df_merge[pct_col], errors="coerce")
                mask &= (pct >= 2) & (pct <= 7)
            mask &= pd.to_numeric(df_merge[amt_col], errors="coerce") > 0
            if "换手率" in df_merge.columns:
                turn = pd.to_numeric(df_merge["换手率"], errors="coerce")
                mask &= (turn >= 3) & (turn <= 15)
            df_filtered = df_merge[mask].copy()
            if len(df_filtered) == 0:
                st.info("当前板块内没有满足启动条件的个股（可能都已涨停或未放量）")
            else:
                if "名称" in df_filtered.columns:
                    df_filtered = df_filtered[~df_filtered["名称"].str.contains("ST", na=False)]
                pe_col = None
                for c in df_filtered.columns:
                    if "市盈率" in c:
                        pe_col = c
                        break
                if pe_col:
                    df_filtered["备注"] = df_filtered[pe_col].apply(
                        lambda x: "亏损" if pd.to_numeric(x, errors="coerce") < 0 else ""
                    )
                else:
                    df_filtered["备注"] = ""
                df_filtered = df_filtered.sort_values(amt_col, ascending=False)
                show_cols = ["代码", "名称", "涨跌幅", "量比", "换手率", amt_col, "备注"]
                show_cols = [c for c in show_cols if c in df_filtered.columns]
                st.dataframe(
                    df_filtered[show_cols].head(30),
                    use_container_width=True, hide_index=True
                )
                st.caption(f"共筛出 {len(df_filtered)} 只，展示前30。条件：量比>1.5、涨幅2%-7%、主力净流入>0、换手3%-15%、非ST。PE为负标注'亏损'不剔除。")
        else:
            st.warning("未识别到资金净额列，请检查数据")
else:
    st.info("请先在上方选择一个热点板块")

st.divider()
st.caption("⚠️ 本工具仅辅助识别资金流向和启动信号，不构成投资建议。数据来自AkShare免费接口，可能存在延迟或缺失。")
