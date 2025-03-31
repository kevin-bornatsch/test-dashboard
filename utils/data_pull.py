import polars as pl
from coinmetrics.api_client import CoinMetricsClient
import os
import streamlit as st
import psycopg2
from datetime import datetime, timedelta, timezone
import datetime as dt
from settings import DB_PW, API_KEY
import pandas as pd
from settings import ttl
import logging
import time


# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

client = CoinMetricsClient(API_KEY)

# ttl = 60*5

@st.cache_data(ttl=ttl)
def get_latest_rr(asset:str, frequency:str):
    data = client.get_asset_metrics(
        assets=asset,
        metrics='ReferenceRateUSD',
        frequency=frequency,
        limit_per_asset=1,
        paging_from='end'
    ).to_list()

    return data[0]['ReferenceRateUSD']

@st.cache_data(ttl=ttl, show_spinner="Querying Data...")
def fetch_data_from_db():
    """
    Fetch prediction data from database with caching for the last 24h.

    Then process the data and return the required dataframes and metrics for display on the streamlit app.

    This approach optimizes memory usage by not storing the same dataframe multiple times.
    
    Returns:
    pl.DataFrame: The query results as a DataFrame
    """

    print('Querying DB for data')
    min_time = (datetime.now(dt.UTC)-timedelta(hours=24)).strftime("%Y-%m-%d %H:%M:%S")
    try:
        print("Fetching fresh data from database")
        start_time = time.time()

        conn = psycopg2.connect(
            host='c38vi3s2tbags3.cluster-czrs8kj4isg7.us-east-1.rds.amazonaws.com',
            database='d2ef7fj4pat9n7',
            user='u12s7t29669au5',
            password=DB_PW
        )
        cur = conn.cursor()

        sql = f"""
        with avg_rewards as (
        select
            row_number() over (partition by prediction_time
        order by
            avg_reward desc) as ranking,
            *
        from
            (
            select
                miner_hotkey ,
                prediction_time,
                evaluation_time,
                avg(reward) as avg_reward,
                avg(interval_lower) as interval_lower,
                avg(interval_upper) as interval_upper,
                avg(point_prediction) as point_prediction,
                max(miner_uid) as miner_uid
            from
                predictions
            where validator_hotkey in ('5F2CsUDVbRbVMXTh9fAzF9GacjVX7UapvRxidrxe7z8BYckQ', 
                '5F4tQyWrhfGVcNhoqeiNsR6KjD4wMZ2kfhLj4oHYuyHbZAc3', 
                '5FFApaS75bv5pJHfAp2FVLBj9ZaXuFDjEypsaBNc1wCfe52v', 
                '5GKyynoDyBwc9H6WXCGsa4B4gr8wcrML8Vyo8o3ScD2DPQHV')
            group by
                miner_hotkey,
                prediction_time,
                evaluation_time)) 
        select
            *
        from
            avg_rewards r
        where
            prediction_time > '{min_time}'
        order by
            prediction_time desc,
            evaluation_time desc,
            ranking asc
        """
        print('Querying data from DB with start time of ' + str(min_time))

        cur.execute(sql)
        rows = cur.fetchall()

        df_results = pd.DataFrame(rows, columns=['ranking','miner_hotkey','prediction_time','evaluation_time', 'avg_reward', 'interval_lower','interval_upper','point_prediction', 'miner_uid'])
        df_results['interval_lower'] = df_results['interval_lower'].astype(float)
        df_results['interval_upper'] = df_results['interval_upper'].astype(float)
        df_results['point_prediction'] = df_results['point_prediction'].astype(float)
        df_results['avg_reward'] = df_results['avg_reward'].astype(float)
        
        cur.close()
        print(df_results)
    except Exception as e:
        print(f"Database query failed: {str(e)}")
        # Re-raise as a more specific exception
        raise RuntimeError(f"Failed to fetch data: {str(e)}") from e
    finally:
        if conn is not None:
            conn.close()
    
    df = pl.DataFrame(df_results)
    df = df.cast({'prediction_time':pl.Datetime(time_zone='UTC')})
    df = df.cast({'evaluation_time':pl.Datetime(time_zone='UTC')})
    print('Queried DB for data')

    print('Calculating top predictions')
    df_top_20 = df.head(20)
    top20_interval_lower = df_top_20['interval_lower'].mean()
    top20_interval_upper = df_top_20['interval_upper'].mean()
    top20_point_prediction = df_top_20['point_prediction'].mean()

    df_top = df.head(1)
    top_miner = df_top['miner_hotkey'][0]
    top_interval_lower = df_top['interval_lower'][0]
    top_interval_upper = df_top['interval_upper'][0]
    top_point_prediction = df_top['point_prediction'][0]
    print('Calculated top predictions')

    print('Creating Leadboard')
    start_time = df['evaluation_time'].min().strftime('%Y-%m-%dT%H:%M:%S')
    df = df.with_columns(pl.col('evaluation_time').dt.replace_time_zone(None))
    data = client.get_asset_metrics(
        assets='btc',
        metrics='ReferenceRateUSD',
        frequency='1s',
        start_time=start_time,
        page_size=10000
    ).to_list()
    data = pl.DataFrame(data).select(['time', 'ReferenceRateUSD']).with_columns(pl.col('time').str.strptime(pl.Datetime, '%Y-%m-%dT%H:%M:%S%.fZ')).sort(by='time')
    df = df.join(data, how='left', left_on='evaluation_time', right_on='time', maintain_order="left")
    df = df.rename({"ReferenceRateUSD":"CM Reference Rate at Eval Time"}).cast({'CM Reference Rate at Eval Time':pl.Float64})
    try:
        df = df.with_columns(
            pl.col("interval_lower").map_elements(lambda x: f"${x:,.2f}", return_dtype=pl.Utf8).alias("Interval Lower Bound"),
            pl.col("interval_upper").map_elements(lambda x: f"${x:,.2f}", return_dtype=pl.Utf8).alias("Interval Upper Bound"),
            pl.col("point_prediction").map_elements(lambda x: f"${x:,.2f}", return_dtype=pl.Utf8).alias("Point Forecast"),
            pl.col("CM Reference Rate at Eval Time").map_elements(lambda x: f"${x:,.2f}" if x is not None else "N/A", return_dtype=pl.Utf8).alias("CM Reference Rate at Eval Time")
        )
        df = df.drop(["interval_lower", "interval_upper", "point_prediction"])
    except Exception as e:
        print("Error formatting columns:", e)
    
    df = df.rename({
        'miner_hotkey': 'Miner Hotkey',
        'evaluation_time': 'Evaluation Time',
        'prediction_time': 'Prediction Time',
        'avg_reward': 'Avg Reward',
        'ranking': 'Rank',
        'miner_uid':'Miner UID'
    })

    # df = df.with_row_count(name='Rank', offset=1)
    df = df.select(['Rank', 'Miner Hotkey', 'Prediction Time', 'Evaluation Time', 'Interval Lower Bound', "Interval Upper Bound", "Point Forecast", "CM Reference Rate at Eval Time", "Avg Reward", "Miner UID"])
    df = df.cast({'Prediction Time':pl.Datetime(time_zone='UTC'), 'Evaluation Time':pl.Datetime(time_zone='UTC')})
    print(df)
    print('Created Leadboard')

    return df, top20_interval_lower, top20_interval_upper, top20_point_prediction, top_miner, top_interval_lower, top_interval_upper, top_point_prediction

@st.cache_data(ttl=ttl)
def query_next_eval():
    print('Querying DB for next eval time')
    # Establish a connection to the database
    connection = psycopg2.connect(
        host='c38vi3s2tbags3.cluster-czrs8kj4isg7.us-east-1.rds.amazonaws.com',
        database='d2ef7fj4pat9n7',
        user='u12s7t29669au5',
        password=DB_PW
    )
    cursor = connection.cursor()

    try:
        # Define the SQL query to fetch the latest prediction
        sql_query = """
        select DISTINCT(evaluation_time) as Next_Evaluation
        from public.predictions p
        where evaluation_time > (select Max(prediction_time) from public.predictions p)
        """
        # Execute the SQL query
        cursor.execute(sql_query)

        # Fetch the result
        latest_prediction = cursor.fetchall()

    finally:
        # Close the cursor and connection
        cursor.close()
        connection.close()
    
    current_time_utc = datetime.now(dt.UTC)
    next_evaluation = min((eval_time for eval_time, in latest_prediction if eval_time > current_time_utc), default=None)

    print('Queried DB for next eval time')
    return next_evaluation.strftime('%H:%M:%S %Z')