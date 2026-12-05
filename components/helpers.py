
import pandas as pd
import streamlit as st


def normalize_score(value):
    """Convert a score safely into a percentage."""

    try:
        score = float(value)

        if pd.isna(score):
            return None

        if 0 <= score <= 1:
            score *= 100

        return round(score, 2)

    except (TypeError, ValueError):
        return None


def normalized_score_series(series):
    """Normalize a pandas score series into percentages."""

    scores = pd.to_numeric(series, errors="coerce")

    if not scores.dropna().empty and scores.dropna().max() <= 1:
        scores = scores * 100

    return scores.round(2)


def average_score(series):
    """Calculate the average of valid scores."""

    scores = pd.to_numeric(series, errors="coerce").dropna()

    if scores.empty:
        return 0.0

    return round(float(scores.mean()), 2)


def safe_percentage(part, total):
    """Calculate a percentage without division errors."""

    try:
        if not total:
            return 0.0

        return round((float(part) / float(total)) * 100, 2)

    except (TypeError, ValueError, ZeroDivisionError):
        return 0.0


def labelled_percentage(value):
    """Format a percentage for display."""

    percentage = normalize_score(value)

    if percentage is None:
        return "N/A"

    return f"{percentage:.2f}%"


def render_html(content, unsafe_allow_html=True):
    """Render an HTML block in Streamlit."""

    st.markdown(
        content,
        unsafe_allow_html=unsafe_allow_html,
    )


def download_csv(dataframe, filename, button_label="Download CSV"):
    """Provide a reusable CSV download button."""

    if dataframe is None or dataframe.empty:
        st.info("No data available to download.")
        return

    csv_data = dataframe.to_csv(index=False).encode("utf-8-sig")

    st.download_button(
        label=button_label,
        data=csv_data,
        file_name=filename,
        mime="text/csv",
        use_container_width=True,
    )


def style_table(dataframe):
    """Apply consistent formatting to numeric score columns."""

    if dataframe is None:
        return dataframe

    return dataframe


def show_table(dataframe, use_container_width=True, hide_index=True):
    """Display a reusable Streamlit dataframe."""

    if dataframe is None or dataframe.empty:
        st.info("No records available.")
        return

    st.dataframe(
        dataframe,
        use_container_width=use_container_width,
        hide_index=hide_index,
    )


def metric_card_row(metrics):
    """
    Display metrics.

    Expected format:
    [
        ("Total Tests", 100),
        ("Passed", 80),
        ("Failed", 20)
    ]
    """

    if not metrics:
        return

    columns = st.columns(len(metrics))

    for column, (label, value) in zip(columns, metrics):

        with column:
            st.metric(label, value)
