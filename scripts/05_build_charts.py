"""Build the project charts, each as a static PNG and an interactive HTML page.

Run:  python scripts/05_build_charts.py   (after scripts 01-03)

Output
------
  outputs/charts/png/<name>.png    matplotlib, for the README and slides
  outputs/charts/html/<name>.html  plotly, interactive (hover for details)

Charts
------
  01_lt2_mw_by_technology        LT2 Window 1 contract capacity by technology
  02_lt2e1_project_prices        LT2e-1 contract price per project ($/MWh)
  03_storage_capacity_prices     battery storage prices: E-LT1 vs LT1 vs LT2c-1
  04_aeso_monthly_price          Alberta monthly average pool price, 2023-2026
  05_aeso_price_extremes         Alberta hours at $0 and above $500 per year
  06_aeso_hour_of_day            Alberta average price by hour of day, per year

Design rules used (so the charts are consistent and honest)
----------------------------------------------------------
- Titles state the takeaway, and every number in a title is computed from the data.
- One colour per technology, the same in every chart (Solar, Wind, Battery Storage).
  Years use one blue from light (2023) to dark (2026), because years are ordered.
  Colours: the reference palette of the dataviz guidelines (colour-blind-safe order).
- Bars start at zero; one y-axis per chart; light solid gridlines; text in grey/black
  (never in the series colour); units on every axis; a source line on every chart.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # draw to files only, no window
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
from matplotlib.ticker import StrMethodFormatter  # noqa: E402

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
PNG_DIR = PROJECT_ROOT / "outputs" / "charts" / "png"
HTML_DIR = PROJECT_ROOT / "outputs" / "charts" / "html"

TIMEZONE = "America/Edmonton"

# ---------------------------------------------------------------------------
# Colours and text styles
# ---------------------------------------------------------------------------
TECH_COLOURS = {  # categorical slots 1-3, always in this order
    "Solar": "#257de0",  # blue
    "Wind": "#f47230",  # orange
    "Battery Storage": "#00b894",  # aqua
}
YEAR_COLOURS = {  # one hue, light -> dark (ordinal ramp, steps 250/400/550/700)
    2023: "#84b9f3",
    2024: "#338ced",
    2025: "#1b64be",
    2026: "#0e3d7e",
}
SERIES_1 = "#257de0"  # blue
SERIES_2 = "#f47230"  # orange
INK = "#191919"  # main text
INK_SECONDARY = "#666666"  # axis labels, subtitles, notes
GRID = "#e7e7e7"  # gridlines (hairline)
AXIS = "#c2c2c2"  # baseline / axis line
FONTS = ["Segoe UI", "DejaVu Sans"]  # system sans (Windows), with a fallback
FONT_CSS = 'system-ui, -apple-system, "Segoe UI", sans-serif'

SOURCE_IESO = "Source: IESO LT2, LT1 and E-LT1 RFP results (ieso.ca)."
SOURCE_AESO = "Source: AESO ETS Historical Pool Price report (aeso.ca), Alberta local time."

plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.sans-serif": FONTS,
        "font.size": 10,
        "text.color": INK,
        "axes.labelcolor": INK_SECONDARY,
        "xtick.color": INK_SECONDARY,
        "ytick.color": INK_SECONDARY,
        "axes.edgecolor": AXIS,
        "axes.linewidth": 0.8,
        "text.parse_math": False,  # "$80 to $90" is money, not a maths formula
    }
)


# ---------------------------------------------------------------------------
# Shared helpers: matplotlib (PNG)
# ---------------------------------------------------------------------------
def new_figure(title: str, subtitle: str, source: str, height: float = 5.6, value_axis="y"):
    """Figure with a left-aligned title, subtitle and source line."""
    fig, ax = plt.subplots(figsize=(10, height), dpi=150)
    fig.subplots_adjust(left=0.08, right=0.97, top=1 - 1.05 / height, bottom=0.62 / height + 0.06)
    fig.text(0.02, 1 - 0.3 / height, title, fontsize=13.5, fontweight="bold", va="top")
    fig.text(0.02, 1 - 0.62 / height, subtitle, fontsize=9.5, color=INK_SECONDARY, va="top")
    fig.text(0.02, 0.02, source, fontsize=8, color=INK_SECONDARY, va="bottom")
    style_axes(ax, value_axis)
    return fig, ax


def style_axes(ax, value_axis: str) -> None:
    """Quiet axes: no box, light solid gridlines behind the data.

    value_axis: "y" for column/line charts, "x" for horizontal bar charts.
    """
    for side in ["top", "right", "left"]:
        ax.spines[side].set_visible(False)
    ax.grid(axis=value_axis, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)
    # Thousands separators on the value axis: 1,000 not 1000
    axis = ax.yaxis if value_axis == "y" else ax.xaxis
    axis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))


def money(value: float, decimals: int = 0) -> str:
    return f"${value:,.{decimals}f}"


def save_png(fig, name: str) -> None:
    PNG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(PNG_DIR / f"{name}.png", facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------------------
# Shared helpers: plotly (HTML)
# ---------------------------------------------------------------------------
def style_plotly(fig, title: str, subtitle: str, source: str, x_title: str, y_title: str):
    """Same look as the PNGs: white background, light gridlines, title + subtitle."""
    fig.update_layout(
        title={
            "text": f"<b>{title}</b><br><span style='font-size:13px;color:{INK_SECONDARY}'>"
            f"{subtitle}</span>",
            "x": 0.01,
            "xanchor": "left",
        },
        font={"family": FONT_CSS, "size": 13, "color": INK},
        plot_bgcolor="white",
        paper_bgcolor="white",
        margin={"l": 70, "r": 30, "t": 110, "b": 90},
        hoverlabel={"bgcolor": "white", "font": {"family": FONT_CSS, "color": INK}},
        legend={"orientation": "h", "x": 0, "y": 1.02, "yanchor": "bottom"},
        barcornerradius=4,  # 4px rounded data-end (the baseline end stays square)
        bargap=0.35,
    )
    fig.add_annotation(
        text=source,
        xref="paper",
        yref="paper",
        x=0,
        y=-0.16,
        showarrow=False,
        xanchor="left",
        font={"size": 11, "color": INK_SECONDARY},
    )
    axis_style = {"gridcolor": GRID, "linecolor": AXIS, "tickfont": {"color": INK_SECONDARY}}
    fig.update_xaxes(title=x_title, **axis_style)
    fig.update_yaxes(title=y_title, **axis_style)
    return fig


def save_html(fig, name: str) -> None:
    """Small HTML file; plotly.js is loaded from the plotly CDN (needs internet)."""
    HTML_DIR.mkdir(parents=True, exist_ok=True)
    # div_id: a fixed ID instead of plotly's random one, so rebuilding unchanged
    # data gives an identical file (no false "modified" files in git).
    html = fig.to_html(include_plotlyjs="cdn", full_html=True, div_id=name)
    # newline="\n": same bytes on Windows, Mac and Linux (Windows would write \r\n).
    (HTML_DIR / f"{name}.html").write_text(html, encoding="utf-8", newline="\n")


def weighted_average(df: pd.DataFrame, weight: str) -> float:
    """IESO's method: price weighted by MWh (energy) or contract MW (capacity)."""
    priced = df.dropna(subset=["price"])
    return (priced["price"] * priced[weight]).sum() / priced[weight].sum()


