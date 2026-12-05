
import streamlit as st
import altair as alt
import pandas as pd


# =========================================================
# CHART CONFIGURATION
# =========================================================

COLORS = {
    "green": "#22C993",
    "red": "#FF5C75",
    "orange": "#FFAA45",
    "blue": "#3985FF",
    "purple": "#7857FF",
}


def configure_chart(chart, height=280):
    return (
        chart.properties(
            height=height,
            background="#171B29"
        )
        .configure_view(stroke="#30364D")
        .configure_axis(
            labelColor="#A5ADC0",
            titleColor="#B6BDCE",
            gridColor="#30364D",
            domainColor="#454C62",
            tickColor="#454C62",
            labelFontSize=11,
            titleFontSize=12,
        )
        .configure_legend(
            labelColor="#B6BDCE",
            titleColor="#F5F6FA",
        )
        .configure_title(color="#F5F6FA")
        .configure(background="#171B29")
    )


# =========================================================
# DONUT CHART
# =========================================================

def show_donut_chart(
    data,
    category,
    value,
    color_domain,
    color_range,
    height=280,
):
    if data.empty:
        st.info("No chart data available.")
        return

    chart_data = data.copy()

    chart_data[value] = pd.to_numeric(
        chart_data[value],
        errors="coerce"
    )

    chart_data = chart_data.dropna(subset=[value])
    chart_data = chart_data[chart_data[value] > 0]

    if chart_data.empty:
        st.info("No positive values available for this chart.")
        return

    chart = (
        alt.Chart(chart_data)
        .mark_arc(
            innerRadius=70,
            outerRadius=110,
            cornerRadius=5,
            padAngle=0.025,
        )
        .encode(
            theta=alt.Theta(f"{value}:Q", stack=True),
            color=alt.Color(
                f"{category}:N",
                scale=alt.Scale(
                    domain=color_domain,
                    range=color_range,
                ),
                legend=alt.Legend(
                    orient="bottom",
                    title=None,
                ),
            ),
            tooltip=[
                alt.Tooltip(f"{category}:N", title="Category"),
                alt.Tooltip(f"{value}:Q", title="Count"),
            ],
            order=alt.Order(f"{value}:Q", sort="descending"),
        )
    )

    st.altair_chart(
        configure_chart(chart, height),
        width="stretch",
    )


# =========================================================
# GAUGE CHART
# =========================================================

def show_gauge_chart(value, label, color):
    if value is None or pd.isna(value):
        st.metric(label, "—")
        return

    value = max(0, min(float(value), 100))

    gauge_data = pd.DataFrame({
        "segment": ["Score", "Remaining"],
        "amount": [value, 100 - value],
    })

    ring = (
        alt.Chart(gauge_data)
        .mark_arc(
            innerRadius=66,
            outerRadius=86,
            cornerRadius=8,
            padAngle=0.025,
        )
        .encode(
            theta=alt.Theta("amount:Q", stack=True),
            color=alt.Color(
                "segment:N",
                scale=alt.Scale(
                    domain=["Score", "Remaining"],
                    range=[color, "#30364D"],
                ),
                legend=None,
            ),
            order=alt.Order("amount:Q", sort="descending"),
        )
    )

    centre_value = (
        alt.Chart(
            pd.DataFrame({"text": [f"{value:.1f}%"]})
        )
        .mark_text(
            color="#FFFFFF",
            fontSize=22,
            fontWeight="bold",
            dy=-5,
        )
        .encode(text="text:N")
    )

    centre_label = (
        alt.Chart(
            pd.DataFrame({"text": [label]})
        )
        .mark_text(
            color="#A5ADC0",
            fontSize=11,
            dy=19,
        )
        .encode(text="text:N")
    )

    chart = alt.layer(
        ring,
        centre_value,
        centre_label,
    ).properties(
        height=210,
        background="#171B29",
    ).configure_view(
        strokeOpacity=0,
    )

    st.altair_chart(chart, width="stretch")


# =========================================================
# STATUS CHART
# =========================================================

def show_status_chart(data):
    if data.empty:
        st.info("No test results available.")
        return

    show_donut_chart(
        data.copy(),
        "status",
        "count",
        ["PASSED", "FAILED", "OTHER"],
        [
            COLORS["green"],
            COLORS["red"],
            COLORS["orange"],
        ],
    )


# =========================================================
# PERCENTAGE BAR CHART
# =========================================================

def show_percentage_chart(data, category, value, title):
    if data.empty:
        st.info("No chart data available.")
        return

    chart = (
        alt.Chart(data)
        .mark_bar(
            cornerRadiusTopRight=7,
            cornerRadiusBottomRight=7,
        )
        .encode(
            y=alt.Y(
                f"{category}:N",
                sort="-x",
                title=None,
            ),
            x=alt.X(
                f"{value}:Q",
                title=title,
                scale=alt.Scale(domain=[0, 100]),
            ),
            color=alt.Color(
                f"{value}:Q",
                scale=alt.Scale(
                    domain=[0, 100],
                    range=["#FFAA45", "#22C993"],
                ),
                legend=None,
            ),
            tooltip=[
                alt.Tooltip(f"{category}:N"),
                alt.Tooltip(f"{value}:Q", format=".2f"),
            ],
        )
    )

    st.altair_chart(
        configure_chart(chart),
        width="stretch",
    )


# =========================================================
# HISTORY CHART
# =========================================================

def show_history_chart(data, value, title, color):
    """Historical run comparison using bars."""

    if data.empty:
        st.info("No historical run data available.")
        return

    plot_data = data.copy()

    plot_data["run_label"] = (
        plot_data["run_id"].fillna("Legacy Run").astype(str)
    )

    chart = (
        alt.Chart(plot_data)
        .mark_bar(
            cornerRadiusTopRight=7,
            color=color,
        )
        .encode(
            x=alt.X(
                "run_label:N",
                sort=None,
                title="Test Run",
                axis=alt.Axis(labelAngle=-35),
            ),
            y=alt.Y(
                f"{value}:Q",
                title=title,
            ),
            tooltip=[
                alt.Tooltip("run_label:N", title="Run ID"),
                alt.Tooltip(f"{value}:Q", title=title),
            ],
        )
    )

    st.altair_chart(
        configure_chart(chart, 300),
        width="stretch",
    )


# =========================================================
# QUALITY CHART
# =========================================================

def show_quality_chart(metrics):
    if metrics.empty:
        st.info("No quality metrics available.")
        return

    show_donut_chart(
        metrics,
        "Metric",
        "Score",
        ["Accuracy", "Relevance", "Safety", "Similarity"],
        [
            COLORS["blue"],
            COLORS["purple"],
            COLORS["green"],
            COLORS["orange"],
        ],
        height=300,
    )
