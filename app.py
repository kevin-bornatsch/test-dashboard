import streamlit as st
import time
from datetime import datetime
import datetime as dt
from streamlit_autorefresh import st_autorefresh
import hmac

from threading import Thread
from streamlit.runtime.scriptrunner import add_script_run_ctx, get_script_run_ctx

import formatting
from settings import ttl

from utils.chart_gen import single_value, DataSource, single_value_html, multi_line_chart
from utils.utils import get_time
from utils.data_pull import get_latest_rr, query_latest_prediction, time_to_next_prediction, query_next_eval, query_miner_leaderboard, fetch_data_from_db, top_predictions, leaderboard, get_latest_next_prediction
import logging
from utils.chart_gen import get_data_source_link

# Function to start the data fetching process
# def start_data_fetch():
#     # Only start fetching if we're not already loading
#     if not st.session_state.loading:
#         st.session_state.loading = True
        
#         # Define a worker function that will run in a separate thread
#         def worker():
#             try:
#                 # Fetch the data
#                 data = fetch_data_from_db()
#                 # Update session state with the results
#                 st.session_state.data = data
#                 st.session_state.data_ready = True
#                 st.session_state.last_refresh_time = time.time()
#             except Exception as e:
#                 print(f"Error fetching data: {e}")
#             finally:
#                 st.session_state.loading = False
#                 # We don't call st.rerun() here as it would interfere with the auto-refresh
        
#         # Start the worker in a separate thread
#         thread = Thread(target=worker)
#         thread.daemon = True  # Make thread daemon so it doesn't block app shutdown

#         # pass the current script run context to the thread
#         ctx = get_script_run_ctx()
#         if ctx is not None:
#             add_script_run_ctx(thread, ctx)
#         thread.start()

# Initialize Page
st.set_page_config(page_title='Precog', layout='wide')
st.logo('./design_assets/cm-mid-wordmark@2x.png')
# count = 
st_autorefresh(interval=(ttl+2)*1000, key='data_refresh')
# print(f"Auto-refresh count: {count}")

# if 'data' not in st.session_state:
#     print('Initializing session state')
#     st.session_state.data = None
# if 'loading' not in st.session_state:
#     print('Initialing loading session state')
#     st.session_state.loading = False
# if 'data_ready' not in st.session_state:
#     print('Initializing data ready in session state')
#     st.session_state.data_ready = False
# if 'last_refresh_time' not in st.session_state:
#     print('Initializing last refresh time in session state')
#     st.session_state.last_refresh_time = time.time()

# "header" columns
rr = float(get_latest_rr('btc', '1s'))
col1, col2, col3, col4 = st.columns([2,1,1,1])
col1.markdown('''📖 [Precog Documentation](https://coinmetrics.io/precog/)''')
col2.image('./design_assets/cm-mid-wordmark-tagline@2x.png')

# col4.plotly_chart(single_value(rr, 'Bitcoin Reference Rate', DataSource.PRICE, number_prefix="$"))

st.title('Precog Insights', anchor=False)
# if st.session_state.last_refresh_time:
#     last_refresh = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(st.session_state.last_refresh_time))
#     # st.caption(f"Last data refresh: {last_refresh} (Auto-refreshes every {ttl//60} minutes)")

# # On each auto-refresh, initiate data fetch if not already loading
# if count > 0:
#     print('start fetching data')
#     start_data_fetch()
#     print('finished fetching data')
# # Also fetch on initial load (count == 0)
# elif count == 0:# and st.session_state.data is None:
#     print('start fetching data w/ count == 0')
#     start_data_fetch()
#     print('finished fetching data w/ count == 0')

# First row of main body
col1, col2, col3, col4 = st.columns(4)
col1.metric(label='BITCOIN REFERENCE RATE', value=f"${rr:,.2f}")
col1.caption("""Source: [Coin Metrics Prices](https://coinmetrics.io/prices/)""")
col2.metric(label='CURRENT TIME', value=get_time(), help='Time the dashboard was last updated. Updates should happen every  5 minutes.')
col3.metric(label='LATEST PREDICTION MADE AT', value=query_latest_prediction())
col3.caption("Prediction made for one hour from timestamp.")
col4.metric(label='NEXT EVALUATION EXPECTED AT', value=str(query_next_eval()))
col4.caption("Evaluations assess price at timestamp to price predicted 1 hour ago.")

# print(st.session_state.data)
st.divider()

# Display data when ready (this container will always exist in the layout)
# data_container = st.container()
# print(st.session_state.data)
# with data_container:
#     if st.session_state.data is not None:
data = fetch_data_from_db()
get_latest_next_prediction(data)
top20_interval_lower, top20_interval_upper, top20_point_prediction, top_miner, top_interval_lower, top_interval_upper, top_point_prediction = top_predictions(data)
df,df_rr = leaderboard(data)
# Second row of main body
st.header("Top 20 Miner's Forecasts", help="Top Miners are determined by average reward over last 12 evaluations")
col1, col2 = st.columns([1,2])
col1.caption("Forecast for 1 hour from "+str(data['prediction_time'][0])+" UTC")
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
st.caption("Forecast for 1 hour from "+str(data['prediction_time'][0])+" UTC")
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
    # else:
    #     st.info("Waiting for data...")

formatting.apply_custom_font()