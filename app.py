@st.cache_data(ttl=600)
def get_ths_constituents(sector_name):
    try:
        # 1. 用行业名称拿到行业代码
        df_names = ak.stock_board_industry_name_ths()
        row = df_names[df_names["name"] == sector_name]
        if row.empty:
            return pd.DataFrame(), f"未找到行业【{sector_name}】对应的同花顺行业代码"

        code = str(row.iloc[0]["code"]).strip()

        # 2. 用行业代码取成分股（更稳定的通用接口）
        df = ak.stock_board_cons_ths(symbol=code)
        if df is None or df.empty:
            return pd.DataFrame(), "同花顺成分股接口返回为空"

        code_col = "代码" if "代码" in df.columns else ("股票代码" if "股票代码" in df.columns else df.columns[0])
        name_col = "名称" if "名称" in df.columns else ("股票简称" if "股票简称" in df.columns else code_col)

        out = pd.DataFrame({
            "代码": df[code_col].astype(str).str[-6:].str.zfill(6),
            "名称": df[name_col].astype(str)
        })
        for c in ["涨跌幅", "最新价", "现价"]:
            if c in df.columns:
                out[c] = pd.to_numeric(df[c], errors="coerce")
        return out, ""

    except Exception as e:
        return pd.DataFrame(), str(e)
