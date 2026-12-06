"""Point-and-click teaching UI for the DEV Lab.

The UI keeps a session-local working dataframe so transformations flow through
Profile, Query, Visualize, and Explain without changing source files.
"""

from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


BASE_DIR = Path(__file__).resolve().parent.parent
KARNATAKA_DIR = BASE_DIR / "karnataka_data"


def _load_file(upload_or_path: Any) -> pd.DataFrame:
    """Load CSV, Excel, or JSON into a dataframe with a friendly error."""
    name = getattr(upload_or_path, "name", str(upload_or_path)).lower()
    suffix = Path(name).suffix
    if suffix == ".csv":
        return pd.read_csv(upload_or_path)
    if suffix in {".xlsx", ".xls"}:
        return pd.read_excel(upload_or_path)
    if suffix == ".json":
        value = json.load(upload_or_path) if hasattr(upload_or_path, "read") else json.loads(Path(upload_or_path).read_text(encoding="utf-8"))
        if isinstance(value, dict) and "data" in value:
            value = value["data"]
        return pd.json_normalize(value)
    raise ValueError("Use a CSV, Excel, or JSON file.")


def _source_options() -> dict[str, Path]:
    files = sorted(KARNATAKA_DIR.glob("karnataka_*.csv")) + sorted(KARNATAKA_DIR.glob("karnataka_*.json"))
    return {
        f"Karnataka · {p.stem.removeprefix('karnataka_').replace('_', ' ').title()}": p
        for p in files
    }


def _working_df() -> pd.DataFrame:
    return st.session_state.get("devlab_working_df", pd.DataFrame()).copy()


def _set_working_df(df: pd.DataFrame, step: str) -> None:
    st.session_state["devlab_working_df"] = df.copy()
    st.session_state.setdefault("devlab_steps", []).append(step)


def _reset_working() -> None:
    st.session_state.pop("devlab_working_df", None)
    st.session_state.pop("devlab_steps", None)
    st.session_state.pop("devlab_source_df", None)


def _numeric(df: pd.DataFrame) -> list[str]:
    return list(df.select_dtypes(include=np.number).columns)


def _categorical(df: pd.DataFrame) -> list[str]:
    return list(df.select_dtypes(exclude=np.number).columns)


def _safe_run(code: str, df: pd.DataFrame) -> pd.DataFrame:
    import builtins
    allowed = {n: getattr(builtins, n) for n in ("len", "int", "float", "str", "list", "dict", "min", "max", "sum", "round", "sorted")}
    scope = {"__builtins__": allowed, "df": df.copy(), "pd": pd, "np": np}
    local: dict[str, Any] = {}
    exec(code, scope, local)
    result = local.get("result", scope.get("result"))
    if result is None:
        raise ValueError("Your code must assign a dataframe to `result`.")
    return result if isinstance(result, pd.DataFrame) else pd.DataFrame({"result": [result]})


