import os
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import pandas as pd
import streamlit as st
from coinmetrics.api_client import CoinMetricsClient

from config import (
    PRE_IPO_IDS,
    PRE_IPO_MARKETS,
    SPCX_BINS_URL,
    SPCX_LADDER_URL,
)

from helpers import (
    classify_market,
    extract_asset,
    extract_builder,
    latest_data_time,
)

API_KEY = os.getenv("CM_API_KEY", "")
client = CoinMetricsClient(API_KEY)

def _yesterday() -> str:
    """Compute yesterday's date fresh each call — prevents stale dates on long-running dynos."""
    return (pd.Timestamp.utcnow() - pd.Timedelta(days=1)).strftime("%Y-%m-%d")

def _d30_start() -> str:
    """Compute 30-day start date fresh each call."""
    return (pd.Timestamp.utcnow() - pd.Timedelta(days=30)).strftime("%Y-%m-%d")


def _to_df(collection) -> pd.DataFrame:
    """Convert a coinmetrics DataCollection to a DataFrame via Python list,
    bypassing Arrow type casting which fails when float strings appear in
    int64-typed fields (e.g. OI value '324484.0000000001')."""
    rows = collection.to_list()
    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(rows)


@dataclass
class DashboardContext:
    snap: pd.DataFrame
    vol30: pd.DataFrame
    preipo_1m: pd.DataFrame
    preipo_1h: pd.DataFrame
    preipo_oi: dict
    preipo_fund: dict
    preipo_oi_h: pd.DataFrame
    preipo_fr_h: pd.DataFrame
    all_oi_snap: dict
    all_fund_snap: dict
    cbrs_ref: pd.DataFrame
    spcx_ladder: pd.DataFrame
    spcx_bins: pd.DataFrame
    total_vol_24h: float
    n_markets: int
    n_hip3: int
    hip3_vol: float
    hip3_pct: float
    preipo_vol_24h: float
    preipo_oi_sum: float
    vol_by_class: pd.Series
    top_preipo_name: str
    top_preipo_vol: float
    last_updated_str: str


@st.cache_data(ttl=300, show_spinner=False)
def fetch_global_snapshot():
    df = _to_df(client.get_market_candles(
        markets=["hyperliquid-*-future"],
        frequency="1d",
        limit_per_market=1,
        paging_from="end",
    ))
    if df.empty:
        return pd.DataFrame()
    df['time']        = pd.to_datetime(df['time'], errors='coerce').dt.tz_localize(None)
    df['usd_volume']  = pd.to_numeric(df['candle_usd_volume'], errors='coerce').fillna(
        pd.to_numeric(df['vwap'], errors='coerce') *
        pd.to_numeric(df['volume'], errors='coerce')
    )
    df['price_close'] = pd.to_numeric(df['price_close'], errors='coerce')
    df['asset']       = df['market'].apply(extract_asset)
    df['builder']     = df['market'].apply(extract_builder)
    df['asset_class'] = df['market'].apply(classify_market)
    df['label']       = df.apply(
        lambda r: f"{r['builder']}:{r['asset']}" if r['builder'] else r['asset'], axis=1
    )
    return df


