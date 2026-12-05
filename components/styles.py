
import streamlit as st


def load_styles():
    st.html("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'DM Sans', sans-serif;
    }

    .stApp {
        background:
            radial-gradient(circle at 85% 0%, rgba(120,87,255,.12), transparent 30%),
            radial-gradient(circle at 5% 35%, rgba(57,133,255,.06), transparent 25%),
            #0B0D14;
        color: #F5F6FA;
    }

    .block-container {
        max-width: 1700px;
        padding: 1.8rem 2.2rem 3rem;
    }

    header[data-testid="stHeader"] {
        background: rgba(11,13,20,.85);
    }

    [data-testid="stSidebar"],
    [data-testid="stSidebar"] > div:first-child {
        background: #10131D;
        border-right: 1px solid #292F43;
    }

    [data-testid="stSidebar"] * {
        color: #F5F6FA;
    }

    h1, h2, h3, h4 {
        color: #F5F6FA !important;
        font-weight: 750 !important;
        letter-spacing: -.35px;
    }

    p, label {
        color: inherit;
    }

    .workspace-label {
        color: #9299AA;
        font-size: 11px;
        font-weight: 800;
        letter-spacing: 2px;
        margin: 12px 0 15px 5px;
    }

    /* Top public navigation */
    [data-testid="stHorizontalBlock"] [class*="st-key-top_nav_"] {
        width: 100%;
    }

    [data-testid="stHorizontalBlock"] [class*="st-key-top_nav_"] button {
        min-height: 46px;
        border-radius: 11px !important;
        font-size: 13px !important;
        font-weight: 700 !important;
        transition: all .2s ease !important;
    }

    [data-testid="stHorizontalBlock"] [class*="st-key-top_nav_"] button[kind="primary"] {
        background: linear-gradient(110deg, #49358C, #263F78) !important;
        border: 1px solid #7857FF !important;
        color: #FFFFFF !important;
        box-shadow: 0 0 15px rgba(120,87,255,.18) !important;
    }

    [data-testid="stHorizontalBlock"] [class*="st-key-top_nav_"] button:hover {
        border-color: #A99AFF !important;
        transform: translateY(-2px);
    }

    [data-testid="stSidebar"] [class*="st-key-nav_"] {
        margin-bottom: 8px;
    }

    [data-testid="stSidebar"] [class*="st-key-nav_"] button {
        width: 100%;
        min-height: 46px;
        text-align: left;
        justify-content: flex-start;
        background: #191E2D !important;
        color: #C4CADD !important;
        border: 1px solid #30364D !important;
        border-radius: 11px !important;
        padding: 10px 15px !important;
        font-size: 13px !important;
        font-weight: 600 !important;
        box-shadow: none !important;
        transition: all .2s ease !important;
    }

    [data-testid="stSidebar"] [class*="st-key-nav_"] button:hover {
        background: #25213D !important;
        color: #FFFFFF !important;
        border-color: #7857FF !important;
        transform: translateX(3px);
    }

    [data-testid="stSidebar"] [class*="st-key-nav_"] button[kind="primary"] {
        background: linear-gradient(110deg, #49358C, #263F78) !important;
        color: #FFFFFF !important;
        border: 1px solid #7857FF !important;
        box-shadow: 0 0 15px rgba(120,87,255,.18) !important;
    }

    .hero {
        background:
            radial-gradient(circle at 90% 10%, rgba(57,133,255,.20), transparent 35%),
            linear-gradient(115deg, #19172D, #171B29 60%, #142036);
        border: 1px solid #38345E;
        border-radius: 20px;
        padding: 28px 30px;
        margin-bottom: 22px;
        box-shadow: 0 12px 35px rgba(0,0,0,.20);
    }

    .hero-title {
        color: #FFFFFF;
        font-size: 29px;
        font-weight: 800;
        letter-spacing: -.6px;
    }

    .hero-subtitle {
        color: #A9B0C3;
        font-size: 14px;
        margin-top: 8px;
        line-height: 1.7;
    }

    .welcome-hero {
        background:
            radial-gradient(circle at 90% 10%, rgba(120,87,255,.23), transparent 35%),
            linear-gradient(115deg, #211B42, #19243F, #171B29);
        border: 1px solid #494078;
        border-radius: 18px;
        padding: 28px;
        margin-bottom: 22px;
        box-shadow: 0 10px 30px rgba(0,0,0,.18);
    }

    .welcome-label {
        color: #B9A7FF;
        font-size: 11px;
        font-weight: 800;
        letter-spacing: 2px;
    }

    .welcome-title {
        color: #FFFFFF;
        font-size: 27px;
        font-weight: 800;
        margin: 10px 0;
    }

    .welcome-description {
        color: #C0C6D6;
        font-size: 14px;
        line-height: 1.8;
        max-width: 950px;
    }

    .feature-card {
        background: linear-gradient(145deg, #1D2233, #151927);
        border: 1px solid #30364D;
        border-radius: 14px;
        padding: 18px;
        min-height: 145px;
    }

    .feature-icon {
        font-size: 22px;
        margin-bottom: 9px;
    }

    .feature-title {
        color: #F5F6FA;
        font-size: 15px;
        font-weight: 750;
        margin-bottom: 7px;
    }

    .feature-description {
        color: #A9B0C3;
        font-size: 12px;
        line-height: 1.65;
    }

    .step-card {
        background: #171B29;
        border: 1px solid #30364D;
        border-radius: 13px;
        padding: 16px;
        min-height: 115px;
    }

    .step-number {
        color: #A99AFF;
        font-size: 11px;
        font-weight: 800;
        letter-spacing: 1px;
    }

    .step-title {
        color: #F5F6FA;
        font-size: 14px;
        font-weight: 750;
        margin: 7px 0;
    }

    .step-description {
        color: #A9B0C3;
        font-size: 12px;
        line-height: 1.6;
    }

    [data-testid="stMetric"] {
        background: linear-gradient(145deg, #1B2030, #151927);
        border: 1px solid #30364D;
        border-radius: 15px;
        padding: 17px 18px;
        min-height: 115px;
        box-shadow: 0 5px 18px rgba(0,0,0,.16);
        transition: all .2s ease;
    }

    [data-testid="stMetric"]:hover {
        border-color: #7857FF;
        transform: translateY(-2px);
        box-shadow: 0 8px 25px rgba(120,87,255,.12);
    }

    [data-testid="stMetricLabel"] {
        color: #A5ADC0 !important;
        font-size: 13px !important;
    }

    [data-testid="stMetricValue"] {
        color: #FFFFFF !important;
        font-size: 27px !important;
        font-weight: 750 !important;
    }

    .stButton > button,
    .stDownloadButton > button {
        background: linear-gradient(110deg, #7857FF, #3985FF);
        color: #FFFFFF !important;
        border: 1px solid #7863FF;
        border-radius: 10px;
        padding: 8px 17px;
        font-weight: 650;
        transition: all .2s ease;
    }

    .stButton > button:hover,
    .stDownloadButton > button:hover {
        border-color: #A99AFF;
        box-shadow: 0 0 18px rgba(120,87,255,.25);
        transform: translateY(-1px);
    }

    [data-testid="stDataFrame"] {
        background: #171B29;
        border: 1px solid #30364D;
        border-radius: 12px;
        overflow: hidden;
    }

    [data-baseweb="select"] > div,
    [data-baseweb="input"] > div,
    [data-baseweb="textarea"] > div {
        background: #171B29 !important;
        border-color: #383F55 !important;
        color: #F5F6FA !important;
    }

    [data-baseweb="popover"] {
        background: #171B29 !important;
    }

    [data-testid="stSelectbox"] label,
    [data-testid="stDateInput"] label,
    [data-testid="stRadio"] label {
        color: #B6BDCE !important;
    }

    .info-panel {
        background: #171B29;
        border: 1px solid #30364D;
        border-radius: 14px;
        padding: 17px;
        margin-bottom: 12px;
        min-height: 112px;
    }

    .panel-label {
        color: #9299AA;
        font-size: 12px;
    }

    .panel-value {
        color: #F5F6FA;
        font-size: 20px;
        font-weight: 750;
        margin-top: 5px;
    }

    .footer {
        background: #141927;
        border: 1px solid #292F43;
        border-radius: 14px;
        padding: 20px;
        text-align: center;
        color: #9299AA;
        font-size: 12px;
    }

    .footer strong {
        color: #A99AFF;
        font-size: 14px;
    }

    hr {
        border-color: #292F43 !important;
    }

    @media (max-width: 768px) {
        .block-container {
            padding: 1rem 1rem 2rem;
        }

        .hero-title, .welcome-title {
            font-size: 22px;
        }

        [data-testid="stMetricValue"] {
            font-size: 21px !important;
        }
    }
    </style>
    """)
