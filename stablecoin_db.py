# %%
import altair
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
# %%
import plotly
import plotly.express as px
from plotly.subplots import make_subplots
import plotly.graph_objects as go
from datetime import date, datetime, time
import numpy as np
from matplotlib import pyplot as plt
import matplotlib as mpl
from matplotlib.offsetbox import OffsetImage, AnnotationBbox
from matplotlib.ticker import FuncFormatter
import matplotlib.ticker as mtick
import psycopg2
#from sqlalchemy import create_engine

from coinmetrics.api_client import CoinMetricsClient
client = CoinMetricsClient("mpiia0rX395GvaX7ilz1")

st.set_page_config(
    page_title="Coin Metrics Stablecoin Dashboard",
    page_icon="🏂",
    layout="wide",
    initial_sidebar_state="expanded"
)

altair.themes.enable("dark")
st.title("Coin Metrics Stablecoin Dashboard")
# %%
# data fetching and processing 
# usdc_avax, usdt_avax, tusd_avax, pyusd_eth, eurcv_eth, eurc_eth, usdc_trx

main_api_stablecoin_assets = ['usdc', 'usdc_sol', 'usdt_eth', 'usdt_trx', 'usdt_sol', 
                              'dai', 'busd', 'gusd', 'husd', 'pax', 'sai', 'tusd', 'usdk']
# staging_api_stablecoin_assets = ['usdc_avax', 'usdt_avax', 'tusd_avax', 'pyusd_eth', 
#                                  'eurcv_eth', 'eurc_eth', 'usdc_trx']

@st.cache_data
def fetch_stablecoin_supply(start_time="2019-01-01", end_time="2024-05-13") -> pd.DataFrame:
    metrics = ["SplyCur"]
    return client.get_asset_metrics(
        assets=main_api_stablecoin_assets, 
        metrics=metrics, 
        start_time=start_time, 
        end_time=end_time, 
        frequency="1d").to_dataframe()

@st.cache_data
def fetch_stablecoin_transfer_value(start_time="2019-01-01", end_time="2024-05-13") -> pd.DataFrame:
    metrics = ["TxTfrValAdjUSD"]
    return client.get_asset_metrics(
        assets=main_api_stablecoin_assets, 
        metrics=metrics, 
        start_time=start_time, 
        end_time=end_time, 
        frequency="1d").to_dataframe()

@st.cache_data
def fetch_act_balances(start_time="2019-01-01", end_time="2024-05-13"):
    asset_list=['usdc', 'usdt_eth', 'usdt_trx', #'usdt_sol', 'usdc_sol', 
                'dai', 'busd', 'gusd', 'husd', 'pax', 'sai', 'tusd', 'usdk']
    metric_list=["AdrBalNtv0.1Cnt", "AdrBalNtv1Cnt", "AdrBalNtv100Cnt", "AdrBalNtv1KCnt", 
                 "AdrBalNtv10KCnt", "AdrBalNtv100KCnt", "AdrBalNtv1MCnt"],
    return client.get_asset_metrics(
        assets=asset_list, 
        metrics=metric_list[0], 
        start_time=start_time, 
        end_time=end_time, 
        frequency="1d"
        ).to_dataframe()

# Read in the data 

tab1, tab2, tab3 = st.tabs(['All', 'Distribution', 'Market Data'])

