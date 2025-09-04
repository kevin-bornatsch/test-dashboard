from os import getenv
import base64
import time as time_module
from concurrent.futures import ThreadPoolExecutor
from functools import wraps
# from turtle import onclick
# from cycler import K

# import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
# import streamlit.components.v1 as components
from streamlit_pills import pills
from coinmetrics.api_client import CoinMetricsClient
from sqlalchemy import create_engine
from streamlit.runtime.scriptrunner import add_script_run_ctx

from utils import apply_custom_font

client = CoinMetricsClient(getenv('CM_KEY', ''))
TODAY = pd.Timestamp.today().strftime('%Y-%m-%d')
DB_URL = "postgresql+psycopg2://u783hklb3afsoa:p79822135969961cc9dcc7a6456ee0da6a17e0a61fd4166fa53dce6ad5d6fbbbb@cb5ajfjosdpmil.cluster-czrs8kj4isg7.us-east-1.rds.amazonaws.com:5432/d40qh4sr1em4ok"


st.set_page_config(
    page_title="Coin Metrics Stablecoin Dashboard",
    page_icon="💵",
    layout="centered",
    initial_sidebar_state="expanded"
)

apply_custom_font()

# st.title("Coin Metrics Stablecoin Dashboard")
col1, col2 = st.columns([20, 10])
with col1:
    st.title('Stablecoin Dashboard', anchor="center")
with col2:
    st.markdown("# ")

    st.markdown(
        """<a href="https://coinmetrics.io">
        <img src="data:image/svg+xml;base64,{}" width="100%">
        </a>""".format(
            base64.b64encode(open("assets/cm-dark-wordmark.svg", "rb").read()).decode()
        ),
        unsafe_allow_html=True,
    )

# %%
# TODO
# usdc_avax, usdt_avax, tusd_avax, pyusd_eth, eurcv_eth, eurc_eth, usdc_trx

# Preload images in the global context
with open("assets/cm-dark-wordmark@2x.png", "rb") as image_file:
    encoded_image = base64.b64encode(image_file.read()).decode()
wordmark_image = f"data:image/png;base64,{encoded_image}"

with open("assets/cm-dark-symbol@2x.png", "rb") as image_file:
    encoded_image = base64.b64encode(image_file.read()).decode()
watermark_image = f"data:image/png;base64,{encoded_image}"

with open("assets/cm-light-combination@2x.png", "rb") as image_file:
    encoded_image = base64.b64encode(image_file.read()).decode()
light_combo_image = f"data:image/png;base64,{encoded_image}"

def calculate_top_stablecoins(stablecoin_supply, last_n_days=90):
    """
    Calculates the total supply of stablecoins over time, categorizing the top 10
    (determined by the last n days) individually and grouping the rest into an
    "Others" category.

    Args:
        stablecoin_supply (pd.DataFrame): DataFrame containing stablecoin supply data
                                          with columns including 'id', 'time', and 'SplyCur'.
        last_n_days (int): Number of days to consider when determining the top 10
                           stablecoins. Defaults to 90.

    Returns:
        pd.DataFrame: DataFrame with the total supply of the top stablecoins
                      and the "Others" category over time.
    """

    # Create 'pure_asset' column (Stablecoin name)
    stablecoin_supply = stablecoin_supply.assign(
        pure_asset=lambda df: np.where(
            df['id'].str.contains("_"),
            df['id'].str.split("_").str[0].replace({"USDE": "USDe"}),
            df['id']
        )
    ).rename(columns={'pure_asset': 'Stablecoin'})

    # Ensure 'time' is datetime
    stablecoin_supply['time'] = pd.to_datetime(stablecoin_supply['time'])

    # Calculate the date from n days ago
    cutoff_date = stablecoin_supply['time'].max() - pd.Timedelta(days=last_n_days)

    # Filter the DataFrame to include only the last N days
    recent_stablecoin_supply = stablecoin_supply[stablecoin_supply['time'] >= cutoff_date]

    # Calculate total supply for each stablecoin over the *last N days*
    total_supply_by_stablecoin = recent_stablecoin_supply.groupby('Stablecoin')['SplyCur'].sum().sort_values(ascending=False)

    # Identify the top 10 stablecoins based on recent activity
    top_10_stablecoins = total_supply_by_stablecoin.head(10).index.tolist()

    # Create 'Stablecoin_Category' column: Top 10 or 'Others'
    stablecoin_supply = stablecoin_supply.assign(
        Stablecoin=lambda df: np.where(
            df['Stablecoin'].isin(top_10_stablecoins),
            df['Stablecoin'],
            'Others'
        )
    )

    # Pivot the table to get the supply of each category over time
    pivot_df = stablecoin_supply.pivot_table(
        index='time',
        columns='Stablecoin',
        values='SplyCur',
        aggfunc='sum'
    )

    # Ensure 'Others' column exists (in case it's empty)
    if 'Others' not in pivot_df.columns:
        pivot_df['Others'] = 0.  # Initialize with zero

    return pivot_df

def title_format(text, font_family="Lato, sans-serif", weight="bold", size=24):
    return {
        "text": f"<b>{text}</b>",
        "font": {"family": font_family, "weight": weight, "size": size},
    }

@st.cache_resource
def get_engine(db_url):
    return create_engine(db_url)

def retry_on_exception(max_retries=3, wait_seconds=3):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    if attempt < max_retries - 1:
                        time_module.sleep(wait_seconds)
                    else:
                        raise e
        return wrapper
    return decorator

def add_images_to_figure(fig, light=False):
    fig.add_layout_image(
        dict(
            source=wordmark_image,
            xref="x domain", yref="y domain",
            x=1, y=1.05,
            sizex=0.23, sizey=0.23,
            xanchor="right", yanchor="bottom",
            sizing='contain'
        )
    )
    if light:
        fig.add_layout_image(
            dict(
                source=light_combo_image,
                xref="x domain", yref="y domain",
                x=0.95, y=0.1,
                sizex=0.5, sizey=0.5,
                xanchor="right", yanchor="bottom",
                opacity=0.35
            )
        )
    else:
        fig.add_layout_image(
            dict(
                source=watermark_image,
                xref="x domain", yref="y domain",
                x=0.8, y=0.3,
                sizex=0.3, sizey=0.3,
                xanchor="center", yanchor="middle",
                opacity=0.35
            )
        )
    return fig

