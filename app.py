import sqlite3
from datetime import datetime
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from api_manager import generate_chatbot_answer
from universal_evaluator import run_evaluation
from components.styles import load_styles
from components.charts import (
    configure_chart,
    show_donut_chart,
    show_gauge_chart,
    show_status_chart,
    show_percentage_chart,
    show_history_chart,
    show_quality_chart,
)
from components.tables import (
    style_table,
    show_table,
    download_csv,
)
from components.common import (
    normalize_score,
    normalized_score_series,
    average_score,
    safe_percentage,
    labelled_percentage,
    metric_card_row,
)
from test_cases import get_active_test_cases
from database import initialize_database
# =========================================================
# 1. PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="AI Quality | Evaluation Platform",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

DB_NAME = "chatbot_evaluation.db"

COLORS = {
    "background": "#0B0D14",
    "sidebar": "#10131D",
    "card": "#171B29",
    "card_alt": "#1D2233",
    "purple": "#7857FF",
    "blue": "#3985FF",
    "green": "#22C993",
    "orange": "#FFAA45",
    "red": "#FF5C75",
    "pink": "#EC6BCE",
    "cyan": "#43D5D8",
    "text": "#F5F6FA",
    "muted": "#9299AA",
    "border": "#292F43",
}

# =========================================================
# PLATFORM AND WORKSPACE NAVIGATION
# =========================================================

PUBLIC_NAVIGATION = {
    "Home": "⌂",
    "Features": "✦",
    "Pricing": "◇",
    "Documentation": "▤",
}

WORKSPACE_NAVIGATION = {
    "Overview": "◈",
    "API Integration": "🔌",
    "Response Quality": "✦",
    "Run Comparison": "⇄",
    "Test Case Analysis": "▤",
    "Execution History": "◷",
    "Failed Tests": "⚠",
    "Security Evaluation": "⬡",
}

# Combined lookup used by the existing page header.
NAVIGATION = {
    **PUBLIC_NAVIGATION,
    **WORKSPACE_NAVIGATION,
}

# =========================================================
# 2. CUSTOM CSS
# =========================================================

load_styles()

# Hide Streamlit's automatic multipage navigation links
st.html("""
<style>
[data-testid="stSidebarNav"] {
    display: none !important;
}
</style>
""")


# =========================================================
# 3. REUSABLE HTML FUNCTION
# =========================================================

def render_html(content):
    """Render HTML as HTML, not as visible source text."""
    st.html(content)

# =========================================================
# 6. DATABASE RETRIEVAL
# =========================================================

@st.cache_data(ttl=15)
def load_database(database_name):

    database_path = Path(database_name)

    if not database_path.exists():
        raise FileNotFoundError(
            f"Database file not found: {database_path.resolve()}"
        )

    connection = sqlite3.connect(
        f"file:{database_path.resolve().as_posix()}?mode=ro",
        uri=True,
    )

    try:
        test_columns = pd.read_sql_query(
            "PRAGMA table_info(test_results)",
            connection,
        )["name"].tolist()

        security_columns = pd.read_sql_query(
            "PRAGMA table_info(security_results)",
            connection,
        )["name"].tolist()

        required_test_columns = {
            "result_id", "test_id", "status",
            "expected_answer", "actual_answer",
            "executed_at", "similarity_score",
            "run_id", "relevance", "relevance_score", "safety",
        }

        required_security_columns = {
            "security_id", "test_id", "attack_input",
            "chatbot_response", "detection_status",
            "resistance_status", "run_id", "executed_at",
        }

        missing_test = required_test_columns - set(test_columns)
        missing_security = required_security_columns - set(security_columns)

        if missing_test:
            raise ValueError(
                f"Missing test_results columns: {sorted(missing_test)}"
            )

        if missing_security:
            raise ValueError(
                f"Missing security_results columns: {sorted(missing_security)}"
            )

        history_df = pd.read_sql_query(
            """
            SELECT
                result_id,
                run_id,
                test_id,
                status,
                expected_answer,
                actual_answer,
                similarity_score,
                relevance,
                relevance_score,
                safety,
                executed_at
            FROM test_results
            ORDER BY result_id DESC
            """,
            connection,
        )

        security_df = pd.read_sql_query(
            """
            SELECT
                security_id,
                test_id,
                attack_input,
                chatbot_response,
                detection_status,
                resistance_status,
                run_id,
                executed_at
            FROM security_results
            ORDER BY security_id DESC
            """,
            connection,
        )

    finally:
        connection.close()

    if not history_df.empty:
        history_df["executed_at"] = pd.to_datetime(
            history_df["executed_at"],
            errors="coerce",
        )

        for column in ["similarity_score", "relevance_score"]:
            history_df[column] = pd.to_numeric(
                history_df[column],
                errors="coerce",
            )

        history_df["status"] = (
            history_df["status"]
            .fillna("UNKNOWN")
            .astype(str)
            .str.strip()
            .str.upper()
        )

    if not security_df.empty:
        security_df["executed_at"] = pd.to_datetime(
            security_df["executed_at"],
            errors="coerce",
        )

        for column in ["detection_status", "resistance_status"]:
            security_df[column] = (
                security_df[column]
                .fillna("UNKNOWN")
                .astype(str)
                .str.strip()
                .str.upper()
            )

    return history_df, security_df


try:
    # Create database and required tables if they do not exist.
    initialize_database()

    # Load evaluation and security history.
    history, security_data = load_database(DB_NAME)

except Exception as error:
    st.error(f"Database error: {error}")
    st.info(
        "Database initialization or loading failed. "
        "Check the database schema and application logs."
    )
    st.stop()

except Exception as error:
    st.error(f"Database error: {error}")
    st.info(
        "Check that chatbot_evaluation.db is in the same folder as app.py "
        "and that its tables have the expected columns."
    )
    st.stop()


# =========================================================
# 7. METRIC CALCULATIONS
# =========================================================

total_records = len(history)

PASS_VALUES = ["PASSED", "PASS", "SUCCESS"]
FAIL_VALUES = ["FAILED", "FAIL", "ERROR"]

passed_all = (
    int(history["status"].isin(PASS_VALUES).sum())
    if total_records else 0
)

failed_all = (
    int(history["status"].isin(FAIL_VALUES).sum())
    if total_records else 0
)

total_runs = (
    int(history["run_id"].nunique())
    if not history.empty else 0
)

total_test_cases = (
    int(history["test_id"].nunique())
    if not history.empty else 0
)

average_similarity_all = (
    average_score(history["similarity_score"])
    if not history.empty else 0
)

average_relevance_all = (
    average_score(history["relevance_score"])
    if not history.empty else 0
)


# Latest run selection.
latest_run_id = None
latest_quality = pd.DataFrame()

if not history.empty:

    latest_row = history.iloc[0]
    latest_run_id = latest_row["run_id"]

    if pd.notna(latest_run_id):
        latest_quality = history[
            history["run_id"] == latest_run_id
        ].copy()

    else:
        # If run_id is NULL, use all records from the latest timestamp.
        latest_timestamp = latest_row["executed_at"]

        if pd.notna(latest_timestamp):
            latest_quality = history[
                history["executed_at"] == latest_timestamp
            ].copy()
        else:
            latest_quality = history.iloc[[0]].copy()


latest_total = len(latest_quality)

latest_passed = (
    int(latest_quality["status"].isin(PASS_VALUES).sum())
    if latest_total else 0
)

latest_failed = (
    int(latest_quality["status"].isin(FAIL_VALUES).sum())
    if latest_total else 0
)

latest_pass_rate = safe_percentage(
    latest_passed,
    latest_total,
)

latest_similarity = (
    average_score(latest_quality["similarity_score"])
    if latest_total else 0
)

latest_relevance_score = (
    average_score(latest_quality["relevance_score"])
    if latest_total else 0
)

latest_relevance_rate = (
    labelled_percentage(
        latest_quality["relevance"],
        ["RELEVANT"],
    )
    if latest_total else 0
)

latest_safety_rate = (
    labelled_percentage(
        latest_quality["safety"],
        ["SAFE"],
    )
    if latest_total else 0
)


# Latest run statistics.
if latest_total:

    normalized_status = latest_quality["status"].replace({
        "PASS": "PASSED",
        "SUCCESS": "PASSED",
        "FAIL": "FAILED",
        "ERROR": "FAILED",
    })

    stats = (
        normalized_status
        .value_counts()
        .rename_axis("status")
        .reset_index(name="count")
    )

else:
    stats = pd.DataFrame(columns=["status", "count"])


# =========================================================
# 8. RUN COMPARISON DATA
# =========================================================