# ---------------------------------------------------------------------------
# Chart 1: LT2 contract capacity by technology
# ---------------------------------------------------------------------------
def chart_lt2_mw_by_technology(lt2: pd.DataFrame) -> None:
    name = "01_lt2_mw_by_technology"
    data = (
        lt2.groupby("technology")
        .agg(
            mw=("contract_capacity_mw", "sum"),
            projects=("project_name", "size"),
            stream=("stream", "first"),
        )
        .sort_values("mw")  # largest at the top of a horizontal bar chart
    )
    total = data["mw"].sum()
    largest = data["mw"].idxmax()
    title = (
        f"{largest} is the largest share of LT2 Window 1: "
        f"{data.loc[largest, 'mw']:,.0f} of {total:,.0f} MW ({data.loc[largest, 'mw'] / total:.0%})"
    )
    subtitle = (
        "Contract capacity of all selected projects: LT2e-1 energy stream (Apr 2026) and "
        "LT2c-1 capacity stream (Jul 2026).\nIncludes Gichigami Wind (200 MW), selected in "
        "April 2026 but absent from the May 2026 price table."
    )
    labels = [
        f"{tech}\n{row.projects} projects, {row.stream.lower()} stream"
        for tech, row in data.iterrows()
    ]
    colours = [TECH_COLOURS[tech] for tech in data.index]

    # PNG
    fig, ax = new_figure(title, subtitle, SOURCE_IESO, height=4.6, value_axis="x")
    fig.subplots_adjust(left=0.24, top=0.74)
    ax.barh(labels, data["mw"], color=colours, height=0.42)
    for i, mw in enumerate(data["mw"]):
        ax.text(mw + total * 0.01, i, f"{mw:,.1f} MW", va="center", fontsize=10)
    ax.set_xlabel("Contract capacity (MW)")
    ax.set_xlim(0, data["mw"].max() * 1.15)
    save_png(fig, name)

    # HTML
    fig = go.Figure(
        go.Bar(
            x=data["mw"],
            y=[label.replace("\n", "<br>") for label in labels],
            orientation="h",
            marker_color=colours,
            text=[f"{mw:,.1f} MW" for mw in data["mw"]],
            textposition="outside",
            customdata=data[["projects"]],
            hovertemplate="%{y}<br><b>%{x:,.1f} MW</b><extra></extra>",
        )
    )
    style_plotly(
        fig, title, subtitle.replace("\n", "<br>"), SOURCE_IESO, "Contract capacity (MW)", ""
    )
    fig.update_layout(margin={"t": 130})
    save_html(fig, name)


