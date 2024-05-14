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

import base64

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
# Preload images in the global context
with open("cm-dark-wordmark@2x.png", "rb") as image_file:
    encoded_image = base64.b64encode(image_file.read()).decode()
wordmark_image = f"data:image/png;base64,{encoded_image}"

with open("cm-dark-symbol@2x.png", "rb") as image_file:
    encoded_image = base64.b64encode(image_file.read()).decode()
watermark_image = f"data:image/png;base64,{encoded_image}"

def add_images_to_figure(fig):
    fig.add_layout_image(
        dict(
            source=wordmark_image,
            xref="paper", yref="paper",
            x=1, y=1.05,
            sizex=0.2, sizey=0.2,
            xanchor="right", yanchor="bottom"
        )
    )

    fig.add_layout_image(
        dict(
            source=watermark_image,
            xref="paper", yref="paper",
            x=0.8, y=0.3,
            sizex=0.4, sizey=0.4,
            xanchor="center", yanchor="middle",
            opacity=0.5
        )
    )
    return fig
    
# def lato bold title:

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

@st.cache_data
def fetch_transfer_ab(start_time="2019-01-01", end_time="2024-05-13"):
    asset_list=['usdc', 'usdt_eth', 'usdt_trx', #'usdt_sol', 'usdc_sol', 
            'busd', 'husd', 'pax']
    metric_list=["TxTfrValBelUSD10kNtv", "TxTfrValBelUSD1kNtv", "TxTfrValBelUSD500Ntv",
                 "TxTfrValBelUSD100Ntv"],
    return client.get_asset_metrics(
        assets=asset_list, 
        metrics=metric_list[0], 
        start_time=start_time, 
        end_time=end_time, 
        frequency="1d"
        ).to_dataframe()

# Read in the data 

all_tab, dist_tab, heat_tab, md_tab = st.tabs(
    ["All", "Distribution", "Time Zone Activity", "Market Data"]
)

with all_tab:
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
        title={
            "text": f"<b>Stablecoin Supply by Asset</b>",
            "font": {"family": "Lato, sans-serif", "weight": "bold", "size": 24},
        },
        xaxis_title="",
        yaxis_title="Supply (Native Units)",
        legend_title="Stablecoin",
        xaxis=dict(type="date"),
        yaxis=dict(tickformat=","),
        font=dict(family="Lato, sans-serif"),
    )

    add_images_to_figure(fig)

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
                color_discrete_sequence=colors)

    # Update layout
    fig.update_layout(
        title={
            "text": f"<b>Adjusted Transfer Value by Stablecoin (USD)</b>",
            "font": {"family": "Lato, sans-serif", "weight": "bold", "size": 24},
        },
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
        bargap=0.2,
        font=dict(family="Lato, sans-serif")
    )

    add_images_to_figure(fig)

    st.plotly_chart(fig, use_container_width=True)

with dist_tab:
    active_balances_df = fetch_act_balances()
    transfer_ab_df = fetch_transfer_ab()

    # Convert 'time' to datetime and set as index
    # active_balances_df.set_index('time', inplace=True)

    # Streamlit widget for asset selection
    selected_asset_bal = st.selectbox(
        "Select an asset:",
        active_balances_df["asset"].unique(),
        index=7,
        format_func=str.upper,
    )

    # Filter the DataFrame based on the selected asset
    filtered_data = active_balances_df[active_balances_df['asset'] == selected_asset_bal]

    # Plotting the first plot
    fig1 = go.Figure()

    # Prepare data for stacked area plot
    for metric in ["AdrBalNtv0.1Cnt", "AdrBalNtv1Cnt", "AdrBalNtv100Cnt", "AdrBalNtv1KCnt", "AdrBalNtv10KCnt", "AdrBalNtv100KCnt", "AdrBalNtv1MCnt"]:
        fig1.add_trace(go.Scatter(x=filtered_data.index, y=filtered_data[metric], mode='lines', name=metric, stackgroup='one'))

    # Update layout for stacked area plot
    fig1.update_layout(
        title={
            'text': f'<b>Distribution of Balance Counts Over Time for ${selected_asset_bal.upper()}</b>',
            'font': {'family': "Lato, sans-serif", 'weight': 'bold', 'size': 24}
        },
        xaxis_title='',
        yaxis_title='Address Count',
        legend_title='',
        font=dict(family="Lato, sans-serif"),
        
    )

    add_images_to_figure(fig1)

    # Display the first plot in Streamlit
    st.plotly_chart(fig1, use_container_width=True)
    
    # Streamlit widget for asset selection
    selected_asset_tfrs = st.selectbox(
        "Select an asset:",
        transfer_ab_df["asset"].unique(),
        index=3,
        format_func=str.upper,
    )

    # Plotting the second plot using transfer_ab_df
    fig2 = go.Figure()

    # Convert 'time' to datetime and set as index for transfer_ab_df
    transfer_ab_df['time'] = pd.to_datetime(transfer_ab_df['time'])
    transfer_ab_df.set_index('time', inplace=True)

    # Filter the DataFrame based on the selected asset
    filtered_transfer_data = transfer_ab_df[transfer_ab_df['asset'] == selected_asset_tfrs]

    # Calculate the total transfer value for each time point
    filtered_transfer_data['TotalTransferValue'] = filtered_transfer_data[["TxTfrValBelUSD10kNtv", "TxTfrValBelUSD1kNtv", "TxTfrValBelUSD500Ntv", "TxTfrValBelUSD100Ntv"]].sum(axis=1)

    # Prepare data for a 100% stacked area plot
    for metric in ["TxTfrValBelUSD10kNtv", "TxTfrValBelUSD1kNtv", "TxTfrValBelUSD500Ntv", "TxTfrValBelUSD100Ntv"]:
        fig2.add_trace(go.Scatter(
            x=filtered_transfer_data.index, 
            y=(filtered_transfer_data[metric] / filtered_transfer_data['TotalTransferValue']) * 100, 
            mode='lines', 
            name=metric, 
            stackgroup='one'
        ))

    # Update layout for the 100% stacked area plot
    fig2.update_layout(
        title={
            "text": f"<b>Time Series of Transfer Values for ${selected_asset_tfrs.upper()} (100% Stacked)</b>",
            "font": {"family": "Lato, sans-serif", "weight": "bold", "size": 24},
        },
        xaxis_title="",
        yaxis_title="Percentage of Total Transfer Value",
        legend_title="",
        font=dict(family="Lato, sans-serif")
    )

    add_images_to_figure(fig2)

    # Display the second plot in Streamlit
    st.plotly_chart(fig2, use_container_width=True)

# %%