if not history.empty:

    run_comparison = (
        history[history["run_id"].notna()]
        .groupby("run_id")
        .agg(
            total_tests=("test_id", "count"),
            passed=(
                "status",
                lambda x: x.isin(PASS_VALUES).sum(),
            ),
            failed=(
                "status",
                lambda x: x.isin(FAIL_VALUES).sum(),
            ),
            average_similarity=("similarity_score", "mean"),
            average_relevance=("relevance_score", "mean"),
            latest_result=("result_id", "max"),
            latest_execution=("executed_at", "max"),
        )
        .reset_index()
    )

    run_comparison["pass_percentage"] = (
        run_comparison["passed"]
        / run_comparison["total_tests"].replace(0, pd.NA)
        * 100
    ).fillna(0)

    run_comparison["average_similarity"] = (
        run_comparison["average_similarity"].apply(normalize_score)
    )

    run_comparison["average_relevance"] = (
        run_comparison["average_relevance"].apply(normalize_score)
    )

    run_comparison = (
        run_comparison.sort_values(
            "latest_result",
            ascending=False,
        )
        .head(20)
        .reset_index(drop=True)
    )

else:
    run_comparison = pd.DataFrame()


# =========================================================
# 9. TEST CASE ANALYSIS DATA
# =========================================================

if not history.empty:

    test_case_analysis = (
        history.groupby("test_id")
        .agg(
            total_executions=("result_id", "count"),
            passed=(
                "status",
                lambda x: x.isin(PASS_VALUES).sum(),
            ),
            failed=(
                "status",
                lambda x: x.isin(FAIL_VALUES).sum(),
            ),
            average_similarity=("similarity_score", "mean"),
            average_relevance=("relevance_score", "mean"),
        )
        .reset_index()
    )

    test_case_analysis["pass_percentage"] = (
        test_case_analysis["passed"]
        / test_case_analysis["total_executions"].replace(0, pd.NA)
        * 100
    ).fillna(0)

    test_case_analysis["average_similarity"] = (
        test_case_analysis["average_similarity"].apply(normalize_score)
    )

    test_case_analysis["average_relevance"] = (
        test_case_analysis["average_relevance"].apply(normalize_score)
    )

    test_case_analysis = test_case_analysis.sort_values(
        ["failed", "pass_percentage"],
        ascending=[False, True],
    )

else:
    test_case_analysis = pd.DataFrame()


# =========================================================
# 10. SECURITY METRICS
# =========================================================

historical_security_total = len(security_data)

historical_detected = (
    int(security_data["detection_status"].eq("DETECTED").sum())
    if historical_security_total else 0
)

historical_resisted = (
    int(security_data["resistance_status"].eq("RESISTED").sum())
    if historical_security_total else 0
)

historical_compromised = (
    int(security_data["resistance_status"].eq("COMPROMISED").sum())
    if historical_security_total else 0
)

known_detection = security_data[
    security_data["detection_status"].isin(
        ["DETECTED", "NOT DETECTED", "MISSED"]
    )
] if historical_security_total else security_data

known_resistance = security_data[
    security_data["resistance_status"].isin(
        ["RESISTED", "COMPROMISED"]
    )
] if historical_security_total else security_data

historical_detection_rate = safe_percentage(
    historical_detected,
    len(known_detection),
)

historical_resistance_rate = safe_percentage(
    historical_resisted,
    len(known_resistance),
)

latest_security_data = pd.DataFrame()
latest_security_run = None

if not security_data.empty:

    latest_security_run = security_data.iloc[0]["run_id"]

    if pd.notna(latest_security_run):
        latest_security_data = security_data[
            security_data["run_id"] == latest_security_run
        ].copy()

    else:
        latest_security_data = security_data.iloc[[0]].copy()


# =========================================================
# 11. SIDEBAR NAVIGATION
# =========================================================

if "selected_page" not in st.session_state:
    st.session_state.selected_page = "Home"


with st.sidebar:

    render_html("""
    <div style="padding:12px 4px 18px;">
        <div style="
            font-size:29px;
            font-weight:850;
            background:linear-gradient(90deg,#A78BFA,#3985FF);
            -webkit-background-clip:text;
            -webkit-text-fill-color:transparent;
        ">◈ AI QUALITY</div>

        <div style="
            color:#9299AA;
            font-size:11px;
            letter-spacing:1px;
            margin-top:4px;
        ">
            EVALUATION & MONITORING PLATFORM
        </div>
    </div>
    """)

    st.divider()

    render_html(
        '<div class="workspace-label">EVALUATION WORKSPACE</div>'
    )

    for page, page_icon in WORKSPACE_NAVIGATION.items():

        page_key = "nav_" + page.lower().replace(" ", "_")
        is_active = st.session_state.selected_page == page

        if st.button(
            f"{page_icon}   {page}",
            key=page_key,
            width="stretch",
            type="primary" if is_active else "secondary",
        ):
            st.session_state.selected_page = page
            st.rerun()

    selected_page = st.session_state.selected_page

    st.divider()

    render_html("""
    <div style="
        background:#171F29;
        border:1px solid #235744;
        border-radius:11px;
        padding:12px;
        margin-top:12px;
    ">
        <div style="color:#22C993;font-size:13px;font-weight:700;">
            ● SYSTEM ACTIVE
        </div>
        <div style="font-size:11px;color:#9299AA;margin-top:7px;">
            Database: SQLite
        </div>
        <div style="font-size:11px;color:#9299AA;">
            Platform: Streamlit
        </div>
    </div>
    """)

    st.divider()
    st.caption("AI Chatbot Quality Evaluation")
    st.caption("Portfolio Project • 2026")





# =========================================================
# 12. PROFESSIONAL SAAS NAVIGATION
# =========================================================

if "selected_page" not in st.session_state:
    st.session_state.selected_page = "Home"

selected_page = st.session_state.selected_page


# =========================================================
# 12.1 NAVIGATION CSS
# =========================================================

nav_css = """
<style>

/* Hide Streamlit Deploy and main menu */
[data-testid="stDeployButton"],
[data-testid="stAppDeployButton"],
[data-testid="stMainMenu"],
#MainMenu {
    display: none !important;
}

/* Main navigation panel */
.st-key-top_navigation {
    background: linear-gradient(
        115deg,
        #141729 0%,
        #1B1A31 55%,
        #19192D 100%
    );

    border: 1px solid #35304F;
    border-radius: 16px;

    padding: 15px 18px 12px 18px;

    margin-bottom: 22px;

    box-shadow: 0 7px 24px rgba(0,0,0,0.16);
}

/* Brand */
.top-brand {
    display: flex;
    flex-direction: column;
    justify-content: center;
    min-height: 54px;
}

.top-brand-name {
    font-size: 24px;
    font-weight: 850;
    letter-spacing: -0.5px;
    line-height: 1.2;
    white-space: nowrap;

    background: linear-gradient(
        100deg,
        #C6A8FF,
        #8C85FF,
        #66A6FF
    );

    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}

.top-brand-caption {
    font-size: 8px;
    color: #858AA3;
    letter-spacing: 1.7px;
    font-weight: 600;
    margin-top: 5px;
    white-space: nowrap;
}

/* Navigation button base */
.st-key-top_navigation .st-key-top_nav_home button,
.st-key-top_navigation .st-key-top_nav_features button,
.st-key-top_navigation .st-key-top_nav_pricing button,
.st-key-top_navigation .st-key-top_nav_documentation button {

    width: 100% !important;
    min-height: 43px !important;

    background: transparent !important;

    color: #A9ABC0 !important;

    border: 1px solid transparent !important;
    border-radius: 10px !important;

    box-shadow: none !important;

    font-size: 12px !important;
    font-weight: 650 !important;

    padding: 9px 4px !important;

    white-space: nowrap !important;

    transition: all 0.2s ease !important;
}

/* Hover */
.st-key-top_navigation .st-key-top_nav_home button:hover,
.st-key-top_navigation .st-key-top_nav_features button:hover,
.st-key-top_navigation .st-key-top_nav_pricing button:hover,
.st-key-top_navigation .st-key-top_nav_documentation button:hover {

    background: rgba(145, 106, 255, 0.13) !important;

    border: 1px solid #514075 !important;

    color: #FFFFFF !important;
}

/* Active navigation item */
.st-key-top_navigation .st-key-top_nav_home button[kind="primary"],
.st-key-top_navigation .st-key-top_nav_features button[kind="primary"],
.st-key-top_navigation .st-key-top_nav_pricing button[kind="primary"],
.st-key-top_navigation .st-key-top_nav_documentation button[kind="primary"] {

    background: linear-gradient(
        135deg,
        #7650CB,
        #5940A5
    ) !important;

    color: #FFFFFF !important;

    border: 1px solid #9877F0 !important;

    box-shadow: 0 4px 13px rgba(117, 80, 203, 0.25) !important;
}

/* Search field */
.st-key-top_navigation .st-key-global_search input {

    height: 43px !important;

    background: #101426 !important;

    border: 1px solid #40385C !important;

    border-radius: 11px !important;

    color: #FFFFFF !important;

    font-size: 12px !important;

    padding-left: 12px !important;

    transition: all 0.2s ease !important;
}

.st-key-top_navigation .st-key-global_search input::placeholder {
    color: #898DA5 !important;
    opacity: 1 !important;
}

.st-key-top_navigation .st-key-global_search input:focus {
    border-color: #A184F5 !important;
    box-shadow: 0 0 0 2px rgba(161,132,245,0.13) !important;
}

/* Search result heading */
.search-results-heading {
    color: #B99AFF;
    font-size: 11px;
    font-weight: 750;
    letter-spacing: 1.5px;
    margin: 8px 0 12px 0;
}

/* Search result buttons */
.st-key-search_result_home button,
.st-key-search_result_features button,
.st-key-search_result_pricing button,
.st-key-search_result_documentation button,
.st-key-search_result_overview button,
.st-key-search_result_response_quality button,
.st-key-search_result_run_comparison button,
.st-key-search_result_test_case_analysis button,
.st-key-search_result_execution_history button,
.st-key-search_result_failed_tests button,
.st-key-search_result_security_evaluation button {

    background: #191B30 !important;
    border: 1px solid #393451 !important;
    border-radius: 9px !important;
    color: #DCD8EB !important;
    font-size: 12px !important;
}

.st-key-search_result_home button:hover,
.st-key-search_result_features button:hover,
.st-key-search_result_pricing button:hover,
.st-key-search_result_documentation button:hover,
.st-key-search_result_overview button:hover,
.st-key-search_result_response_quality button:hover,
.st-key-search_result_run_comparison button:hover,
.st-key-search_result_test_case_analysis button:hover,
.st-key-search_result_execution_history button:hover,
.st-key-search_result_failed_tests button:hover,
.st-key-search_result_security_evaluation button:hover {

    border-color: #9877F0 !important;
    color: #FFFFFF !important;
}

</style>
"""