def format_with_suffix(value):
    if not isinstance(value, (int, float)):
        return value
    abs_value = abs(value)
    if abs_value >= 1e9:
        formatted_value = f"${abs_value / 1e9:.2f} B"
    elif abs_value >= 1e6:
        formatted_value = f"${abs_value / 1e6:.2f} M"
    elif abs_value >= 1e3:
        formatted_value = f"${abs_value / 1e3:.2f} K"
    else:
        formatted_value = f"${abs_value:,.2f}"

    if value < 0:
        return f"({formatted_value})"
    return formatted_value

@retry_on_exception()
@st.cache_data(show_spinner=False, ttl=pd.Timedelta(hours=6)) # pyright: ignore
def fetch_stablecoin_supply(start_time:str="2019-01-01", end_time:str=TODAY) -> pd.DataFrame:
    asset_list = [
        "usdc_eth", "usdc_sol", "usdt_eth", "usdt_trx", "usdt_sol",
        "dai", "busd", "gusd", "husd", "pax", "sai", "tusd_eth", # 'tusd_avaxc'
        "usdk","usdc_avaxc", "usdc_trx", "usdt_avaxc", "pyusd_eth", 'usdt_omni',
        "eurc_eth", "tusd_trx", "fdusd_eth", # eurcv_eth
        "pyusd_sol",
        "buidl_eth", "crvusd_eth", "frax_eth", "lusd_eth", "usdd_eth", "usdm_eth", "usde_eth", 
        "usdc_base.eth", "usdc_op.eth"
    ] 
    metrics = ["SplyCur"]
    cm_api_supplies = (
        client.get_asset_metrics(
            assets=asset_list,
            metrics=metrics,
            start_time=start_time,
            end_time=end_time,
            frequency="1d",
            ignore_forbidden_errors=True,
            ignore_unsupported_errors=True
        )
        .parallel()
        .to_dataframe()
    )

    with get_engine(DB_URL).connect() as connection:
        query = f"""
            SELECT * FROM stable_supplies
            WHERE date BETWEEN '{start_time}' AND '{end_time}'
            """
        # temp fix using ffill()
        db_supplies = pd.read_sql(query, connection).ffill()
        combined = (pd.concat([cm_api_supplies, db_supplies], axis=0)
        .assign(
            SplyCur=lambda df: np.where(
                df['SplyCur'].notna(),
                df['SplyCur'],
                df['supply'].ffill()
                ),
            time=lambda df: np.where(
                df['time'].notna(),
                df['time'],
                pd.to_datetime(df['date'], utc=True)
                ),
            asset=lambda df: np.where(
                df['asset'].notna(),
                df['asset'],
                df['token']
            ),
            id=lambda df: np.where(
                df['network'].isna(),
                np.where(
                    ~df['asset'].str.contains("_", na=False),
                    df['asset'].str.upper() + "_eth",
                    df['asset'].str.split("_").str[0].str.upper() + "_" +  df['asset'].str.split("_").str[1]
                ),
                df['asset'].str.split("_").str[0].str.upper() + "_" + df['network'].str.lower()
            ),
            network=lambda df: np.where(
                df['network'].notna(),
                np.where(
                    df['network'].str.capitalize().str.contains('Eth'),
                    'Ethereum',
                    df['network'].str.capitalize().replace({"Bsc": "BSC"})
                ),
                np.where(
                    df['asset'].str.contains("_"),
                    df['asset'].str.split("_").str[1].replace({
                        'trx': 'Tron',
                        'sol': 'Solana',
                        'eth': 'Ethereum',
                        'avaxc': 'Avalanche',
                        'omni': "Omni",
                        'base.eth': "Base",
                        'op.eth': "Optimism"
                    }),
                    "Ethereum"
                )
            ),
            pure_asset=lambda df: np.where(
                df['id'].str.contains("_"),
                df['id'].str.split("_").str[0],
                df['id']
                )
        )
        .drop(columns=["date", "supply", "token"])) # replaced by `time`, SplyCur, asset
    return (
        combined
    )


@retry_on_exception()
@st.cache_data(show_spinner=False)
def fetch_stablecoin_transfer_value(start_time:str="2019-01-01", end_time:str=TODAY) -> pd.DataFrame:
    asset_list = [
        "usdc_eth", "usdc_sol", "usdt_eth", "usdt_trx", "usdt_sol",
        "dai", "busd", "gusd", "husd", "pax", "sai", "tusd_eth",
        "usdk","usdc_avaxc", "usdc_trx", "usdt_avaxc", "pyusd_eth",
        "eurc_eth", "tusd_trx", "fdusd_eth", 'usdt_omni',
        "pyusd_sol",
        "crvusd_eth", "frax_eth", "lusd_eth", "usdd_eth", "usde_eth", "usdm_eth", "susde_eth", "usde.e_sol", "sdai_eth",
        "usdc_base.eth", "usdc_op.eth"
    ]
    metrics = ["TxTfrValAdjUSD"]
    stablecoin_transfer_value = (
        client.get_asset_metrics(
            assets=asset_list,
            metrics=metrics,
            start_time=start_time,
            end_time=end_time,
            frequency="1d",
            ignore_forbidden_errors=True,
            ignore_unsupported_errors=True
        )
        .parallel()
        .to_dataframe()
    )

    stablecoin_transfer_value = stablecoin_transfer_value.convert_dtypes()
    stablecoin_transfer_value = stablecoin_transfer_value.map(
        lambda x: float("nan") if pd.isna(x) else x
    )
    stablecoin_transfer_value["time"] = pd.to_datetime(
        stablecoin_transfer_value["time"]
    )
    stablecoin_transfer_value["TxTfrValAdjUSD"] = pd.to_numeric(
        stablecoin_transfer_value["TxTfrValAdjUSD"], errors="coerce"
    ).fillna(0) # pyright: ignore

    # Group by 'asset' and resample by month
    stablecoin_transfer_value.set_index("time", inplace=True)
    monthly_totals = (
        stablecoin_transfer_value.groupby("asset")
        .resample("ME")["TxTfrValAdjUSD"]
        .sum()
    )
    pivot_data = monthly_totals.unstack(level=0)
    long_format = pivot_data.reset_index().melt(
        id_vars=["time"], var_name="asset", value_name="TxTfrValAdjUSD"
    )
    return long_format

