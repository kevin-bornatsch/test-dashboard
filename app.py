import streamlit as st
from streamlit_autorefresh import st_autorefresh

import formatting
from settings import ttl

from utils.chart_gen import DataSource, multi_line_chart
from utils.utils import get_time
from utils.data_pull import get_latest_rr, query_next_eval, fetch_data_from_db

# Initialize Page
st.set_page_config(page_title='Precog', layout='wide')
st.logo('./design_assets/cm-mid-wordmark@2x.png')
st_autorefresh(interval=(ttl+2)*1000, key='data_refresh')

# "header" columns
rr = float(get_latest_rr('btc', '1s'))
col1, col2, col3, col4 = st.columns([2,1,1,1])
col1.markdown('''📖 [Precog Documentation](https://coinmetrics.io/precog/)''')
col2.image('./design_assets/cm-mid-wordmark-tagline@2x.png')

st.title('Precog Insights', anchor=False)

# Pull relevant data from DB
df, top20_interval_lower, top20_interval_upper, top20_point_prediction, top_miner, top_interval_lower, top_interval_upper, top_point_prediction = fetch_data_from_db()

# First row of main body
col1, col2, col3, col4 = st.columns(4)
col1.metric(label='BITCOIN REFERENCE RATE', value=f"${rr:,.2f}")
col1.caption("""Source: [Coin Metrics Prices](https://coinmetrics.io/prices/)""")
col2.metric(label='CURRENT TIME', value=get_time(), help='Time the dashboard was last updated. Updates should happen every  5 minutes.')
col3.metric(label='LATEST PREDICTION MADE AT', value=str(df['Prediction Time'][0])[11:-6] + " UTC")
col3.caption("Prediction made for one hour from timestamp.")
col4.metric(label='NEXT EVALUATION EXPECTED AT', value=str(query_next_eval()))
col4.caption("Evaluations compare the price at the time of evaluation to the price predicted by miners 1 hour ago.")

st.divider()

# Second row of main body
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
# Third row of main body
st.header("Top Miner's Forecasts", help="Top Miners are determined by average reward over last 12 evaluations")
st.text('Top miner in last interval: '+str(top_miner))
st.caption("Forecast for 1 hour from "+str(df['Prediction Time'][0])+" UTC")
col1, col2, col3 = st.columns(3)
col1.metric(label='TOP MINER POINT FORCAST', value=f"${top_point_prediction:,.2f}", help='Delta compared to current Reference Rate', delta=f"{(top_point_prediction-rr):,.2f} USD")
col1.caption("""Source: [Coin Metrics Precog](https://coinmetrics.io/precog/)""")
# col1.plotly_chart(single_value(top_point_prediction, 'TOP MINER POINT FORCAST<br>(Diff from current RR)', DataSource.PRECOG, number_prefix="$", comparison=rr))
col2.metric(label='TOP MINER INTERVAL LOWER', value=f"${top_interval_lower:,.2f}")
col2.caption("""Source: [Coin Metrics Precog](https://coinmetrics.io/precog/)""")
# col2.plotly_chart(single_value(top_interval_lower, 'TOP MINER INTERVAL LOWER<br> ', DataSource.PRECOG, number_prefix="$"))
col3.metric(label='TOP MINER INTERVAL UPPER', value=f"${top_interval_upper:,.2f}")
col3.caption("""Source: [Coin Metrics Precog](https://coinmetrics.io/precog/)""")
# col3.plotly_chart(single_value(top_interval_upper, 'TOP MINER INTERVAL UPPER<br> ', DataSource.PRECOG, number_prefix="$"))
st.divider()
# Fourth row of main body
st.header('Miner Leaderboard', help='Miner results are averaged across all validator results and ordered by the Average Reward at the Evaluation Time.')
st.dataframe(df, use_container_width=True, height=1000)

formatting.apply_custom_font()