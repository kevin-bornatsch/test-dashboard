# -*- coding: utf-8 -*-
"""BT_Miner_Analysis Module"""
# core.py - Main analysis and trading functions

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Tuple, Dict, List, Callable
import pytz
import polars as pl

from coinmetrics.api_client import CoinMetricsClient
import psycopg2
import plotly.graph_objects as go
import streamlit as st
from settings import ttl
import graph_styles as gs
import formatting

class MinerAnalysis:
    def __init__(self, db_credentials: Dict, cm_api_key: str):
        self.db_credentials = db_credentials
        self.client = CoinMetricsClient(cm_api_key)
        
    def get_db_connection(self):
        try:
            return psycopg2.connect(**self.db_credentials)
        except psycopg2.Error as e:
            raise ConnectionError(f"Database connection failed: {e}")

    def query_miner_data(self, min_time: str, max_time: str = None, limit: int = 1000000) -> pd.DataFrame:
        if max_time:
            max_time_str = f' and prediction_time <= \'{max_time}\' '
        else:
            max_time_str = ''
            
        query = f"""
        WITH avg_rewards as (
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
			group by
				miner_hotkey,
				prediction_time,
				evaluation_time))
		select * from avg_rewards r
		where prediction_time >= '{min_time}' {max_time_str}
		order by prediction_time desc, evaluation_time desc, ranking asc
		limit {limit}
	"""
        try:
            with self.get_db_connection() as conn:
                return pd.read_sql_query(query, conn)
        except psycopg2.Error as e:
            raise RuntimeError(f"Query failed: {e}")

    def get_reference_rates(self, start: str, end: str) -> pd.DataFrame:
        try:
            return self.client.get_asset_metrics(
                assets='btc',
                metrics='ReferenceRateUSD',
                frequency='1m',
                start_time=start,
                end_time=end
            ).to_dataframe()
        except Exception as e:
            print(f"Error fetching reference rates: {e}")
            return pd.DataFrame()

    def merge_market_data(self, miner_df: pd.DataFrame, rr_df: pd.DataFrame) -> pd.DataFrame:
        pred_rr = pd.merge(miner_df, rr_df, left_on='prediction_time', right_on='time', how='left')
        pred_rr = pred_rr.rename(columns={'ReferenceRateUSD': 'RR_pred_time'}).drop(columns=['time', 'asset'])
        pred_rr = pd.merge(pred_rr, rr_df, left_on='evaluation_time', right_on='time', how='left')
        pred_rr = pred_rr.rename(columns={'ReferenceRateUSD': 'RR_eval_time'}).drop(columns=['time', 'asset'])

        pred_rr = self._add_diff_columns(pred_rr)
        return pred_rr

    def _add_diff_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        df['diff_pred'] = df.point_prediction - df.RR_pred_time
        df['diff_obs'] = df.RR_eval_time - df.RR_pred_time
        return df

    def calculate_entropy(self, df: pd.DataFrame, bins: int = 10,
                         range: List[Tuple[float, float]] = None) -> float:
        if range is None:
            range = [[df.diff_obs.min(), df.diff_obs.max()],
                    [df.diff_pred.min(), df.diff_pred.max()]]

        H, *_ = np.histogram2d(df.diff_obs, df.diff_pred,
                              bins=[bins, bins], range=range)
        p = H/H.sum()
        mask = p != 0
        S = -np.nansum(p[mask]*np.log2(p[mask])) / np.log((~df.diff_pred.isna()).sum())
        return S

    def prepare_trading_preds(self, miner_data: pd.DataFrame, top_N: int) -> pd.DataFrame:
        miner_data = miner_data.groupby('prediction_time') \
                                .apply(lambda x: x.nlargest(top_N, 'avg_reward')) \
                                .reset_index(drop=True)
        return miner_data