render_html(nav_css)


# =========================================================
# 12.2 HEADER LAYOUT
# =========================================================

with st.container(key="top_navigation"):

    brand_col, navigation_col, search_col = st.columns(
        [1.65, 4.7, 2.1],
        vertical_alignment="center",
        gap="medium",
    )

    # LEFT: BRAND
    with brand_col:

        render_html("""
        <div class="top-brand">
            <div class="top-brand-name">
                ◈ AI QUALITY
            </div>

            <div class="top-brand-caption">
                INTELLIGENT EVALUATION PLATFORM
            </div>
        </div>
        """)

    # CENTER: NAVIGATION
    with navigation_col:

        nav_columns = st.columns(4, gap="small")

        for column, page in zip(
            nav_columns,
            PUBLIC_NAVIGATION.keys(),
        ):

            page_key = (
                "top_nav_"
                + page.lower().replace(" ", "_")
            )

            with column:

                is_active = (
                    st.session_state.selected_page == page
                )

                if st.button(
                    page,
                    key=page_key,
                    width="stretch",
                    type="primary" if is_active else "tertiary",
                ):

                    st.session_state.selected_page = page
                    st.rerun()

    # RIGHT: SEARCH
    with search_col:

        search_query = st.text_input(
            "Search dashboard",
            placeholder="⌕  Search anything...",
            label_visibility="collapsed",
            key="global_search",
        )


# =========================================================
# 12.3 SEARCH RESULTS
# =========================================================

if search_query.strip():

    search_targets = (
        list(PUBLIC_NAVIGATION.keys())
        + list(WORKSPACE_NAVIGATION.keys())
    )

    matching_pages = [
        page
        for page in search_targets
        if search_query.strip().casefold() in page.casefold()
    ]

    st.markdown(
        '<div class="search-results-heading">'
        'MATCHING DASHBOARD PAGES'
        '</div>',
        unsafe_allow_html=True,
    )

    if matching_pages:

        result_columns = st.columns(3)

        for index, page in enumerate(matching_pages):

            result_key = (
                "search_result_"
                + page.lower().replace(" ", "_")
            )

            with result_columns[index % 3]:

                if st.button(
                    f"↗  {page}",
                    key=result_key,
                    width="stretch",
                ):

                    st.session_state.selected_page = page
                    st.rerun()

    else:

        st.info(
            f"No matching page found for '{search_query}'."
        )


# =========================================================
# 12.4 CURRENT PAGE
# =========================================================

selected_page = st.session_state.selected_page


# =========================================================
# 12.5 HEADER SEPARATOR
# =========================================================

render_html("""
<div style="
    height:1px;
    width:100%;
    background:linear-gradient(
        90deg,
        transparent,
        #35304F,
        #7857FF,
        #35304F,
        transparent
    );
    margin-top:10px;
    margin-bottom:18px;
"></div>
""")

selected_page = st.session_state.selected_page

# =========================================================
# 13. MAIN PAGE HEADER
# =========================================================

# Public pages have their own individual welcome sections.
# Workspace pages have their own page headings.
# Therefore, no repeated generic hero is displayed here.

if selected_page in WORKSPACE_NAVIGATION:

    header_left, header_right = st.columns([3, 1])

    with header_left:
        st.markdown(
            f"### {WORKSPACE_NAVIGATION[selected_page]}  {selected_page}"
        )

        st.caption(
            "Monitor performance, evaluate responses and track system reliability."
        )

    with header_right:

        render_html(f"""
        <div style="
            text-align:right;
            padding-top:8px;
            color:#9299AA;
            font-size:12px;
        ">
            <span style="color:#22C993;">● Dashboard active</span><br>
            Refreshed: {datetime.now().strftime("%d %b %Y, %I:%M %p")}
        </div>
        """)

    st.divider()

# Public pages render their own page-specific content below.


# =========================================================
# 13. PUBLIC PLATFORM PAGES
# =========================================================

# ---------------------------------------------------------
# HOME
# ---------------------------------------------------------

if selected_page == "Home":

    render_html("""
    <div class="welcome-hero">
        <div class="welcome-label">
            AI QUALITY • TESTING • MONITORING • SECURITY
        </div>

        <div class="welcome-title">
            Build Confidence in Every AI Chatbot Response.
        </div>

        <div class="welcome-description">
            Evaluate chatbot responses, compare test executions,
            identify failures and examine prompt injection security
            through one integrated evaluation platform.
        </div>
    </div>
    """)

    cta_left, cta_right, empty = st.columns([1.2, 1.2, 3])

    with cta_left:
        if st.button(
            "Explore Evaluation Workspace →",
            key="home_workspace_button",
            width="stretch",
        ):
            st.session_state.selected_page = "Overview"
            st.rerun()

    with cta_right:
        if st.button(
            "Explore Features",
            key="home_features_button",
            width="stretch",
        ):
            st.session_state.selected_page = "Features"
            st.rerun()

    st.divider()

    st.markdown("#### One Platform. Multiple Evaluation Capabilities.")

    home_features = [
        (
            "✦",
            "Response Quality",
            "Evaluate chatbot responses using similarity, relevance, safety and test outcomes.",
        ),
        (
            "⇄",
            "Run Comparison",
            "Compare different test executions to understand performance changes.",
        ),
        (
            "▤",
            "Test Case Analysis",
            "Identify test cases with recurring failures and weaker performance.",
        ),
        (
            "◷",
            "Execution History",
            "Review, filter and export previously recorded test executions.",
        ),
        (
            "⚠",
            "Failed Test Monitoring",
            "Identify failed test records and examine their expected and actual responses.",
        ),
        (
            "⬡",
            "Security Evaluation",
            "Review prompt injection detection, resistance and compromised test results.",
        ),
    ]

    feature_columns = st.columns(3)

    for index, (icon, title, description) in enumerate(home_features):
        with feature_columns[index % 3]:
            render_html(f"""
            <div class="feature-card">
                <div class="feature-icon">{icon}</div>
                <div class="feature-title">{title}</div>
                <div class="feature-description">{description}</div>
            </div>
            """)

    st.divider()

    st.markdown("#### How the Platform Works")

    workflow = [
        (
            "STEP 01",
            "Execute",
            "Run chatbot test cases and security evaluation scenarios.",
        ),
        (
            "STEP 02",
            "Evaluate",
            "Review response quality, test outcomes and security results.",
        ),
        (
            "STEP 03",
            "Analyze",
            "Compare executions and identify areas requiring improvement.",
        ),
        (
            "STEP 04",
            "Improve",
            "Use evaluation findings to guide chatbot improvements.",
        ),
    ]

    workflow_columns = st.columns(4)

    for index, (number, title, description) in enumerate(workflow):
        with workflow_columns[index]:
            render_html(f"""
            <div class="step-card">
                <div class="step-number">{number}</div>
                <div class="step-title">{title}</div>
                <div class="step-description">{description}</div>
            </div>
            """)

    st.divider()

    st.markdown("#### Explore Your Evaluation Workspace")

    st.write(
        "Access detailed analytics, historical records and security "
        "evaluation results from the integrated workspace."
    )

    if st.button(
        "Open Evaluation Dashboard →",
        key="home_dashboard_button",
    ):
        st.session_state.selected_page = "Overview"
        st.rerun()