@retry_on_exception()
@st.cache_data(show_spinner=False)
def fetch_act_balances(start_time="2019-01-01", end_time=TODAY):
    asset_list=[
        "usdc_eth", "usdt_eth", "usdt_trx", #'usdt_sol', 'usdc_sol',
        "dai", "busd", "gusd", "husd", "pax", "sai", "tusd", # 'tusd_avaxc'
        "usdk","usdc_avaxc", "usdc_trx", "usdt_avaxc", "pyusd_eth", 'usdt_omni',
        "eurc_eth", "tusd_trx", "fdusd_eth", # eurcv_eth
        "crvusd_eth", "frax_eth", "lusd_eth", "usdd_eth", "usde_eth",
        "usdc_base.eth", "usdc_op.eth"
    ]
    metric_list = [
            "AdrBalNtv0.1Cnt",
            "AdrBalNtv1Cnt",
            "AdrBalNtv100Cnt",
            "AdrBalNtv1KCnt",
            "AdrBalNtv10KCnt",
            "AdrBalNtv100KCnt",
            "AdrBalNtv1MCnt",
        ]
    return (
        client.get_asset_metrics(
            assets=asset_list,
            metrics=metric_list,
            start_time=start_time,
            end_time=end_time,
            frequency="1d",
            ignore_forbidden_errors=True,
            ignore_unsupported_errors=True
        )
        .parallel()
        .to_dataframe()
    )

@retry_on_exception()
@st.cache_data(show_spinner=False)
def fetch_transfer_ab(start_time="2019-01-01", end_time=TODAY):
    asset_list = [
        "usdc_eth", "usdt_eth", "usdt_trx", # "usdt_sol"
        "busd", "husd", "pax", # 'tusd_avaxc', "dai", "sai", "tusd", "gusd"
        "usdc_avaxc", "usdc_trx", "usdt_avaxc", "pyusd_eth", 'usdt_omni', # usdk
        "eurc_eth", "tusd_trx", "fdusd_eth", # eurcv_eth
        "pyusd_sol",
        "crvusd_eth", "frax_eth", "lusd_eth", "usdd_eth", "usde_eth", "usde.e_sol",
        "usdc_base.eth", "usdc_op.eth"
    ]
    metric_list = [
            "TxTfrValBelUSD10kNtv",
            "TxTfrValBelUSD1kNtv",
            "TxTfrValBelUSD500Ntv",
            "TxTfrValBelUSD100Ntv",
        ]

    return (
        client.get_asset_metrics(
            assets=asset_list,
            metrics=metric_list,
            start_time=start_time,
            end_time=end_time,
            frequency="1d",
            ignore_forbidden_errors=True,
            ignore_unsupported_errors=True
        )
        .parallel()
        .to_dataframe()
    )

@retry_on_exception()
@st.cache_data(show_spinner=False)
def fetch_md(start_time="2021-01-01", end_time=TODAY) -> pd.DataFrame:
    md_asset_list = [
        "usdc", "usdt", "dai", # "busd",
        "gusd", "husd", "usdp", "tusd",
        "usdk", "pyusd", "fdusd", "ousd",
        "susd", "usdd",
        "crvusd", "frax", "lusd", "usde", "usdm"
    ]
    metric_list = [
        "volatility_realized_usd_rolling_7d",
        "volume_reported_future_usd_1d",
        "volume_trusted_spot_usd_1d",
    ]
    return (
        client.get_asset_metrics(
            assets=md_asset_list,
            metrics=metric_list,
            start_time=start_time,
            end_time=end_time,
            frequency="1d",
        )
        .parallel(time_increment=pd.Timedelta(weeks=30)) # pyright: ignore
        .to_dataframe()
    )

@st.cache_data(show_spinner=False)
def fetch_data_concurrently():
    start_time = "2019-01-01"
    end_time = TODAY
    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = {
            "supply": executor.submit(fetch_stablecoin_supply, start_time, end_time),
            "transfer_value": executor.submit(fetch_stablecoin_transfer_value, start_time, end_time),
            "md": executor.submit(fetch_md), # only defined after 2021
            'act_bal': executor.submit(fetch_act_balances, start_time, end_time),
            'trf_ab': executor.submit(fetch_transfer_ab, start_time, end_time)
        }

        for t in executor._threads:
            add_script_run_ctx(t)

        results = {key: future.result() for key, future in futures.items()}

    return results

with st.spinner("Fetching data..."):
    st.session_state['data'] = fetch_data_concurrently()

all_tab, bal_tab, heat_tab, md_tab, about_tab = st.tabs( # adopt_tab,
    ["All", "Balances", "Time Zone Activity", "Market Data", "About"] # "Adoption",
)

