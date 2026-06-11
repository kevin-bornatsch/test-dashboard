import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from config import (
    AXIS_STYLE,
    CLASS_COLORS,
    PLOTLY_BASE,
    PRE_IPO_IDS,
    PRE_IPO_MARKETS,
)
from data import DashboardContext, fetch_preipo_intraday
from helpers import (
    add_weekend_shading,
    fmt_price,
    fmt_rate,
    fmt_rate_ann,
    fmt_usd,
    kpi_card,
    leaderboard_table,
    oi_change_7d,
    pct_change,
    price_change_30d,
    spot_card,
    vol_rank,
)


@st.fragment
def market_detail_panel(ctx: DashboardContext):
    st.markdown('<div class="section-hdr">Market Detail</div>', unsafe_allow_html=True)

    selected_name = st.selectbox(
        "Select market",
        options=[v['name'] for v in PRE_IPO_MARKETS.values()],
        label_visibility="collapsed",
    )
    selected_id = next(k for k, v in PRE_IPO_MARKETS.items() if v['name'] == selected_name)
    meta        = PRE_IPO_MARKETS[selected_id]

    mdf_1m = ctx.preipo_1m[ctx.preipo_1m['market'] == selected_id].sort_values('time') \
             if not ctx.preipo_1m.empty else pd.DataFrame()
    mdf_1h = ctx.preipo_1h[ctx.preipo_1h['market'] == selected_id].sort_values('time') \
             if not ctx.preipo_1h.empty else pd.DataFrame()
    oi_h   = ctx.preipo_oi_h[ctx.preipo_oi_h['market'] == selected_id].sort_values('date') \
             if not ctx.preipo_oi_h.empty else pd.DataFrame()
    fr_h   = ctx.preipo_fr_h[ctx.preipo_fr_h['market'] == selected_id].sort_values('time') \
             if not ctx.preipo_fr_h.empty else pd.DataFrame()

    if not mdf_1h.empty:
        is_cbrs = selected_id == "hyperliquid-xyz:CBRS-future"

        title_str = '30-Day Price · HL 1HR VWAP · grey = weekend'
        if is_cbrs:
            title_str += ' · dashed = Nasdaq close'

        st.markdown(f'<div class="chart-label">{title_str}</div>',
                    unsafe_allow_html=True)

        fig_week = make_subplots(
            rows=2, cols=1, shared_xaxes=True,
            row_heights=[0.7, 0.3], vertical_spacing=0.03,
        )

        fig_week.add_trace(go.Scatter(
            x=mdf_1h['time'], y=mdf_1h['price_line'],
            mode='lines',
            line=dict(color='#22CAAD', width=1.5),
            name='HL VWAP',
            hovertemplate='%{x}<br>HL VWAP: $%{y:,.4f}<extra></extra>',
        ), row=1, col=1)

        if is_cbrs and not ctx.cbrs_ref.empty:
            fig_week.add_trace(go.Scatter(
                x=ctx.cbrs_ref['time'],
                y=ctx.cbrs_ref['close'],
                mode='lines',
                line=dict(color='#FFFFFF', width=1.5, dash='dash'),
                name='Nasdaq (hourly)',
                connectgaps=False,
                hovertemplate='%{x}<br>Nasdaq: $%{y:,.2f}<extra></extra>',
            ), row=1, col=1)

        fig_week.add_trace(go.Bar(
            x=mdf_1h['time'], y=mdf_1h['usd_volume'],
            marker_color='#22CAAD', opacity=0.35, name='Volume',
            hovertemplate='%{x}<br>Vol: $%{y:,.0f}<extra></extra>',
        ), row=2, col=1)

        if is_cbrs:
            fig_week.add_vline(
                x=pd.Timestamp("2026-05-14T16:59:00").timestamp() * 1000,
                line_color='#F0A211',
                line_width=1,
                line_dash='dot',
                annotation_text="CBRS IPO · May 14",
                annotation_font_color='#F0A211',
                annotation_font_size=10,
                annotation_position="top right",
            )

        add_weekend_shading(fig_week, mdf_1h, row=1)
        add_weekend_shading(fig_week, mdf_1h, row=2)

        fig_week.update_layout(
            **PLOTLY_BASE, height=420,
            showlegend=is_cbrs,
            legend=dict(
                bgcolor='rgba(0,0,0,0)',
                font=dict(color='#888', size=10),
                orientation='h', yanchor='bottom', y=1.02,
                xanchor='left', x=0,
            ),
            xaxis_rangeslider_visible=False,
            yaxis=dict(**AXIS_STYLE, tickprefix='$'),
            yaxis2=dict(**AXIS_STYLE, tickprefix='$', tickformat='~s'),
            xaxis=dict(**AXIS_STYLE, showgrid=False,
                       range=[mdf_1h['time'].min(), mdf_1h['time'].max()]),
            xaxis2=dict(**AXIS_STYLE, showgrid=False, tickformat='%b %d',
                        range=[mdf_1h['time'].min(), mdf_1h['time'].max()]),
        )
        st.plotly_chart(fig_week, use_container_width=True)
    else:
        st.info("30-day context data unavailable.")

    if not mdf_1m.empty:
        st.markdown('<div class="chart-label">Intraday · 1-min OHLCV · drag slider to zoom</div>',
                    unsafe_allow_html=True)
        mdf_plot = mdf_1m.copy()
        fig_intra = make_subplots(
            rows=2, cols=1, shared_xaxes=True,
            row_heights=[0.65, 0.35], vertical_spacing=0.03,
        )
        fig_intra.add_trace(go.Candlestick(
            x=mdf_plot['time'],
            open=mdf_plot['price_open'], high=mdf_plot['price_high'],
            low=mdf_plot['price_low'],   close=mdf_plot['price_close'],
            increasing_line_color='#22CAAD', decreasing_line_color='#E03A3A',
            increasing_fillcolor='#22CAAD', decreasing_fillcolor='#E03A3A',
            name='Price',
        ), row=1, col=1)
        fig_intra.add_trace(go.Bar(
            x=mdf_plot['time'], y=mdf_plot['usd_volume'],
            marker_color='#22CAAD', opacity=0.4, name='Volume',
            hovertemplate='%{x}<br>Vol: $%{y:,.0f}<extra></extra>',
        ), row=2, col=1)
        fig_intra.update_layout(
            **PLOTLY_BASE, height=400, showlegend=False,
            xaxis_rangeslider_visible=False,
            yaxis=dict(**AXIS_STYLE, tickprefix='$'),
            yaxis2=dict(**AXIS_STYLE, tickprefix='$', tickformat='~s'),
        )
        fig_intra.update_xaxes(**AXIS_STYLE, showgrid=False, row=1, col=1)
        fig_intra.update_xaxes(
            **AXIS_STYLE, showgrid=False, row=2, col=1,
            rangeslider=dict(
                visible=True,
                bgcolor='#131620',
                bordercolor='#1E2130',
                thickness=0.07,
            ),
        )
        st.plotly_chart(fig_intra, use_container_width=True)
    else:
        st.info(f"No intraday data available for {meta['name']}.")

    oi_col, fr_col = st.columns(2)
    with oi_col:
        st.markdown('<div class="section-hdr">Open Interest (30d)</div>', unsafe_allow_html=True)
        if not oi_h.empty:
            fig_oi = go.Figure(go.Scatter(
                x=oi_h['date'], y=oi_h['value_usd'],
                fill='tozeroy', fillcolor='rgba(34,202,173,0.08)',
                line=dict(color='#22CAAD', width=1.5),
                hovertemplate='%{x|%b %d}<br>OI: $%{y:,.0f}<extra></extra>',
            ))
            fig_oi.update_layout(
                **PLOTLY_BASE, height=220,
                yaxis=dict(**AXIS_STYLE, tickprefix='$', tickformat='~s'),
                xaxis=dict(**AXIS_STYLE, showgrid=False, tickformat='%b %d'),
            )
            st.plotly_chart(fig_oi, use_container_width=True)
        else:
            st.info("OI history unavailable.")

    with fr_col:
        st.markdown('<div class="section-hdr">Funding Rate (30d)</div>', unsafe_allow_html=True)
        if not fr_h.empty:
            colors = ['#22CAAD' if r >= 0 else '#E03A3A' for r in fr_h['rate']]
            fig_fr = go.Figure(go.Bar(
                x=fr_h['time'], y=fr_h['rate'] * 100,
                marker_color=colors,
                hovertemplate='%{x}<br>Rate: %{y:.4f}%<extra></extra>',
            ))
            fig_fr.add_hline(y=0, line_color='#333', line_width=1)
            fig_fr.update_layout(
                **PLOTLY_BASE, height=220,
                yaxis=dict(**AXIS_STYLE, ticksuffix='%'),
                xaxis=dict(**AXIS_STYLE, showgrid=False, tickformat='%b %d'),
            )
            st.plotly_chart(fig_fr, use_container_width=True)
        else:
            st.info("Funding rate history unavailable.")


