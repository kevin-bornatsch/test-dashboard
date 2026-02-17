# -*- coding: utf-8 -*-
"""BT_Miner_Analysis Module"""
# core.py - Main analysis and trading functions

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime, timedelta
from typing import Tuple, Dict, List, Callable

from coinmetrics.api_client import CoinMetricsClient
import psycopg2

class MinerAnalysis:
    def __init__(self, db_credentials: Dict, cm_api_key: str):
        self.db_credentials = db_credentials
        self.client = CoinMetricsClient(cm_api_key)
        
    # Database functions
    def get_db_connection(self):
        """Create PostgreSQL database connection"""
        try:
            return psycopg2.connect(**self.db_credentials)
        except psycopg2.Error as e:
            raise ConnectionError(f"Database connection failed: {e}")

    def query_miner_data(self, min_time: str, max_time: str = None, limit: int = 1000000) -> pd.DataFrame:
        """Query miner predictions from PostgreSQL"""
        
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

    # CoinMetrics functions
    def get_reference_rates(self, start: str, end: str) -> pd.DataFrame:
        """Get reference rates from CoinMetrics"""
        return self.client.get_asset_metrics(
            assets='btc',
            metrics='ReferenceRateUSD',
            frequency='1m',
            start_time=start,
            end_time=end
        ).to_dataframe()

    # Data processing
    def merge_market_data(self, miner_df: pd.DataFrame, rr_df: pd.DataFrame) -> pd.DataFrame:
        """Merge miner data with reference rates"""
        pred_rr = pd.merge(miner_df, rr_df, left_on='prediction_time', right_on='time', how='left')
        pred_rr = pred_rr.rename(columns={'ReferenceRateUSD': 'RR_pred_time'}).drop(columns=['time', 'asset'])
        pred_rr = pd.merge(pred_rr, rr_df, left_on='evaluation_time', right_on='time', how='left')
        pred_rr = pred_rr.rename(columns={'ReferenceRateUSD': 'RR_eval_time'}).drop(columns=['time', 'asset'])

        pred_rr = self._add_diff_columns(pred_rr)
        return pred_rr

    def _add_diff_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add difference columns (internal helper)"""
        df['diff_pred'] = df.point_prediction - df.RR_pred_time
        df['diff_obs'] = df.RR_eval_time - df.RR_pred_time
        return df

    # Analysis functions
    def calculate_entropy(self, df: pd.DataFrame, bins: int = 10, 
                         range: List[Tuple[float, float]] = None) -> float:
        """Calculate prediction entropy using 2D histogram to analyze randomness"""
        if range is None:
            range = [[df.diff_obs.min(), df.diff_obs.max()],
                    [df.diff_pred.min(), df.diff_pred.max()]]
                    
        H, *_ = np.histogram2d(df.diff_obs, df.diff_pred, 
                              bins=[bins, bins], range=range)
        p = H/H.sum()
        mask = p != 0
        S = -np.nansum(p[mask]*np.log2(p[mask])) / np.log((~miner_df.diff_pred.isna()).sum())
        return S

    def prepare_trading_preds(self, miner_data: pd.DataFrame, top_N: int) -> pd.DataFrame:
        """
        Aggregate top N miner predictions for trading simulation
        """
        miner_data =  miner_data.groupby('prediction_time') \
                                .apply(lambda x: x.nlargest(top_N, 'avg_reward')) \
                                .reset_index(drop=True)
        return miner_data




# plotting.py - Visualization functions

class TradingSimulator:
    def __init__(self, 
                 strategy: Callable[[pd.DataFrame, float, float], float],
                 initial_usd: float = 1000,
                 initial_btc_usd_value: float = 1000,
                 trade_volume: float = 1.0,
                 min_perc: float = 0.001):
        """
        Initialize the Trading Simulator.
        
        :param strategy: A function that takes miner data and returns trade volume.
        :param initial_usd: Initial USD balance.
        :param initial_btc: Initial BTC balance.
        :param trade_volume: Maximum trade volume per step.
        :param min_perc: Minimum percentage for trade decision.
        """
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
        """
        Run the trading simulation.

        :param miner_preds: DataFrame containing aggregated miner Precog predictions
        :param prices: DataFrame returned by coinmetrics API client of ReferenceRates
        :param start_time: Simulation start time.
        :param duration_days: Number of days to run the simulation.
        :param wallet_floor: Boolean to block trades that put balance into negative.
        :return: DataFrame with timestamps and portfolio values.
        """

        # Define simulation end time
        max_end_time = miner_preds.prediction_time.max()
        end_time = min(start_time + timedelta(days=duration_days), max_end_time)

        # Initialize portfolio state
        portfolio = []
        current_ts = start_time
        usd_bal = self.initial_usd

        # Get initial BTC price

        btc_price = prices.loc[prices.time == current_ts, 'ReferenceRateUSD'].iloc[0]
        btc_bal = self.initial_btc_usd_value / btc_price

        # Store initial portfolio state
        portfolio.append({
            'timestamp': current_ts,
            'trade_vol': 0,
            'usd_balance': usd_bal,
            'btc_balance': btc_bal,
            'btc_price': btc_price
        })
        
        # Simulate trading over time
        while current_ts < end_time:
            current_ts += timedelta(minutes=5)
            current_pred = miner_preds.loc[miner_preds.prediction_time == current_ts]
            btc_price = prices.loc[prices.time == current_ts, 'ReferenceRateUSD'].iloc[0]
            
            if current_pred.empty:
                print(f'Skip {current_ts}. No Pred')
                continue

            # Use the strategy function to determine trade volume
            trade = self.strategy(current_pred, btc_price, current_ts, self.min_perc, self.trade_volume)
            

            # Execute trade
            new_usd = usd_bal - trade
            new_btc = btc_bal + (trade / btc_price)

            if wallet_floor and (new_usd < 0 or new_btc < 0):
                continue  # Skip invalid trades

            usd_bal = new_usd
            btc_bal = new_btc

            # Record portfolio state
            portfolio.append({
                'timestamp': current_ts,
                'trade_vol': trade,
                'usd_balance': usd_bal,
                'btc_balance': btc_bal,
                'btc_price': btc_price
            })

        # Convert results to DataFrame
        portfolio_df = pd.DataFrame(portfolio)
        portfolio_df['total_bal_usd'] = portfolio_df['usd_balance'] + portfolio_df['btc_balance'] * portfolio_df['btc_price']

        return portfolio_df



# Trading simulation
def fixed_volume_strat(miner_preds: pd.DataFrame,
                       price: pd.DataFrame,
                       timestamp: pd.Timestamp,
                       min_perc: float,
                       volume: float) -> float:
    """
    Implement buy/sell fixed strategy
    Returns: USD amount to trade (positive = buy BTC, negative = sell BTC)
    """
    agg_pred = miner_preds[
        ['point_prediction']
    ].mean()['point_prediction']

    perc_chg = (agg_pred - price) / price

    if perc_chg > min_perc:
        return volume
    elif perc_chg < -min_perc:
        return -volume
    return 0.0


def hold_only(miner_preds: pd.DataFrame,
              prices: pd.DataFrame,
              timestamp: pd.Timestamp,
              min_perc: float,
              volume: float) -> float:
    """
    Implement non-trading strategy (hold-only)
    Returns: USD amount to trade (positive = buy BTC, negative = sell BTC)
    """
    return 0
        
class MinerVisualization:

    @staticmethod
    def plot_strategy_performance(trade_df: pd.DataFrame):
        """Plot trading strategy results"""
        fig, ax = plt.subplots()
        ax.plot(trade_df.timestamp, trade_df.total_usd, label='Strategy')
        ax.plot(trade_df.timestamp, trade_df.btc_hold_value, label='BTC Hold')
        ax.set_ylabel('Portfolio Value (USD)')
        ax.legend()
        return fig# config.py - Configuration

DB_CONFIG = {
    "host": "c38vi3s2tbags3.cluster-czrs8kj4isg7.us-east-1.rds.amazonaws.com",
    "database": "d2ef7fj4pat9n7",
    "user": "u12s7t29669au5",
    "password": "pb756c92291647f46d7c16207c33daf052e40e32fe5db6ce5a96fb76d3146b4a2"  # Should use proper secret management
}

COINMETRICS_API_KEY = "jAwn15KyijB8h6Hqa3vM"