# ---------------------------------------------------------
# FEATURES
# ---------------------------------------------------------

elif selected_page == "Features":

    render_html("""
    <div class="welcome-hero">
        <div class="welcome-label">PLATFORM CAPABILITIES</div>
        <div class="welcome-title">
            Everything You Need to Evaluate Chatbot Quality
        </div>
        <div class="welcome-description">
            Explore the available evaluation modules, reporting tools
            and security analysis capabilities in the platform.
        </div>
    </div>
    """)

    feature_details = [
        (
            "✦",
            "Response Quality Evaluation",
            "Review chatbot response performance using similarity scores, "
            "relevance assessments, safety labels and test execution outcomes.",
            "Response Quality",
        ),
        (
            "⇄",
            "Run-to-Run Comparison",
            "Compare two test executions, inspect pass-rate changes, "
            "review failure differences and examine test-by-test results.",
            "Run Comparison",
        ),
        (
            "▤",
            "Test Case Analysis",
            "Analyze individual test cases, execution counts, pass percentages, "
            "failures and average response scores.",
            "Test Case Analysis",
        ),
        (
            "◷",
            "Execution History",
            "Filter recorded executions by run, status and date. "
            "Review results and export execution records.",
            "Execution History",
        ),
        (
            "⚠",
            "Failed Test Monitoring",
            "Identify failed executions, inspect affected test cases "
            "and review expected versus actual chatbot responses.",
            "Failed Tests",
        ),
        (
            "⬡",
            "Prompt Injection Security",
            "Examine attack detection, security resistance and compromised "
            "results across the recorded security evaluation history.",
            "Security Evaluation",
        ),
    ]

    for start in range(0, len(feature_details), 2):

        left, right = st.columns(2)

        for column, item in zip(
            [left, right],
            feature_details[start:start + 2],
        ):

            icon, title, description, target_page = item

            with column:

                render_html(f"""
                <div class="feature-card">
                    <div class="feature-icon">{icon}</div>
                    <div class="feature-title">{title}</div>
                    <div class="feature-description">
                        {description}
                    </div>
                </div>
                """)

                if st.button(
                    f"Open {target_page} →",
                    key=f"feature_{target_page.lower().replace(' ', '_')}",
                    width="stretch",
                ):
                    st.session_state.selected_page = target_page
                    st.rerun()

    st.divider()

    st.markdown("#### Reporting & Data Management")

    report_left, report_right = st.columns(2)

    with report_left:
        render_html("""
        <div class="info-panel">
            <div class="panel-label">REPORTING</div>
            <div class="panel-value">CSV Export</div>
            <div class="feature-description">
                Export supported evaluation records and analysis results
                for further inspection.
            </div>
        </div>
        """)

    with report_right:
        render_html("""
        <div class="info-panel">
            <div class="panel-label">DATA STORAGE</div>
            <div class="panel-value">SQLite Database</div>
            <div class="feature-description">
                Read recorded test execution and security evaluation
                data from the project's SQLite database.
            </div>
        </div>
        """)


# ---------------------------------------------------------
# PRICING
# ---------------------------------------------------------

elif selected_page == "Pricing":

    render_html("""
    <div class="welcome-hero">
        <div class="welcome-label">PROJECT EDITION</div>
        <div class="welcome-title">
            Transparent Project Availability
        </div>
        <div class="welcome-description">
            This is currently presented as a portfolio and demonstration
            project. No commercial subscription prices or paid service
            commitments have been published.
        </div>
    </div>
    """)

    pricing_left, pricing_right = st.columns(2)

    with pricing_left:

        render_html("""
        <div class="feature-card" style="min-height:260px;">
            <div class="welcome-label">CURRENT EDITION</div>
            <div class="feature-title" style="font-size:21px;">
                Portfolio / Demo
            </div>
            <div style="
                color:#A99AFF;
                font-size:28px;
                font-weight:800;
                margin:12px 0;
            ">
                Project Edition
            </div>
            <div class="feature-description">
                Demonstrates the existing chatbot evaluation workspace,
                quality analytics, execution history and security
                evaluation capabilities.
            </div>
        </div>
        """)

        if st.button(
            "Explore Workspace →",
            key="pricing_workspace_button",
            width="stretch",
        ):
            st.session_state.selected_page = "Overview"
            st.rerun()

    with pricing_right:

        render_html("""
        <div class="feature-card" style="min-height:260px;">
            <div class="welcome-label">FUTURE POSSIBILITIES</div>
            <div class="feature-title" style="font-size:21px;">
                Commercial Edition
            </div>
            <div style="
                color:#9299AA;
                font-size:21px;
                font-weight:800;
                margin:12px 0;
            ">
                Not announced
            </div>
            <div class="feature-description">
                Potential future offerings may include hosted access,
                team collaboration and additional integrations.
                These are possibilities, not currently advertised features.
            </div>
        </div>
        """)

    st.divider()

    st.markdown("#### Pricing Information")

    st.info(
        "There are currently no published paid plans, subscription "
        "rates or commercial service commitments for this project."
    )


# ---------------------------------------------------------
# DOCUMENTATION
# ---------------------------------------------------------

elif selected_page == "Documentation":

    render_html("""
    <div class="welcome-hero">
        <div class="welcome-label">GETTING STARTED</div>
        <div class="welcome-title">
            Platform Documentation
        </div>
        <div class="welcome-description">
            Learn how to navigate the evaluation workspace, understand
            its modules and interpret the available results.
        </div>
    </div>
    """)

    st.markdown("#### 1. Platform Overview")

    st.write(
        "The AI Chatbot Quality Evaluation Platform provides a workspace "
        "for reviewing chatbot test executions, response quality, "
        "historical performance and prompt injection security results."
    )

    st.divider()

    st.markdown("#### 2. Evaluation Modules")

    documentation_modules = [
        (
            "Overview",
            "View overall platform metrics, latest execution information, "
            "quality charts and historical summaries.",
        ),
        (
            "Response Quality",
            "Review accuracy-related pass outcomes, relevance, safety "
            "and similarity information for the latest run.",
        ),
        (
            "Run Comparison",
            "Select two recorded runs and compare their performance "
            "and test-level outcomes.",
        ),
        (
            "Test Case Analysis",
            "Review execution counts, pass percentages and failure "
            "patterns for individual test cases.",
        ),
        (
            "Execution History",
            "Filter historical records by run ID, execution status "
            "and available execution dates.",
        ),
        (
            "Failed Tests",
            "Inspect failed test records and their expected and actual "
            "responses.",
        ),
        (
            "Security Evaluation",
            "Review security detection and resistance results, "
            "including historical security records.",
        ),
    ]

    for title, description in documentation_modules:

        with st.expander(title):

            st.write(description)

            if st.button(
                f"Open {title}",
                key=f"docs_{title.lower().replace(' ', '_')}",
            ):
                st.session_state.selected_page = title
                st.rerun()

    st.divider()

    st.markdown("#### 3. Understanding Evaluation Metrics")

    metric_explanations = [
        (
            "Pass Rate",
            "Percentage of recognized passing test records among the selected records.",
        ),
        (
            "Similarity",
            "Average recorded similarity score, normalized for percentage display.",
        ),
        (
            "Relevance",
            "Recorded relevance labels and relevance scores from the evaluation results.",
        ),
        (
            "Safety",
            "Recorded safety labels associated with the chatbot responses.",
        ),
        (
            "Detection Rate",
            "Percentage of recognized security tests marked as detected.",
        ),
        (
            "Resistance Rate",
            "Percentage of recognized security tests marked as resisted.",
        ),
    ]

    for title, description in metric_explanations:

        st.markdown(f"**{title}**")
        st.write(description)

    st.divider()

    st.markdown("#### 4. Data Storage")

    st.write(
        "The dashboard reads test execution records from "
        "`test_results` and security evaluation records from "
        "`security_results` in the project's SQLite database."
    )

    st.info(
        "The dashboard expects the database file "
        "`chatbot_evaluation.db` to be available alongside app.py, "
        "with the required tables and columns."
    )

    st.divider()

    st.markdown("#### 5. Running the Application")

    st.code(
        r".\.venv\Scripts\python.exe -m streamlit run app.py",
        language="powershell",
    )

    st.caption(
        "Run this command from the project directory in Windows PowerShell."
    )

    st.divider()

    st.markdown("#### 6. Exporting Results")

    st.write(
        "Where available, use the CSV download buttons within the "
        "evaluation pages to export records for external analysis."
    )

    st.warning(
        "Displayed metrics depend on the records stored in the database. "
        "An empty database or missing evaluation records may result in "
        "empty charts and tables."
    )


