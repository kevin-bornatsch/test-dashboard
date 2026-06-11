from pathlib import Path

import pandas as pd

REFRESH_INTERVAL_MS = 60_000  # auto-refresh every 60s

ROOT_DIR = Path(__file__).resolve().parent.parent
SPCX_SHEET_ID   = "1WlZovftOkmmUDnCu7Idub2779SQ1LrnYQxTvCygfAhY"
SPCX_BINS_URL   = f"https://docs.google.com/spreadsheets/d/{SPCX_SHEET_ID}/export?format=csv&gid=0"
SPCX_LADDER_URL = f"https://docs.google.com/spreadsheets/d/{SPCX_SHEET_ID}/export?format=csv&gid=1622160223"

CSS = """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Urbanist:wght@300;400;500;600;700&display=swap');

    html, body, [class*="css"] { font-family: 'Urbanist', sans-serif; }
    .stApp { background-color: #0C0E14; color: #E8E8E8; }
    .block-container { padding: 2rem 3rem; max-width: 1500px; }
    h1, h2, h3 { font-family: 'Urbanist', sans-serif; font-weight: 600; color: #FFFFFF; }

    .stTabs [data-baseweb="tab-list"] {
        background: transparent;
        border-bottom: 1px solid #1E2130;
        gap: 0;
    }
    .stTabs [data-baseweb="tab"] {
        font-family: 'Urbanist', sans-serif;
        font-size: 11px;
        letter-spacing: 0.12em;
        text-transform: uppercase;
        color: #888;
        padding: 0.6rem 1.4rem;
        background: transparent;
        border: none;
    }
    .stTabs [aria-selected="true"] {
        color: #22CAAD !important;
        border-bottom: 2px solid #22CAAD !important;
        background: transparent !important;
    }

    .kpi-card {
        background: #131620;
        border: 1px solid #1E2130;
        border-radius: 10px;
        padding: 1.2rem 1.4rem;
    }
    .kpi-label {
        font-family: 'Urbanist', sans-serif;
        font-size: 10px;
        letter-spacing: 0.14em;
        text-transform: uppercase;
        color: #777;
        margin-bottom: 0.5rem;
    }
    .kpi-value {
        font-family: 'Urbanist', sans-serif;
        font-size: 24px;
        font-weight: 500;
        color: #FFFFFF;
        line-height: 1.1;
    }
    .kpi-sub {
        font-family: 'Urbanist', sans-serif;
        font-size: 11px;
        color: #888;
        margin-top: 0.3rem;
    }
    .up   { color: #22CAAD; }
    .down { color: #E03A3A; }

    .spot-card {
        background: #131620;
        border: 1px solid #1E2130;
        border-radius: 10px;
        padding: 1.3rem 1.5rem;
        position: relative;
        overflow: hidden;
    }
    .spot-card::before {
        content: '';
        position: absolute;
        top: 0; left: 0; right: 0;
        height: 2px;
        background: currentColor;
    }
    }
    .spot-ticker {
        font-family: 'Urbanist', sans-serif;
        font-size: 11px;
        font-weight: 500;
        color: #22CAAD;
        letter-spacing: 0.1em;
        margin-bottom: 0.2rem;
    }
    .spot-name {
        font-family: 'Urbanist', sans-serif;
        font-size: 18px;
        font-weight: 600;
        color: #FFFFFF;
        margin-bottom: 0.8rem;
    }
    .spot-price {
        font-family: 'Urbanist', sans-serif;
        font-size: 28px;
        font-weight: 500;
        color: #FFFFFF;
        line-height: 1;
    }
    .spot-change {
        font-family: 'Urbanist', sans-serif;
        font-size: 13px;
        margin-top: 0.3rem;
    }
    .spot-stats {
        display: flex;
        gap: 1.5rem;
        margin-top: 1rem;
        padding-top: 1rem;
        border-top: 1px solid #1E2130;
    }
    .spot-stat-label {
        font-family: 'Urbanist', sans-serif;
        font-size: 9px;
        letter-spacing: 0.12em;
        text-transform: uppercase;
        color: #777;
        margin-bottom: 0.2rem;
    }
    .spot-stat-value {
        font-family: 'Urbanist', sans-serif;
        font-size: 13px;
        color: #E0E0E0;
    }

    .section-hdr {
        font-family: 'Urbanist', sans-serif;
        font-size: 10px;
        letter-spacing: 0.18em;
        text-transform: uppercase;
        color: #999;
        border-bottom: 1px solid #1A1D28;
        padding-bottom: 0.5rem;
        margin-bottom: 1.5rem;
        margin-top: 2.5rem;
    }

    .chart-label {
        font-family: 'Urbanist', sans-serif;
        font-size: 10px;
        letter-spacing: 0.12em;
        text-transform: uppercase;
        color: #888;
        margin-bottom: 0.3rem;
    }

    .leaderboard-wrap {
        background: #131620;
        border: 1px solid #1E2130;
        border-radius: 8px;
        overflow: hidden;
    }
    .leaderboard-table {
        width: 100%;
        border-collapse: collapse;
        background: #131620;
    }
    .leaderboard-table th {
        background: #0C0E14;
        color: #22CAAD;
        font-family: 'Urbanist', sans-serif;
        font-size: 10px;
        letter-spacing: 0.1em;
        text-transform: uppercase;
        text-align: left;
        padding: 0.65rem 0.85rem;
        border-bottom: 1px solid #1E2130;
    }
    .leaderboard-table td {
        background: #131620;
        color: #CCCCCC;
        font-family: 'Urbanist', sans-serif;
        font-size: 12px;
        padding: 0.55rem 0.85rem;
        border-bottom: 1px solid #1A1D28;
    }
    .leaderboard-table tr:last-child td { border-bottom: none; }
    .leaderboard-table tr:hover td { background: #1A1D28; }
    .leaderboard-table td.rank { color: #888; width: 2.5rem; }

    footer { visibility: hidden; }
    #MainMenu { visibility: hidden; }
    header { visibility: hidden; }
</style>
"""

