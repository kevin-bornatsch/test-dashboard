from plotly import graph_objects as go
from typing import Any, Dict, List, Optional, Union, cast
from enum import Enum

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


graph_style = go.Layout(
        height=500,
        colorway=CM_CHART_COLORS,
        font={'family':"Lato, sans-serif"},
        hovermode='x unified',
        # hoverlabel={'namelength':1},
        xaxis={
            'hoverformat':'%b %d, %Y %H:%M:%S UTC',  # Format with UTC label
            'title_text':"Time (UTC)"
        },
        legend={
            'yanchor':'bottom',
            'y':-0.55,
            'xanchor':"left",
            'x':0.01,
            'orientation':'h',
        },
        title={
            'font':{'size':25, 'family':'Lato, sans-serif'},
            'xref':'paper'
        },
        yaxis={
            'tickprefix': '$',
            'tickformat': ',.0f',
            'separatethousands': True
        },
        paper_bgcolor='white',
        plot_bgcolor='white'
    )

green_red_style = go.Layout(
    height=500,
    colorway=CM_CHART_GREEN_RED,
    font={'family':"Lato, sans-serif"},
    hovermode='x unified',
    legend={
        'yanchor':'bottom',
        'y':-0.55,
        'xanchor':"left",
        'x':0.01,
        'orientation':'h',
    },
    title={
        'font':{'size':25, 'family':'Lato, sans-serif'},
        'xref':'paper'
    }
)

single_value_style = go.Layout(
    height=100,
    margin={'t': 35,
        'r': 50,
        'b': 20,
        'l': 0,
        'pad': 5,},
    font={'family':"Lato, sans-serif"},
    title={
            'font':{'size':20, 'family':'Lato, sans-serif'},
            'xref':'paper'
        }
)

bar_chart_style = go.Layout(
        height=500,
        colorway=CM_CHART_COLORS,
        font={'family':"Lato, sans-serif"},
        hovermode='x unified',
        # legend={
        #     'yanchor':'bottom',
        #     'y':-0.55,
        #     'xanchor':"left",
        #     'x':0.01,
        #     'orientation':'h',
        # },
        title={
            'font':{'size':25, 'family':'Lato, sans-serif'},
            'xref':'paper'
        }
    )