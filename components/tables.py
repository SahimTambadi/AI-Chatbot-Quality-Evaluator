
import streamlit as st
import pandas as pd


def style_table(df):
    return (
        df.style
        .format(precision=2)
        .set_properties(**{
            "background-color": "#171B29",
            "color": "#E5E7EB",
            "border-color": "#30364D",
        })
    )


def show_table(df, height=400):
    if df is None or df.empty:
        st.info("No data available.")
        return

    st.dataframe(
        style_table(df),
        use_container_width=True,
        height=height,
        hide_index=True,
    )


def download_csv(
    df,
    filename="evaluation_results.csv",
    label="Download CSV",
):
    if df is None or df.empty:
        st.info("No data available to download.")
        return

    csv = df.to_csv(index=False).encode("utf-8")

    st.download_button(
        label=label,
        data=csv,
        file_name=filename,
        mime="text/csv",
        use_container_width=True,
    )
