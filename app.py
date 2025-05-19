import streamlit as st
from streamlit_autorefresh import st_autorefresh
from analytics_tab import render_analytics_tab


import formatting
from settings import ttl

from utils.chart_gen import DataSource, multi_line_chart
from utils.utils import get_time
from utils.data_pull import get_latest_rr, query_next_eval, fetch_data_from_db

st.set_page_config(page_title='Precog', layout='wide')
st_autorefresh(interval=(ttl+2)*1000, key='data_refresh')

# Apply styles directly
st.markdown("""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Lato:ital,wght@0,100;0,300;0,400;0,700;0,900;1,100;1,300;1,400;1,700;1,900&display=swap');
        
        :root {
            --color-primary-white: #FFFFFF;
            --color-primary-purple-1: #ECEEF6;
            --color-primary-purple-2: #D2D6E8;
            --color-primary-purple-3: #BAC0DD;
            --color-primary-purple-4: #757CA1;
            --color-primary-purple-5: #495070;
            --color-primary-purple-6: #292D3E;
            --color-primary-purple-7: #1E2130;
            --color-primary-purple-8: #161823;
            --color-secondary-red-1: #FDD8DA;
            --color-secondary-red-2: #F9A9AE;
            --color-secondary-red-3: #F47B81;
            --color-secondary-red-4: #F04C55;
            --color-secondary-red-5: #DE333C;
            --color-secondary-red-6: #CB1922;
            --color-secondary-red-7: #B90009;
            --color-secondary-red-8: #970008;
            --color-secondary-green-1: #DEFAB5;
            --color-secondary-green-2: #C3EB89;
            --color-secondary-green-3: #A8DC5C;
            --color-secondary-green-4: #8DCD30;
            --color-secondary-green-5: #63B22D;
            --color-secondary-green-6: #389729;
            --color-secondary-green-7: #0E7C26;
            --color-secondary-green-8: #026618;
            --color-secondary-blue-1: #D3F2FF;
            --color-secondary-blue-2: #9CE0FB;
            --color-secondary-blue-3: #66CDF8;
            --color-secondary-blue-4: #2FBBF4;
            --color-secondary-blue-5: #25A3DA;
            --color-secondary-blue-6: #1A8BBF;
            --color-secondary-blue-7: #1072A5;
            --color-secondary-blue-8: #055A8A;
            --color-secondary-yellow-1: #FFEBB4;
            --color-secondary-yellow-2: #FFDA73;
            --color-secondary-yellow-3: #FFC931;
            --color-secondary-yellow-4: #FCAF27;
            --color-secondary-yellow-5: #F9951D;
            --color-secondary-yellow-6: #F77C14;
            --color-secondary-yellow-7: #F4620A;
            --color-secondary-yellow-8: #F14800;
        }

        body {
            font-family: 'Lato', sans-serif;
        }
        
        h1 {
            font-size: 2rem !important;
            font-weight: 600 !important;
        }
        
        h2 {
            font-size: 1.5rem !important;
            font-weight: 600 !important;
        }
        
        h3 {
            font-size: 1.5rem !important;
            font-weight: 500 !important;
            padding-top: 0 !important;
        }
        
        .stColumn {
            padding: 1rem;
            background: white;
            border: 1px solid var(--color-primary-purple-7);
            border-bottom-width: 2px;
            border-radius: 3px;
        }
        
        [class^="st-emotion-cache"] a {
            color: var(--color-secondary-blue-6);
            text-decoration: none;
        }
        
        [class^="st-emotion-cache"] a:hover {
            text-decoration: underline;
        }
        
        .precog-docs {
            padding: .5rem 1rem;
            border: 1px solid var(--color-primary-purple-3);
            background: transparent;
            border-radius: 3px;
            text-decoration: none;
            color: var(--color-primary-purple-7) !important;
        }
        
        .precog-docs:hover {
            border: 1px solid var(--color-primary-purple-7) !important;
            text-decoration: none !important;
        }
        
        .precog-docs:active {
            border: 1px solid var(--color-primary-purple-3) !important;
            border-top-width: 2px !important;
            background: var(--color-primary-purple-2) !important;
            text-decoration: none !important;
        }
        
        [data-baseweb="tab-list"] {
            gap: 0;
        }
        
        [data-baseweb="tab-list"]::after {
            display: inline-flex;
            content: '';
            width: 100%;
            height: 40px;
            border-bottom: 1px solid var(--color-primary-purple-7);
        }
        
        [data-baseweb="tab"] {
            padding: 1rem 2rem;
            border: none;
            border-bottom: 1px solid var(--color-primary-purple-7);
            color: var(--color-primary-purple-3);
            border-radius: 3px 3px 0 0;
        }
        
        [data-baseweb="tab"]:active {
            border-bottom: 1px solid var(--color-primary-purple-7);
            color: var(--color-primary-purple-3);
            background: var(--color-primary-purple-2);
        }
        
        [data-baseweb="tab"] > div > p {
            font-size: 1rem !important;
        }
        
         [data-baseweb="tab"][aria-selected="true"] {
             border: 1px solid var(--color-primary-purple-7);
             border-bottom: none;
             border-radius: 3px 3px 0 0;
            color: var(--color-primary-purple-7);
         }
         
         [data-baseweb="tab-border"],
         [data-baseweb="tab-highlight"]{
             display: none !important;
         }
    </style>
""", unsafe_allow_html=True)