with all_tab:
    stablecoin_supply = st.session_state['data']['supply']
    stablecoin_transfer_value = st.session_state['data']['transfer_value']

    # TOTAL STABLECOIN SUPPLY
    def prepare_supplies(df):
        return (
            df
            .sort_values(by='time')
            .assign(
                SplyCur=lambda df: np.where(
                    df['id'].isin(['USDT_polygon', 'USDT_arbitrum', 'USDT_optimism']), # adjust bridged assets
                    df['SplyCur'] * -1,
                    df['SplyCur']
                )
            )
            .pivot_table(
                index="time",
                columns="pure_asset",
                values="SplyCur",
                aggfunc="sum"
            )
        )

    total_supply = (
        stablecoin_supply
        .sort_values(by='time')
        .pivot_table(
            index="time",
            columns="pure_asset",
            values="SplyCur",
            aggfunc="sum"
        )
        .assign(
            total=lambda x: x.sum(axis=1),
        )
        .assign(
            delta=lambda x: x.total.diff()
        )
        .filter(['total', 'delta'])
    )

    formatted_total_supply = f"${total_supply['total'].div(1e9).iloc[-1]:.1f}B"

    tether_supply = (
        prepare_supplies(stablecoin_supply)
        [['USDT']]
        .assign(
            delta=lambda x: x['USDT'].diff()
        )

    )

    formatted_tether_supply = f"${tether_supply['USDT'].div(1e9).iloc[-1]:.1f}B"

    ethereum_supply = (
        stablecoin_supply
        .sort_values(by='time')
        .query("network == 'Ethereum'")
        .pivot_table(
                index="time",
                columns="network",
                values="SplyCur",
                aggfunc="sum"
            )
        .assign(
            delta=lambda x: x['Ethereum'].diff()
        )
    )

    formatted_ethereum_supply = f"${ethereum_supply['Ethereum'].div(1e9).iloc[-1]:.1f}B"

    def format_supply(value):
        if abs(value) >= 1e9:
            return f"{value / 1e9:.2f}B"
        elif abs(value) >= 1e6:
            return f"{value / 1e6:.2f}M"
        elif abs(value) >= 1e3:
            return f"{value / 1e3:.2f}K"
        else:
            return f"{value:.2f}"

    formatted_total_delta = format_supply(total_supply['delta'].iloc[-1])
    formatted_tether_delta = format_supply(tether_supply['delta'].iloc[-1])
    formatted_ethereum_delta = format_supply(ethereum_supply['delta'].iloc[-1])



    # greatest_change_asset_idx = stablecoin_supply.groupby('asset')['SplyCur'].diff().abs().idxmax()
    # greatest_change_asset = stablecoin_supply.loc[greatest_change_asset_idx, 'asset']
    # greatest_change_value = stablecoin_supply.loc[greatest_change_asset_idx, 'SplyCur']

    # greatest_change_network_idx = stablecoin_supply.groupby('network')['SplyCur'].diff().abs().idxmax()
    # greatest_change_network = stablecoin_supply.loc[greatest_change_network_idx, 'network']
    # greatest_change_network_value = stablecoin_supply.loc[greatest_change_network_idx, 'SplyCur']

    # insights = {
    #     "total_supply": total_supply,
    #     "tether_supply": tether_supply,
    #     "ethereum_supply": ethereum_supply,
    #     "greatest_change_asset": greatest_change_asset,
    #     "greatest_change_value": greatest_change_value,
    #     "greatest_change_network": greatest_change_network,
    #     "greatest_change_network_value": greatest_change_network_value
    # }

    col1, col2, col3 = st.columns(3)
    with col1:
        delta_1 = total_supply['delta'].div(1e9).iloc[-1]
        # delta_color = "inverse" if delta_1 > 0 else "normal"
        st.metric(label="#### Total Supply",
                  value=formatted_total_supply,
                  delta=formatted_total_delta,
                #   delta_color=delta_color,
                  help="*Total aggregated stablecoin supply over all assets.*"
                  )
    with col2:
        delta_2 = tether_supply['delta'].div(1e9).iloc[-1]
        # delta_color = "inverse" if delta_2 > 0 else "normal"
        st.metric(label="#### Tether Supply",
                  value=formatted_tether_supply,
                  delta=formatted_tether_delta,
                #   delta_color=delta_color,
                  help="*Total Tether stablecoin supply aggregated over Ethereum, Tron, Solana, Arbitrum, and Polygon.*"
                  )
    with col3:
        delta_3 = ethereum_supply['delta'].div(1e9).iloc[-1]
        # delta_color = "inverse" if delta_2 > 0 else "normal"
        st.metric(label="#### Ethereum Supply",
                  value=formatted_ethereum_supply,
                  delta=formatted_ethereum_delta,
                #   delta_color=delta_color,
                  help="*Total stablecoin market cap hosted on the Ethereum Layer-1.*"
                  )
    col1, col2, col3 = st.columns(3)

    # STABLECOIN SUPPLY BY ASSET

    # Streamlit toggle to switch between displaying asset names or network
    # display_option = st.radio("Display by:", ('Asset', 'Network'))

    paragraph = f"""
    As of today, the total stablecoin supply stands at **\{format_with_suffix(total_supply['total'].iloc[-1])}**.
    Tether (USDT) remains a dominant player with a supply of **\{format_with_suffix(tether_supply['USDT'].iloc[-1])}**,
    while Ethereum hosts a significant portion of the stablecoin market with a supply of **\{format_with_suffix(ethereum_supply['Ethereum'].iloc[-1])}**.
    # """
    # The asset with the greatest change in supply is {insights['greatest_change_asset'].upper() if isinstance(insights['greatest_change_asset'], str) else insights['greatest_change_asset']},
    # which saw a change of {format_with_suffix(insights['greatest_change_value'])}.
    # On the network side, {insights['greatest_change_network']} experienced the most significant change,
    # with a supply change of {format_with_suffix(insights['greatest_change_network_value'])}.

    # Display paragraph
    # st.markdown("### Key Insights")
    # st.write(paragraph)
    # st.write("")
    # display_option = st.toggle("Aggregate by asset:", value=False)
    display_type = pills(
            "",
            ["Network", "Stablecoin"],
            ["🌐", "💵", ]
    )
    display_option = True if display_type == 'Stablecoin' else False

    if display_option:
        agg_title_string = "Asset"
        pivot_df = calculate_top_stablecoins(stablecoin_supply)
    else:
        agg_title_string = "Network"
        pivot_df = (stablecoin_supply
                        .rename(columns={'network': 'Network'})
                        .pivot_table(index='time',
                                     columns='Network',
                                     values='SplyCur',
                                     aggfunc='sum')
        )
        pivot_df = pivot_df[sorted(pivot_df.columns, reverse=True)]

    colors = px.colors.qualitative.Plotly
    fig = go.Figure()

    # dataframe_table = stablecoin_supply.sort_values("SplyCur").pivot_table(index='asset', values='SplyCur', aggfunc=list).bfill()
    # dataframe_table['Last Supply'] = dataframe_table['SplyCur'].apply(lambda x: x[-1] if isinstance(x, list) else x)
    # pivot_df = dataframe_table[['SplyCur', 'Last Supply']]
    # st.data_editor(
    #     dataframe_table,
    #     column_config={
    #         'Last Supply': st.column_config.NumberColumn("Last Supply", format="$ %.3fB", width="small"),
    #         'SplyCur': st.column_config.AreaChartColumn("Supply Over Time", width="large"),
    #     },
    #     column_order=['Last Supply', "SplyCur"],
    #     use_container_width=True,
    #     num_rows="fixed",
    #     disabled=True,
    # )

    for i, column in enumerate(pivot_df.columns):
        fig.add_trace(go.Scatter(
            x=pivot_df.index, y=pivot_df[column].div(1e9),
            mode='lines', stackgroup='one',
            name=column, line=dict(width=0.5),
            fill='tonexty', line_color=colors[i % len(colors)],
            hovertemplate = "$%{y:.1f}B",
            # showlegend=False
        ))

    # Update layout to add titles and axis labels
    fig.update_layout(
        title=title_format(f"Stablecoin Supply by {agg_title_string}"),
        xaxis_title="",
        yaxis_title="Supply (USD)",
        legend_title=f"{agg_title_string}s",
        xaxis=dict(type="date"),
        yaxis={
                "tickformat":"$,.3~g",
                "ticks":"outside",
                "ticksuffix":"B"
        },
        font=dict(family="Lato, sans-serif"),
        hovermode="x unified",
        annotations=[
            dict(
                x=-0.1,
                y=-0.25,
                xref="paper",
                yref="paper",
                showarrow=False,
                text="Source: <a href='https://coinmetrics.io/network-data-pro/' style='color:#1f77b4;'>Coin Metrics Network Data and CM Labs. Top 10 based on last 90 d.</a>",
                font=dict(size=14)
            )
        ]
    )

    add_images_to_figure(fig)

    st.plotly_chart(fig, use_container_width=True)

    st.markdown(f"#### Market Cap Trends by {agg_title_string}")

    display_df = pd.concat(
            [
                pivot_df.iloc[-1].div(1e9).rename('Market Cap'),
                pivot_df.diff().iloc[-1].div(1e6).rename('1D Change'),
                (pivot_df
                .reset_index()
                .drop(columns="time")
                .T
                .apply(
                    lambda x: x.tail(180).fillna(0).div(1e6).tolist(),
                    axis=1
                )
                .rename("spark_line")),
            ]
        , axis=1).sort_values(by='Market Cap', ascending=False)

    # Display the DataFrame with sparklines using method chaining
    st.data_editor(
        display_df,
        use_container_width=True,
        column_config={
            "Market Cap": st.column_config.NumberColumn(
                "Market Cap",
                format="$ %.2f B",
                help="Current market cap",
            ),
            "1D Change": st.column_config.NumberColumn(
                "1D Change",
                format="$ %.2f M",
                help="1 day change in million",
            ),
            "spark_line": st.column_config.AreaChartColumn(
                "Supply last 6 months",
                width="medium",
                help="Supply trend over the last 6 months",
            )
        },
        disabled=True
    )

    # remove download button from dataframe
    st.markdown(
                """
                <style>
                [data-testid="stElementToolbar"] {
                    display: none;
                }
                </style>
                """,
                unsafe_allow_html=True
            )


    # Define a color palette
    colors = px.colors.qualitative.Plotly + px.colors.qualitative.Pastel_r

    # Create the Plotly bar chart
    fig = px.bar(
        stablecoin_transfer_value.assign(TxTfrValAdjUSD=lambda x: x['TxTfrValAdjUSD'].div(1e9)),
        x="time",
        y="TxTfrValAdjUSD",
        color="asset",
        labels={"TxTfrValAdjUSD": "Transfer Value (USD)", "time": "Month"},
        color_discrete_sequence=colors,
    )

    # Update layout
    fig.update_layout(
        title=title_format("Adjusted Transfer Value by Stablecoin"),
        xaxis_title='Month',
        yaxis_title='Transfer Value (USD)',
        legend_title="Stablecoin",
        xaxis=dict(type='date'),
        yaxis=dict(
            tickformat="$,.0f",
            ticks="outside",
            ticksuffix="B",
        ),
        bargap=0.08,
        font=dict(family="Lato, sans-serif"),
        annotations=[
            dict(
                x=-0.1,
                y=-0.25,
                xref="paper",
                yref="paper",
                showarrow=False,
                text="Source: <a href='https://coinmetrics.io/network-data-pro/' style='color:#1f77b4;'>Coin Metrics Network Data</a>",
                font=dict(size=14)
            )
        ]
    )

    add_images_to_figure(fig)

    st.plotly_chart(fig, use_container_width=True)