def _recipes() -> dict[str, list[dict[str, str]]]:
    recipes: dict[str, list[dict[str, str]]] = {k: [] for k in ("Profile", "Clean", "Stats", "Pandas", "Charts")}
    def add(group: str, title: str, code: str, unit: str, why: str) -> None:
        recipes[group].append({"title": title, "code": code, "unit": unit, "why": why})
    add("Profile", "Preview rows", "result = df.head(10)", "Unit 1", "Inspect the grain and values before analysis.")
    add("Profile", "List columns and types", "result = pd.DataFrame({'column': list(df.columns), 'dtype': [str(t) for t in df.dtypes]})", "Unit 1", "Build a quick schema reference.")
    add("Profile", "Missing values", "result = df.isna().sum().reset_index(name='missing_count')", "Unit 1", "Find fields that need cleaning.")
    add("Profile", "Unique counts", "result = df.nunique(dropna=False).reset_index(name='unique_count')", "Unit 1", "Separate identifiers from categorical fields.")
    add("Profile", "Descriptive statistics", "result = df.describe(include='all').transpose().reset_index()", "Unit 1", "Summarise spread, centre, and frequency.")
    add("Profile", "Duplicate rows", "result = pd.DataFrame({'duplicate_rows': [int(df.duplicated().sum())]})", "Unit 1", "Check whether the grain is duplicated.")
    add("Clean", "Drop duplicates", "result = df.drop_duplicates()", "Unit 2", "Keep one copy of each repeated record.")
    add("Clean", "Drop missing rows", "result = df.dropna()", "Unit 2", "Use when complete cases are appropriate.")
    add("Clean", "Lowercase text", "result = df.copy()\nresult['text_lower'] = result.select_dtypes(exclude='number').iloc[:, 0].astype(str).str.lower()", "Unit 2", "Normalise text for matching.")
    add("Clean", "Trim text", "result = df.copy()\n_col = result.select_dtypes(exclude='number').columns[0]\nresult[_col] = result[_col].astype(str).str.strip()", "Unit 2", "Remove accidental whitespace.")
    add("Clean", "Sort rows", "result = df.sort_values(df.columns[0])", "Unit 2", "Create a predictable display order.")
    add("Clean", "Rename a column", "result = df.rename(columns={df.columns[0]: 'renamed_field'})", "Unit 2", "Make a field name easier to explain.")
    add("Stats", "Mean, median, std", "result = df.select_dtypes('number').agg(['mean', 'median', 'std']).transpose().reset_index()", "Unit 3", "Compare centre and variability.")
    add("Stats", "IQR", "n = df.select_dtypes('number')\nresult = pd.DataFrame({'iqr': n.quantile(.75) - n.quantile(.25)})", "Unit 3", "Measure the middle fifty percent.")
    add("Stats", "Correlation matrix", "result = df.select_dtypes('number').corr()", "Unit 3", "Explore linear association; correlation is not causation.")
    add("Stats", "Group and count", "result = df.groupby(df.columns[0], dropna=False).size().reset_index(name='count')", "Unit 3", "Compare category frequencies.")
    add("Stats", "Group and average", "_n = df.select_dtypes('number').columns[0]\nresult = df.groupby(df.columns[0], dropna=False)[_n].mean().reset_index()", "Unit 3", "Compare a numeric measure across groups.")
    add("Stats", "Crosstab", "result = pd.crosstab(df.iloc[:, 0], df.iloc[:, 1])", "Unit 3", "Compare two categorical fields.")
    add("Pandas", "Filter above median", "_n = df.select_dtypes('number').columns[0]\nresult = df[df[_n] >= df[_n].median()]", "Unit 2", "Keep records at or above a typical value.")
    add("Pandas", "Select useful columns", "result = df.iloc[:, :3]", "Unit 2", "Create a focused analytical view.")
    add("Pandas", "Reset index", "result = df.reset_index(drop=True)", "Unit 2", "Rebuild a clean row index after filtering.")
    add("Pandas", "Melt to long form", "result = df.melt(id_vars=[df.columns[0]], var_name='measure', value_name='value')", "Unit 2", "Reshape wide data for charting.")
    add("Pandas", "Set hierarchical index", "result = df.set_index(df.columns[:2].tolist())", "Unit 2", "Organise rows by two dimensions.")
    add("Charts", "Histogram", "_n = df.select_dtypes('number').columns[0]\nresult = df[[_n]].dropna()", "Unit 4", "Show the distribution of one numeric field.")
    add("Charts", "Bar chart by category", "result = df.iloc[:, 0].value_counts().reset_index(name='count')", "Unit 4", "Compare category sizes.")
    add("Charts", "Scatter plot", "result = df.select_dtypes('number').iloc[:, :2].dropna()", "Unit 4", "Explore the relationship between two measures.")
    add("Charts", "Box plot", "_n = df.select_dtypes('number').columns[0]\nresult = df[[_n]].dropna()", "Unit 4", "Compare spread and possible outliers.")
    add("Charts", "Festivals by month", "work = df.copy()\nwork['month'] = pd.to_datetime(work['start_date']).dt.month_name()\nresult = work.groupby('month').size().reset_index(name='festival_count')", "Unit 4", "Count festivals across calendar months.")
    add("Charts", "Footfall by place", "result = df.groupby('city_name')['expected_footfall'].sum().reset_index().sort_values('expected_footfall', ascending=False)", "Unit 4", "Compare expected visitors across places.")
    add("Charts", "Popularity versus value", "result = df[['popularity_score', 'value_score', 'poi_category']].dropna()", "Unit 4", "Compare visitor interest with cultural value.")
    add("Charts", "Interactions by month", "work = df.copy()\nwork['month'] = pd.to_datetime(work['occurred_at']).dt.month_name()\nresult = work.groupby('month').size().reset_index(name='interaction_count')", "Unit 4", "Show when engagement is highest.")
    return recipes