# ---------------------------------------------------------------------------
# Chart 2: LT2e-1 contract price per project
# ---------------------------------------------------------------------------
def chart_lt2e1_project_prices(lt2: pd.DataFrame) -> None:
    name = "02_lt2e1_project_prices"
    energy = lt2[lt2["procurement"] == "LT2e-1"]
    priced = energy.dropna(subset=["price"]).sort_values("price", ascending=False)
    average = weighted_average(priced, "expected_annual_production_mwh")
    unpriced = energy.loc[energy["price"].isna(), "project_name"].tolist()

    title = (
        f"LT2e-1 contract prices range from {money(priced['price'].min(), 2)} "
        f"to {money(priced['price'].max(), 2)}/MWh"
    )
    subtitle = (
        f"{len(priced)} projects in IESO's May 2026 price table, lowest price at the top. "
        f"Weighted average {money(average, 2)}/MWh (by expected MWh, IESO's method)."
    )
    if unpriced:
        subtitle += f"\nNo published price: {', '.join(unpriced)}."
    colours = [TECH_COLOURS[tech] for tech in priced["technology"]]

    # PNG
    fig, ax = new_figure(title, subtitle, SOURCE_IESO, height=6.6, value_axis="x")
    fig.subplots_adjust(left=0.27, top=0.78)
    ax.barh(priced["project_name"], priced["price"], color=colours, height=0.6)
    for i, price in enumerate(priced["price"]):
        ax.text(price + 0.8, i, money(price, 2), va="center", fontsize=9)
    ax.axvline(average, color=INK_SECONDARY, linewidth=1.2)
    ax.text(
        average,
        len(priced) - 0.35,
        f" Weighted average {money(average, 2)}",
        color=INK_SECONDARY,
        fontsize=9,
        va="bottom",
    )
    ax.set_xlabel("Contract price ($/MWh)")
    ax.set_xlim(0, priced["price"].max() * 1.12)
    ax.set_ylim(-0.6, len(priced) + 0.3)
    # Legend above the plot (one square per technology shown), clear of the bars
    handles = [Patch(color=TECH_COLOURS[t], label=t) for t in priced["technology"].unique()]
    ax.legend(
        handles=handles,
        loc="lower left",
        bbox_to_anchor=(0, 1.0),
        ncol=len(handles),
        frameon=False,
        borderaxespad=0.2,
    )
    save_png(fig, name)

    # HTML: one trace per technology, so the legend can toggle them
    fig = go.Figure()
    for tech in priced["technology"].unique():
        rows = priced[priced["technology"] == tech]
        fig.add_bar(
            x=rows["price"],
            y=rows["project_name"],
            orientation="h",
            name=tech,
            marker_color=TECH_COLOURS[tech],
            customdata=rows[
                ["contract_capacity_mw", "expected_annual_production_mwh", "proponent"]
            ],
            hovertemplate=(
                "<b>%{y}</b><br>Price: $%{x:,.2f}/MWh<br>Capacity: %{customdata[0]:,.1f} MW"
                "<br>Expected production: %{customdata[1]:,.0f} MWh/yr"
                "<br>Proponent: %{customdata[2]}<extra></extra>"
            ),
        )
    fig.add_vline(x=average, line_color=INK_SECONDARY, line_width=1.5)
    fig.add_annotation(
        x=average,
        y=1.0,
        yref="paper",
        text=f"Weighted average {money(average, 2)}",
        showarrow=False,
        xanchor="left",
        yanchor="bottom",
        font={"color": INK_SECONDARY},
    )
    style_plotly(
        fig, title, subtitle.replace("\n", "<br>"), SOURCE_IESO, "Contract price ($/MWh)", ""
    )
    fig.update_yaxes(categoryorder="array", categoryarray=priced["project_name"][::-1].tolist())
    fig.update_layout(
        height=620, margin={"t": 140, "l": 230}, legend={"y": -0.12, "yanchor": "top"}
    )
    save_html(fig, name)


