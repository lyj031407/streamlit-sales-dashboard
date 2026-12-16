"""经营数据洞察看板 —— Streamlit 数据可视化 Dashboard。

本地运行:  streamlit run app.py
数据来源:  内置 data/sales_sample.csv，或侧边栏上传同结构 CSV
"""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

APP_DIR = Path(__file__).resolve().parent
DATA_CANDIDATES = [
    APP_DIR / "sales_sample.csv.gz",
    APP_DIR / "data" / "sales_sample.csv.gz",
    APP_DIR / "sales_sample.csv",
    APP_DIR / "data" / "sales_sample.csv",
]
DATA_PATH = next((p for p in DATA_CANDIDATES if p.exists()), DATA_CANDIDATES[-1])

PRIMARY = "#2F6BFF"
PALETTE = ["#2F6BFF", "#00B3A4", "#FF8A3D", "#8E6BFF", "#F2555A", "#3AC97B"]
REQUIRED_COLUMNS = [
    "date",
    "region",
    "category",
    "channel",
    "orders",
    "revenue",
    "cost",
    "new_customers",
]
WEEKDAY_LABELS = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
PREVIEW_ROWS = 100

st.set_page_config(
    page_title="经营数据洞察看板",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------- 样式
st.markdown(
    """
    <style>
      .block-container {padding-top: 2.1rem; padding-bottom: 2.5rem; max-width: 1400px;}
      h1, h2, h3 {letter-spacing: .2px;}
      .hero-sub {color: #6B7785; font-size: .94rem; margin: -.4rem 0 1.1rem 0;}
      .kpi {
        border: 1px solid #E6EAF2; border-radius: 14px; padding: 14px 16px 12px 16px;
        background: linear-gradient(180deg, #FFFFFF 0%, #FAFBFF 100%);
        box-shadow: 0 1px 2px rgba(23, 43, 77, .04);
      }
      .kpi-label {color: #6B7785; font-size: .82rem; letter-spacing: .3px;}
      .kpi-value {color: #14203A; font-size: 1.62rem; font-weight: 700; line-height: 1.55;}
      .kpi-delta {font-size: .8rem; font-weight: 600;}
      .up {color: #E0483E;}
      .down {color: #12946B;}
      .flat {color: #8A94A6;}
      .panel-title {font-size: 1.0rem; font-weight: 650; color: #14203A; margin: .2rem 0 .1rem 0;}
      .panel-note {color: #8A94A6; font-size: .8rem; margin-bottom: .2rem;}
      .foot {color: #9AA4B2; font-size: .78rem; border-top: 1px solid #EDF0F6; padding-top: .8rem;}
      div[data-testid="stTabs"] button p {font-size: .95rem; font-weight: 600;}
      /* 修正：非首个页签内的 Plotly 图表会被置为 visibility:hidden */
      .js-plotly-plot {visibility: visible !important;}
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------- 数据
@st.cache_data(show_spinner="正在载入数据…")
def load_sample(path: str) -> pd.DataFrame:
    frame = pd.read_csv(path, parse_dates=["date"])
    return frame.sort_values("date").reset_index(drop=True)


@st.cache_data(show_spinner="正在解析上传文件…")
def load_uploaded(raw: bytes, name: str) -> pd.DataFrame:
    from io import BytesIO

    buffer = BytesIO(raw)
    if name.lower().endswith((".xlsx", ".xls")):
        frame = pd.read_excel(buffer)
    else:
        frame = pd.read_csv(buffer)
    frame["date"] = pd.to_datetime(frame["date"])
    return frame.sort_values("date").reset_index(drop=True)


def validate(frame: pd.DataFrame) -> str | None:
    missing = [c for c in REQUIRED_COLUMNS if c not in frame.columns]
    if missing:
        return "缺少字段：" + "、".join(missing)
    return None


def enrich(frame: pd.DataFrame) -> pd.DataFrame:
    out = frame.copy()
    out["profit"] = out["revenue"] - out["cost"]
    out["month"] = out["date"].dt.to_period("M").dt.to_timestamp()
    out["weekday"] = out["date"].dt.strftime("%u").astype(int) - 1  # 周一=0，兼容 pandas 2/3
    out["margin"] = (out["profit"] / out["revenue"].replace(0, pd.NA)).astype(float)
    return out


# ---------------------------------------------------------------- 工具
def money(value: float) -> str:
    value = float(value or 0)
    if abs(value) >= 1e8:
        return f"¥{value / 1e8:,.2f} 亿"
    if abs(value) >= 1e4:
        return f"¥{value / 1e4:,.1f} 万"
    return f"¥{value:,.0f}"


def count(value: float) -> str:
    value = float(value or 0)
    if abs(value) >= 1e4:
        return f"{value / 1e4:,.1f} 万"
    return f"{value:,.0f}"


def pct_delta(current: float, previous: float) -> tuple[str, str]:
    if not previous:
        return "— 无可比区间", "flat"
    change = (current - previous) / abs(previous) * 100
    arrow = "▲" if change >= 0 else "▼"
    cls = "up" if change >= 0 else "down"
    return f"{arrow} {abs(change):.1f}% 较上一周期", cls


def style_fig(fig: go.Figure, height: int = 340, legend: bool = False) -> go.Figure:
    fig.update_layout(
        template="plotly_white",
        height=height,
        margin=dict(l=8, r=8, t=18, b=8),
        font=dict(family="Inter, 'PingFang SC', 'Microsoft YaHei', sans-serif", size=12, color="#3C4859"),
        showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, font=dict(size=11)),
        hoverlabel=dict(bgcolor="white", font_size=12, bordercolor="#E6EAF2"),
        hovermode="x unified",
        separators=".,",
    )
    fig.update_xaxes(showgrid=False, linecolor="#E6EAF2", ticks="outside", tickcolor="#E6EAF2")
    fig.update_yaxes(gridcolor="#F0F3F8", zeroline=False, linecolor="#E6EAF2")
    return fig


def kpi_card(label: str, value: str, delta: str, tone: str) -> str:
    return (
        f'<div class="kpi"><div class="kpi-label">{label}</div>'
        f'<div class="kpi-value">{value}</div>'
        f'<div class="kpi-delta {tone}">{delta}</div></div>'
    )


# ---------------------------------------------------------------- 侧边栏
st.sidebar.markdown("### 数据与筛选")

source = st.sidebar.radio("数据来源", ["内置示例数据", "上传 CSV / Excel"], index=0)
raw_file = None
if source == "上传 CSV / Excel":
    raw_file = st.sidebar.file_uploader(
        "选择文件",
        type=["csv", "xlsx", "xls"],
        help="需包含字段：date, region, category, channel, orders, revenue, cost, new_customers",
    )

df = None
if raw_file is None:
    df = load_sample(str(DATA_PATH))
    st.sidebar.caption(f"示例数据 {len(df):,} 行 · {df['date'].min():%Y-%m-%d} 至 {df['date'].max():%Y-%m-%d}")
else:
    try:
        candidate = load_uploaded(raw_file.getvalue(), raw_file.name)
        problem = validate(candidate)
        if problem:
            st.sidebar.error(problem)
        else:
            df = candidate
    except Exception as exc:  # noqa: BLE001
        st.sidebar.error(f"文件解析失败：{exc}")

if df is None:
    st.title("📊 经营数据洞察看板")
    st.info("先上传一份包含标准字段的数据文件，或切换回内置示例数据。")
    st.stop()

df = enrich(df)

data_min, data_max = df["date"].min().date(), df["date"].max().date()
default_start = max(data_min, data_max - timedelta(days=180))
date_range = st.sidebar.date_input(
    "统计区间", value=(default_start, data_max), min_value=data_min, max_value=data_max,
)
if isinstance(date_range, (list, tuple)) and len(date_range) == 2:
    start, end = date_range
elif isinstance(date_range, (list, tuple)) and len(date_range) == 1:
    start = end = date_range[0]
else:
    start = end = date_range

regions = st.sidebar.multiselect("大区", sorted(df["region"].unique()), default=sorted(df["region"].unique()))
categories = st.sidebar.multiselect(
    "品类", sorted(df["category"].unique()), default=sorted(df["category"].unique())
)
channels = st.sidebar.multiselect(
    "渠道", sorted(df["channel"].unique()), default=sorted(df["channel"].unique())
)
granularity = st.sidebar.radio("趋势粒度", ["按日", "按周", "按月"], index=1, horizontal=True)

st.sidebar.divider()
st.sidebar.caption("口径：销售额=订单金额合计，毛利=销售额−成本，客单价=销售额/订单数。")

# ---------------------------------------------------------------- 筛选
mask = (
    (df["date"].dt.date >= start)
    & (df["date"].dt.date <= end)
    & df["region"].isin(regions or [])
    & df["category"].isin(categories or [])
    & df["channel"].isin(channels or [])
)
view = df.loc[mask]

span_days = (end - start).days + 1
prev_start = start - timedelta(days=span_days)
prev_end = start - timedelta(days=1)
prev_mask = (
    (df["date"].dt.date >= prev_start)
    & (df["date"].dt.date <= prev_end)
    & df["region"].isin(regions or [])
    & df["category"].isin(categories or [])
    & df["channel"].isin(channels or [])
)
prev = df.loc[prev_mask]

# ---------------------------------------------------------------- 页头
st.title("📊 经营数据洞察看板")
st.markdown(
    f'<div class="hero-sub">当前视角：{start:%Y-%m-%d} 至 {end:%Y-%m-%d} · '
    f"{len(regions)} 个大区 · {len(categories)} 个品类 · {len(channels)} 个渠道 · "
    f"共 {len(view):,} 条明细</div>",
    unsafe_allow_html=True,
)

if view.empty:
    st.warning("当前筛选条件下没有数据，请放宽时间或维度筛选。")
    st.stop()

# ---------------------------------------------------------------- KPI
revenue = view["revenue"].sum()
orders = view["orders"].sum()
profit = view["profit"].sum()
aov = revenue / orders if orders else 0
margin = profit / revenue if revenue else 0
new_ratio = view["new_customers"].sum() / orders if orders else 0

prev_rev = prev["revenue"].sum()
prev_orders = prev["orders"].sum()
prev_aov = prev_rev / prev_orders if prev_orders else 0
prev_margin = prev["profit"].sum() / prev_rev if prev_rev else 0
prev_new = prev["new_customers"].sum() / prev_orders if prev_orders else 0

c1, c2, c3, c4, c5 = st.columns(5)
cards = [
    (c1, "销售额", money(revenue), pct_delta(revenue, prev_rev)),
    (c2, "订单量", count(orders), pct_delta(orders, prev_orders)),
    (c3, "客单价", f"¥{aov:,.1f}", pct_delta(aov, prev_aov)),
    (c4, "毛利率", f"{margin * 100:.1f}%", pct_delta(margin, prev_margin)),
    (c5, "新客占比", f"{new_ratio * 100:.1f}%", pct_delta(new_ratio, prev_new)),
]
for col, label, value, (delta_text, tone) in cards:
    col.markdown(kpi_card(label, value, delta_text, tone), unsafe_allow_html=True)

st.write("")

VIEW_OPTIONS = ["总览", "趋势分析", "区域与品类", "明细数据"]
active_view = (
    st.segmented_control("视图", VIEW_OPTIONS, default="总览", label_visibility="collapsed") or "总览"
)

# ---------------------------------------------------------------- 总览
if active_view == "总览":
    left, right = st.columns([1.55, 1])
    with left:
        st.markdown('<div class="panel-title">月度销售额与毛利</div>', unsafe_allow_html=True)
        monthly = view.groupby("month", as_index=False).agg(revenue=("revenue", "sum"), profit=("profit", "sum"))
        fig = go.Figure()
        fig.add_bar(
            x=monthly["month"], y=monthly["revenue"] / 1e4, name="销售额",
            marker_color="rgba(47,107,255,.85)", marker_line_width=0,
            hovertemplate="销售额 %{y:,.0f} 万元<extra></extra>",
        )
        fig.add_scatter(
            x=monthly["month"], y=monthly["profit"] / 1e4, name="毛利", mode="lines+markers",
            line=dict(color="#00B3A4", width=2.4), marker=dict(size=5),
            hovertemplate="毛利 %{y:,.0f} 万元<extra></extra>",
        )
        style_fig(fig, height=352, legend=True)
        fig.update_xaxes(tickformat="%Y-%m")
        fig.update_yaxes(title_text="万元")
        st.plotly_chart(fig, config={"displayModeBar": False})

    with right:
        st.markdown('<div class="panel-title">品类销售额结构</div>', unsafe_allow_html=True)
        by_cat = view.groupby("category", as_index=False)["revenue"].sum().sort_values("revenue", ascending=False)
        fig = go.Figure(
            go.Pie(
                labels=by_cat["category"], values=by_cat["revenue"], hole=0.6,
                marker=dict(colors=PALETTE, line=dict(color="white", width=2)),
                textinfo="percent", textfont_size=12,
                hovertemplate="%{label}<br>¥%{value:,.0f} · %{percent}<extra></extra>",
            )
        )
        fig.update_layout(
            annotations=[dict(text=money(revenue), x=0.5, y=0.5, font_size=17, showarrow=False, font_color="#14203A")]
        )
        style_fig(fig, height=352, legend=True)
        fig.update_layout(legend=dict(orientation="h", y=-0.08, x=0.5, xanchor="center", font=dict(size=11)))
        st.plotly_chart(fig, config={"displayModeBar": False})

    st.write("")
    a, b = st.columns([1.25, 1])
    with a:
        st.markdown('<div class="panel-title">渠道销售额对比</div>', unsafe_allow_html=True)
        by_channel = view.groupby("channel", as_index=False).agg(revenue=("revenue", "sum"), orders=("orders", "sum"))
        by_channel["aov"] = by_channel["revenue"] / by_channel["orders"].replace(0, pd.NA)
        by_channel = by_channel.sort_values("revenue")
        channel_colors = [PALETTE[i % len(PALETTE)] for i in range(len(by_channel))][::-1]
        fig = go.Figure(
            go.Bar(
                x=by_channel["revenue"] / 1e4, y=by_channel["channel"], orientation="h",
                marker_color=channel_colors,
                marker_line_width=0,
                text=[money(v) for v in by_channel["revenue"]], textposition="outside",
                hovertemplate="%{y}<br>销售额 %{x:,.0f} 万元<extra></extra>",
            )
        )
        fig.update_xaxes(showgrid=True, gridcolor="#F0F3F8")
        fig.update_yaxes(showgrid=False)
        style_fig(fig, height=290)
        fig.update_layout(hovermode="closest", margin=dict(l=8, r=64, t=12, b=8))
        st.plotly_chart(fig, config={"displayModeBar": False})

    with b:
        st.markdown('<div class="panel-title">关键指标概览</div>', unsafe_allow_html=True)
        summary = pd.DataFrame(
            {
                "指标": ["统计天数", "日均销售额", "毛利额", "订单均价(单笔)", "贡献 TOP 大区"],
                "数值": [
                    f"{span_days} 天",
                    money(revenue / max(span_days, 1)),
                    money(profit),
                    f"¥{revenue / orders:,.1f}" if orders else "—",
                    view.groupby("region")["revenue"].sum().idxmax(),
                ],
            }
        )
        st.table(summary.set_index("指标"))

# ---------------------------------------------------------------- 趋势
elif active_view == "趋势分析":
    freq, freq_label = {"按日": "D", "按周": "W", "按月": "MS"}[granularity], granularity
    trend = (
        view.set_index("date")
        .resample(freq)
        .agg(revenue=("revenue", "sum"), orders=("orders", "sum"))
        .reset_index()
    )
    trend = trend[trend["revenue"] > 0]
    window = 7 if freq == "D" else (4 if freq == "W" else 3)
    trend["ma"] = trend["revenue"].rolling(window, min_periods=1).mean()

    st.markdown(f'<div class="panel-title">销售额趋势（{freq_label}）与 {window} 期移动平均</div>', unsafe_allow_html=True)
    fig = go.Figure()
    fig.add_scatter(
        x=trend["date"], y=trend["revenue"] / 1e4, name="销售额", mode="lines",
        line=dict(color="rgba(47,107,255,.28)", width=1.2), fill="tozeroy",
        fillcolor="rgba(47,107,255,.10)", hovertemplate="%{y:,.0f} 万元<extra></extra>",
    )
    fig.add_scatter(
        x=trend["date"], y=trend["ma"] / 1e4, name=f"{window} 期均线", mode="lines",
        line=dict(color=PRIMARY, width=2.6), hovertemplate="均线 %{y:,.0f} 万元<extra></extra>",
    )
    style_fig(fig, height=330, legend=True)
    fig.update_xaxes(tickformat="%m-%d" if freq == "D" else "%Y-%m")
    fig.update_yaxes(title_text="万元")
    st.plotly_chart(fig, config={"displayModeBar": False})

    st.write("")
    l2, r2 = st.columns(2)
    with l2:
        st.markdown('<div class="panel-title">月度环比变化</div>', unsafe_allow_html=True)
        mom = view.groupby("month", as_index=False)["revenue"].sum()
        mom["mom"] = mom["revenue"].pct_change() * 100
        mom = mom.dropna(subset=["mom"])
        colors = ["#E0483E" if v >= 0 else "#12946B" for v in mom["mom"]]
        fig = go.Figure(
            go.Bar(
                x=mom["month"], y=mom["mom"], marker_color=colors, marker_line_width=0,
                hovertemplate="%{x|%Y-%m}<br>环比 %{y:.1f}%<extra></extra>",
            )
        )
        fig.update_xaxes(tickformat="%Y-%m")
        fig.update_yaxes(ticksuffix="%")
        style_fig(fig, height=300)
        fig.update_layout(bargap=0.55)
        st.plotly_chart(fig, config={"displayModeBar": False})

    with r2:
        st.markdown('<div class="panel-title">星期 × 月份 日均销售额热力</div>', unsafe_allow_html=True)
        daily = view.groupby("date", as_index=False)["revenue"].sum()
        daily["month"] = daily["date"].dt.month
        daily["weekday"] = daily["date"].dt.strftime("%u").astype(int) - 1
        pivot = daily.pivot_table(index="weekday", columns="month", values="revenue", aggfunc="mean").reindex(
            index=range(7), columns=range(1, 13)
        )
        fig = go.Figure(
            go.Heatmap(
                z=pivot.values / 1e4, x=[f"{m}月" for m in pivot.columns], y=WEEKDAY_LABELS,
                colorscale=[[0, "#F4F7FF"], [0.5, "#9DB8FF"], [1, "#2F6BFF"]],
                hovertemplate="%{y} · %{x}<br>日均 %{z:,.0f} 万元<extra></extra>",
                colorbar=dict(thickness=10, outlinewidth=0, tickfont=dict(size=10)),
            )
        )
        style_fig(fig, height=300)
        fig.update_layout(hovermode="closest")
        st.plotly_chart(fig, config={"displayModeBar": False})

# ---------------------------------------------------------------- 区域与品类
elif active_view == "区域与品类":
    l3, r3 = st.columns([1, 1])
    with l3:
        st.markdown('<div class="panel-title">大区销售额与毛利率</div>', unsafe_allow_html=True)
        by_region = (
            view.groupby("region", as_index=False)
            .agg(revenue=("revenue", "sum"), profit=("profit", "sum"))
            .sort_values("revenue", ascending=False)
        )
        by_region["margin"] = by_region["profit"] / by_region["revenue"] * 100
        fig = make_subplots(specs=[[{"secondary_y": True}]])
        fig.add_bar(
            x=by_region["region"], y=by_region["revenue"] / 1e4, name="销售额",
            marker_color="rgba(47,107,255,.85)", marker_line_width=0,
            hovertemplate="%{x}<br>销售额 %{y:,.0f} 万元<extra></extra>",
        )
        fig.add_scatter(
            x=by_region["region"], y=by_region["margin"], name="毛利率", mode="lines+markers",
            line=dict(color="#FF8A3D", width=2.4), marker=dict(size=7),
            hovertemplate="毛利率 %{y:.1f}%<extra></extra>",
            secondary_y=True,
        )
        fig.update_yaxes(title_text="万元", secondary_y=False)
        lo = max(0, int(by_region["margin"].min()) - 8)
        hi = min(100, int(by_region["margin"].max()) + 8)
        fig.update_yaxes(
            title_text="毛利率", secondary_y=True, ticksuffix="%", tickformat=".0f",
            range=[lo, hi], color="#FF8A3D", gridcolor="rgba(0,0,0,0)",
        )
        style_fig(fig, height=330, legend=True)
        st.plotly_chart(fig, config={"displayModeBar": False})

    with r3:
        st.markdown('<div class="panel-title">品类 × 大区 销售额占比</div>', unsafe_allow_html=True)
        cross = (
            view.pivot_table(index="region", columns="category", values="revenue", aggfunc="sum")
            .fillna(0)
            .sort_values(by=list(view["category"].unique())[0], ascending=False)
        )
        share = cross.div(cross.sum(axis=1), axis=0) * 100
        fig = go.Figure()
        for idx, cat in enumerate(cross.columns):
            fig.add_bar(
                x=share.index, y=share[cat], name=cat,
                marker_color=PALETTE[idx % len(PALETTE)], marker_line_width=0,
                hovertemplate=f"{cat}<br>占比 %{{y:.1f}}%<extra></extra>",
            )
        fig.update_layout(barmode="stack", bargap=0.45)
        fig.update_yaxes(ticksuffix="%")
        style_fig(fig, height=330, legend=True)
        st.plotly_chart(fig, config={"displayModeBar": False})

    st.write("")
    st.markdown('<div class="panel-title">订单量 · 客单价 · 销售额 分布</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="panel-note">气泡大小代表销售额；靠右代表走量，靠上代表高客单价。</div>', unsafe_allow_html=True
    )
    bubble = (
        view.groupby(["region", "category"], as_index=False)
        .agg(revenue=("revenue", "sum"), orders=("orders", "sum"))
    )
    bubble["aov"] = bubble["revenue"] / bubble["orders"].replace(0, pd.NA)
    fig = go.Figure()
    for idx, region in enumerate(sorted(bubble["region"].unique())):
        part = bubble[bubble["region"] == region]
        fig.add_scatter(
            x=part["orders"], y=part["aov"], mode="markers", name=region,
            marker=dict(
                size=part["revenue"], sizemode="area", sizeref=2.0 * bubble["revenue"].max() / (46 ** 2),
                sizemin=5, color=PALETTE[idx % len(PALETTE)], opacity=0.72,
                line=dict(color="white", width=1.2),
            ),
            text=part["category"],
            hovertemplate="%{text} · " + region + "<br>订单 %{x:,.0f} · 客单价 ¥%{y:,.0f}<extra></extra>",
        )
    style_fig(fig, height=380, legend=True)
    fig.update_layout(hovermode="closest")
    fig.update_xaxes(showgrid=True, gridcolor="#F0F3F8")
    st.plotly_chart(fig, config={"displayModeBar": False})

# ---------------------------------------------------------------- 明细
else:
    st.markdown('<div class="panel-title">按品类汇总</div>', unsafe_allow_html=True)
    summary = (
        view.groupby("category", as_index=False)
        .agg(
            销售额=("revenue", "sum"),
            毛利=("profit", "sum"),
            订单量=("orders", "sum"),
            新客数=("new_customers", "sum"),
        )
        .sort_values("销售额", ascending=False)
    )
    summary["客单价"] = summary["销售额"] / summary["订单量"]
    summary["毛利率"] = summary["毛利"] / summary["销售额"] * 100
    summary_view = pd.DataFrame(
        {
            "品类": summary["category"],
            "销售额": summary["销售额"].map(money),
            "毛利": summary["毛利"].map(money),
            "订单量": summary["订单量"].map(lambda v: f"{v:,.0f}"),
            "新客数": summary["新客数"].map(lambda v: f"{v:,.0f}"),
            "客单价": summary["客单价"].map(lambda v: f"¥{v:,.1f}"),
            "毛利率": summary["毛利率"].map(lambda v: f"{v:.1f}%"),
        }
    )
    st.table(summary_view.set_index("品类"))

    st.write("")
    st.markdown('<div class="panel-title">明细记录</div>', unsafe_allow_html=True)
    detail = view[["date", "region", "category", "channel", "orders", "revenue", "cost", "profit", "new_customers"]]
    detail = detail.rename(
        columns={
            "date": "日期", "region": "大区", "category": "品类", "channel": "渠道",
            "orders": "订单量", "revenue": "销售额", "cost": "成本", "profit": "毛利", "new_customers": "新客数",
        }
    )
    detail = detail.sort_values("日期", ascending=False).reset_index(drop=True)
    preview = detail.head(PREVIEW_ROWS).copy()
    preview["日期"] = preview["日期"].dt.strftime("%Y-%m-%d")
    for col in ("销售额", "成本", "毛利"):
        preview[col] = preview[col].map(lambda v: f"¥{v:,.2f}")
    st.caption(f"按日期倒序预览前 {min(PREVIEW_ROWS, len(detail)):,} 条，共 {len(detail):,} 条；完整数据请用下方按钮导出。")
    st.table(preview)

    st.download_button(
        "⬇️ 下载当前筛选数据（CSV）",
        data=detail.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"dashboard_export_{start}_{end}.csv",
        mime="text/csv",
    )

st.markdown(
    '<div class="foot">本看板为演示用示例数据（脚本随机生成，非真实经营数据）。'
    "指标口径与筛选条件实时联动，可用于替换为自己的业务数据。</div>",
    unsafe_allow_html=True,
)