def _render_profile(df: pd.DataFrame) -> None:
    st.markdown("### Profile <span class='devlab-badge'>Syllabus: Unit 1</span>", unsafe_allow_html=True)
    st.caption("What this does: establishes the dataset shape, grain, types, and quality before analysis.")
    nums = _numeric(df)
    cards = st.columns(5)
    cards[0].metric("Rows", f"{len(df):,}")
    cards[1].metric("Columns", f"{len(df.columns):,}")
    cards[2].metric("Numeric", f"{len(nums):,}")
    cards[3].metric("Missing cells", f"{int(df.isna().sum().sum()):,}")
    cards[4].metric("Duplicates", f"{int(df.duplicated().sum()):,}")
    rows = []
    for col in df.columns:
        unique = df[col].nunique(dropna=False)
        numeric = pd.api.types.is_numeric_dtype(df[col])
        detected = "Numerical-Discrete" if numeric and unique < 20 else "Numerical-Continuous" if numeric else "Categorical"
        rows.append({"Name": col, "Dtype": str(df[col].dtype), "Unique": unique, "Missing %": f"{df[col].isna().mean():.1%}", "Detected type": detected})
    st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True, height=420)
    st.info("EDA steps: inspect → clean → transform → summarise → visualise → explain. Classical analysis describes samples; Bayesian analysis combines data with prior beliefs.")
    if st.button("Full auto EDA report", key="devlab_auto_eda", type="primary"):
        st.session_state["devlab_eda_report"] = df.describe(include="all").transpose().reset_index()
    if "devlab_eda_report" in st.session_state:
        st.dataframe(st.session_state["devlab_eda_report"], hide_index=True, use_container_width=True)


def _render_transform(df: pd.DataFrame) -> pd.DataFrame:
    st.markdown("### Transform <span class='devlab-badge'>Syllabus: Units 2 & 5</span>", unsafe_allow_html=True)
    st.caption("What this does: applies common cleaning and reshaping operations without requiring students to write code.")
    actions = ["Remove duplicates", "Missing data", "Replace values", "Binning", "String tools", "Reshape"]
    action = st.pills("Transform action", actions, default=actions[0], key="devlab_transform_action_ui", label_visibility="collapsed") or actions[0]
    working = df.copy()
    if action == "Remove duplicates" and st.button("Remove duplicate rows", key="devlab_remove_dupes"):
        _set_working_df(working.drop_duplicates(), "Removed duplicate rows")
    elif action == "Missing data":
        st.bar_chart(working.isna().sum())
        method = st.pills("Method", ["Drop rows", "Mean", "Median", "Mode", "Forward fill", "Backward fill"], default="Drop rows", key="devlab_missing_method", label_visibility="collapsed") or "Drop rows"
        if st.button("Apply missing-data method", key="devlab_apply_missing"):
            if method == "Drop rows": out = working.dropna()
            elif method == "Mean": out = working.fillna(working.mean(numeric_only=True))
            elif method == "Median": out = working.fillna(working.median(numeric_only=True))
            elif method == "Mode": out = working.fillna(working.mode().iloc[0])
            elif method == "Forward fill": out = working.ffill()
            else: out = working.bfill()
            _set_working_df(out, f"Missing data: {method}")
    elif action == "Replace values":
        col = st.selectbox("Column", list(working.columns), key="devlab_replace_col")
        old = st.text_input("Old value", key="devlab_replace_old")
        new = st.text_input("New value", key="devlab_replace_new")
        if st.button("Replace values", key="devlab_replace"):
            _set_working_df(working.assign(**{col: working[col].replace(old, new)}), f"Replaced values in {col}")
    elif action == "Binning":
        cols = _numeric(working)
        if cols:
            col = st.selectbox("Numeric column", cols, key="devlab_bin_col")
            bins = st.slider("Number of bins", 2, 12, 5, key="devlab_bin_count")
            method = st.pills("Binning method", ["Equal width", "Equal frequency"], default="Equal width", key="devlab_bin_method", label_visibility="collapsed") or "Equal width"
            if st.button("Create bins", key="devlab_bins"):
                out = working.copy()
                out[f"{col}_bin"] = pd.qcut(out[col], bins, duplicates="drop") if method == "Equal frequency" else pd.cut(out[col], bins)
                _set_working_df(out, f"Binned {col}")
        else: st.info("Binning needs a numeric column.")
    elif action == "String tools":
        cols = _categorical(working)
        if cols:
            col = st.selectbox("Text column", cols, key="devlab_string_col")
            operation = st.pills("Operation", ["lower", "upper", "strip", "contains"], default="lower", key="devlab_string_op", label_visibility="collapsed") or "lower"
            if st.button("Apply string operation", key="devlab_string_apply"):
                out = working.copy(); text = out[col].astype(str)
                out[col] = text.str.lower() if operation == "lower" else text.str.upper() if operation == "upper" else text.str.strip() if operation == "strip" else text.str.contains(st.text_input("Contains text", key="devlab_contains_text"), case=False, na=False)
                _set_working_df(out, f"String operation: {operation}")
        else: st.info("This dataset has no text columns.")
    elif action == "Reshape":
        st.caption("Melt keeps one identifier column and turns other columns into measure/value rows.")
        if st.button("Melt to long format", key="devlab_melt") and len(working.columns) > 1:
            _set_working_df(working.melt(id_vars=[working.columns[0]]), "Melted to long format")
    st.markdown("**Before / after preview**")
    st.dataframe(working.head(20), hide_index=True, use_container_width=True, height=280)
    if st.session_state.get("devlab_steps"):
        st.caption("Steps applied: " + " → ".join(st.session_state["devlab_steps"][-8:]))
    if st.button("Undo last step", key="devlab_undo") and st.session_state.get("devlab_steps"):
        st.session_state["devlab_steps"].pop()
        _reset_working()
    return _working_df()