st.markdown("""
    <div style="display: flex; justify-content: space-between; align-items: center; padding: 0 0 2rem 0">
        <svg width="223" height="24" viewBox="0 0 167 18" fill="currentColor" xmlns="http://www.w3.org/2000/svg">
            <path d="M0,8.99C0,3.75,4.03,0,9.44,0c3.01,0,5.52,1.09,7.16,3.08l-2.59,2.39c-1.17-1.34-2.64-2.04-4.38-2.04
            c-3.26,0-5.57,2.29-5.57,5.57c0,3.28,2.31,5.57,5.57,5.57c1.74,0,3.21-0.7,4.38-2.06l2.59,2.39C14.96,16.9,12.45,18,9.41,18
            C4.02,18,0,14.25,0,9.01V8.99z M17.95,9c0-5.17,4.03-9,9.52-9s9.52,3.8,9.52,9s-4.05,9-9.52,9S17.95,14.17,17.95,9z M32.92,9
            c0-3.31-2.34-5.57-5.44-5.57S22.04,5.69,22.04,9s2.34,5.57,5.44,5.57S32.92,12.31,32.92,9z M39.69,0.3h4.03v17.4h-4.03V0.3z
            M62.39,0.3v17.4h-3.31L50.4,7.14V17.7h-3.98V0.3h3.33l8.65,10.56V0.3H62.39z M81.53,17.7L81.51,2.81l-7.28,12.58h-0.62L66.33,2.86
            V17.7h-1.24V0.3h1.07l7.78,13.45L81.72,0.3h1.04l0.02,17.4H81.53z M97.49,16.56v1.14H85.48V0.3h11.63v1.14H86.74V8.3h9.27v1.12
            h-9.27v7.13h10.74L97.49,16.56z M100.19,1.44V0.3h13.8v1.14h-6.26V17.7h-1.27V1.44H100.19z M128.77,17.7l-4.15-5.82
            c-0.55,0.07-1.09,0.12-1.69,0.12h-4.97v5.69h-1.27V0.3h6.24c4.38,0,7.01,2.19,7.01,5.87c0,2.76-1.49,4.67-4.08,5.44l4.35,6.09
            H128.77z M122.93,10.89c3.73,0,5.72-1.74,5.72-4.72s-1.99-4.72-5.72-4.72h-4.97v9.45h4.97V10.89z M132.91,0.3h1.27v17.4h-1.27V0.3z
            M136.88,8.99c0-5.17,3.93-8.99,9.2-8.99c2.51,0,4.77,0.81,6.31,2.46l-0.81,0.84c-1.52-1.5-3.37-2.1-5.45-2.1
            c-4.54,0-7.96,3.35-7.96,7.81c0,4.46,3.42,7.81,7.96,7.81c2.08,0,3.93-0.63,5.45-2.13l0.81,0.84c-1.55,1.65-3.8,2.48-6.31,2.48
            c-5.27,0-9.2-3.83-9.2-8.99V8.99z M153.73,15.59l0.58-0.96c1.22,1.27,3.47,2.23,5.86,2.23c3.55,0,5.12-1.55,5.12-3.47
            c0-5.32-11.08-2.13-11.08-8.67c0-2.51,1.93-4.72,6.29-4.72c1.95,0,3.98,0.61,5.35,1.6l-0.48,1.04c-1.47-1.01-3.27-1.5-4.87-1.5
            c-3.45,0-4.99,1.6-4.99,3.55c0,5.32,11.08,2.18,11.08,8.62c0,2.51-2,4.69-6.39,4.69c-2.64,0-5.17-0.99-6.46-2.41H153.73z"></path>
        </svg>
        <a href="https://coinmetrics.io/precog/" target="_blank" class="precog-docs">
            Precog Documentation
        </a>
    </div>
""", unsafe_allow_html=True)

