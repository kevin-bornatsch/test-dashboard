import pandas as pd

from config import (
    COMMODITIES_SET,
    EQUITIES_SET,
    FX_SET,
    INDICES_SET,
    PRE_IPO_SET,
)


def extract_asset(market):
    if ':' in market:
        return market.split(':')[1].replace('-future', '')
    return market.replace('hyperliquid-', '').replace('-future', '')


def extract_builder(market):
    if ':' in market:
        return market.replace('hyperliquid-', '').split(':')[0]
    return ''


def classify_market(market):
    asset   = extract_asset(market).upper()
    is_hip3 = ':' in market
    if not is_hip3:              return 'Crypto'
    if asset in PRE_IPO_SET:     return 'Pre-IPO'
    if asset in COMMODITIES_SET: return 'Commodities'
    if asset in INDICES_SET:     return 'Indices'
    if asset in EQUITIES_SET:    return 'DeFi Equity Perps'
    if asset in FX_SET:          return 'FX'
    return 'Crypto'


def fmt_usd(x):
    if x is None or pd.isna(x): return '—'
    x = float(x)
    if abs(x) >= 1e12: return f"${x/1e12:.2f}T"
    if abs(x) >= 1e9:  return f"${x/1e9:.2f}B"
    if abs(x) >= 1e6:  return f"${x/1e6:.1f}M"
    if abs(x) >= 1e3:  return f"${x/1e3:.0f}K"
    return f"${x:,.2f}"


def fmt_price(x):
    if x is None or pd.isna(x): return '—'
    x = float(x)
    if x >= 10000: return f"${x:,.0f}"
    if x >= 1000:  return f"${x:,.2f}"
    if x >= 1:     return f"${x:.4f}"
    return f"${x:.6f}"


def fmt_pct(x):
    if x is None or pd.isna(x): return '—'
    return f"{x:+.2f}%"


def fmt_rate(x):
    if x is None or pd.isna(x): return '—'
    return f"{float(x)*100:.4f}%"


def fmt_rate_ann(x):
    """
    Hyperliquid settles funding every hour (period = 01:00:00).
    CM returns the 1-hour rate, so annualised = rate × 24 × 365.
    """
    if x is None or pd.isna(x): return '—'
    return f"{float(x)*100*24*365:.1f}%"


def pct_change(a, b):
    if a is None or b is None: return None
    if pd.isna(a) or pd.isna(b) or b == 0: return None
    return (a - b) / abs(b) * 100


def weekend_move(df):
    """
    Returns % price change over the most recent Sat/Sun period
    from a 1h candle dataframe. Returns None if no weekend data.
    """
    if df.empty:
        return None
    sorted_df = df.sort_values('time')
    wknd = sorted_df[sorted_df['time'].dt.weekday >= 5]
    if wknd.empty:
        return None
    latest = wknd['time'].iloc[-1]
    if latest.weekday() == 6:
        sat = latest.normalize() - pd.Timedelta(days=1)
    else:
        sat = latest.normalize()
    window = wknd[wknd['time'].dt.normalize() >= sat]
    if window.empty:
        return None
    open_p = window['price_open'].iloc[0]
    close_p = window['price_close'].iloc[-1]
    return pct_change(close_p, open_p)


def oi_change_7d(oi_hist_df):
    """% change in OI over last 7 days from daily OI history df."""
    if oi_hist_df.empty or len(oi_hist_df) < 2: return None
    sorted_df = oi_hist_df.sort_values('date')
    recent  = sorted_df['value_usd'].iloc[-1]
    week_ago = sorted_df[sorted_df['date'] <= sorted_df['date'].iloc[-1] - pd.Timedelta(days=7)]
    if week_ago.empty: return None
    return pct_change(recent, week_ago['value_usd'].iloc[-1])


def price_change_30d(mdf_1h):
    """% price change over last 30 days from 1h candle df."""
    if mdf_1h is None or mdf_1h.empty or len(mdf_1h) < 2: return None
    sorted_df = mdf_1h.sort_values('time')
    return pct_change(
        sorted_df['price_close'].iloc[-1],
        sorted_df['price_close'].iloc[0]
    )


def vol_rank(market_id, snap_df):
    """Rank of this market by 24h volume among all Hyperliquid markets."""
    if snap_df.empty: return None
    ranked = snap_df.sort_values('usd_volume', ascending=False).reset_index(drop=True)
    ranked.index = range(1, len(ranked) + 1)
    match = ranked[ranked['market'] == market_id]
    return int(match.index[0]) if not match.empty else None


def latest_data_time(*frames):
    """Newest timestamp across loaded Coin Metrics timeseries."""
    times = []
    for df in frames:
        if isinstance(df, pd.DataFrame) and not df.empty and 'time' in df.columns:
            t = pd.to_datetime(df['time'], errors='coerce').max()
            if pd.notna(t):
                times.append(pd.Timestamp(t).tz_localize(None))
    return max(times) if times else None