@st.cache_data(ttl=60, show_spinner=False)
def fetch_preipo_intraday():
    """Last 24h of 1-min candles — for real-time intraday chart."""
    start  = (datetime.now(timezone.utc) - timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M:%SZ")
    end    = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    df = _to_df(client.get_market_candles(
        markets=PRE_IPO_IDS,
        start_time=start,
        end_time=end,
        frequency="1m",
    ))
    if df.empty:
        return pd.DataFrame()
    df['time']        = pd.to_datetime(df['time'], errors='coerce').dt.tz_localize(None)
    df['price_close'] = pd.to_numeric(df['price_close'], errors='coerce')
    df['price_open']  = pd.to_numeric(df['price_open'],  errors='coerce')
    df['price_high']  = pd.to_numeric(df['price_high'],  errors='coerce')
    df['price_low']   = pd.to_numeric(df['price_low'],   errors='coerce')
    df['usd_volume']  = pd.to_numeric(df['candle_usd_volume'], errors='coerce').fillna(
        pd.to_numeric(df['vwap'], errors='coerce') *
        pd.to_numeric(df['volume'], errors='coerce')
    )
    return df


@st.cache_data(ttl=300, show_spinner=False)
def fetch_preipo_weekly():
    """Last 30 days of 1h candles — for context chart with weekend shading."""
    start  = (datetime.now(timezone.utc) - timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
    end    = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    df = _to_df(client.get_market_candles(
        markets=PRE_IPO_IDS,
        start_time=start,
        end_time=end,
        frequency="1h",
    ))
    if df.empty:
        return pd.DataFrame()
    df['time']        = pd.to_datetime(df['time'], errors='coerce').dt.tz_localize(None)
    df['price_close'] = pd.to_numeric(df['price_close'], errors='coerce')
    df['price_open']  = pd.to_numeric(df['price_open'],  errors='coerce')
    df['price_high']  = pd.to_numeric(df['price_high'],  errors='coerce')
    df['price_low']   = pd.to_numeric(df['price_low'],   errors='coerce')
    df['vwap']        = pd.to_numeric(df['vwap'], errors='coerce')
    df['usd_volume']  = pd.to_numeric(df['candle_usd_volume'], errors='coerce').fillna(
        df['vwap'] * pd.to_numeric(df['volume'], errors='coerce')
    )
    df['price_line']  = df['vwap'].fillna(df['price_close'])
    return df


@st.cache_data(ttl=300, show_spinner=False)
def fetch_preipo_oi():
    df = _to_df(client.get_market_open_interest(
        markets=PRE_IPO_IDS,
        limit_per_market=1,
        paging_from="end",
    ))
    if df.empty:
        return {}
    df['value_usd'] = pd.to_numeric(df['value_usd'], errors='coerce')
    return df.set_index('market')['value_usd'].to_dict()


@st.cache_data(ttl=300, show_spinner=False)
def fetch_preipo_funding():
    df = _to_df(client.get_market_funding_rates(
        markets=PRE_IPO_IDS,
        limit_per_market=1,
        paging_from="end",
    ))
    if df.empty:
        return {}
    df['rate'] = pd.to_numeric(df['rate'], errors='coerce')
    return df.set_index('market')['rate'].to_dict()


@st.cache_data(ttl=600, show_spinner=False)
def fetch_preipo_oi_history():
    df = _to_df(client.get_market_open_interest(
        markets=PRE_IPO_IDS,
        start_time=_d30_start(),
        end_time=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        granularity="1h",  # hourly then resample to daily
    ))
    if df.empty:
        return pd.DataFrame()
    df['time']      = pd.to_datetime(df['time'], errors='coerce').dt.tz_localize(None)
    df['value_usd'] = pd.to_numeric(df['value_usd'], errors='coerce')
    # resample hourly to daily — take last OI snapshot per day per market
    df['date'] = df['time'].dt.normalize()
    df = (
        df.groupby(['market', 'date'])['value_usd']
        .last()
        .reset_index()
    )
    return df


@st.cache_data(ttl=600, show_spinner=False)
def fetch_preipo_funding_history():
    df = _to_df(client.get_market_funding_rates(
        markets=PRE_IPO_IDS,
        start_time=_d30_start(),
        end_time=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        paging_from="start",
    ))
    if df.empty:
        return pd.DataFrame()
    df['time'] = pd.to_datetime(df['time'], errors='coerce').dt.tz_localize(None)
    df['rate'] = pd.to_numeric(df['rate'], errors='coerce')
    return df


@st.cache_data(ttl=600, show_spinner=False)
def fetch_30d_daily_volume():
    df = _to_df(client.get_market_candles(
        markets=PRE_IPO_IDS,
        start_time=_d30_start(),
        end_time=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        frequency="1h",  # hourly then resample to daily
    ))
    if df.empty:
        return pd.DataFrame()
    df['time']       = pd.to_datetime(df['time'], errors='coerce').dt.tz_localize(None)
    df['usd_volume'] = pd.to_numeric(df['candle_usd_volume'], errors='coerce').fillna(
        pd.to_numeric(df['vwap'], errors='coerce') *
        pd.to_numeric(df['volume'], errors='coerce')
    )
    # resample hourly to daily — sum volume within each day
    df['date'] = df['time'].dt.normalize()
    df = (
        df.groupby(['market', 'date'])['usd_volume']
        .sum()
        .reset_index()
        .rename(columns={'date': 'time'})
    )
    df['asset_class'] = df['market'].apply(classify_market)
    return df


@st.cache_data(ttl=300, show_spinner=False)
def fetch_all_oi_snapshot():
    df = _to_df(client.get_market_open_interest(
        markets=["hyperliquid-*-future"],
        limit_per_market=1,
        paging_from="end",
    ))
    if df.empty:
        return {}
    df['value_usd'] = pd.to_numeric(df['value_usd'], errors='coerce')
    return df.set_index('market')['value_usd'].to_dict()


@st.cache_data(ttl=300, show_spinner=False)
def fetch_all_funding_snapshot():
    df = _to_df(client.get_market_funding_rates(
        markets=["hyperliquid-*-future"],
        limit_per_market=1,
        paging_from="end",
    ))
    if df.empty:
        return {}
    df['rate'] = pd.to_numeric(df['rate'], errors='coerce')
    return df.set_index('market')['rate'].to_dict()


@st.cache_data(ttl=3600, show_spinner=False)
def load_spcx_execution_data():
    """Load execution data from Google Sheets — updates hourly."""
    try:
        ladder = pd.read_csv(SPCX_LADDER_URL)
        bins   = pd.read_csv(SPCX_BINS_URL)

        ladder['date'] = pd.to_datetime(ladder['date'], errors='coerce')
        for col in ['spread_cost', 'temp_impact', 'time_risk', 'total_mi_bps',
                    'avg_spread_bps', 'daily_volume', 'daily_vol_pct']:
            ladder[col] = pd.to_numeric(ladder[col], errors='coerce')

        bins['time'] = pd.to_datetime(
            bins['market_timestamp_bin_start'], errors='coerce', utc=True
        ).dt.tz_localize(None)
        for col in ['quoted_spread_median', 'quoted_spread_avg',
                    'bid_avg', 'offer_avg', 'traded_volume', 'vwap']:
            bins[col] = pd.to_numeric(bins[col], errors='coerce')

        bins['mid']        = (bins['bid_avg'] + bins['offer_avg']) / 2
        bins['spread_bps'] = (bins['quoted_spread_median'] / bins['vwap'] * 10000)

        print(f"Execution data loaded: {len(ladder)} ladder rows, {len(bins)} bins rows")
        return ladder, bins

    except Exception as e:
        print(f"Execution data fetch failed: {e}")
        return pd.DataFrame(), pd.DataFrame()


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_cbrs_nasdaq():
    try:
        import yfinance as yf
        df = yf.download("CBRS", period="30d", interval="1h", progress=False, auto_adjust=True)
        if df.empty:
            return pd.DataFrame()
        df.columns = [col[0].lower() if isinstance(col, tuple) else col.lower()
                      for col in df.columns]
        df = df.reset_index()
        df.columns = [str(c).lower() for c in df.columns]
        time_col = next((c for c in df.columns if c in ('datetime', 'date', 'index')), None)
        if time_col is None:
            return pd.DataFrame()
        df = df.rename(columns={time_col: 'time'})
        df['time']  = pd.to_datetime(df['time']).dt.tz_localize(None)
        df['close'] = pd.to_numeric(df['close'], errors='coerce')
        # no market hours filter — keep all points
        return df[['time', 'close']].dropna()
    except Exception as e:
        print(f"yfinance CBRS fetch failed: {e}")
        return pd.DataFrame()


def _build_context(
    snap,
    vol30,
    preipo_1m,
    preipo_1h,
    preipo_oi,
    preipo_fund,
    preipo_oi_h,
    preipo_fr_h,
    all_oi_snap,
    all_fund_snap,
    cbrs_ref,
    spcx_ladder,
    spcx_bins,
) -> DashboardContext:
    total_vol_24h  = snap['usd_volume'].sum()           if not snap.empty else 0
    n_markets      = snap['market'].nunique()            if not snap.empty else 0
    n_hip3         = snap[snap['market'].str.contains(':')]['market'].nunique() if not snap.empty else 0
    hip3_vol       = snap[snap['market'].str.contains(':')]['usd_volume'].sum() if not snap.empty else 0
    hip3_pct       = (hip3_vol / total_vol_24h * 100)   if total_vol_24h > 0 else 0
    preipo_vol_24h = snap[snap['market'].isin(PRE_IPO_IDS)]['usd_volume'].sum() if not snap.empty else 0
    preipo_oi_sum  = sum(v for v in preipo_oi.values() if v is not None and not pd.isna(v))
    vol_by_class   = snap.groupby('asset_class')['usd_volume'].sum() if not snap.empty else pd.Series(dtype=float)

    top_preipo_df   = snap[snap['market'].isin(PRE_IPO_IDS) & snap['usd_volume'].notna()].sort_values('usd_volume', ascending=False)
    top_preipo_name = PRE_IPO_MARKETS.get(top_preipo_df['market'].iloc[0], {}).get('ticker', '—') if not top_preipo_df.empty else '—'
    top_preipo_vol  = top_preipo_df['usd_volume'].iloc[0] if not top_preipo_df.empty else 0

    last_data_ts = latest_data_time(preipo_1m, snap, preipo_fr_h)
    last_updated_str = (
        last_data_ts.strftime('%d %b %Y  %H:%M UTC')
        if last_data_ts is not None else '—'
    )

    return DashboardContext(
        snap=snap,
        vol30=vol30,
        preipo_1m=preipo_1m,
        preipo_1h=preipo_1h,
        preipo_oi=preipo_oi,
        preipo_fund=preipo_fund,
        preipo_oi_h=preipo_oi_h,
        preipo_fr_h=preipo_fr_h,
        all_oi_snap=all_oi_snap,
        all_fund_snap=all_fund_snap,
        cbrs_ref=cbrs_ref,
        spcx_ladder=spcx_ladder,
        spcx_bins=spcx_bins,
        total_vol_24h=total_vol_24h,
        n_markets=n_markets,
        n_hip3=n_hip3,
        hip3_vol=hip3_vol,
        hip3_pct=hip3_pct,
        preipo_vol_24h=preipo_vol_24h,
        preipo_oi_sum=preipo_oi_sum,
        vol_by_class=vol_by_class,
        top_preipo_name=top_preipo_name,
        top_preipo_vol=top_preipo_vol,
        last_updated_str=last_updated_str,
    )


def load_all_data() -> DashboardContext:
    with st.spinner("Loading market data..."):
        with ThreadPoolExecutor(max_workers=10) as executor:
            f_snap        = executor.submit(fetch_global_snapshot)
            f_vol30       = executor.submit(fetch_30d_daily_volume)
            f_1m          = executor.submit(fetch_preipo_intraday)
            f_1h          = executor.submit(fetch_preipo_weekly)
            f_oi          = executor.submit(fetch_preipo_oi)
            f_fund        = executor.submit(fetch_preipo_funding)
            f_oi_h        = executor.submit(fetch_preipo_oi_history)
            f_fr_h        = executor.submit(fetch_preipo_funding_history)
            f_all_oi      = executor.submit(fetch_all_oi_snapshot)
            f_all_fund    = executor.submit(fetch_all_funding_snapshot)
            f_cbrs        = executor.submit(fetch_cbrs_nasdaq)
            spcx_ladder, spcx_bins = load_spcx_execution_data()

        return _build_context(
            snap=f_snap.result(),
            vol30=f_vol30.result(),
            preipo_1m=f_1m.result(),
            preipo_1h=f_1h.result(),
            preipo_oi=f_oi.result(),
            preipo_fund=f_fund.result(),
            preipo_oi_h=f_oi_h.result(),
            preipo_fr_h=f_fr_h.result(),
            all_oi_snap=f_all_oi.result(),
            all_fund_snap=f_all_fund.result(),
            cbrs_ref=f_cbrs.result(),
            spcx_ladder=spcx_ladder,
            spcx_bins=spcx_bins,
        )
