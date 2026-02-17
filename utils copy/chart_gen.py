import plotly.graph_objects as go
from coinmetrics.api_client import CoinMetricsClient
import os
from enum import Enum
import polars as pl
from datetime import datetime, timedelta
import datetime as dt
import formatting
from typing import Any, Dict, List, Optional, Union, cast
from plotly.subplots import make_subplots
# import plotly.express as px
import streamlit as st
import numpy as np
import graph_styles as gs
import requests
from settings import ttl

CM_CHART_COLORS = [
    '#1E2130',   # cmPurple7
    # '#BAC0DD',   # cmPurple3
    '#ff9900',   # chartOrangeBTC
    '#FFC931',   # cmYellow3
    
    '#25A3DA',   # chartIndigoETH
    # '#FFE119',   # chartYellow
    '#4363D8',   # chartBlue
    '#9C28B1',   # chartPurple
    '#25C6DA',   # chartCyan
    '#F032E6',   # chartMagenta
    '#BFEF45',   # chartLime
    '#019688',   # chartTeal
    '#FF8B7F',   # chartPink
    '#FF7A00',   # chartOrange
    '#B869C5',   # chartLavander
    '#795547',   # chartBrown
    '#FFF69E',   # chartBeige
    '#800000',   # chartMaroon
    '#AAFFC3',   # chartMint
    '#808000',   # chartOlive
    '#FFD8B1',   # chartApricot
    '#3939AC',   # chartNavy
    '#90A4AD',   # chartGrey
]

CM_CHART_GREEN_RED = [
    '#4EB265',   # chartGreen
    '#E6194B',   # chartRed
    '#37367b',   # chartIndigoETH
]

class DataSource(Enum):
    ND = "Network Data"
    MD = "Market Data"
    ATLAS = "Atlas"
    PRICE = "Prices"
    PRECOG = "Precog"

def get_data_source_link(data_type: Union[DataSource, List[DataSource]]) -> str:
    base_url = "https://coinmetrics.io/"
    if isinstance(data_type, list):
        sources = []
        for dt in data_type:
            if dt == DataSource.ND:
                sources.append(f"<a href='{base_url}network-data-pro/' style='color:#1f77b4;'>Coin Metrics {dt.value}</a>")
            elif dt == DataSource.MD:
                sources.append(f"<a href='{base_url}market-data/' style='color:#1f77b4;'>Coin Metrics {dt.value}</a>")
            elif dt == DataSource.ATLAS:
                sources.append(f"<a href='{base_url}atlas/' style='color:#1f77b4;'>Coin Metrics {dt.value}</a>")
            elif dt == DataSource.PRICE:
                sources.append(f"<a href='{base_url}prices/' style='color:#1f77b4;'>Coin Metrics {dt.value}</a>")
            elif dt == DataSource.PRECOG:
                sources.append(f"<a href='{base_url}precog/' style='color:#1f77b4;'>Coin Metrics {dt.value}</a>")
        return "Source: " + " & ".join(sources)
    elif data_type == DataSource.ND:
        return f"Source: <a href='{base_url}network-data-pro/' style='color:#1f77b4;'>Coin Metrics {data_type.value}</a>"
    elif data_type == DataSource.MD:
        return f"Source: <a href='{base_url}market-data/' style='color:#1f77b4;'>Coin Metrics {data_type.value}</a>"
    elif data_type == DataSource.ATLAS:
        return f"Source: <a href='{base_url}atlas/' style='color:#1f77b4;'>Coin Metrics {data_type.value}</a>"
    elif data_type == DataSource.PRICE:
        return f"Source: <a href='{base_url}prices/' style='color:#1f77b4;'>Coin Metrics {data_type.value}</a>"
    elif data_type == DataSource.PRECOG:
        return f"Source: <a href='{base_url}precog/' style='color:#1f77b4;'>Coin Metrics {data_type.value}</a>"
    else:
        return "Source: Unknown"

def annotation(data_source):
    return dict(
        x=0,
        y=-0.3,
        xref="paper",
        yref="paper",
        showarrow=False,
        text=get_data_source_link(data_type=data_source),
        font=dict(size=14),
    )