def kpi_card(label, value, sub=None, color_cls=None):
    sub_html = f'<div class="kpi-sub {color_cls or ""}">{sub}</div>' if sub else ''
    return f"""<div class="kpi-card">
        <div class="kpi-label">{label}</div>
        <div class="kpi-value">{value}</div>
        {sub_html}
    </div>"""


def leaderboard_table(df, class_colors):
    cols = list(df.columns)
    header = "".join(f"<th>{c}</th>" for c in cols)
    rows = []
    for idx, row in df.iterrows():
        asset_class = row.get('Class', '')
        color = class_colors.get(asset_class, '#555')
        class_badge = (
            f'<span style="background:{color}22; color:{color}; '
            f'font-size:9px; padding:2px 7px; border-radius:4px; '
            f'letter-spacing:0.08em; border:1px solid {color}44;">'
            f'{asset_class}</span>'
        )
        cells = f'<td class="rank">{idx}</td>'
        for col_name, val in zip(cols, row):
            if col_name == 'Class':
                cells += f'<td>{class_badge}</td>'
            elif col_name == 'HIP-3' and val == '✓':
                cells += '<td style="color:#22CAAD;">✓</td>'
            elif col_name == 'Funding (Ann.)':
                try:
                    num = float(str(val).replace('%',''))
                    color_fr = '#22CAAD' if num >= 0 else '#E03A3A'
                    cells += f'<td style="color:{color_fr};">{val}</td>'
                except:
                    cells += f'<td>{val}</td>'
            elif col_name == '24h Volume':
                cells += f'<td style="color:#FFFFFF; font-weight:500;">{val}</td>'
            else:
                cells += f'<td>{val}</td>'
        rows.append(f"<tr>{cells}</tr>")
    body = "".join(rows)
    return f"""<div class="leaderboard-wrap">
        <table class="leaderboard-table">
            <thead><tr><th>#</th>{header}</tr></thead>
            <tbody>{body}</tbody>
        </table>
    </div>"""


def spot_card(meta, market_id, price, prev_price,
              direction, dir_color, chg_pct, chg_30d,
              oi, funding, oi_chg_7d, rank, implied_val=None, val_label=None):
    chg_cls     = "up" if (chg_pct or 0) >= 0 else "down"
    chg_str     = fmt_pct(chg_pct)  if chg_pct  is not None else '—'
    chg_30d_str = fmt_pct(chg_30d)  if chg_30d  is not None else '—'
    chg_30d_cls = "up" if (chg_30d or 0) >= 0 else "down"
    rank_str    = f"#{rank} by vol" if rank else '—'
    oi_chg_str  = fmt_pct(oi_chg_7d) if oi_chg_7d is not None else '—'
    oi_chg_cls  = "up" if (oi_chg_7d or 0) >= 0 else "down"

    return f"""<div class="spot-card">
        <div class="spot-ticker">{meta['ticker']}</div>
        <div class="spot-name">{meta['name']}</div>
        <div class="spot-price" style="color:{dir_color}">
            {direction} {fmt_price(price)}
        </div>
        <div style="font-family:'Urbanist',sans-serif; font-size:9px;
                    color:#555; letter-spacing:0.08em; margin-top:0.15rem;">
            Last trade · prev {fmt_price(prev_price)}
        </div>
        <div class="spot-change {chg_cls}">{chg_str}
            <span style="color:#555">24h</span>
            &nbsp;&nbsp;
            <span class="{chg_30d_cls}" style="font-size:11px">{chg_30d_str} 30d</span>
        </div>
        <div class="spot-stats">
            <div>
                <div class="spot-stat-label">Open Interest</div>
                <div class="spot-stat-value">{fmt_usd(oi)}
                    <span class="{oi_chg_cls}" style="font-size:10px"> {oi_chg_str} 7d</span>
                </div>
            </div>
            <div>
                <div class="spot-stat-label">Funding</div>
                <div class="spot-stat-value">
                    {fmt_rate(funding)} · {fmt_rate_ann(funding)} ann.
                </div>
            </div>
            <div>
                <div class="spot-stat-label">{val_label if implied_val is not None else 'HL Rank'}</div>
                <div class="spot-stat-value" style="color:{dir_color if implied_val is not None else '#E0E0E0'}">
                    {fmt_usd(implied_val) if implied_val is not None else rank_str}
                </div>
            </div>
        </div>
    </div>"""


def add_weekend_shading(fig, df, row=1):
    """Add grey shading for Sat/Sun periods on a plotly figure."""
    if df.empty: return
    for date in pd.date_range(df['time'].min().date(),
                               df['time'].max().date() + pd.Timedelta(days=1), freq='D'):
        if date.weekday() >= 5:
            fig.add_vrect(
                x0=date, x1=date + pd.Timedelta(days=1),
                fillcolor='rgba(255,255,255,0.12)',
                layer='below', line_width=0,
                row=row, col=1,
            )