class TradingSimulator:
    def __init__(self,
                 strategy: Callable[[pd.DataFrame, float, float], float],
                 initial_usd: float = 1000,
                 initial_btc_usd_value: float = 1000,
                 trade_volume: float = 1.0,
                 min_perc: float = 0.001):
        self.strategy = strategy
        self.initial_usd = initial_usd
        self.initial_btc_usd_value = initial_btc_usd_value
        self.trade_volume = trade_volume
        self.min_perc = min_perc

    def simulate(self, miner_preds: pd.DataFrame,
                 prices: pd.DataFrame,
                 start_time: pd.Timestamp,
                 duration_days: int = 7,
                 wallet_floor=True) -> pd.DataFrame:
        prices = prices.copy()
        miner_preds = miner_preds.copy()

        max_end_time = miner_preds.prediction_time.max()
        end_time = min(start_time + timedelta(days=duration_days), max_end_time)

        portfolio = []
        current_ts = start_time
        usd_bal = self.initial_usd

        def round_to_minute(ts):
            return ts.replace(second=0, microsecond=0)

        try:
            current_ts_rounded = round_to_minute(current_ts)
            prices_rounded = prices.copy()
            prices_rounded['time'] = prices_rounded['time'].dt.floor('min')
            btc_price = prices_rounded.loc[prices_rounded.time == current_ts_rounded, 'ReferenceRateUSD'].iloc[0]
        except IndexError:
            closest_time = prices.iloc[(prices.time - current_ts).abs().argsort()[:1]].time.iloc[0]
            btc_price = prices.loc[prices.time == closest_time, 'ReferenceRateUSD'].iloc[0]

        btc_bal = self.initial_btc_usd_value / btc_price

        portfolio.append({
            'timestamp': current_ts,
        'trade_vol': 0,
            'usd_balance': usd_bal,
            'btc_balance': btc_bal,
            'btc_price': btc_price
        })

        while current_ts < end_time:
            current_ts += timedelta(minutes=5)
            current_ts_rounded = round_to_minute(current_ts)
            current_pred = miner_preds[miner_preds.prediction_time.dt.floor('min') == current_ts_rounded]

            try:
                btc_price = prices_rounded.loc[prices_rounded.time == current_ts_rounded, 'ReferenceRateUSD'].iloc[0]
            except IndexError:
                closest_time = prices.iloc[(prices.time - current_ts).abs().argsort()[:1]].time.iloc[0]
                btc_price = prices.loc[prices.time == closest_time, 'ReferenceRateUSD'].iloc[0]

            if current_pred.empty:
                continue

            trade = self.strategy(current_pred, btc_price, current_ts, self.min_perc, self.trade_volume)

            new_usd = usd_bal - trade
            new_btc = btc_bal + (trade / btc_price)

            if wallet_floor and (new_usd < 0 or new_btc < 0):
                continue

            usd_bal = new_usd
            btc_bal = new_btc

            portfolio.append({
                'timestamp': current_ts,
                'trade_vol': trade,
                'usd_balance': usd_bal,
                'btc_balance': btc_bal,
                'btc_price': btc_price
            })

        portfolio_df = pd.DataFrame(portfolio)
        portfolio_df['total_bal_usd'] = portfolio_df['usd_balance'] + portfolio_df['btc_balance'] * portfolio_df['btc_price']

        return portfolio_df