def _render_query(df: pd.DataFrame) -> None:
    st.markdown("### Query & statistics <span class='devlab-badge'>Syllabus: Unit 3</span>", unsafe_allow_html=True)
    st.caption("What this does: answers analytical questions with point-and-click statistics, groupings, pivots, and correlations.")
    mode = st.pills("Analysis mode", ["Univariate", "Bivariate", "Multivariate", "Query builder"], default="Univariate", key="devlab_query_mode", label_visibility="collapsed") or "Univariate"
    nums = _numeric(df)
    if mode == "Univariate" and nums:
        col = st.selectbox("Numeric column", nums, key="devlab_stat_col")
        s = df[col].dropna()
        stat = pd.DataFrame({"measure": ["mean", "median", "mode", "variance", "std", "range", "IQR", "skew", "kurtosis"], "value": [s.mean(), s.median(), s.mode().iloc[0] if not s.mode().empty else np.nan, s.var(), s.std(), s.max()-s.min(), s.quantile(.75)-s.quantile(.25), s.skew(), s.kurtosis()]})
        st.dataframe(stat, hide_index=True, use_container_width=True)
    elif mode == "Bivariate" and len(nums) >= 2:
        st.plotly_chart(px.scatter(df, x=nums[0], y=nums[1], color=_categorical(df)[0] if _categorical(df) else None), use_container_width=True)
        st.caption("Correlation describes association; it does not imply causation.")
    elif mode == "Multivariate" and len(nums) >= 2:
        corr = df[nums].corr()
        st.plotly_chart(px.imshow(corr, text_auto=True, color_continuous_scale="RdBu_r", zmin=-1, zmax=1), use_container_width=True)
        pairs = corr.where(np.triu(np.ones(corr.shape), 1).astype(bool)).stack().abs().sort_values(ascending=False).head(10).reset_index(name="absolute_correlation")
        st.dataframe(pairs, hide_index=True, use_container_width=True)
    elif mode == "Query builder":
        selected = st.multiselect("Select columns", list(df.columns), default=list(df.columns[: min(4, len(df.columns))]), key="devlab_query_cols")
        order = st.selectbox("Order by", ["None"] + list(df.columns), key="devlab_query_order")
        limit = st.slider("Limit", 5, 100, 20, key="devlab_query_limit")
        result = df[selected or list(df.columns)].copy()
        if order != "None": result = result.sort_values(order, ascending=False)
        st.code(f"SELECT {', '.join(selected) if selected else '*'} FROM working_data ORDER BY {order if order != 'None' else 'none'} LIMIT {limit}", language="sql")
        st.dataframe(result.head(limit), hide_index=True, use_container_width=True)
    else:
        st.info("Choose a mode whose required column types exist in this dataset.")