def render_tab_preipo(ctx: DashboardContext):
    st.markdown('<div class="section-hdr">Pre-IPO Market Trends · 30 Days</div>',
                unsafe_allow_html=True)

    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        st.markdown('<div class="chart-label">Total Open Interest</div>',
                    unsafe_allow_html=True)
        if not ctx.preipo_oi_h.empty:
            oi_total = (
                ctx.preipo_oi_h.groupby('date')['value_usd']
                .sum()
                .reset_index()
                .sort_values('date')
            )
            fig_oi_agg = go.Figure()
            fig_oi_agg.add_trace(go.Scatter(
                x=oi_total['date'],
                y=oi_total['value_usd'],
                fill='tozeroy',
                fillcolor='rgba(34,202,173,0.08)',
                line=dict(color='#22CAAD', width=1.5),
                hovertemplate='%{x|%b %d}<br>OI: $%{y:,.0f}<extra></extra>',
            ))
            fig_oi_agg.update_layout(
                **PLOTLY_BASE, height=260,
                yaxis=dict(
                    **AXIS_STYLE,
                    tickprefix='$',
                    tickformat='~s',
                ),
                xaxis=dict(**AXIS_STYLE, showgrid=False, tickformat='%b %d'),
            )
            st.plotly_chart(fig_oi_agg, use_container_width=True)
        else:
            st.info("OI history unavailable.")

    with chart_col2:
        st.markdown('<div class="chart-label">Total Daily Volume</div>',
                    unsafe_allow_html=True)
        if not ctx.vol30.empty:
            preipo_vol_30d = (
                ctx.vol30[ctx.vol30['market'].isin(PRE_IPO_IDS)]
                .groupby('date')['usd_volume']
                .sum()
                .reset_index()
                .sort_values('date')
            )
            if not preipo_vol_30d.empty:
                fig_vol_agg = go.Figure()
                fig_vol_agg.add_trace(go.Bar(
                    x=preipo_vol_30d['date'],
                    y=preipo_vol_30d['usd_volume'],
                    marker_color='#22CAAD',
                    opacity=0.8,
                    hovertemplate='%{x|%b %d}<br>Vol: $%{y:,.0f}<extra></extra>',
                ))
                fig_vol_agg.update_layout(
                **PLOTLY_BASE, height=260,
                yaxis=dict(
                    **AXIS_STYLE,
                    tickprefix='$',
                    tickformat='~s',
                ),
                xaxis=dict(**AXIS_STYLE, showgrid=False, tickformat='%b %d'),
                bargap=0.2,
            )
                st.plotly_chart(fig_vol_agg, use_container_width=True)
            else:
                st.info("No pre-IPO volume data in range.")
        else:
            st.info("Volume history unavailable.")

    st.markdown("""
    <div style="font-family:'Urbanist',sans-serif; font-size:10px; color:#555;
                text-align:right; margin-top:-0.5rem; margin-bottom:1rem;">
        Charts include current day data · updated hourly
    </div>
    """, unsafe_allow_html=True)     

    st.markdown('<div class="section-hdr">Pre-IPO Perpetual Pricing</div>',
                unsafe_allow_html=True)

    @st.fragment(run_every=10)
    def live_price_cards():
        fresh = fetch_preipo_intraday()
        cols  = st.columns(4)
        for i, (market_id, meta) in enumerate(PRE_IPO_MARKETS.items()):

            mdf_1m = fresh[fresh['market'] == market_id].sort_values('time') \
                     if not fresh.empty else pd.DataFrame()
            mdf_1h = ctx.preipo_1h[ctx.preipo_1h['market'] == market_id].sort_values('time') \
                     if not ctx.preipo_1h.empty else pd.DataFrame()
            oi_hist = ctx.preipo_oi_h[ctx.preipo_oi_h['market'] == market_id] \
                      if not ctx.preipo_oi_h.empty else pd.DataFrame()

            price      = mdf_1m['price_close'].iloc[-1] if not mdf_1m.empty else None
            prev_price = mdf_1m['price_close'].iloc[-2] if len(mdf_1m) > 1 else price
            direction  = '↑' if (price or 0) >= (prev_price or 0) else '↓'
            dir_color  = '#22CAAD' if (price or 0) >= (prev_price or 0) else '#E03A3A'

            older         = mdf_1m[mdf_1m['time'] <= mdf_1m['time'].iloc[-1] - pd.Timedelta(hours=24)] \
                            if not mdf_1m.empty else pd.DataFrame()
            price_24h_ago = older['price_close'].iloc[-1] if not older.empty else None
            chg_pct       = pct_change(price, price_24h_ago)
            chg_30d       = price_change_30d(mdf_1h)
            oi            = ctx.preipo_oi.get(market_id)
            funding       = ctx.preipo_fund.get(market_id)
            oi_chg_7d_val = oi_change_7d(oi_hist)
            rank          = vol_rank(market_id, ctx.snap)

            from config import IMPLIED_VAL_MULTIPLIER, IMPLIED_VAL_LABEL
            multiplier  = IMPLIED_VAL_MULTIPLIER.get(market_id)
            implied_val = price * multiplier if (price and multiplier) else None
            val_label   = IMPLIED_VAL_LABEL.get(market_id)

            with cols[i % 4]:
                st.markdown(spot_card(
                    meta, market_id, price, prev_price,
                    direction, dir_color, chg_pct, chg_30d,
                    oi, funding, oi_chg_7d_val, rank, implied_val, val_label
                ), unsafe_allow_html=True)

    live_price_cards()

    st.markdown("""
    <div style="font-family:'Urbanist',sans-serif; font-size:11px; color:#666;
                line-height:1.7; padding:0.75rem 1rem; margin-top:0.5rem;
                background:#0F111A; border-left:2px solid #1E2130;
                border-radius:0 6px 6px 0;">
        <span style="color:#999;">Note &nbsp;·&nbsp;</span>
        <span style="color:#22CAAD;">xyz: (Trade.xyz)</span>
        contracts: SPCX, CBRS are denominated in <b style="color:#E0E0E0;">share price</b>,
        referencing internal orderbook trades for pre-IPO equity.
        &nbsp;&nbsp;
        <span style="color:#22CAAD;">vntl: (Ventuals)</span>
        contracts: OPENAI, ANTHR are denominated in
        <b style="color:#E0E0E0;">implied company valuation</b>,
        where the price represents the market's view of total enterprise value in billions of USD.
        &nbsp;&nbsp;
        <span style="color:#555;">Neither contract represents ownership of shares.
        </span>
    </div>
    """, unsafe_allow_html=True)

    market_detail_panel(ctx)

    st.markdown("""
    <div style="font-family:'Urbanist',sans-serif; font-size:11px; color:#666;
                line-height:1.7; padding:0.75rem 1rem; margin-top:0.5rem;
                background:#0F111A; border-left:2px solid #1E2130;
                border-radius:0 6px 6px 0;">
        <span style="color:#999;">Disclaimer &nbsp;·&nbsp;</span>
        Talos Global, Inc. and its affiliates ("Talos") is not an investment advisor or broker/dealer. This information does not constitute an offer to buy or sell, or a promotion or recommendation of, any digital asset, security, derivative, commodity, financial instrument or product or trading strategy. This information is not intended to constitute investment advice or a recommendation to make (or refrain from making) any kind of investment decision and may not be relied on as such.<br><br>
        This information is subject to change without notice. It is provided only for general informational, illustrative, and/or marketing purposes and is not intended for retail clients. The information provided was obtained from sources believed to be reliable at the time of preparation, however Talos makes no representation as to its accuracy, suitability, non-infringement of third-party rights, or otherwise. Talos disclaims all liability, expenses, or costs arising from or connected with the information provided.<br><br>
        Any prices, quotes, rates, valuations, or other financial figures referenced or displayed in this material do not represent the prices of equity securities of the issuer company. Rather, the instruments described herein represent synthetic instruments designed to provide economic exposure to the performance of an underlying equity security or other asset without owning the asset itself. All content is provided for informational and illustrative purposes only. It does not represent firm offers, executable prices, or commitments of any kind, and should not be relied upon as indicative of current or future market prices or the terms on which any transaction may be executed.
        </span>
    </div>
    """, unsafe_allow_html=True)