PRE_IPO_MARKETS = {
    "hyperliquid-xyz:SPCX-future": {"name": "SpaceX", "ticker": "xyz:SPCX", "color": "#22CAAD"},
    "hyperliquid-xyz:CBRS-future": {"name": "Cerebras", "ticker": "xyz:CBRS", "color": "#00BCD6"},
    "hyperliquid-vntl:OPENAI-future": {"name": "OpenAI", "ticker": "vntl:OPENAI", "color": "#9258D7"},
    "hyperliquid-vntl:ANTHROPIC-future": {"name": "Anthropic", "ticker": "vntl:ANTHR", "color": "#F0A211"},
}

PRE_IPO_IDS = list(PRE_IPO_MARKETS.keys())

STACK_ORDER = ['Pre-IPO', 'DeFi Equity Perps', 'Indices', 'Commodities', 'FX', 'Crypto']
CLASS_COLORS = {
    'Pre-IPO': '#22CAAD',
    'DeFi Equity Perps': '#00BCD6',
    'Indices': '#9258D7',
    'Commodities': '#F0A211',
    'FX': '#4A7FBF',
    'Crypto': '#8892A4',
}

PRE_IPO_SET = {'SPCX', 'CBRS', 'OPENAI', 'ANTHROPIC'}
COMMODITIES_SET = {
    'GOLD', 'SILVER', 'COPPER', 'OIL', 'PLATINUM', 'PALLADIUM', 'NATGAS', 'USOIL',
    'USENERGY', 'URNM', 'CL', 'BRENTOIL', 'WTI', 'ALUMINIUM', 'CORN', 'WHEAT',
    'SOY', 'GAS', 'TTF', 'URANIUM', 'GOLDJM', 'SILVERJM', 'H100', 'DRAM',
}
INDICES_SET = {
    'USA500', 'US500', 'SP500', 'USTECH', 'SMALL2000', 'XYZ100', 'USAR', 'USBOND',
    'MAG7', 'SEMIS', 'SEMI', 'INFOTECH', 'DEFENSE', 'ROBOT', 'NUCLEAR', 'ENERGY',
    'BIOTECH', 'GLDMINE', 'KWEB', 'EWJ', 'EWY', 'USA100', 'VIX', 'DXY', 'IBOV',
    'JP225', 'JPN225', 'NIFTY', 'KR200', 'XLE', 'EWT', 'EWZ',
}
EQUITIES_SET = {
    'AAPL', 'NVDA', 'TSLA', 'MSFT', 'GOOGL', 'META', 'AMZN', 'COIN', 'HOOD', 'INTC',
    'BABA', 'AMD', 'MU', 'NFLX', 'ORCL', 'PLTR', 'MSTR', 'CRCL', 'TSM', 'RIVN',
    'HYUNDAI', 'SMSN', 'SKHX', 'SNDK', 'RTX', 'BMNR', 'COST', 'DKNG', 'HIMS', 'LLY',
    'ARM', 'ASML', 'AVGO', 'BX', 'CAR', 'EBAY', 'GME', 'MRVL', 'TENCENT', 'XIAOMI',
    'SOFTBANK', 'KIOXIA', 'ZM', 'BB', 'BIRD', 'CRWV', 'RKLB',
}
FX_SET = {'EUR', 'JPY', 'GBP', 'KRW'}

IMPLIED_VAL_MULTIPLIER = {
    "hyperliquid-xyz:SPCX-future":          13_100_000_000,
    "hyperliquid-xyz:CBRS-future":             281_000_000,
    "hyperliquid-vntl:OPENAI-future":        1_000_000_000,
    "hyperliquid-vntl:ANTHROPIC-future":     1_000_000_000,
}

IMPLIED_VAL_LABEL = {
    "hyperliquid-xyz:SPCX-future":          "Implied Val (FD)",
    "hyperliquid-xyz:CBRS-future":          "Implied Val (FD)",
    "hyperliquid-vntl:OPENAI-future":       "Implied Valuation",
    "hyperliquid-vntl:ANTHROPIC-future":    "Implied Valuation",
}

PLOTLY_BASE = dict(
    paper_bgcolor='#0C0E14',
    plot_bgcolor='#0C0E14',
    font=dict(family='Urbanist', color='#888', size=11),
    margin=dict(l=10, r=10, t=30, b=10),
    hoverlabel=dict(bgcolor='#131620', bordercolor='#1E2130',
                    font=dict(family='Urbanist', color='#E8E8E8', size=11)),
)
AXIS_STYLE = dict(gridcolor='#1A1D28', linecolor='#1E2130',
                  tickfont=dict(family='Urbanist', color='#888', size=10))