with bal_tab:
    active_balances_df = st.session_state['data']['act_bal']
    transfer_ab_df = st.session_state['data']['trf_ab']

    # Convert 'time' to datetime and set as index
    active_balances_df.set_index('time', inplace=True)

    # Streamlit widget for asset selection
    selected_asset_bal = st.selectbox(
        "Select an asset:",
        active_balances_df["asset"].unique(),
        index=0,
        format_func=str.upper,
    )

    # Filter the DataFrame based on the selected asset
    filtered_data = active_balances_df[active_balances_df['asset'] == selected_asset_bal]

    # Plotting the first plot
    fig1 = go.Figure()

    # Define a mapping for the metric names to more readable labels
    metric_labels = {
        "AdrBalNtv0.1Cnt": "<$0.1",
        "AdrBalNtv1Cnt": "<$1",
        "AdrBalNtv100Cnt": "<$100",
        "AdrBalNtv1KCnt": "<$1K",
        "AdrBalNtv10KCnt": "<$10K",
        "AdrBalNtv100KCnt": "<$100K",
        "AdrBalNtv1MCnt": "<$1M"
    }

    # Prepare data for stacked area plot
    for metric, label in metric_labels.items():
        fig1.add_trace(go.Scatter(x=filtered_data.index, y=filtered_data[metric], mode='lines', name=label, stackgroup='one'))

    # Update layout for stacked area plot
    fig1.update_layout(
        title=title_format(
            f"Balance Distribution Over Time for ${selected_asset_bal.upper()}" # type: ignore
        ),
        xaxis_title="",
        yaxis_title="Address Count Under USD Value",
        legend_title="",
        font=dict(family="Lato, sans-serif"),
        # labels={'TxTfrValAdjUSD': 'Transfer Value (USD)', 'time': 'Month'},
        annotations=[
            dict(
                x=-0.1,
                y=-0.25,
                xref="paper",
                yref="paper",
                showarrow=False,
                text="Source: <a href='https://coinmetrics.io/network-data-pro/' style='color:#1f77b4;'>Coin Metrics Network Data</a>",
                font=dict(size=14)
            )
        ]
    )

    add_images_to_figure(fig1)

    # Display the first plot in Streamlit
    st.plotly_chart(fig1, use_container_width=True)

    # Streamlit widget for asset selection
    selected_asset_tfrs = st.selectbox(
        "Select an asset:",
        transfer_ab_df["asset"].unique(),
        index=0,
        format_func=str.upper,
    )

    # Plotting the second plot using transfer_ab_df
    fig2 = go.Figure()

    # Convert 'time' to datetime and set as index for transfer_ab_df
    transfer_ab_df['time'] = pd.to_datetime(transfer_ab_df['time'])
    transfer_ab_df.set_index('time', inplace=True)

    # Filter the DataFrame based on the selected asset
    filtered_transfer_data = transfer_ab_df[transfer_ab_df['asset'] == selected_asset_tfrs]

    # Calculate the total transfer value for each time point using .loc
    filtered_transfer_data = filtered_transfer_data.assign(
        TotalTransferValue=lambda df: df[
            [
                "TxTfrValBelUSD10kNtv",
                "TxTfrValBelUSD1kNtv",
                "TxTfrValBelUSD500Ntv",
                "TxTfrValBelUSD100Ntv",
            ]
        ].sum(axis=1)
    )

    # Define a mapping for the metric names to more readable labels
    metric_labels = {
        "TxTfrValBelUSD10kNtv": "Tx < $10K",
        "TxTfrValBelUSD1kNtv": "Tx < $1K",
        "TxTfrValBelUSD500Ntv": "Tx < $500",
        "TxTfrValBelUSD100Ntv": "Tx < $100"
    }

    # Prepare data for a 100% stacked area plot
    for metric, label in metric_labels.items():
        fig2.add_trace(go.Scattergl(
            x=filtered_transfer_data.index,
            y=(filtered_transfer_data[metric] / filtered_transfer_data['TotalTransferValue']),
            mode='lines',
            name=label,
            # stackgroup='one'
        ))

    # Update layout for the 100% stacked area plot
    fig2.update_layout(
        title=title_format(
            f"Time Series of Transfer Values for ${selected_asset_tfrs.upper()} (100% Stacked)" # type: ignore
        ),
        xaxis_title="",
        yaxis_title="Percentage of Total Transfer Value",
        yaxis=dict(tickformat=".0%", ticks="outside", exponentformat="e"),
        legend_title="",
        font=dict(family="Lato, sans-serif"),
        annotations=[
            dict(
                x=-0.1,
                y=-0.25,
                xref="paper",
                yref="paper",
                showarrow=False,
                text="Source: <a href='https://coinmetrics.io/network-data-pro/' style='color:#1f77b4;'>Coin Metrics Network Data</a>",
                font=dict(size=14)
            )
        ]
    )

    add_images_to_figure(fig2)

    # Display the second plot in Streamlit
    st.plotly_chart(fig2, use_container_width=True)


