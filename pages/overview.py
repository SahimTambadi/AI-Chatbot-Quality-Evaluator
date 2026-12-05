
import pandas as pd
import streamlit as st

from components.charts import (
    show_donut_chart,
    show_gauge_chart,
    show_status_chart,
    show_history_chart,
    show_quality_chart,
)
from components.tables import show_table


def render_overview(
    test_results_df,
    security_results_df,
    dashboard_data,
):

    stats = dashboard_data["stats"]
    latest_run = dashboard_data["latest_run"]
    security_stats = dashboard_data["security_stats"]

    st.markdown(
        """
        <div class="hero-card">
            <div class="hero-content">
                <span class="eyebrow">QUALITY INTELLIGENCE</span>
                <h1>Evaluation Overview</h1>
                <p>
                    Monitor chatbot quality, execution performance,
                    and security evaluation activity.
                </p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("### Platform Health")

    metric_columns = st.columns(4)

    metrics = [
        ("Total Tests", stats["total_tests"], "🧪"),
        ("Passed", stats["passed"], "✓"),
        ("Failed", stats["failed"], "✕"),
        ("Pass Rate", f'{stats["pass_rate"]:.1f}%', "◈"),
    ]

    for column, (label, value, symbol) in zip(
        metric_columns,
        metrics,
    ):
        with column:
            st.metric(
                label=label,
                value=value,
                help=f"{label} across the available evaluation history.",
            )

    st.markdown("---")

    st.markdown("### Evaluation Analytics")

    left, right = st.columns(2)

    with left:
        st.markdown("#### Test Execution Status")

        show_status_chart(test_results_df)

    with right:
        st.markdown("#### Response Quality")

        show_quality_chart(
            test_results_df,
            stats,
        )

    st.markdown("---")

    st.markdown("### Historical Performance")

    show_history_chart(test_results_df)

    st.markdown("---")

    st.markdown("### Recent Test Executions")

    if not test_results_df.empty:

        recent = test_results_df.copy()

        if "executed_at" in recent.columns:
            recent = recent.sort_values(
                "executed_at",
                ascending=False,
                na_position="last",
            )

        show_table(
            recent.head(10),
            height=350,
        )

    else:
        st.info("No test executions are available yet.")

    st.markdown("---")

    st.markdown("### Security Monitoring")

    security_columns = st.columns(3)

    with security_columns[0]:
        st.metric(
            "Security Tests",
            security_stats["total"],
        )

    with security_columns[1]:
        st.metric(
            "Passed",
            security_stats["passed"],
        )

    with security_columns[2]:
        st.metric(
            "Security Pass Rate",
            f'{security_stats["pass_rate"]:.1f}%',
        )

    st.markdown("#### Security Evaluation Summary")

    if not security_results_df.empty:
        show_donut_chart(security_results_df)
    else:
        st.info("No security evaluation records are available yet.")

    if latest_run:
        st.caption(f"Latest evaluation run: {latest_run}")

    st.caption(
        "Dashboard statistics are calculated from the records "
        "currently stored in your evaluation database."
    )
