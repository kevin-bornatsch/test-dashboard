import streamlit as st

try:
    from streamlit_autorefresh import st_autorefresh
except ModuleNotFoundError:
    st_autorefresh = None

from config import CSS, REFRESH_INTERVAL_MS
from data import load_all_data
from views import (
    render_tab_execution,
    render_tab_overview,
    render_tab_preipo,
)


def run():
    st.set_page_config(
        page_title="Hyperliquid Pre-IPO: Digital Asset Lens",
        page_icon="⬡",
        layout="wide",
        initial_sidebar_state="collapsed",
    )

    if st_autorefresh is not None:
        st_autorefresh(interval=REFRESH_INTERVAL_MS, key="hl_data_refresh")

    st.markdown(CSS, unsafe_allow_html=True)

    ctx = load_all_data()

    st.markdown(f"""
    <div style="display:flex; align-items:center; justify-content:space-between;
                padding: 0.5rem 0 1.5rem 0; border-bottom: 1px solid #1A1D28; margin-bottom: 0.5rem;">
        <div>
            <div style="font-family:'Urbanist',sans-serif; font-size:10px;
                        letter-spacing:0.2em; text-transform:uppercase; color:#22CAAD;
                        margin-bottom:0.4rem;">Talos Research · Hyperliquid</div>
            <h1 style="font-size:28px; font-weight:700; margin:0; color:#FFFFFF;
                       letter-spacing:-0.02em;">Hyperliquid Pre-IPO: Digital Assets Lens</h1>
        </div>
        <div style="text-align:right;">
            <div style="font-family:'Urbanist',sans-serif; font-size:10px; color:#22CAAD;">
                Last updated: {ctx.last_updated_str}</div>
            <div style="font-family:'Urbanist',sans-serif; font-size:10px; color:#666; margin-top:0.25rem;">
                Coin Metrics · 1-min candles · refreshes every 60s</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    tab_preipo, tab_overview, tab_execution = st.tabs([
        "Pre-IPO Spotlight", "Markets Overview", "SPCX · Execution Analysis"
    ])

    with tab_preipo:
        render_tab_preipo(ctx)

    with tab_overview:
        render_tab_overview(ctx)

    with tab_execution:
        render_tab_execution(ctx)

    st.markdown("""
    <div style="font-family:'Urbanist',sans-serif; font-size:10px; color:#444;
                text-align:center; margin-top:3rem; padding-top:1rem;
                border-top:1px solid #1A1D28;">
        Source: Coin Metrics · Hyperliquid perpetual futures · 1-min price candles ·
        OI &amp; funding ~5 min · Talos Research
    </div>
    """, unsafe_allow_html=True)