with heat_tab:
    @st.cache_data
    def fetch_heatmap_data(asset_name, start_date, end_date, db_url):
        engine = get_engine(db_url)
        query = f"""
        SELECT * FROM heatmap_data
        WHERE asset_name = '{asset_name}'
        AND day BETWEEN '{start_date}' AND '{end_date}'
        """
        return pd.read_sql(query, engine)

    def plot_heatmaps(dfs, data_type="tx_count"):
        # Define trading hours for NYSE, HKSE, and LSE in UTC (24-hour format)
        trading_hours = {
            'NYSE': {'start': 14, 'end': 21},  # New York Stock Exchange: 9:00-16:00 EST, converted to UTC
            'HKSE': {'start': 1, 'end': 8},    # Hong Kong Stock Exchange: 9:00-16:00 HKT, converted to UTC
            'LSE': {'start': 8, 'end': 16},    # London Stock Exchange: 8:00-16:00 GMT, no conversion needed
        }

        for df in dfs:
            try:
                # Ensure the dataframe is filled with 0 for missing day/hour combinations
                all_days = pd.date_range(start=df.day.min(), end=df.day.max(), freq='D')
                all_hours = pd.Series(range(24), name='hour')
                full_index = pd.MultiIndex.from_product([all_days, all_hours], names=['day', 'hour'])
                df_full = df.set_index(['day', 'hour']).reindex(full_index, fill_value=0).reset_index()

                fig = go.Figure(data=go.Heatmap(
                    z=df_full[data_type],
                    x=df_full.day,
                    y=df_full.hour,
                    colorscale='plasma',
                    hovertemplate='Date: %{x}<br>Hour: %{y}:00<br>Value: %{z}<extra></extra>'
                ))

                fig.update_layout(
                    title=title_format(f"${df.iloc[1].asset_name.upper()} Tx. Count Activity"),
                    xaxis_title='',
                    yaxis_title='Hour of Day (UTC)',
                    yaxis=dict(tickmode='array', tickvals=list(range(24)), ticktext=[f"{hour:02d}:00" for hour in range(24)], autorange="reversed"),
                    font=dict(family="Lato, sans-serif"),
                    annotations=[
                        dict(
                            x=-0.14,
                            y=-0.29,
                            xref="paper",
                            yref="paper",
                            showarrow=False,
                            text="Source: <a href='https://coinmetrics.io/atlas/' style='color:#1f77b4;'>Coin Metrics ATLAS</a>",
                            font=dict(size=14)
                        )
                    ]
                )
            except IndexError:
                # st.dataframe(df)
                st.error(f"{df.iloc[1].asset_name.upper()} not defined before {df['day']}")

            # Add horizontal lines for trading hours and label them on the right hand side of the chart
            for market, hours in trading_hours.items():
                fig.add_shape(
                    type="line",
                    x0=0, x1=1, y0=hours['start'], y1=hours['start'],
                    line=dict(color="white", width=1, dash="dash"),
                    xref='paper', yref='y'
                )
                fig.add_shape(
                    type="line",
                    x0=0, x1=1, y0=hours['end'], y1=hours['end'],
                    line=dict(color="white", width=1, dash="dash"),
                    xref='paper', yref='y'
                )
                fig.add_annotation(
                    x=0.01, y=hours['start'], text=f"{market} open", showarrow=False,
                    xref='paper', yref='y', xanchor='left', yanchor='bottom', font=dict(size=8, color='white')
                )
                fig.add_annotation(
                    x=0.01, y=hours['end'], text=f"{market} close", showarrow=False,
                    xref='paper', yref='y', xanchor='left', yanchor='top', font=dict(size=8, color='white')
                )
            add_images_to_figure(fig, light=True)
            st.plotly_chart(fig, use_container_width=True)

    col1, col2 = st.columns(2)

    with col1:
        selected_heat_stables = st.multiselect(
            label="Select stablecoins:",
            options=[
                "dai",
                "eurc_eth",
                "gusd",
                "usdp",
                "pyusd_eth",
                "usdc_eth",
                "usdc_trx",
                "usdt_eth",
                "usdt_trx",
                "usdc_avaxc",
                "usdt_avaxc",
            ],
            default=["usdc_eth", "usdt_eth", "usdt_trx"],
        )

    with col2:
        selected_heat_data_type = st.selectbox(
            label="Select data type:",
            options=['Transaction Count', 'Cumulative Change'],
            index=0,
            key='selected_heat_data_type'
        )
    date_selection = st.date_input(
        "Select date range",
        value=(
            pd.to_datetime(TODAY, utc=True)-pd.Timedelta(weeks=8),
            pd.to_datetime(TODAY, utc=True)-pd.Timedelta(days=1)
        ), # pyright: ignore
        min_value=pd.to_datetime("2023-01-01", utc=True),
        max_value=pd.to_datetime(TODAY, utc=True),
        format="YYYY/MM/DD"
    )

    if len(date_selection) != 2: # pyright: ignore
        st.error("Please select both start and end dates.")
    else:
        select_start_date, select_end_date = date_selection # pyright: ignore
        if select_start_date > select_end_date:
            st.error("Start date cannot be after end date.")
        elif (select_end_date - select_start_date).days > 30*3:
            st.error("Date range cannot exceed 3 months.")
        else:
            # Update charts if conditions are met
            selected_heat_data_type = st.session_state.get('selected_heat_data_type', 'Transaction Count')
            heatmap_data = [fetch_heatmap_data(asset_name=asset, start_date=select_start_date, end_date=select_end_date, db_url=DB_URL) for asset in selected_heat_stables]
            if selected_heat_data_type == 'Transaction Count':
                plot_heatmaps(heatmap_data, data_type='tx_count')
            elif selected_heat_data_type == 'Cumulative Change':
                plot_heatmaps(heatmap_data, data_type='absolute_cumulative_change')