def _render_visualize(df: pd.DataFrame) -> None:
    st.markdown("### Visualize <span class='devlab-badge'>Syllabus: Unit 4</span>", unsafe_allow_html=True)
    st.caption("What this does: builds a chart from the working dataset. Only compatible fields are offered for each chart.")
    nums, cats = _numeric(df), _categorical(df)
    chart = st.selectbox("Chart type", ["Histogram", "Density / KDE", "Box", "Violin", "ECDF", "Bar", "Scatter", "Bubble", "Line", "Pie", "Heatmap", "Scatter matrix"], key="devlab_chart_type")
    x = st.selectbox("X / category", list(df.columns), key="devlab_chart_x")
    y = st.selectbox("Y / value", nums or list(df.columns), key="devlab_chart_y")
    color = st.selectbox("Color", ["None"] + cats, key="devlab_chart_color")
    color_arg = None if color == "None" else color
    try:
        if chart == "Histogram": fig = px.histogram(df, x=x, color=color_arg)
        elif chart == "Density / KDE": fig = px.histogram(df, x=x, color=color_arg, marginal="rug", histnorm="probability density")
        elif chart == "Box": fig = px.box(df, x=x if x in cats else None, y=y, color=color_arg)
        elif chart == "Violin": fig = px.violin(df, x=x if x in cats else None, y=y, color=color_arg, box=True)
        elif chart == "ECDF": fig = px.ecdf(df, x=y, color=color_arg)
        elif chart == "Bar": fig = px.bar(df, x=x, y=y, color=color_arg)
        elif chart in {"Scatter", "Bubble"}: fig = px.scatter(df, x=x, y=y, color=color_arg, size=y if chart == "Bubble" else None)
        elif chart == "Line": fig = px.line(df.sort_values(x), x=x, y=y, color=color_arg)
        elif chart == "Pie": fig = px.pie(df, names=x, values=y)
        elif chart == "Heatmap": fig = px.imshow(df[nums].corr(), text_auto=True, color_continuous_scale="RdBu_r", zmin=-1, zmax=1)
        else: fig = px.scatter_matrix(df, dimensions=nums[: min(5, len(nums))], color=color_arg)
        fig.update_layout(height=560, margin=dict(l=20, r=20, t=45, b=45), paper_bgcolor="#fffdfa", plot_bgcolor="#fffdfa")
        st.plotly_chart(fig, use_container_width=True)
    except Exception as exc:
        st.info(f"This chart needs compatible fields. Try another X/Y selection. ({exc})")


def _render_explain(df: pd.DataFrame) -> None:
    st.markdown("### Explain <span class='devlab-badge'>All syllabus units</span>", unsafe_allow_html=True)
    st.caption("What this does: turns the current analysis into plain-English findings suitable for a viva or report.")
    insights = []
    if len(df): insights.append(f"The working dataset contains {len(df):,} rows and {len(df.columns):,} columns.")
    missing = int(df.isna().sum().sum())
    insights.append(f"It contains {missing:,} missing cells and {int(df.duplicated().sum()):,} duplicate rows.")
    for col in _categorical(df)[:2]:
        if not df[col].dropna().empty:
            insights.append(f"The most common {col} is {df[col].value_counts().index[0]}.")
    for col in _numeric(df)[:2]:
        insights.append(f"The average {col} is {df[col].mean():,.2f}.")
    st.success(" ".join(insights))
    st.checkbox("Unit 1 · Profiling", value=True, disabled=True)
    st.checkbox("Unit 2 · Cleaning and transformation", value=bool(st.session_state.get("devlab_steps")), disabled=True)
    st.checkbox("Unit 3 · Statistics and query", value=True, disabled=True)
    st.checkbox("Unit 4 · Visualisation", value=True, disabled=True)
    st.checkbox("Unit 5 · Reproducible pandas workflows", value=True, disabled=True)
    findings = st.text_area("Key findings", key="devlab_key_findings", height=150)
    if st.button("Download summary report", key="devlab_download_report"):
        html = f"<html><body><h1>DEV Lab report</h1><p>{'<br>'.join(insights)}</p><h2>Key findings</h2><p>{findings}</p>{df.head(30).to_html(index=False)}</body></html>"
        st.download_button("Download HTML report", html, "devlab_report.html", "text/html", key="devlab_report_file")