with tab1:
    stablecoin_supply = fetch_stablecoin_supply()
    stablecoin_transfer_value = fetch_stablecoin_transfer_value()

    # TOTAL STABLECOIN SUPPLY 
    stablecoin_supply = fetch_stablecoin_supply()
    # stablecoin_supply['time'] = pd.to_datetime(stablecoin_supply['time'])
    latest_supply_per_asset = stablecoin_supply.sort_values(by='time').groupby('asset').last()
    total_supply = latest_supply_per_asset['SplyCur'].sum()
    total_supply_in_billions = total_supply / 1e9
    formatted_total_supply = f"{total_supply_in_billions:.1f}B"

    st.markdown("#### Total Stablecoin Supply")
    st.metric(label="", value=formatted_total_supply)

    # STABLECOIN SUPPLY BY ASSET
    stablecoin_supply['time'] = pd.to_datetime(stablecoin_supply['time'])
    stablecoin_supply['SplyCur'] = pd.to_numeric(stablecoin_supply['SplyCur'], errors='coerce')

    pivot_df = stablecoin_supply.pivot(index='time', columns='asset', values='SplyCur').fillna(0)
    colors = px.colors.qualitative.Plotly
    fig = go.Figure()

    for i, column in enumerate(pivot_df.columns):
        fig.add_trace(go.Scatter(
            x=pivot_df.index, y=pivot_df[column],
            mode='lines', stackgroup='one', 
            name=column, line=dict(width=0.5),
            fill='tonexty', line_color=colors[i % len(colors)]  
        ))

    # Update layout to add titles and axis labels
    fig.update_layout(
        title='Stablecoin Supply by Asset',
        xaxis_title='Time', yaxis_title='Supply (Native Units)',
        legend_title='Stablecoin',
        xaxis=dict(type='date'), yaxis=dict(tickformat=",")
    )

    st.plotly_chart(fig, use_container_width=True) 

    # STABLECOIN TRANSFER VALUE
    stablecoin_transfer_value = stablecoin_transfer_value.convert_dtypes()
    stablecoin_transfer_value = stablecoin_transfer_value.applymap(lambda x: float('nan') if pd.isna(x) else x)
    stablecoin_transfer_value['time'] = pd.to_datetime(stablecoin_transfer_value['time'])
    stablecoin_transfer_value['TxTfrValAdjUSD'] = pd.to_numeric(stablecoin_transfer_value['TxTfrValAdjUSD'], errors='coerce').fillna(0)

    # Group by 'asset' and resample by month
    stablecoin_transfer_value.set_index('time', inplace=True)
    monthly_totals = stablecoin_transfer_value.groupby('asset').resample('M')['TxTfrValAdjUSD'].sum()
    pivot_data = monthly_totals.unstack(level=0)
    long_format = pivot_data.reset_index().melt(id_vars=['time'], var_name='asset', value_name='TxTfrValAdjUSD')

    # Define a color palette
    colors = px.colors.qualitative.Plotly

    # Create the Plotly bar chart
    fig = px.bar(long_format, x='time', y='TxTfrValAdjUSD', color='asset', 
                labels={'TxTfrValAdjUSD': 'Transfer Value (USD)', 'time': 'Month'},
                title='Adjusted Transfer Value by Stablecoin (USD)',
                color_discrete_sequence=colors)

    # Update layout
    fig.update_layout(
        xaxis_title='Month',
        yaxis_title='Transfer Value (USD)',
        legend_title="Stablecoin",
        xaxis=dict(type='date'),
        yaxis=dict(
            tickformat="$,.0f",
            ticks="outside",
            tickprefix="$",
            exponentformat='e'
        ),
        bargap=0.2
    )
    st.plotly_chart(fig, use_container_width=True)

with tab2:
    active_balances = fetch_act_balances()

    # Convert 'time' to datetime and set as index
    active_balances.set_index('time', inplace=True)

    # Generate a list of unique assets for the dropdown
    assets_list = active_balances['asset'].unique()

    # Streamlit widget for asset selection
    selected_asset = st.selectbox('Select an asset:', assets_list, format_func=str.upper)

    # Filter the DataFrame based on the selected asset
    filtered_data = active_balances[active_balances['asset'] == selected_asset]

    # Plotting
    fig = go.Figure()

    # Prepare data for stacked area plot
    for metric in ["AdrBalNtv0.1Cnt", "AdrBalNtv1Cnt", "AdrBalNtv100Cnt", "AdrBalNtv1KCnt", "AdrBalNtv10KCnt", "AdrBalNtv100KCnt", "AdrBalNtv1MCnt"]:
        fig.add_trace(go.Scatter(x=filtered_data.index, y=filtered_data[metric], mode='lines', name=metric, stackgroup='one'))

    # Update layout for stacked area plot
    fig.update_layout(title=f'Distribution of Balance Counts Over Time for {selected_asset}',
                    xaxis_title='Time',
                    yaxis_title='Count',
                    legend_title='Balance Metric')

    # Display the plot in Streamlit
    st.plotly_chart(fig, use_container_width=True)