with md_tab:
    st.subheader("Market Data Metrics")

    # Fetch market data
    market_data = st.session_state['data']['md']

    # Volatility Realized USD Rolling 7D
    volatility_data = market_data.pivot(index='time', columns='asset', values='volatility_realized_usd_rolling_7d').fillna(0)
    fig_volatility = go.Figure()
    for asset in volatility_data.columns:
        fig_volatility.add_trace(go.Scatter(
            x=volatility_data.index, y=volatility_data[asset],
            mode='lines', name=asset, opacity=1
        ))
    fig_volatility.update_layout(
        title=title_format("Volatility Realized USD Rolling 7D"),
        xaxis_title="",
        yaxis_title="Volatility",
        legend_title="Asset",
        yaxis=dict(ticksuffix="%"),
        font=dict(family="Lato, sans-serif"),
        annotations=[
            dict(
                x=-0.1,
                y=-0.25,
                xref="paper",
                yref="paper",
                showarrow=False,
                text="Source: <a href='https://coinmetrics.io/market-data-feed/' style='color:#1f77b4;'>Coin Metrics Market Data Feed</a>",
                font=dict(size=14)
            )
        ]
    )
    add_images_to_figure(fig_volatility)
    st.plotly_chart(fig_volatility, use_container_width=True)

    # Volume Trusted Spot USD 1D
    volume_spot_data = market_data.pivot(index='time', columns='asset', values='volume_trusted_spot_usd_1d').fillna(0)
    fig_volume_spot = go.Figure()
    for asset in volume_spot_data.columns:
        fig_volume_spot.add_trace(go.Scatter(
            x=volume_spot_data.index, y=volume_spot_data[asset],
            mode='lines', name=asset, opacity=1
        ))
    fig_volume_spot.update_layout(
        title=title_format("Volume Trusted Spot"),
        xaxis_title="",
        yaxis_title="Volume USD",
        legend_title="Asset",
        yaxis=dict(tickprefix="$"),
        font=dict(family="Lato, sans-serif"),
        annotations=[
            dict(
                x=-0.1,
                y=-0.25,
                xref="paper",
                yref="paper",
                showarrow=False,
                text="Source: <a href='https://coinmetrics.io/market-data-feed/' style='color:#1f77b4;'>Coin Metrics Market Data Feed</a>",
                font=dict(size=14)
            )
        ]
    )
    add_images_to_figure(fig_volume_spot)
    st.plotly_chart(fig_volume_spot, use_container_width=True)

    # Volume Reported Future USD 1D
    volume_future_data = market_data.pivot(index='time', columns='asset', values='volume_reported_future_usd_1d').fillna(0)
    fig_volume_future = go.Figure()
    for asset in volume_future_data.columns:
        fig_volume_future.add_trace(go.Scatter(
            x=volume_future_data.index, y=volume_future_data[asset],
            mode='lines', name=asset, opacity=1
        ))
    fig_volume_future.update_layout(
        title=title_format("Volume Reported Future"),
        xaxis_title="",
        yaxis_title="Volume USD",
        legend_title="Asset",
        yaxis=dict(tickprefix="$"),
        font=dict(family="Lato, sans-serif"),
        annotations=[
            dict(
                x=-0.1,
                y=-0.25,
                xref="paper",
                yref="paper",
                showarrow=False,
                text="Source: <a href='https://coinmetrics.io/market-data-feed/' style='color:#1f77b4;'>Coin Metrics Market Data Feed</a>",
                font=dict(size=14)
            )
        ]
    )
    add_images_to_figure(fig_volume_future)
    st.plotly_chart(fig_volume_future, use_container_width=True)