# ---------------------------------------------------------------------------
# Chart 3: battery storage capacity prices across procurements
# ---------------------------------------------------------------------------
def chart_storage_capacity_prices(lt2: pd.DataFrame, earlier: pd.DataFrame) -> None:
    name = "03_storage_capacity_prices"
    groups = [
        ("E-LT1", "E-LT1\n(results Sep 2023)", earlier),
        ("LT1", "LT1\n(results table, Apr 2026 version)", earlier),
        ("LT2c-1", "LT2c-1\n(results Jul 2026)", lt2),
    ]
    rows = []
    for procurement, label, df in groups:
        storage = df[(df["procurement"] == procurement) & (df["technology"] == "Battery Storage")]
        rows.append(
            {
                "procurement": procurement,
                "label": label,
                "price": weighted_average(storage, "contract_capacity_mw"),
                "mw": storage["contract_capacity_mw"].sum(),
                "projects": len(storage),
            }
        )
    data = pd.DataFrame(rows)
    prices = data["price"].tolist()
    always_lower = all(later < earlier for earlier, later in zip(prices, prices[1:], strict=False))
    trend = "fell in each procurement" if always_lower else "changed"
    title = (
        f"Battery storage capacity prices {trend}: "
        f"{money(prices[0])} to {money(prices[-1])} per MW-business day"
    )
    subtitle = (
        "Contract-MW-weighted average price of selected battery storage projects. Each RFP "
        "has its own contract and rules,\nso compare with care. Units: $/MW-business day "
        "(not comparable with $/MWh energy prices)."
    )
    colour = TECH_COLOURS["Battery Storage"]

    # PNG
    fig, ax = new_figure(title, subtitle, SOURCE_IESO, height=5.2)
    fig.subplots_adjust(top=0.76, bottom=0.2)
    ax.bar(data["label"], data["price"], color=colour, width=0.32)
    for i, row in data.iterrows():
        ax.text(i, row.price + 12, money(row.price, 2), ha="center", fontsize=10)
    ax.set_ylabel("$/MW-business day")
    ax.set_ylim(0, max(prices) * 1.15)
    save_png(fig, name)

    # HTML
    fig = go.Figure(
        go.Bar(
            x=[label.replace("\n", "<br>") for label in data["label"]],
            y=data["price"],
            marker_color=colour,
            text=[money(p, 2) for p in data["price"]],
            textposition="outside",
            customdata=data[["projects", "mw"]],
            hovertemplate=(
                "%{x}<br><b>$%{y:,.2f}/MW-business day</b><br>%{customdata[0]} projects, "
                "%{customdata[1]:,.1f} MW<extra></extra>"
            ),
        )
    )
    style_plotly(fig, title, subtitle.replace("\n", "<br>"), SOURCE_IESO, "", "$/MW-business day")
    fig.update_layout(margin={"t": 130})
    save_html(fig, name)