def render_tab_overview(ctx: DashboardContext):
    st.markdown('<div class="section-hdr">Latest Day Snapshot</div>', unsafe_allow_html=True)

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.markdown(kpi_card("Total 24h Volume", fmt_usd(ctx.total_vol_24h),
                             f"across {ctx.n_markets} markets"), unsafe_allow_html=True)
    with k2:
        st.markdown(kpi_card("HIP-3 Volume Share", f"{ctx.hip3_pct:.1f}%",
                             fmt_usd(ctx.hip3_vol) + f" · {ctx.n_hip3} markets"), unsafe_allow_html=True)
    with k3:
        st.markdown(kpi_card("Pre-IPO Volume (24h)", fmt_usd(ctx.preipo_vol_24h),
                             f"Top: {ctx.top_preipo_name} · {fmt_usd(ctx.top_preipo_vol)}", "up"),
                    unsafe_allow_html=True)
    with k4:
        st.markdown(kpi_card("Pre-IPO Open Interest", fmt_usd(ctx.preipo_oi_sum),
                             "xyz:SPCX · xyz:CBRS · vntl:OPENAI · vntl:ANTHR"),
                    unsafe_allow_html=True)

    st.markdown('<div class="section-hdr">Top 20 Markets by 24h Volume</div>',
                unsafe_allow_html=True)

    if not ctx.snap.empty:
        ldr = ctx.snap.copy()
        ldr['is_hip3']   = ldr['market'].str.contains(':')
        ldr['oi_usd']    = ldr['market'].map(ctx.all_oi_snap)
        ldr['fund_rate'] = ldr['market'].map(ctx.all_fund_snap)

        ldr = (
            ldr.sort_values('usd_volume', ascending=False)
            .head(20)
            .reset_index(drop=True)
        )
        ldr.index = range(1, len(ldr) + 1)

        display = ldr[['label', 'asset_class', 'is_hip3',
                        'price_close', 'usd_volume', 'oi_usd',
                        'fund_rate']].copy()
        display.columns = ['Asset', 'Class', 'HIP-3',
                            'Price', '24h Volume', 'Open Interest',
                            'Funding Rate']

        display['Funding (Ann.)'] = ldr['fund_rate'].apply(fmt_rate_ann)
        display['HIP-3']          = display['HIP-3'].map({True: '✓', False: ''})
        display['Price']          = display['Price'].apply(fmt_price)
        display['24h Volume']     = display['24h Volume'].apply(fmt_usd)
        display['Open Interest']  = display['Open Interest'].apply(fmt_usd)
        display['Funding Rate']   = display['Funding Rate'].apply(fmt_rate)

        st.markdown(leaderboard_table(display, CLASS_COLORS), unsafe_allow_html=True)
    else:
        st.info("Snapshot data unavailable.")
    
    st.markdown("""
    <div style="font-family:'Urbanist',sans-serif; font-size:11px; color:#666;
                line-height:1.7; padding:0.75rem 1rem; margin-top:0.5rem;
                background:#0F111A; border-left:2px solid #1E2130;
                border-radius:0 6px 6px 0;">
        <span style="color:#999;">Disclaimer &nbsp;·&nbsp;</span>
        Talos Global, Inc. and its affiliates ("Talos") is not an investment advisor or broker/dealer. This information does not constitute an offer to buy or sell, or a promotion or recommendation of, any digital asset, security, derivative, commodity, financial instrument or product or trading strategy. This information is not intended to constitute investment advice or a recommendation to make (or refrain from making) any kind of investment decision and may not be relied on as such.<br><br>
        This information is subject to change without notice. It is provided only for general informational, illustrative, and/or marketing purposes and is not intended for retail clients. The information provided was obtained from sources believed to be reliable at the time of preparation, however Talos makes no representation as to its accuracy, suitability, non-infringement of third-party rights, or otherwise. Talos disclaims all liability, expenses, or costs arising from or connected with the information provided.<br><br>
        Any prices, quotes, rates, valuations, or other financial figures referenced or displayed in this material do not represent the prices of equity securities of the issuer company. Rather, the instruments described herein represent synthetic instruments designed to provide economic exposure to the performance of an underlying equity security or other asset without owning the asset itself. All content is provided for informational and illustrative purposes only. It does not represent firm offers, executable prices, or commitments of any kind, and should not be relied upon as indicative of current or future market prices or the terms on which any transaction may be executed.
        </span>
    </div>
    """, unsafe_allow_html=True)