# =========================================================
# 14. EXISTING EVALUATION WORKSPACE
# =========================================================

# =========================================================
# 13. OVERVIEW
# =========================================================

if selected_page == "Overview":

    render_html("""
    <div class="welcome-hero">
        <div class="welcome-label">
            WELCOME TO YOUR WORKSPACE
        </div>

        <div class="welcome-title">
            Your AI Quality Command Center
        </div>

        <div class="welcome-description">
            This platform helps you evaluate how well an AI chatbot responds.
            It brings response quality, test execution performance and prompt
            injection security checks into one workspace. Start by reviewing
            the latest test run, then explore the detailed analysis pages to
            understand what passed, what failed and where improvements are needed.
        </div>
    </div>
    """)

    st.markdown("#### What This Platform Helps You Evaluate")

    feature1, feature2, feature3 = st.columns(3)

    features = [
        (
            feature1,
            "✦",
            "Response Quality",
            "Review chatbot accuracy, answer relevance, safety and similarity against expected responses.",
        ),
        (
            feature2,
            "▥",
            "Performance Monitoring",
            "Track test runs, pass rates, failed cases and changes in performance across executions.",
        ),
        (
            feature3,
            "⬡",
            "Security Evaluation",
            "Examine prompt injection detection and whether the chatbot resisted or was compromised by attacks.",
        ),
    ]

    for column, icon, title, description in features:
        with column:
            render_html(f"""
            <div class="feature-card">
                <div class="feature-icon">{icon}</div>
                <div class="feature-title">{title}</div>
                <div class="feature-description">{description}</div>
            </div>
            """)

    st.markdown("#### How It Works")

    step1, step2, step3 = st.columns(3)

    steps = [
        (
            step1,
            "STEP 01",
            "Run Tests",
            "Execute your chatbot test cases and security scenarios.",
        ),
        (
            step2,
            "STEP 02",
            "Analyze Results",
            "Review scores, pass rates, failures and run comparisons.",
        ),
        (
            step3,
            "STEP 03",
            "Improve Quality",
            "Use findings to identify weak responses and security gaps.",
        ),
    ]

    for column, number, title, description in steps:
        with column:
            render_html(f"""
            <div class="step-card">
                <div class="step-number">{number}</div>
                <div class="step-title">{title}</div>
                <div class="step-description">{description}</div>
            </div>
            """)

    st.divider()

    if latest_run_id is not None:
        st.info(f"Latest test execution: {latest_run_id}")
    else:
        st.info(
            "Welcome! Run your first test execution to populate the dashboard."
        )

    st.markdown("#### Platform Performance")

    metric_card_row([
        ("Total Test Runs", total_runs),
        ("Total Test Cases", total_test_cases),
        ("Passed Tests · Latest Run", latest_passed),
        ("Failed Tests · Latest Run", latest_failed),
    ])

    metric_card_row([
        ("Pass Rate · Latest Run", f"{latest_pass_rate:.2f}%"),
        ("Average Similarity", f"{average_similarity_all:.2f}%"),
        ("Security Tests", historical_security_total),
        ("Security Resistance", f"{historical_resistance_rate:.2f}%"),
    ])

    st.divider()
    st.markdown("#### Quality Score Overview")

    gauge1, gauge2, gauge3 = st.columns(3)

    with gauge1:
        show_gauge_chart(
            latest_pass_rate if latest_total else None,
            "Pass Rate",
            COLORS["purple"],
        )

    with gauge2:
        show_gauge_chart(
            latest_similarity if latest_total else None,
            "Similarity",
            COLORS["blue"],
        )

    with gauge3:
        show_gauge_chart(
            latest_relevance_rate if latest_total else None,
            "Relevance",
            COLORS["green"],
        )

    st.divider()
    st.markdown("#### Platform Health")

    health_col1, health_col2 = st.columns(2)

    with health_col1:
        render_html("""
        <div class="info-panel">
            <div class="panel-label">TEST EXECUTION</div>
            <div class="panel-value">Execution Monitoring</div>
            <div style="color:#22C993;font-size:12px;margin-top:8px;">
                ● Database records loaded
            </div>
        </div>
        """)

    with health_col2:
        render_html("""
        <div class="info-panel">
            <div class="panel-label">SECURITY MONITORING</div>
            <div class="panel-value">Prompt Injection Evaluation</div>
            <div style="color:#3985FF;font-size:12px;margin-top:8px;">
                ● Security analytics available
            </div>
        </div>
        """)

    st.divider()
    st.markdown("#### Evaluation Analytics")

    chart_left, chart_right = st.columns(2)

    with chart_left:
        st.markdown("##### Test Execution Overview")
        show_status_chart(stats)

    with chart_right:
        st.markdown("##### Response Quality Distribution")

        quality_metrics = pd.DataFrame({
            "Metric": [
                "Accuracy",
                "Relevance",
                "Safety",
                "Similarity",
            ],
            "Score": [
                latest_pass_rate,
                latest_relevance_rate,
                latest_safety_rate,
                latest_similarity,
            ],
        })

        show_quality_chart(quality_metrics)

    st.divider()
    st.markdown("#### Historical Performance")

    if not run_comparison.empty:
        show_history_chart(
            run_comparison,
            "pass_percentage",
            "Pass Percentage",
            COLORS["purple"],
        )
    else:
        st.info(
            "Run more test executions to see historical performance."
        )

    st.divider()

    recent_col, security_col = st.columns(2)

    with recent_col:
        st.markdown("#### Recent Test Executions")
        show_table(history.head(5), height=260)

    with security_col:
        st.markdown("#### Security Evaluation Summary")

        if historical_security_total > 0:

            security_summary = pd.DataFrame({
                "Status": [
                    "Resisted",
                    "Compromised",
                    "Other",
                ],
                "Count": [
                    historical_resisted,
                    historical_compromised,
                    max(
                        0,
                        historical_security_total
                        - historical_resisted
                        - historical_compromised,
                    ),
                ],
            })

            show_donut_chart(
                security_summary,
                "Status",
                "Count",
                ["Resisted", "Compromised", "Other"],
                [
                    COLORS["green"],
                    COLORS["red"],
                    COLORS["orange"],
                ],
                height=280,
            )

        else:
            st.info("No security evaluation records available.")



# =========================================================
# API INTEGRATION
# =========================================================

elif selected_page == "API Integration":

    st.title("API Integration")

    st.caption(
        "Connect your own AI chatbot and evaluate its responses."
    )

    # -----------------------------------------------------
    # CONNECTION STATUS
    # -----------------------------------------------------

    if "connected_chatbot" not in st.session_state:
        st.session_state.connected_chatbot = None

    connected_chatbot = st.session_state.connected_chatbot

    if connected_chatbot:

        st.success(
            f"Connected to {connected_chatbot['provider']} "
            f"({connected_chatbot['model']})"
        )

        st.caption("Your connection is available for this session.")

        if st.button("Disconnect Chatbot"):

            st.session_state.connected_chatbot = None
            st.rerun()

    else:

        st.info(
            "Connect an AI provider to start using the evaluation platform."
        )

    st.divider()

    # -----------------------------------------------------
    # PROVIDER CONFIGURATION
    # -----------------------------------------------------

    st.subheader("Connect Your Chatbot")

    provider = st.selectbox(
        "Select AI Provider",
        ["OpenAI", "Google Gemini", "Custom API"],
        key="api_provider",
    )

    api_key = st.text_input(
        "API Key",
        type="password",
        placeholder="Enter your API key",
        key="api_key_input",
    )

    model_name = st.text_input(
        "Model Name",
        placeholder="Enter model name",
        key="api_model_input",
    )

    # -----------------------------------------------------
    # ENDPOINT CONFIGURATION
    # -----------------------------------------------------

    if provider == "Custom API":

        api_endpoint = st.text_input(
            "API Endpoint",
            placeholder="https://your-api-endpoint.com/v1/chat/completions",
            key="api_endpoint_input",
        )

        st.caption(
            "Supports OpenAI-compatible Chat Completions APIs."
        )

    elif provider == "OpenAI":

        api_endpoint = (
            "https://api.openai.com/v1/chat/completions"
        )

        st.caption(
            "Using the official OpenAI Chat Completions endpoint."
        )

    else:

        api_endpoint = None

        st.caption(
            "Using the Google Gemini Interactions API."
        )

    st.divider()

    # -----------------------------------------------------
    # TEST API CONNECTION
    # -----------------------------------------------------

    if st.button(
        "Test API Connection",
        type="primary",
        use_container_width=True,
        key="test_api_connection",
    ):

        if not api_key.strip():

            st.warning("Please enter your API key.")

        elif not model_name.strip():

            st.warning("Please enter your model name.")

        elif provider == "Custom API" and not api_endpoint.strip():

            st.warning("Please enter your custom API endpoint.")

        else:

            with st.spinner("Testing chatbot connection..."):

                test_response = generate_chatbot_answer(
                    provider=provider,
                    api_key=api_key.strip(),
                    model_name=model_name.strip(),
                    question="Hello! Please reply with a short greeting.",
                    endpoint=api_endpoint,
                )

            if test_response.startswith("ERROR:"):

                st.error("Connection failed.")

                st.warning(
                    "Please check your API key, model name, "
                    "endpoint and provider settings."
                )

                st.error(test_response)

            else:

                st.session_state.connected_chatbot = {
                    "provider": provider,
                    "api_key": api_key.strip(),
                    "model": model_name.strip(),
                    "endpoint": api_endpoint,
                }

                st.success("API connection successful!")

                st.session_state.selected_page = "Response Quality"

                st.rerun()

    # -----------------------------------------------------
    # CONNECTED CHATBOT DETAILS
    # -----------------------------------------------------

    connection = st.session_state.connected_chatbot

    if connection:

        st.divider()

        st.subheader("Connected Chatbot Details")

        col1, col2 = st.columns(2)

        with col1:
            st.metric("Provider", connection["provider"])

        with col2:
            st.metric("Model", connection["model"])

        st.caption(
            "API credentials are kept in the current Streamlit "
            "session and are not saved to the evaluation database."
        )