# ---------------------------------------------------------------------------
# Chart 4: AESO monthly average pool price
# ---------------------------------------------------------------------------
def year_label(year: int, annual: pd.DataFrame) -> str:
    is_full = bool(annual.loc[year, "is_full_year"])
    return str(year) if is_full else f"{year} (Jan–Nov)"


def chart_aeso_monthly_price(monthly: pd.DataFrame, annual: pd.DataFrame) -> None:
    name = "04_aeso_monthly_price"
    monthly = monthly.assign(month_start=pd.to_datetime(monthly["month_start"]))
    first_year, last_year = annual.index.min(), annual.index.max()
    first_avg = annual.loc[first_year, "avg_price_cad_mwh"]
    last_avg = annual.loc[last_year, "avg_price_cad_mwh"]
    verb = "fell" if last_avg < first_avg else "rose"
    title = (
        f"Alberta's average pool price {verb} from {money(first_avg, 2)}/MWh in {first_year} "
        f"to {money(last_avg, 2)}/MWh in {year_label(last_year, annual)}"
    )
    subtitle = (
        "Monthly average of hourly pool prices (blue line); grey segments show each "
        "calendar-year average, labelled along the bottom."
    )
    peak = monthly.loc[monthly["avg_price_cad_mwh"].idxmax()]

    # PNG
    fig, ax = new_figure(title, subtitle, SOURCE_AESO)
    ax.plot(monthly["month_start"], monthly["avg_price_cad_mwh"], color=SERIES_1, linewidth=2)
    for year, row in annual.iterrows():
        months = monthly[monthly["year"] == year]["month_start"]
        start, end = months.min(), months.max() + pd.offsets.MonthEnd(0)
        ax.hlines(row.avg_price_cad_mwh, start, end, color=INK_SECONDARY, linewidth=1.2)
        # Label in the empty band above the x-axis, centred under the year's segment
        ax.text(
            start + (end - start) / 2,
            4,
            f"{year_label(year, annual)} average: {money(row.avg_price_cad_mwh, 2)}",
            fontsize=8.5,
            color=INK_SECONDARY,
            ha="center",
            va="bottom",
        )
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.set_xlim(
        monthly["month_start"].min() - pd.Timedelta(days=20),
        monthly["month_start"].max() + pd.Timedelta(days=40),
    )
    ax.plot(
        peak["month_start"],
        peak["avg_price_cad_mwh"],
        "o",
        color=SERIES_1,
        markersize=6,
        markeredgecolor="white",
        markeredgewidth=1.5,
    )
    ax.annotate(
        f"Highest month: {pd.Timestamp(peak['month_start']):%b %Y}, "
        f"{money(peak['avg_price_cad_mwh'], 2)}",
        (peak["month_start"], peak["avg_price_cad_mwh"]),
        xytext=(10, -4),
        textcoords="offset points",
        fontsize=9,
        va="top",
    )
    ax.set_ylabel("Average pool price ($/MWh)")
    ax.set_ylim(0, monthly["avg_price_cad_mwh"].max() * 1.12)
    save_png(fig, name)

    # HTML
    fig = go.Figure()
    fig.add_scatter(
        x=monthly["month_start"],
        y=monthly["avg_price_cad_mwh"],
        mode="lines",
        name="Monthly average",
        line={"color": SERIES_1, "width": 2},
        customdata=monthly[["hours_above_500", "hours_at_or_below_0", "max_price_cad_mwh"]],
        hovertemplate=(
            "<b>%{x|%b %Y}</b><br>Average: $%{y:,.2f}/MWh<br>Hours above $500: "
            "%{customdata[0]}<br>Hours at $0: %{customdata[1]}<br>Highest hour: "
            "$%{customdata[2]:,.2f}<extra></extra>"
        ),
    )
    for year, row in annual.iterrows():
        months = monthly[monthly["year"] == year]["month_start"]
        end = months.max() + pd.offsets.MonthEnd(0)
        fig.add_scatter(
            x=[months.min(), end],
            y=[row.avg_price_cad_mwh] * 2,
            mode="lines",
            line={"color": INK_SECONDARY, "width": 1.5},
            name=f"{year_label(year, annual)} average",
            showlegend=False,
            hovertemplate=f"{year_label(year, annual)} average: "
            f"{money(row.avg_price_cad_mwh, 2)}/MWh<extra></extra>",
        )
    style_plotly(fig, title, subtitle, SOURCE_AESO, "", "Average pool price ($/MWh)")
    fig.update_layout(hovermode="closest", showlegend=False)
    fig.update_yaxes(rangemode="tozero")
    save_html(fig, name)