@st.cache_data(ttl=ttl)
def multi_line_chart(_df:pl.DataFrame,title_str='', data_source=Union[DataSource, List[DataSource]]):
    df = _df.filter(pl.col('Rank') <= 20)
    df = df.with_columns(
        pl.col('Interval Lower Bound').str.replace(',', '').str.slice(1).cast(pl.Float64),
        pl.col('Interval Upper Bound').str.replace(',', '').str.slice(1).cast(pl.Float64),
        pl.col('Point Forecast').str.replace(',', '').str.slice(1).cast(pl.Float64),
        pl.col('CM Reference Rate at Eval Time').str.replace(',', '').str.slice(1).cast(pl.Float64)
    )
    # print(df)
    df = df.group_by('Evaluation Time').agg(pl.col('Interval Lower Bound').mean(), pl.col('Interval Upper Bound').mean(), pl.col('Point Forecast').mean(), pl.col('CM Reference Rate at Eval Time').mean()).sort(by='Evaluation Time')
    plots = []
    plots.append(
        go.Scatter(
            x=df['Evaluation Time'],
            y=df['CM Reference Rate at Eval Time'],
            mode='lines',
            name='CM Reference Rate at Eval Time'
        )
    )
    plots.append(
        go.Scatter(
            x=df['Evaluation Time'],
            y=df['Interval Lower Bound'],
            mode='lines',
            name='Avg Interval Lower Bound',
            line=dict(dash='dot')
        )
    )
    plots.append(
        go.Scatter(
            x=df['Evaluation Time'],
            y=df['Interval Upper Bound'],
            mode='lines',
            name='Avg Interval Upper Bound',
            line=dict(dash='dot')
        )
    )
    plots.append(
        go.Scatter(
            x=df['Evaluation Time'],
            y=df['Point Forecast'],
            mode='lines',
            name='Avg Point Forecast',
            # line=dict(dash='dash')
        )
    )

    
    
    style = gs.graph_style
    style.title.text = '{}'.format(title_str).upper()
    fig = go.Figure(data=plots, layout=style)
        
    fig = formatting.add_images_to_figure(fig)
    fig.update_layout(
        annotations=[
            annotation(data_source)
        ]
    )
    return(fig)

def single_value(number, title_str, data_source:Union[DataSource, List[DataSource]], number_prefix="", comparison=0) -> go.Figure:
    if comparison == 0:
        fig = go.Figure(go.Indicator(
            domain= {'x': [0, 1], 'y': [0, 1]},
            value=number,
            number= {'valueformat': number_prefix+",.2f"},
            align='left',
            mode='number',
            # delta={'reference': df['ReferenceRateUSD'].iloc[-2]},
        ))
    else:
        fig = go.Figure(go.Indicator(
            domain= {'x': [0, 1], 'y': [0, 1]},
            value=number,
            number= {'valueformat': number_prefix+",.2f", 'font': {'size': 40}},
            align='left',
            mode='number+delta',
            delta={
                'reference': comparison, 
                "valueformat": ".2f", 
                "prefix": "$",
                'font': {'size': 20}}
        ))
    
    fig = formatting.add_images_to_figure(fig, light=False)
    style = gs.single_value_style
    style.title.text = '{}'.format(title_str).upper()
    if '<br>' in title_str:
        style.height = 150
        style.margin.t = 70
    elif comparison != 0:
        style.height = 120
        # style.margin.t = 70
    else:
        style = gs.single_value_style
        style.title.text = '{}'.format(title_str).upper()
        style.height = 100
        style.margin.t = 35
    fig.update_layout(style)

    fig.update_layout(
        annotations=[
            annotation(data_source),
        ],
    )
    
    return fig

def single_value_html(title:str, value:str):
    html_template = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <style>
            .container {{
                display: flex;
                justify-content: space-between;
                align-items: center;
                padding: 10px;
                font-family: 'Lato', sans-serif;
            }}
            .title {{
                font-size: 20px;
                font-weight: bold;
                color: #333;
            }}
            .value {{
                font-size: 36px;
                
                color: #555;
            }}
            .logo img {{
                height: 20px;
            }}
        </style>
    </head>
    <body>

    <div class="container">
        <div>
            <div class="title">{title}</div>
            <div class="value">{value}</div>
        </div>
        
    </div>

    </body>
    </html>
    """
    return html_template