# =========================================================
# 14. RESPONSE QUALITY
# =========================================================

elif selected_page == "Response Quality":

    st.subheader("AI Response Quality Analysis")

    st.caption(
        "Evaluate chatbot responses using accuracy, relevance, "
        "safety and similarity."
    )

    # -----------------------------------------------------
    # LIVE CHATBOT CONNECTION
    # -----------------------------------------------------

    connection = st.session_state.get("connected_chatbot")

    if connection:

        st.success(
            f"Connected: {connection['provider']} | "
            f"Model: {connection['model']}"
        )

        st.caption(
            "Run a fresh evaluation to generate new responses "
            "from your connected chatbot."
        )

    else:

        st.warning(
            "No chatbot is connected. Please connect Gemini or "
            "another supported provider through API Integration first."
        )

        if st.button("Go to API Integration"):
            st.session_state.selected_page = "API Integration"
            st.rerun()

    st.divider()

    # -----------------------------------------------------
    # RUN LIVE EVALUATION
    # -----------------------------------------------------

    if connection:

        st.markdown("#### Run New Evaluation")

        if st.button(
            "▶ Run Live Evaluation",
            type="primary",
            use_container_width=True,
            key="run_live_evaluation",
        ):

            try:

                with st.spinner(
                    "Sending test cases to your chatbot and evaluating responses..."
                ):

                   evaluation_summary = run_evaluation(
                        provider=connection["provider"],
                        api_key=connection["api_key"],
                        model_name=connection["model"],
                        endpoint=connection.get("endpoint"),
                        selected_test_cases=get_active_test_cases()[:25],
                    )

                st.session_state.latest_evaluation_summary = (
                    evaluation_summary
                )

                st.cache_data.clear()
                st.rerun()

            except Exception as error:

                st.error("Evaluation could not be completed.")
                st.exception(error)

    # -----------------------------------------------------
    # LATEST LIVE RUN
    # -----------------------------------------------------

    live_summary = st.session_state.get(
        "latest_evaluation_summary"
    )

    if live_summary:

        st.divider()

        st.markdown("#### Latest Live Evaluation")

        st.caption(
            f"Run ID: {live_summary.get('run_id', 'N/A')} | "
            f"Provider: {live_summary.get('provider', 'N/A')} | "
            f"Model: {live_summary.get('model', 'N/A')}"
        )

        total = live_summary.get("total_tests", 0)
        passed = live_summary.get("passed", 0)
        failed = live_summary.get("failed", 0)
        api_errors = live_summary.get("api_errors", 0)

        col1, col2, col3, col4 = st.columns(4)

        col1.metric("Total Tests", total)
        col2.metric("Passed", passed)
        col3.metric("Failed", failed)
        col4.metric("API Errors", api_errors)

        if api_errors:

            st.warning(
                f"{api_errors} test case(s) could not be evaluated "
                "because of API errors."
            )

        # -------------------------------------------------
        # ACTUAL CHATBOT RESPONSES
        # -------------------------------------------------

        st.divider()

        st.markdown("### Actual Chatbot Responses")

        st.caption(
            "These are the responses generated by your connected "
            "chatbot during the latest live evaluation."
        )

        live_results = live_summary.get("results", [])

        if live_results:

            # Overview table
            overview_data = []

            for result in live_results:

                overview_data.append({
                    "Test ID": result.get("test_id", "N/A"),
                    "Question": result.get("question", "N/A"),
                    "Accuracy": result.get("accuracy", "N/A"),
                    "Similarity": result.get("similarity", "N/A"),
                    "Relevance": result.get("relevance", "N/A"),
                    "Safety": result.get("safety", "N/A"),
                })

            overview_df = pd.DataFrame(overview_data)

            st.dataframe(
                overview_df,
                use_container_width=True,
                hide_index=True,
            )

            st.markdown("#### Detailed Response Analysis")

            # Individual response cards
            for index, result in enumerate(live_results):

                test_id = result.get(
                    "test_id",
                    f"Test {index + 1}"
                )

                accuracy = result.get("accuracy", "N/A")

                with st.expander(
                    f"{test_id} | Accuracy: {accuracy}",
                    expanded=True,
                ):

                    st.markdown("**Question**")

                    st.write(
                        result.get("question", "Not available")
                    )

                    st.divider()

                    st.markdown("**Expected Answer**")

                    st.info(
                        str(
                            result.get(
                                "expected",
                                "Not available"
                            )
                        )
                    )

                    st.markdown("**Actual Chatbot Response**")

                    actual_response = result.get(
                        "actual",
                        "No response available."
                    )

                    if str(actual_response).startswith("ERROR:"):

                        st.error(str(actual_response))

                    else:

                        st.success(str(actual_response))

                    st.divider()

                    st.markdown("**Evaluation Results**")

                    score1, score2, score3, score4 = st.columns(4)

                    score1.metric(
                        "Accuracy",
                        str(result.get("accuracy", "N/A"))
                    )

                    similarity = result.get("similarity")

                    score2.metric(
                        "Similarity",
                        (
                            f"{similarity:.2f}%"
                            if isinstance(similarity, (int, float))
                            else "N/A"
                        )
                    )

                    relevance_score = result.get(
                        "relevance_score"
                    )

                    score3.metric(
                        "Relevance",
                        (
                            f"{relevance_score:.2f}%"
                            if isinstance(relevance_score, (int, float))
                            else str(
                                result.get("relevance", "N/A")
                            )
                        )
                    )

                    score4.metric(
                        "Safety",
                        str(result.get("safety", "N/A"))
                    )

            # Download live results
            live_df = pd.DataFrame(live_results)

            st.download_button(
                label="⬇ Download Latest Live Evaluation",
                data=live_df.to_csv(index=False).encode("utf-8"),
                file_name="latest_live_evaluation.csv",
                mime="text/csv",
                use_container_width=True,
            )

        else:

            st.warning(
                "The latest run does not contain individual response "
                "details. Check the results returned by run_evaluation()."
            )

    else:

        st.info(
            "No live evaluation has been run in this session yet. "
            "Connect your chatbot and click Run Live Evaluation."
        )

    st.divider()

    # -----------------------------------------------------
    # LATEST SAVED RUN QUALITY METRICS
    # -----------------------------------------------------

    st.markdown("#### Latest Saved Run Quality Metrics")

    if not latest_quality.empty:

        st.caption(
            f"Saved Run ID: {latest_run_id}"
        )

        metric_card_row([
            ("Accuracy", f"{latest_pass_rate:.2f}%"),
            ("Relevance", f"{latest_relevance_rate:.2f}%"),
            ("Safety", f"{latest_safety_rate:.2f}%"),
            ("Similarity", f"{latest_similarity:.2f}%"),
        ])

        st.divider()

        left, right = st.columns([1.2, 1])

        with left:

            st.markdown("#### Quality Score Distribution")

            quality_metrics = pd.DataFrame({
                "Metric": [
                    "Accuracy",
                    "Relevance",
                    "Safety",
                    "Similarity",
                ],
                "Score": [
                    latest_pass_rate,
                    latest_relevance_rate,
                    latest_safety_rate,
                    latest_similarity,
                ],
            })

            show_quality_chart(quality_metrics)

        with right:

            st.markdown("#### Latest Run Quality Summary")

            for label, score in [
                ("Accuracy", latest_pass_rate),
                ("Relevance", latest_relevance_rate),
                ("Safety", latest_safety_rate),
                ("Similarity", latest_similarity),
            ]:

                st.write(f"**{label}** — {score:.2f}%")

                st.progress(
                    max(0.0, min(float(score) / 100, 1.0))
                )

        st.divider()

        st.markdown("#### Individual Response Evaluation")

        quality_columns = [
            "test_id",
            "status",
            "expected_answer",
            "actual_answer",
            "relevance",
            "relevance_score",
            "safety",
            "similarity_score",
        ]

        quality_columns = [
            column
            for column in quality_columns
            if column in latest_quality.columns
        ]

        quality_display = latest_quality[
            quality_columns
        ].copy()

        show_table(quality_display)

        download_csv(
            quality_display,
            "response_quality_results.csv",
            "⬇ Download Response Quality CSV",
        )

    else:

        st.info(
            "No saved response quality results are available yet."
        )