# ---------------------------------------------------------------------------
# Chart 5: AESO price extremes per year
# ---------------------------------------------------------------------------
def chart_aeso_price_extremes(annual: pd.DataFrame) -> None:
    name = "05_aeso_price_extremes"
    years = annual.index.tolist()
    labels = [year_label(y, annual).replace(" (", "\n(") for y in years]
    zero, high = annual["hours_at_or_below_0"], annual["hours_above_500"]
    first, last = years[0], years[-1]
    title = (
        f"Hours at $0 rose from {zero[first]:,} ({first}) to {zero[last]:,} ({last}); "
        f"hours above $500 fell from {high[first]:,} to {high[last]:,}"
    )
    subtitle = (
        "Hours per calendar year with a pool price at or below $0/MWh (the price floor) and "
        f"above $500/MWh.\n{last} covers January to November only."
    )
    series = [
        ("Hours at or below $0/MWh", zero, SERIES_1),
        ("Hours above $500/MWh", high, SERIES_2),
    ]

    # PNG: grouped columns
    fig, ax = new_figure(title, subtitle, SOURCE_AESO)
    fig.subplots_adjust(top=0.79, bottom=0.17)
    width = 0.3
    for i, (label, values, colour) in enumerate(series):
        positions = [x + (i - 0.5) * (width + 0.02) for x in range(len(years))]
        ax.bar(positions, values, width=width, color=colour, label=label)
        for x, value in zip(positions, values, strict=True):
            ax.text(x, value + 12, f"{value:,}", ha="center", fontsize=9)
    ax.set_xticks(range(len(years)), labels)
    ax.set_ylabel("Hours per year")
    ax.set_ylim(0, max(zero.max(), high.max()) * 1.15)
    ax.legend(loc="upper left", frameon=False)
    save_png(fig, name)

    # HTML
    fig = go.Figure()
    for label, values, colour in series:
        fig.add_bar(
            x=[lbl.replace("\n", " ") for lbl in labels],
            y=values,
            name=label,
            marker_color=colour,
            text=[f"{v:,}" for v in values],
            textposition="outside",
            hovertemplate="%{x}<br>" + label + ": <b>%{y:,}</b><extra></extra>",
        )
    style_plotly(fig, title, subtitle.replace("\n", "<br>"), SOURCE_AESO, "", "Hours per year")
    fig.update_layout(barmode="group", bargroupgap=0.06, margin={"t": 140})
    save_html(fig, name)