tab1, tab2, tab3 = st.tabs(["Precog Insights", "Miner Leaderboard", "Analytics"])
df, top20_interval_lower, top20_interval_upper, top20_point_prediction, top_miner, top_interval_lower, top_interval_upper, top_point_prediction = fetch_data_from_db()

with tab1:
    st.title('Precog Insights', anchor=False)

    rr = float(get_latest_rr('btc', '1s'))

    col1, col2, col3, col4 = st.columns(4)
    col1.metric(label='BITCOIN REFERENCE RATE', value=f"${rr:,.2f}")
    col1.caption("""Source: [Coin Metrics Prices](https://coinmetrics.io/prices/)""")
    col2.metric(label='CURRENT TIME', value=get_time(), help='Time the dashboard was last updated. Updates should happen every  5 minutes.')
    col3.metric(label='LATEST PREDICTION MADE AT', value=str(df['Prediction Time'][0])[11:-6] + " UTC")
    col3.caption("Prediction made for one hour from timestamp.")
    col4.metric(label='NEXT EVALUATION EXPECTED AT', value=str(query_next_eval()))
    col4.caption("Evaluations compare the price at the time of evaluation to the price predicted by miners 1 hour ago.")

    st.divider()

    st.header("Top 20 Miner's Forecasts", help="Top Miners are determined by average reward over last 12 evaluations")
    col1, col2 = st.columns([1,2])
    col1.caption("Forecast for 1 hour from "+str(df['Prediction Time'][0])+" UTC")
    col1.metric(label='TOP 20 AVG POINT FORCAST', value=f"${top20_point_prediction:,.2f}", help='Delta compared to current Reference Rate', delta=f"{(top20_point_prediction-rr):,.2f} USD")
    col1.caption("""Source: [Coin Metrics Precog](https://coinmetrics.io/precog/)""")
    col1.metric(label='TOP 20 AVG INTERVAL LOWER', value=f"${top20_interval_lower:,.2f}")
    col1.caption("""Source: [Coin Metrics Precog](https://coinmetrics.io/precog/)""")
    col1.metric(label='TOP 20 AVG INTERVAL UPPER', value=f"${top20_interval_upper:,.2f}")
    col1.caption("""Source: [Coin Metrics Precog](https://coinmetrics.io/precog/)""")

    col2.plotly_chart(multi_line_chart(df, title_str="Miner Predictions Over Time", data_source=DataSource.PRECOG))
    st.divider()

    st.header("Top Miner's Forecasts", help="Top Miners are determined by average reward over last 12 evaluations")
    st.text('Top miner in last interval: '+str(top_miner))
    st.caption("Forecast for 1 hour from "+str(df['Prediction Time'][0])+" UTC")
    col1, col2, col3 = st.columns(3)
    col1.metric(label='TOP MINER POINT FORCAST', value=f"${top_point_prediction:,.2f}", help='Delta compared to current Reference Rate', delta=f"{(top_point_prediction-rr):,.2f} USD")
    col1.caption("""Source: [Coin Metrics Precog](https://coinmetrics.io/precog/)""")
    col2.metric(label='TOP MINER INTERVAL LOWER', value=f"${top_interval_lower:,.2f}")
    col2.caption("""Source: [Coin Metrics Precog](https://coinmetrics.io/precog/)""")
    col3.metric(label='TOP MINER INTERVAL UPPER', value=f"${top_interval_upper:,.2f}")
    col3.caption("""Source: [Coin Metrics Precog](https://coinmetrics.io/precog/)""")

with tab2:
    st.title('Miner Leaderboard', anchor=False)
    st.caption('Miner results are averaged across all validator results and ordered by the Average Reward at the Evaluation Time.')
    st.dataframe(df, use_container_width=True, height=1000)

with tab3:
    render_analytics_tab(df)

formatting.apply_custom_font()