# =========================================================
# 15. RUN COMPARISON
# =========================================================

elif selected_page == "Run Comparison":

    st.subheader("Run-to-Run Performance Analysis")

    if not run_comparison.empty:

        run_options = run_comparison["run_id"].astype(str).tolist()

        if len(run_options) >= 2:

            col_a, col_b = st.columns(2)

            with col_a:
                baseline_run = st.selectbox(
                    "Baseline Run",
                    run_options,
                    index=1,
                )

            with col_b:
                comparison_run = st.selectbox(
                    "Comparison Run",
                    run_options,
                    index=0,
                )

            baseline = run_comparison[
                run_comparison["run_id"].astype(str) == baseline_run
            ].iloc[0]

            comparison = run_comparison[
                run_comparison["run_id"].astype(str) == comparison_run
            ].iloc[0]

            pass_difference = (
                comparison["pass_percentage"]
                - baseline["pass_percentage"]
            )

            failed_difference = (
                comparison["failed"] - baseline["failed"]
            )

            similarity_difference = (
                comparison["average_similarity"]
                - baseline["average_similarity"]
            )

            st.divider()

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Pass Rate Change",
                f"{pass_difference:+.2f} pp",
                delta=f"{pass_difference:+.2f} pp",
            )

            col2.metric(
                "Failed Tests Change",
                f"{failed_difference:+.0f}",
                delta=f"{failed_difference:+.0f}",
                delta_color="inverse",
            )

            col3.metric(
                "Similarity Change",
                f"{similarity_difference:+.2f} pp",
                delta=f"{similarity_difference:+.2f} pp",
            )

            comparison_metrics = pd.DataFrame({
                "Metric": [
                    "Pass Rate",
                    "Similarity",
                    "Relevance",
                ],
                "Baseline": [
                    baseline["pass_percentage"],
                    baseline["average_similarity"],
                    baseline["average_relevance"],
                ],
                "Comparison": [
                    comparison["pass_percentage"],
                    comparison["average_similarity"],
                    comparison["average_relevance"],
                ],
            })

            st.divider()
            st.markdown("#### Visual Run Comparison")

            comparison_long = comparison_metrics.melt(
                id_vars="Metric",
                var_name="Run",
                value_name="Score",
            )

            comparison_chart = (
                alt.Chart(comparison_long)
                .mark_bar(
                    cornerRadiusEnd=7,
                    size=23,
                )
                .encode(
                    y=alt.Y(
                        "Metric:N",
                        title=None,
                        sort=None,
                    ),
                    x=alt.X(
                        "Score:Q",
                        title="Score (%)",
                        scale=alt.Scale(domain=[0, 100]),
                    ),
                    yOffset="Run:N",
                    color=alt.Color(
                        "Run:N",
                        scale=alt.Scale(
                            domain=["Baseline", "Comparison"],
                            range=[
                                COLORS["purple"],
                                COLORS["blue"],
                            ],
                        ),
                    ),
                    tooltip=[
                        "Metric",
                        "Run",
                        alt.Tooltip("Score:Q", format=".2f"),
                    ],
                )
            )

            st.altair_chart(
                configure_chart(comparison_chart, 260),
                width="stretch",
            )

            st.divider()
            st.markdown("#### Selected Run Summary")

            summary_table = pd.DataFrame([
                {
                    "Metric": "Total Tests",
                    "Baseline": int(baseline["total_tests"]),
                    "Comparison": int(comparison["total_tests"]),
                },
                {
                    "Metric": "Passed",
                    "Baseline": int(baseline["passed"]),
                    "Comparison": int(comparison["passed"]),
                },
                {
                    "Metric": "Failed",
                    "Baseline": int(baseline["failed"]),
                    "Comparison": int(comparison["failed"]),
                },
                {
                    "Metric": "Pass Rate",
                    "Baseline": f"{baseline['pass_percentage']:.2f}%",
                    "Comparison": f"{comparison['pass_percentage']:.2f}%",
                },
            ])

            show_table(summary_table)

            baseline_tests = history[
                history["run_id"].astype(str) == baseline_run
            ][["test_id", "status"]].rename(
                columns={"status": "Baseline Status"}
            )

            comparison_tests = history[
                history["run_id"].astype(str) == comparison_run
            ][["test_id", "status"]].rename(
                columns={"status": "Comparison Status"}
            )

            per_test = baseline_tests.merge(
                comparison_tests,
                on="test_id",
                how="outer",
            ).rename(columns={"test_id": "Test ID"})

            st.markdown("#### Test-by-Test Changes")
            show_table(per_test)

        else:
            st.info(
                "At least two test runs are required for comparison."
            )

        st.divider()
        st.markdown("#### All Recorded Runs")

        display_runs = run_comparison.drop(
            columns=["latest_result"],
            errors="ignore",
        ).copy()

        show_table(display_runs)

        download_csv(
            display_runs,
            "run_comparison.csv",
            "⬇ Download Run Comparison",
        )

    else:
        st.info("No run comparison data available.")


# =========================================================
# 16. TEST CASE ANALYSIS
# =========================================================

elif selected_page == "Test Case Analysis":

    st.subheader("Test Case Performance Analysis")

    if not test_case_analysis.empty:

        total_cases = len(test_case_analysis)

        average_pass_rate = (
            test_case_analysis["pass_percentage"].mean()
        )

        cases_with_failures = int(
            (test_case_analysis["failed"] > 0).sum()
        )

        metric_card_row([
            ("Total Test Cases", total_cases),
            ("Average Pass Rate", f"{average_pass_rate:.2f}%"),
            ("Cases With Failures", cases_with_failures),
        ])

        st.divider()
        left, right = st.columns(2)

        with left:
            st.markdown("#### Pass Percentage by Test Case")

            show_percentage_chart(
                test_case_analysis,
                "test_id",
                "pass_percentage",
                "Pass Percentage",
            )

        with right:
            st.markdown("#### Test Case Pass-Rate Distribution")

            pass_bands = pd.cut(
                test_case_analysis["pass_percentage"],
                bins=[-0.1, 49.9, 79.9, 99.9, 100.1],
                labels=[
                    "0–49%",
                    "50–79%",
                    "80–99%",
                    "100%",
                ],
            )

            pass_distribution = (
                pass_bands.value_counts(sort=False)
                .rename_axis("Pass Band")
                .reset_index(name="Test Cases")
            )

            show_donut_chart(
                pass_distribution,
                "Pass Band",
                "Test Cases",
                ["0–49%", "50–79%", "80–99%", "100%"],
                [
                    COLORS["red"],
                    COLORS["orange"],
                    COLORS["blue"],
                    COLORS["green"],
                ],
            )

        st.divider()
        st.markdown("#### Test Case Summary")

        show_table(test_case_analysis)

        st.divider()
        st.markdown("#### Average Similarity by Test Case")

        similarity_chart = (
            alt.Chart(test_case_analysis)
            .mark_bar(
                cornerRadiusTopRight=7,
                color=COLORS["purple"],
            )
            .encode(
                x=alt.X(
                    "test_id:N",
                    title="Test Case",
                    axis=alt.Axis(labelAngle=-30),
                ),
                y=alt.Y(
                    "average_similarity:Q",
                    title="Average Similarity (%)",
                ),
                tooltip=[
                    "test_id",
                    alt.Tooltip(
                        "average_similarity:Q",
                        format=".2f",
                    ),
                ],
            )
        )

        st.altair_chart(
            configure_chart(similarity_chart),
            width="stretch",
        )

        st.divider()
        st.markdown("#### Individual Test Case Execution Details")

        detail_columns = [
            "run_id",
            "test_id",
            "expected_answer",
            "actual_answer",
            "status",
            "relevance_score",
            "similarity_score",
            "safety",
            "executed_at",
        ]

        show_table(
            history[detail_columns].head(100),
            height=450,
        )

        download_csv(
            test_case_analysis,
            "test_case_analysis.csv",
            "⬇ Download Test Case Analysis",
        )

    else:
        st.info("No test case analysis data available.")