def render_dev_lab_ui() -> None:
    st.markdown("## DEV Lab <em>Teaching Workbench</em>", unsafe_allow_html=True)
    st.caption("Point-and-click exploration for Karnataka data, with code always available for viva explanations.")
    sources = _source_options()
    with st.sidebar:
        st.markdown("### DEV Lab controls")
        upload = st.file_uploader("Upload CSV / Excel / JSON", type=["csv", "xlsx", "xls", "json"], key="devlab_upload")
        if st.button("Reset working dataset", key="devlab_reset"):
            _reset_working(); st.rerun()
    options = list(sources) + (["Uploaded file"] if upload is not None else [])
    default = st.session_state.get("devlab_source", next((x for x in options if "Attractions Poi" in x), options[0] if options else ""))
    source = st.selectbox(
        "Working dataset",
        options,
        index=options.index(default) if default in options else 0,
        key="devlab_source",
        help="This selection feeds every DEV Lab tab: Profile, Transform, Query, Visualize, and Explain.",
    )
    st.caption("The selected working dataset is shared across all five tabs. Use the sidebar to upload a new file or apply global filters.")
    try:
        if source == "Uploaded file": raw = _load_file(upload)
        else: raw = _load_file(sources[source])
    except Exception as exc:
        st.error(f"Could not load this dataset: {exc}"); return
    if "devlab_source_df" not in st.session_state or st.session_state.get("devlab_source_name") != source:
        st.session_state["devlab_source_df"] = raw.copy(); st.session_state["devlab_working_df"] = raw.copy(); st.session_state["devlab_source_name"] = source; st.session_state["devlab_steps"] = []
    df = _working_df()
    with st.sidebar:
        st.markdown("**Global filters**")
        for col in _categorical(df)[:3]:
            vals = st.multiselect(col, sorted(df[col].dropna().astype(str).unique())[:100], key=f"devlab_filter_{col}")
            if vals: df = df[df[col].astype(str).isin(vals)]
        for col in _numeric(df)[:2]:
            lo, hi = float(df[col].min()), float(df[col].max())
            if np.isfinite(lo) and np.isfinite(hi) and lo != hi:
                bounds = st.slider(col, lo, hi, (lo, hi), key=f"devlab_filter_num_{col}")
                df = df[df[col].between(*bounds)]
        st.download_button("Download working CSV", df.to_csv(index=False), "working_dataset.csv", "text/csv", key="devlab_download_csv")
        st.download_button("Download working JSON", df.to_json(orient="records", indent=2), "working_dataset.json", "application/json", key="devlab_download_json")
    tab_profile, tab_transform, tab_query, tab_visual, tab_explain = st.tabs(["Profile", "Transform", "Query", "Visualize", "Explain"])
    with tab_profile: _render_profile(df)
    with tab_transform: _render_transform(df)
    with tab_query: _render_query(df)
    with tab_visual: _render_visualize(df)
    with tab_explain: _render_explain(df)
    with st.expander("Advanced: write your own code"):
        st.caption("Optional: point-and-click features are above. Advanced users can edit pandas code against `df` and assign the output to `result`.")
        code = st.text_area("Advanced pandas code", value="result = df.head(10)", height=220, key="devlab_advanced_code")
        if st.button("Run advanced code", key="devlab_advanced_run"):
            try: st.dataframe(_safe_run(code, df), hide_index=True, use_container_width=True, height=520)
            except Exception as exc: st.error(f"Code could not run: {exc}")