# with adopt_tab:
#     stablecoins = ["USDT", "USDC", "DAI", "BUSD", "TUSD", "EURC"]
#     selected_stablecoin = pills("Select Stablecoin", stablecoins, index=0)


# # Sample data for each country
#     country_data = {
#         "Country": [
#             "Argentina", "Armenia", "Australia", "Bangladesh", "Belarus", "Bhutan", "Bolivia",
#             "Budapest", "Bosnia and Herzegovina", "Brazil", "Bulgaria", "Canada", "Cuba",
#             "Czech Republic", "Dominican Republic", "Austria", "Belgium", "Cyprus", "Estonia",
#             "Finland", "France", "Germany", "Greece", "Hungary", "Ireland", "Italy", "Latvia",
#             "Lithuania", "Luxembourg", "Malta", "Netherlands", "Portugal", "Slovakia",
#             "Slovenia", "Georgia", "Iceland", "India", "Japan", "Madagascar",
#             "Mongolia", "Nigeria", "Pakistan", "Peru", "Poland", "Romania", "Russia",
#             "Singapore", "South Africa", "South Korea", "Sri Lanka", "Switzerland",
#             "Tonga", "Turkey", "Ukraine", "United Kingdom", "United States", "Spain",
#             "China", "Mexico", "Chile", "Colombia"
#         ],
#         "Value": [
#             56768.97, 24.5, 9612.667, 1957.233, 5155.967, None, 138825.9, None, 167598.7,
#             6954.4, 8330.2, 1424.333, None, 1631.167, 830173.1, 830173.1, 830173.1, 830173.1,
#             830173.1, 830173.1, 830173.1, 830173.1, 830173.1, 830173.1, 830173.1,
#             830173.1, 830173.1, 830173.1, 830173.1, 830173.1, 830173.1, 830173.1,
#             830173.1, 8493.467, 5213.867, 2947.667, 277395.1, 1008.833, None, 551410.8,
#             None, 83.83333, 1316.7, 10853.37, 30950.93, 67.03333, 1894.4, 4355.167,
#             6666756.0, 1999.133, 11974.43, 19059.57, 2394415.0, 4345.767, 118178.4,
#             7303386.0, 830173.1, 2900059, 823588, 1128952, 183052
#         ]
#     }

#     # st.write(f"Number of countries: {len(country_data['Country'])}")
#     # st.write(f"Number of values: {len(country_data['Value'])}")

#     fig = px.choropleth(
#         pd.DataFrame(country_data).assign(log_value = lambda df: np.log(df['Value'])),
#         locations='Country',
#         locationmode='country names',
#         color='Value',
#         scope="world",
#         projection='equal earth',
#         color_continuous_scale='plasma'
#     )
#     fig.update_geos(
#         showcountries=True,
#         countrycolor="black",
#         showocean=True,
#         oceancolor="lightblue",
#         showcoastlines=True,
#     )
#     fig.update_layout(
#         title=title_format("Global Adoption"),
#         font=dict(family="Lato, sans-serif"),
#         paper_bgcolor="rgba(255,255,255,0)",
#         plot_bgcolor="rgba(50,50,50,0)",
#     )

#     fig.update_traces(marker=dict(line=dict(color='black', width=0.5)))

#     st.plotly_chart(fig, use_container_width=True)

#     st.caption("""
#     This visualization represents the global adoption of stablecoins across various countries. The color intensity indicates the aggregate volume traded for a single currency in each country. Countries with higher trading volumes are depicted with more intense colors, providing a clear view of where stablecoin adoption is most prevalent.
#     """)

with about_tab:
    st.markdown("### Coin Metrics Network Data")
    st.write("""
    Coin Metrics Network Data provides comprehensive and high-fidelity data on various blockchain networks. This data includes metrics such as transaction counts, active addresses, and transfer values, which are crucial for understanding the underlying activity and health of blockchain networks. By leveraging this data, analysts and investors can gain insights into network usage patterns, identify trends, and make informed decisions.
    """)

    st.markdown("### Coin Metrics Market Data")
    st.write("""
    Coin Metrics Market Data offers a detailed view of the trading activity across different cryptocurrency markets. This includes data on spot and futures trading volumes, realized volatility, and other key market indicators. Such data is essential for traders, market makers, and institutional investors who need to track market dynamics, assess liquidity, and manage risk effectively.
    """)

    st.markdown("### Coin Metrics ATLAS")
    st.write("""
    Coin Metrics ATLAS is a powerful tool that provides a unified view of both on-chain and market data. It enables users to perform in-depth analysis by combining network and market metrics, offering a holistic perspective on the cryptocurrency ecosystem. ATLAS is designed to support advanced research, trading strategies, and investment decisions by providing a comprehensive and integrated data platform.
    """)


# %%
