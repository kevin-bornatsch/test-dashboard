import streamlit as st
import plotly.graph_objects as go
import pandas as pd
from datetime import datetime, timedelta
import pytz
import numpy as np
from precog_analysis_utils import MinerAnalysis, TradingSimulator, fixed_volume_strat, hold_only
import polars as pl

from settings import DB_USER, DB_HOST, DB_NAME, DB_PW, API_KEY, ttl
import graph_styles as gs
import formatting

def downsample_data(df, time_col, value_cols, rule='5T'):
    df = df.set_index(time_col)
    df_resampled = df[value_cols].resample(rule).mean().reset_index()
    return df_resampled

@st.cache_data(ttl=ttl, show_spinner=False)
def render_analytics_tab(_input_miner_data:pl.DataFrame):
    st.title("Trading Analysis & Simulation")

    try:
        today = datetime.now(pytz.UTC).replace(hour=0, minute=0, second=0, microsecond=0)
        end_time = today - timedelta(days=1)
        start_time = end_time - timedelta(days=7)
        duration_days = 7
        initial_usd = 1000
        initial_btc = 1000

        db_credentials = {
            "host": DB_HOST,
            "database": DB_NAME,
            "user": DB_USER,
            "password": DB_PW
        }
        cm_api_key = API_KEY

        analyzer = MinerAnalysis(db_credentials, cm_api_key)

        start_str = start_time.strftime('%Y-%m-%d')
        end_str = end_time.strftime('%Y-%m-%d')

        with st.spinner('Fetching data...\nThis might take some time.\nNext step is to run the simulation. Please wait until you see "Running Simulation..."'):
            miner_data = analyzer.query_miner_data(
                min_time=start_str,
                max_time=end_str
            )
            # miner_data = _input_miner_data.to_pandas()
            # miner_data = miner_data.rename(columns={
            #     'Prediction Time':'prediction_time', 
            #     'Evaluation Time':'evaluation_time',
            #     'Point Forecast':'point_prediction',
            #     'Prediction Time':'prediction_time'})
            # miner_data['point_prediction'] = miner_data['point_prediction'].str.replace('$', '', regex=False).str.replace(',', '', regex=False).astype(float)
            # print(miner_data['point_prediction'])
            # print(_input_miner_data.columns)

            market_data = analyzer.get_reference_rates(
                start=start_str,
                end=end_str
            )

        if market_data.empty or miner_data.empty:
            st.error("No data available for the selected time range.")
            return

        miner_data['prediction_time'] = pd.to_datetime(miner_data['prediction_time'])
        miner_data['evaluation_time'] = pd.to_datetime(miner_data['evaluation_time'])
        market_data['time'] = pd.to_datetime(market_data['time'])

        miner_data = analyzer.merge_market_data(miner_data, market_data)

        market_data_downsampled = downsample_data(
            market_data,
            'time',
            ['ReferenceRateUSD'],
            '5T'
        )

        miner_data_agg = miner_data.groupby('prediction_time').agg({
            'point_prediction': 'mean',
            'diff_obs': 'mean',
            'diff_pred': 'mean'
        }).reset_index()

        with st.spinner('Running simulation...'):
            simulator = TradingSimulator(
                strategy=fixed_volume_strat,
                initial_usd=initial_usd,
                initial_btc_usd_value=initial_btc
            )

            results = simulator.simulate(
                miner_preds=miner_data,
                prices=market_data,
                start_time=start_time,
                duration_days=duration_days
            )

            initial_btc_amount = initial_btc / results['btc_price'].iloc[0]
            results['btc_hold_value'] = initial_btc_amount * results['btc_price']
            results['total_usd'] = results['total_bal_usd']

            results_downsampled = downsample_data(
                results,
                'timestamp',
                ['total_usd', 'btc_hold_value', 'trade_vol', 'usd_balance', 'btc_balance', 'btc_price'],
                '5T'
            )

            plotly_config = {
                'displayModeBar': True,
                'displaylogo': False,
                'modeBarButtonsToShow': [
                    'zoom2d',
                    'pan2d',
                    'zoomIn2d',
                    'zoomOut2d',
                    'autoScale2d',
                    'resetScale2d',
                    'toImage'
                ]
            }

            legend_settings = dict(
                orientation="h",
                yanchor="bottom",
                y=-0.5,
                xanchor="center",
                x=0.5,
                font=dict(size=14)
            )

            col1, col2 = st.columns(2)

            with col1:
                st.subheader("Strategy vs Hold Performance")
                # fig = go.Figure()

                strategy_data = results_downsampled['total_usd']
                hold_data = results_downsampled['btc_hold_value']
                timestamps = results_downsampled['timestamp']

                strategy_max_idx = strategy_data.idxmax()
                strategy_min_idx = strategy_data.idxmin()
                hold_max_idx = hold_data.idxmax()
                hold_min_idx = hold_data.idxmin()

                plots = []
                style = gs.graph_style
                plots.append(
                    go.Scatter(
                        x=timestamps,
                        y=strategy_data,
                        name='Strategy',
                        mode='lines',
                        line=dict(color='#25A3DA', width=2, shape='hv')
                    )
                )
                plots.append(
                    go.Scatter(
                        x=[timestamps[strategy_max_idx], timestamps[strategy_min_idx],
                        timestamps.iloc[0], timestamps.iloc[-1]],
                        y=[strategy_data[strategy_max_idx], strategy_data[strategy_min_idx],
                        strategy_data.iloc[0], strategy_data.iloc[-1]],
                        mode='markers',
                        marker=dict(color='#25A3DA', size=8, symbol='circle'),
                        name='Strategy Points',
                        showlegend=False
                    )
                )
                plots.append(
                    go.Scatter(
                        x=timestamps,
                        y=hold_data,
                        name='BTC Hold',
                        mode='lines',
                        line=dict(color='#FF9900', width=2, shape='hv')
                    )
                )
                plots.append(
                    go.Scatter(
                        x=[timestamps[hold_max_idx], timestamps[hold_min_idx],
                        timestamps.iloc[0], timestamps.iloc[-1]],
                        y=[hold_data[hold_max_idx], hold_data[hold_min_idx],
                        hold_data.iloc[0], hold_data.iloc[-1]],
                        mode='markers',
                        marker=dict(color='#FF9900', size=8, symbol='circle'),
                        name='Hold Points',
                        showlegend=False
                    )
                )
                style.title.text = '{}'.format("").upper()
                fig = go.Figure(data = plots, layout=style)
                fig = formatting.add_images_to_figure(fig)
                st.plotly_chart(fig, use_container_width=True, config=plotly_config)

            with col2:
                plots = []
                st.subheader("BTC Price vs Predictions")
                # fig = go.Figure()

                prediction_interval = 3
                miner_data_sparse = miner_data_agg.iloc[::prediction_interval].copy()

                plots.append(go.Scatter(
                    x=market_data_downsampled['time'],
                    y=market_data_downsampled['ReferenceRateUSD'],
                    name='Current Price',
                    mode='lines',
                    line=dict(color='#FF9900', width=2)
                ))

                plots.append(go.Scatter(
                    x=miner_data_sparse['prediction_time'],
                    y=miner_data_sparse['point_prediction'],
                    name='Predictions',
                    mode='markers',
                    marker=dict(
                        color='#25A3DA',
                        size=6
                    )
                ))

                # fig.update_layout(
                #     height=375,
                #     margin=dict(l=0, r=0, t=30, b=50),
                #     yaxis_title='Price (USD)',
                #     legend=legend_settings,
                #     template='plotly_white'
                # )
                style.title.text = '{}'.format("").upper()
                fig = go.Figure(data = plots, layout=style)
                fig = formatting.add_images_to_figure(fig)
                st.plotly_chart(fig, use_container_width=True, config=plotly_config)

            col3, col4 = st.columns(2)

            with col3:
                st.subheader("Trading Volume Over Time")
                hourly_trades = results_downsampled.resample('1H', on='timestamp').agg({
                    'trade_vol': 'sum'
                }).reset_index()
                non_zero_trades = hourly_trades[hourly_trades['trade_vol'] != 0]

                # fig = go.Figure()
                plots=[]
                bar_style = gs.bar_chart_style
                plots.append(go.Bar(
                    x=non_zero_trades['timestamp'],
                    y=non_zero_trades['trade_vol'],
                    name='Trade Volume',
                    marker_color='#25A3DA',
                    width=3600000
                ))

                max_abs_vol = max(
                    abs(non_zero_trades['trade_vol'].max()),
                    abs(non_zero_trades['trade_vol'].min())
                )
                bar_style.title.text = '{}'.format("").upper()
                fig = go.Figure(data = plots, layout=bar_style)
                fig = formatting.add_images_to_figure(fig)
                y_padding = max_abs_vol * 0.1
                fig.update_layout(
                    height=375,
                    margin=dict(l=0, r=0, t=30, b=50),
                    yaxis=dict(
                        title='Trade Volume (USD)',
                        range=[-max_abs_vol - y_padding, max_abs_vol + y_padding],
                        zeroline=True,
                        zerolinewidth=1,
                        zerolinecolor='rgba(0,0,0,0.2)',
                        gridcolor='rgba(0,0,0,0.1)',
                        gridwidth=1
                    ),
                    legend=legend_settings,
                    template='plotly_white',
                    paper_bgcolor='white',
                    plot_bgcolor='white',
                    yaxis_tickformat=',f'
                )
                st.plotly_chart(fig, use_container_width=True, config=plotly_config)

            with col4:
                st.subheader("Portfolio Composition")
                # fig = go.Figure()

                btc_value = results_downsampled['btc_balance'] * results_downsampled['btc_price']

                plots = []
                plots.append(go.Scatter(
                    x=results_downsampled['timestamp'],
                    y=results_downsampled['usd_balance'],
                    name='USD',
                    stackgroup='one',
                    mode='none',
                    fillcolor='#25A3DA',
                    line=dict(shape='spline', smoothing=0.3)
                ))

                plots.append(go.Scatter(
                    x=results_downsampled['timestamp'],
                    y=btc_value,
                    name='BTC',
                    stackgroup='one',
                    mode='none',
                    fillcolor='#FF9900',
                    line=dict(shape='spline', smoothing=0.3)
                ))
                style.title.text = '{}'.format("").upper()
                fig = go.Figure(data = plots, layout=style)
                fig = formatting.add_images_to_figure(fig)
                fig.update_layout(
                    # height=375,
                    # margin=dict(l=0, r=0, t=30, b=50),
                    yaxis_title='Value (USD)',
                    # legend=legend_settings,
                    # template='plotly_white',
                    paper_bgcolor='white',
                    plot_bgcolor='white'
                    # legend=legend_settings,
                    # template='plotly_white'
                )
                st.plotly_chart(fig, use_container_width=True, config=plotly_config)

            col5 = st.columns(1)

            with col5[0]:
                st.subheader("Prediction Accuracy Analysis")
                fig = go.Figure()

                fig.add_trace(go.Scatter(
                    x=miner_data_agg['diff_obs'],
                    y=miner_data_agg['diff_pred'],
                    mode='markers',
                    name='Predictions',
                    marker=dict(
                        color='#25A3DA',
                        size=4,
                        opacity=0.6
                    )
                ))

                fig.add_hline(y=0, line_dash="dash", line_color="red", opacity=0.3)
                fig.add_vline(x=0, line_dash="dash", line_color="red", opacity=0.3)
                fig.update_layout(
                    height=375,
                    margin=dict(l=0, r=0, t=30, b=50),
                    xaxis_title='Observed Price Change (USD)',
                    yaxis_title='Predicted Price Change (USD)',
                    legend=legend_settings,
                    template='plotly_white',
                    paper_bgcolor='white',
                    plot_bgcolor='white',
                )
                st.plotly_chart(fig, use_container_width=True, config=plotly_config)

    except Exception as e:
        st.error(f"Error initializing analysis: {str(e)}")
        import traceback
        st.error(f"Detailed error:\n{traceback.format_exc()}")