def render_tab_execution(ctx: DashboardContext):
    st.markdown('<div class="section-hdr">SPCX · Execution & Liquidity · Talos Research</div>',
                unsafe_allow_html=True)

    if ctx.spcx_ladder.empty and ctx.spcx_bins.empty:
        st.info("Execution data unavailable at this time.")
    else:

        if not ctx.spcx_ladder.empty:
            latest_date = ctx.spcx_ladder['date'].max()
            latest      = ctx.spcx_ladder[ctx.spcx_ladder['date'] == latest_date]
            avg_spread  = latest['avg_spread_bps'].iloc[0]  if not latest.empty else None
            daily_vol   = latest['daily_volume'].iloc[0]    if not latest.empty else None
            mi_1k       = latest[latest['coins_bucket'] == 1000]['total_mi_bps'].values
            mi_10k      = latest[latest['coins_bucket'] == 10000]['total_mi_bps'].values

            k1, k2, k3, k4 = st.columns(4)
            with k1:
                st.markdown(kpi_card("Avg Bid-Ask Spread",
                    f"{avg_spread:.1f} bps" if avg_spread else '—',
                    f"as of {latest_date.strftime('%b %d')}"),
                    unsafe_allow_html=True)
            with k2:
                st.markdown(kpi_card("Daily Volume",
                    f"{daily_vol:,.0f} contracts" if daily_vol else '—',
                    "SPCX PERP on Hyperliquid"),
                    unsafe_allow_html=True)
            with k3:
                st.markdown(kpi_card("Impact @ 1,000",
                    f"{mi_1k[0]:.1f} bps" if len(mi_1k) else '—',
                    "total execution cost"),
                    unsafe_allow_html=True)
            with k4:
                st.markdown(kpi_card("Impact @ 10,000",
                    f"{mi_10k[0]:.1f} bps" if len(mi_10k) else '—',
                    "total execution cost"),
                    unsafe_allow_html=True)

        st.markdown('<div class="section-hdr">Spread & Volatility</div>',
                    unsafe_allow_html=True)

        sp_col, vol_col = st.columns(2)

        with sp_col:
            st.markdown('<div class="chart-label">Bid-Ask Spread · Hourly Median (bps)</div>',
                        unsafe_allow_html=True)
            if not ctx.spcx_bins.empty:
                bins_hourly = (
                    ctx.spcx_bins.set_index('time')
                    .resample('1h')['spread_bps']
                    .median()
                    .reset_index()
                    .dropna()
                )
                fig_spread = go.Figure(go.Scatter(
                    x=bins_hourly['time'],
                    y=bins_hourly['spread_bps'],
                    fill='tozeroy',
                    fillcolor='rgba(34,202,173,0.06)',
                    line=dict(color='#22CAAD', width=1.5),
                    hovertemplate='%{x}<br>Spread: %{y:.2f} bps<extra></extra>',
                ))
                fig_spread.update_layout(
                    **PLOTLY_BASE, height=250,
                    xaxis=dict(**AXIS_STYLE, showgrid=False, tickformat='%b %d'),
                    yaxis=dict(**AXIS_STYLE, ticksuffix=' bps'),
                )
                st.plotly_chart(fig_spread, use_container_width=True)
            else:
                st.info("Spread data unavailable.")

        with vol_col:
            st.markdown('<div class="chart-label">Realised Volatility · Daily (%)</div>',
                        unsafe_allow_html=True)
            if not ctx.spcx_ladder.empty:
                vol_trend = (
                    ctx.spcx_ladder.drop_duplicates('date')
                    .sort_values('date')
                )
                fig_vol = go.Figure(go.Scatter(
                    x=vol_trend['date'],
                    y=vol_trend['daily_vol_pct'],
                    fill='tozeroy',
                    fillcolor='rgba(146,88,215,0.06)',
                    line=dict(color='#9258D7', width=1.5),
                    hovertemplate='%{x|%b %d}<br>Vol: %{y:.2f}%<extra></extra>',
                ))
                fig_vol.update_layout(
                    **PLOTLY_BASE, height=250,
                    xaxis=dict(**AXIS_STYLE, showgrid=False, tickformat='%b %d'),
                    yaxis=dict(**AXIS_STYLE, ticksuffix='%'),
                )
                st.plotly_chart(fig_vol, use_container_width=True)
            else:
                st.info("Volatility data unavailable.")

        st.markdown('<div class="section-hdr">Market Impact Model</div>',
                    unsafe_allow_html=True)

        if not ctx.spcx_ladder.empty:
            mi_col, trend_col = st.columns(2)

            with mi_col:
                st.markdown('<div class="chart-label">Latest Day · Total Impact by Trade Size</div>',
                            unsafe_allow_html=True)
                latest_ladder = (
                    ctx.spcx_ladder[ctx.spcx_ladder['date'] == ctx.spcx_ladder['date'].max()]
                    .sort_values('coins_bucket')
                )
                fig_ladder = go.Figure()
                fig_ladder.add_trace(go.Bar(
                    x=latest_ladder['coins_bucket'].apply(lambda x: f"{int(x):,}"),
                    y=latest_ladder['total_mi_bps'],
                    marker_color='#22CAAD', opacity=0.85,
                    name='Total MI (bps)',
                    hovertemplate='Size: %{x}<br>Total MI: %{y:.2f} bps<extra></extra>',
                ))
                fig_ladder.add_trace(go.Bar(
                    x=latest_ladder['coins_bucket'].apply(lambda x: f"{int(x):,}"),
                    y=latest_ladder['spread_cost'],
                    marker_color='#9258D7', opacity=0.85,
                    name='Spread Cost (bps)',
                    hovertemplate='Size: %{x}<br>Spread: %{y:.2f} bps<extra></extra>',
                ))
                fig_ladder.update_layout(
                    **PLOTLY_BASE, height=260,
                    barmode='overlay',
                    xaxis=dict(
                        **AXIS_STYLE,
                        showgrid=False,
                        type='category',
                        categoryorder='array',
                        categoryarray=[f"{int(x):,}" for x in sorted(
                            latest_ladder['coins_bucket'].unique()
                        )],
                    ),
                    yaxis=dict(**AXIS_STYLE, ticksuffix=' bps'),
                    legend=dict(bgcolor='rgba(0,0,0,0)',
                                font=dict(color='#888', size=10),
                                orientation='h', yanchor='bottom',
                                y=1.02, xanchor='left', x=0),
                )
                st.plotly_chart(fig_ladder, use_container_width=True)

            with trend_col:
                st.markdown('<div class="chart-label">Impact Over Time · Select Size</div>',
                            unsafe_allow_html=True)
                selected_size = st.selectbox(
                    "size",
                    options=sorted(ctx.spcx_ladder['coins_bucket'].unique()),
                    index=2,
                    format_func=lambda x: f"{int(x):,} contracts",
                    label_visibility="collapsed",
                )
                mi_trend = (
                    ctx.spcx_ladder[ctx.spcx_ladder['coins_bucket'] == selected_size]
                    .sort_values('date')
                )
                fig_mi = go.Figure()
                fig_mi.add_trace(go.Scatter(
                    x=mi_trend['date'], y=mi_trend['total_mi_bps'],
                    mode='lines+markers',
                    line=dict(color='#22CAAD', width=1.5),
                    marker=dict(size=5), name='Total MI',
                    hovertemplate='%{x|%b %d}<br>Total MI: %{y:.2f} bps<extra></extra>',
                ))
                fig_mi.add_trace(go.Scatter(
                    x=mi_trend['date'], y=mi_trend['spread_cost'],
                    mode='lines+markers',
                    line=dict(color='#9258D7', width=1.5, dash='dot'),
                    marker=dict(size=5), name='Spread Cost',
                    hovertemplate='%{x|%b %d}<br>Spread: %{y:.2f} bps<extra></extra>',
                ))
                fig_mi.update_layout(
                    **PLOTLY_BASE, height=260,
                    xaxis=dict(**AXIS_STYLE, showgrid=False, tickformat='%b %d'),
                    yaxis=dict(**AXIS_STYLE, ticksuffix=' bps'),
                    legend=dict(bgcolor='rgba(0,0,0,0)',
                                font=dict(color='#888', size=10),
                                orientation='h', yanchor='bottom',
                                y=1.02, xanchor='left', x=0),
                )
                st.plotly_chart(fig_mi, use_container_width=True)

        st.markdown("""
        <div style="font-family:'Urbanist',sans-serif; font-size:10px; color:#444;
                    margin-top:1rem; padding-top:0.75rem; border-top:1px solid #1A1D28;">
            Market impact model · Talos Research ;·&nbsp;
        </div>
        """, unsafe_allow_html=True)

        st.markdown("""
        <div style="font-family:'Urbanist',sans-serif; font-size:11px; color:#666;
                    line-height:1.7; padding:0.75rem 1rem; margin-top:0.5rem;
                    background:#0F111A; border-left:2px solid #1E2130;
                    border-radius:0 6px 6px 0;">
            <span style="color:#999;">Disclaimer &nbsp;·&nbsp;</span>
            Talos Global, Inc. and its affiliates ("Talos") is not an investment advisor or broker/dealer. This information does not constitute an offer to buy or sell, or a promotion or recommendation of, any digital asset, security, derivative, commodity, financial instrument or product or trading strategy. This information is not intended to constitute investment advice or a recommendation to make (or refrain from making) any kind of investment decision and may not be relied on as such.<br><br>
            This information is subject to change without notice. It is provided only for general informational, illustrative, and/or marketing purposes and is not intended for retail clients. The information provided was obtained from sources believed to be reliable at the time of preparation, however Talos makes no representation as to its accuracy, suitability, non-infringement of third-party rights, or otherwise. Talos disclaims all liability, expenses, or costs arising from or connected with the information provided.<br><br>
            Any prices, quotes, rates, valuations, or other financial figures referenced or displayed in this material do not represent the prices of equity securities of the issuer company. Rather, the instruments described herein represent synthetic instruments designed to provide economic exposure to the performance of an underlying equity security or other asset without owning the asset itself. All content is provided for informational and illustrative purposes only. It does not represent firm offers, executable prices, or commitments of any kind, and should not be relied upon as indicative of current or future market prices or the terms on which any transaction may be executed.
            </span>
        </div>
        """, unsafe_allow_html=True)