# ---------------------------------------------------------------------------
# Chart 6: AESO average price by hour of day
# ---------------------------------------------------------------------------
def chart_aeso_hour_of_day(hourly: pd.DataFrame, annual: pd.DataFrame) -> None:
    name = "06_aeso_hour_of_day"
    local = pd.to_datetime(hourly["datetime"], utc=True).dt.tz_convert(TIMEZONE)
    # Table: one row per hour of day (0-23), one column per year, cells = average price
    profile = hourly.assign(year=local.dt.year, hour=local.dt.hour).pivot_table(
        index="hour", columns="year", values="pool_price_cad_mwh", aggfunc="mean"
    )
    peak_hours = sorted(set(profile.idxmax()))
    low_hours = sorted(set(profile.idxmin()))
    peak_text = (
        f"{peak_hours[0]:02d}:00–{peak_hours[-1]:02d}:00"
        if len(peak_hours) > 1
        else f"{peak_hours[0]:02d}:00"
    )
    title = f"Every year, prices peak in the evening (hours starting {peak_text})"
    if len(low_hours) == 1:
        title += f" and are lowest at {low_hours[0]:02d}:00"
    subtitle = (
        "Average pool price by hour of day (hour beginning, Alberta local time), one line per "
        f"year. {year_label(profile.columns[-1], annual)}."
    )
    hour_labels = [f"{h:02d}:00" for h in profile.index]

    # PNG
    fig, ax = new_figure(title, subtitle, SOURCE_AESO)
    for year in profile.columns:
        ax.plot(
            profile.index,
            profile[year],
            color=YEAR_COLOURS[year],
            linewidth=2,
            label=year_label(year, annual),
            solid_capstyle="round",
        )
    ax.set_xticks(range(0, 24, 2), hour_labels[::2])
    ax.set_xlim(-0.3, 23.3)
    ax.set_xlabel("Hour of day (hour beginning)")
    ax.set_ylabel("Average pool price ($/MWh)")
    ax.set_ylim(0, profile.max().max() * 1.1)
    ax.legend(loc="upper left", frameon=False)
    save_png(fig, name)

    # HTML
    fig = go.Figure()
    for year in profile.columns:
        fig.add_scatter(
            x=hour_labels,
            y=profile[year],
            mode="lines",
            name=year_label(year, annual),
            line={"color": YEAR_COLOURS[year], "width": 2},
            hovertemplate=f"{year_label(year, annual)}: " + "$%{y:,.2f}/MWh<extra></extra>",
        )
    style_plotly(
        fig,
        title,
        subtitle,
        SOURCE_AESO,
        "Hour of day (hour beginning)",
        "Average pool price ($/MWh)",
    )
    fig.update_layout(hovermode="x unified")
    fig.update_yaxes(rangemode="tozero")
    save_html(fig, name)


def main() -> None:
    lt2 = pd.read_csv(PROCESSED_DIR / "ieso_lt2_projects.csv")
    earlier = pd.read_csv(PROCESSED_DIR / "ieso_lt1_elt1_projects.csv")
    monthly = pd.read_csv(PROCESSED_DIR / "aeso_pool_price_monthly.csv")
    annual = pd.read_csv(PROCESSED_DIR / "aeso_pool_price_annual.csv").set_index("year")
    hourly = pd.read_csv(PROCESSED_DIR / "aeso_pool_price_hourly.csv")

    chart_lt2_mw_by_technology(lt2)
    chart_lt2e1_project_prices(lt2)
    chart_storage_capacity_prices(lt2, earlier)
    chart_aeso_monthly_price(monthly, annual)
    chart_aeso_price_extremes(annual)
    chart_aeso_hour_of_day(hourly, annual)

    for path in sorted(PNG_DIR.glob("*.png")) + sorted(HTML_DIR.glob("*.html")):
        print(f"Saved {path.relative_to(PROJECT_ROOT)} ({path.stat().st_size / 1024:,.0f} KB)")


if __name__ == "__main__":
    main()