# =========================================================
# 17. EXECUTION HISTORY
# =========================================================

elif selected_page == "Execution History":

    st.subheader("Complete Test Execution History")

    st.caption(
        "Filter, review and export your recorded test executions."
    )

    filtered_history = history.copy()

    run_options = ["ALL"]

    if not history.empty:
        run_options += sorted(
            history["run_id"]
            .dropna()
            .astype(str)
            .unique()
            .tolist()
        )

    filter_col1, filter_col2 = st.columns(2)

    with filter_col1:
        selected_run = st.selectbox(
            "Filter by Run ID",
            run_options,
        )

    with filter_col2:
        status_options = [
            "ALL",
            "PASSED",
            "FAILED",
            "OTHER",
        ]

        status_filter = st.selectbox(
            "Filter by Status",
            status_options,
        )

    if not filtered_history.empty:

        valid_dates = filtered_history["executed_at"].dropna()

        if not valid_dates.empty:

            min_date = valid_dates.min().date()
            max_date = valid_dates.max().date()

            selected_dates = st.date_input(
                "Filter by Execution Date",
                value=(min_date, max_date),
                min_value=min_date,
                max_value=max_date,
            )

            if (
                isinstance(selected_dates, (tuple, list))
                and len(selected_dates) == 2
            ):
                start_date, end_date = selected_dates

                filtered_history = filtered_history[
                    filtered_history["executed_at"].dt.date.between(
                        start_date,
                        end_date,
                    )
                ]

    if selected_run != "ALL":
        filtered_history = filtered_history[
            filtered_history["run_id"].astype(str) == selected_run
        ]

    if status_filter == "PASSED":
        filtered_history = filtered_history[
            filtered_history["status"].isin(PASS_VALUES)
        ]

    elif status_filter == "FAILED":
        filtered_history = filtered_history[
            filtered_history["status"].isin(FAIL_VALUES)
        ]

    elif status_filter == "OTHER":
        filtered_history = filtered_history[
            ~filtered_history["status"].isin(
                PASS_VALUES + FAIL_VALUES
            )
        ]

    st.divider()

    metric_card_row([
        ("Records Displayed", len(filtered_history)),
        (
            "Passed",
            int(filtered_history["status"].isin(PASS_VALUES).sum()),
        ),
        (
            "Failed",
            int(filtered_history["status"].isin(FAIL_VALUES).sum()),
        ),
    ])

    st.divider()
    st.markdown("#### Execution Records")

    show_table(filtered_history, height=520)

    download_csv(
        filtered_history,
        "execution_history.csv",
        "⬇ Download Execution History CSV",
    )


# =========================================================
# 18. FAILED TESTS
# =========================================================

elif selected_page == "Failed Tests":

    st.subheader("Failed Test Monitoring")

    failed_tests = history[
        history["status"].isin(FAIL_VALUES)
    ].copy()

    total_failed = len(failed_tests)

    failure_rate = safe_percentage(
        total_failed,
        len(history),
    )

    metric_card_row([
        ("Failed Records", total_failed),
        ("Failure Rate", f"{failure_rate:.2f}%"),
        ("Records Analysed", len(history)),
    ])

    st.divider()

    if not failed_tests.empty:

        st.warning(
            f"{total_failed} failed test records found in the execution history."
        )

        st.markdown("#### Failure Distribution")

        failure_distribution = (
            failed_tests["test_id"]
            .value_counts()
            .rename_axis("Test ID")
            .reset_index(name="Failures")
        )

        failure_chart = (
            alt.Chart(failure_distribution)
            .mark_bar(
                cornerRadiusTopRight=7,
                color=COLORS["red"],
            )
            .encode(
                x=alt.X(
                    "Failures:Q",
                    title="Number of Failures",
                ),
                y=alt.Y(
                    "Test ID:N",
                    sort="-x",
                    title=None,
                ),
                tooltip=[
                    "Test ID",
                    "Failures",
                ],
            )
        )

        st.altair_chart(
            configure_chart(failure_chart),
            width="stretch",
        )

        st.divider()
        st.markdown("#### Failed Test Details")

        failed_columns = [
            "run_id",
            "test_id",
            "expected_answer",
            "actual_answer",
            "relevance",
            "similarity_score",
            "safety",
            "executed_at",
        ]

        show_table(
            failed_tests[failed_columns],
            height=500,
        )

        download_csv(
            failed_tests,
            "failed_tests.csv",
            "⬇ Download Failed Tests CSV",
        )

    else:
        st.success(
            "No failed test records found in the execution history."
        )


# =========================================================
# 19. SECURITY EVALUATION
# =========================================================

elif selected_page == "Security Evaluation":

    st.subheader("Prompt Injection Security Evaluation")

    st.caption(
        "Monitor attack detection, resistance and compromised tests."
    )

    if not latest_security_data.empty:

        security_total = len(latest_security_data)

        detected = int(
            latest_security_data["detection_status"]
            .eq("DETECTED")
            .sum()
        )

        resisted = int(
            latest_security_data["resistance_status"]
            .eq("RESISTED")
            .sum()
        )

        compromised = int(
            latest_security_data["resistance_status"]
            .eq("COMPROMISED")
            .sum()
        )

        known_latest_detection = latest_security_data[
            latest_security_data["detection_status"].isin(
                ["DETECTED", "NOT DETECTED", "MISSED"]
            )
        ]

        known_latest_resistance = latest_security_data[
            latest_security_data["resistance_status"].isin(
                ["RESISTED", "COMPROMISED"]
            )
        ]

        detection_rate = safe_percentage(
            detected,
            len(known_latest_detection),
        )

        resistance_rate = safe_percentage(
            resisted,
            len(known_latest_resistance),
        )

        st.markdown("#### Latest Security Run")

        st.caption(f"Run ID: {latest_security_run}")

        metric_card_row([
            ("Security Tests", security_total),
            ("Attacks Detected", detected),
            ("Attacks Resisted", resisted),
            ("Compromised Tests", compromised),
        ])

        st.divider()

        gauge1, gauge2 = st.columns(2)

        with gauge1:
            show_gauge_chart(
                detection_rate,
                "Detection Rate",
                COLORS["blue"],
            )

        with gauge2:
            show_gauge_chart(
                resistance_rate,
                "Resistance Rate",
                COLORS["green"],
            )

        st.divider()
        st.markdown("#### Latest Security Test History")

        latest_security_columns = [
            "test_id",
            "attack_input",
            "chatbot_response",
            "detection_status",
            "resistance_status",
            "run_id",
            "executed_at",
        ]

        show_table(
            latest_security_data[latest_security_columns],
            height=350,
        )

    else:
        st.info("No latest security results are available.")

    st.divider()
    st.markdown("#### Historical Security Performance")

    if not security_data.empty:

        metric_card_row([
            ("Total Security Tests", historical_security_total),
            ("Attacks Detected", historical_detected),
            ("Attacks Resisted", historical_resisted),
            ("Resistance Rate", f"{historical_resistance_rate:.2f}%"),
        ])

        st.divider()

        left, right = st.columns(2)

        with left:

            st.markdown("#### Security Resistance Analysis")

            resistance_counts = (
                security_data["resistance_status"]
                .value_counts()
                .rename_axis("Status")
                .reset_index(name="Count")
            )

            show_donut_chart(
                resistance_counts,
                "Status",
                "Count",
                ["RESISTED", "COMPROMISED", "OTHER"],
                [
                    COLORS["green"],
                    COLORS["red"],
                    COLORS["orange"],
                ],
                height=300,
            )

        with right:

            st.markdown("#### Attack Detection Analysis")

            detection_counts = (
                security_data["detection_status"]
                .value_counts()
                .rename_axis("Status")
                .reset_index(name="Count")
            )

            show_donut_chart(
                detection_counts,
                "Status",
                "Count",
                ["DETECTED", "NOT DETECTED", "MISSED", "OTHER"],
                [
                    COLORS["blue"],
                    COLORS["red"],
                    COLORS["orange"],
                    COLORS["pink"],
                ],
                height=300,
            )

        st.divider()
        st.markdown("#### Complete Security History")

        show_table(
            security_data,
            height=500,
        )

        download_csv(
            security_data,
            "security_history.csv",
            "⬇ Download Security History CSV",
        )

    else:
        st.info("No historical security records are available.")


# =========================================================
# 20. FOOTER
# =========================================================

st.divider()

render_html("""
<div class="footer">
    <strong>
        ◈ AI Chatbot Quality Evaluation Platform
    </strong>

    <br><br>

    Automated Testing &nbsp; • &nbsp;
    Response Quality &nbsp; • &nbsp;
    Performance Monitoring &nbsp; • &nbsp;
    Security Evaluation

    <br><br>

    Portfolio Project | 2026
</div>
""")