class MinerVisualization:
    @staticmethod
    def plot_strategy_performance(trade_df: pd.DataFrame, miner_data: pd.DataFrame, prices: pd.DataFrame):
        figures = []
        plots = []
        style = gs.graph_style
        analyzer = MinerAnalysis(db_credentials={}, cm_api_key="")
        merged_data = analyzer.merge_market_data(miner_data, prices)
        initial_btc = trade_df.iloc[0].btc_balance
        trade_df['btc_hold_value'] = trade_df.btc_price * initial_btc
        plots.append(
            go.Scatter(
                x=trade_df.timestamp,
                y=trade_df.total_bal_usd,
                name='Strategy'
            )
        )
        plots.append(
            go.Scatter(
                x=trade_df.timestamp,
                y=trade_df.btc_hold_value,
                name='BTC Hold'
            )
        )
        fig1 = go.Figure(data = plots, layout=style)
        fig1 = formatting.add_images_to_figure(fig1)
        # fig1.add_trace(go.Scatter(
        #     x=trade_df.timestamp,
        #     y=trade_df.total_bal_usd,
        #     name='Strategy'
        # ))
        
        # fig1.add_trace(go.Scatter(
        #         x=trade_df.timestamp,
        #     y=trade_df.btc_hold_value,
        #         name='BTC Hold'
        #     ))
        # fig1.update_layout(
        #     title='Strategy vs Hold Performance',
        #     xaxis_title='Time',
        #     yaxis_title='Portfolio Value (USD)',
        #     showlegend=True,
        # )
        figures.append(fig1)

        fig2 = go.Figure()
        fig2.add_trace(go.Scatter(
            x=merged_data.prediction_time,
            y=merged_data.RR_pred_time,
            name='BTC Price'
        ))
        fig2.add_trace(go.Scatter(
            x=merged_data.prediction_time,
            y=merged_data.point_prediction,
            name='Predictions',
            mode='markers'
        ))
        fig2.update_layout(
            title='BTC Price vs Predictions',
            xaxis_title='Time',
            yaxis_title='Price (USD)',
            showlegend=True
        )
        figures.append(fig2)

        fig3 = go.Figure()
        fig3.add_trace(go.Scatter(
            x=trade_df.timestamp,
            y=trade_df.trade_vol,
            name='Trading Volume'
        ))
        fig3.update_layout(
            title='Trading Volume Over Time',
            xaxis_title='Time',
            yaxis_title='Volume (USD)',
            showlegend=True
        )
        figures.append(fig3)

        fig4 = go.Figure()
        fig4.add_trace(go.Scatter(
            x=merged_data.prediction_time,
            y=merged_data.diff_pred,
            name='Prediction Error',
            mode='markers'
        ))
        fig4.add_trace(go.Scatter(
            x=merged_data.prediction_time,
            y=merged_data.interval_upper - merged_data.point_prediction,
            name='Upper Bound Error',
            mode='markers'
        ))
        fig4.add_trace(go.Scatter(
            x=merged_data.prediction_time,
            y=merged_data.interval_lower - merged_data.point_prediction,
            name='Lower Bound Error',
            mode='markers'
        ))
        fig4.update_layout(
            title='Prediction Accuracy Analysis',
            xaxis_title='Time',
            yaxis_title='Error (USD)',
            showlegend=True
        )
        figures.append(fig4)

        fig5 = go.Figure()
        fig5.add_trace(go.Scatter(
            x=trade_df.timestamp,
            y=trade_df.usd_balance,
            name='USD Balance',
            stackgroup='portfolio'
        ))
        fig5.add_trace(go.Scatter(
            x=trade_df.timestamp,
            y=trade_df.btc_balance * trade_df.btc_price,
            name='BTC Balance (USD)',
            stackgroup='portfolio'
        ))
        fig5.update_layout(
            title='Portfolio Composition Over Time',
            xaxis_title='Time',
            yaxis_title='Value (USD)',
            showlegend=True
        )
        figures.append(fig5)

        return figures

def fixed_volume_strat(miner_preds: pd.DataFrame,
                       price: float,
                       timestamp: pd.Timestamp,
                       min_perc: float,
                       volume: float) -> float:
    agg_pred = miner_preds[['point_prediction']].mean()['point_prediction']
    perc_chg = (agg_pred - price) / price

    if perc_chg > min_perc:
        return volume
    elif perc_chg < -min_perc:
        return -volume
    return 0.0

def hold_only(miner_preds: pd.DataFrame,
              price: float,
              timestamp: pd.Timestamp,
              min_perc: float,
              volume: float) -> float:
    return 0