
import streamlit as st
import pandas as pd


def normalize_score(value):
    try:
        value = float(value)
        if 0 <= value <= 1:
            return value * 100
        return value
    except (TypeError, ValueError):
        return 0.0


def normalized_score_series(series):
    return series.apply(normalize_score)


def average_score(series):
    if series is None or series.empty:
        return 0.0

    return round(normalized_score_series(series).mean(), 2)


def safe_percentage(value, total):
    if not total:
        return 0.0

    return round((value / total) * 100, 2)


def labelled_percentage(value, labels=None):
    try:
        if isinstance(value, pd.Series):
            if value.empty:
                return 0.0

            normalized = (
                value.astype(str)
                .str.strip()
                .str.upper()
            )

            if labels:
                target_labels = [
                    str(label).strip().upper()
                    for label in labels
                ]

                percentage = (
                    normalized.isin(target_labels).sum()
                    / len(normalized)
                ) * 100

                return round(percentage, 2)

            return 0.0

        return normalize_score(value)

    except (TypeError, ValueError):
        return 0.0


def metric_card_row(metrics):
    columns = st.columns(len(metrics))

    for column, metric in zip(columns, metrics):
        with column:
            if isinstance(metric, dict):
                label = metric["label"]
                value = metric["value"]
                delta = metric.get("delta")
            else:
                label, value = metric[0], metric[1]
                delta = metric[2] if len(metric) > 2 else None

            st.metric(label=label, value=value, delta=delta)