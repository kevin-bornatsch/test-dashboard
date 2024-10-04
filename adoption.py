# ---
# jupyter:
#   jupytext:
#     cell_metadata_filter: -all
#     custom_cell_magics: kql
#     text_representation:
#       extension: .py
#       format_name: percent
#       format_version: '1.3'
#       jupytext_version: 1.11.2
#   kernelspec:
#     display_name: .venv
#     language: python
#     name: python3
# ---

# %%
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from coinmetrics.api_client import CoinMetricsClient
from datetime import datetime, timedelta
import os
from tqdm import tqdm

CM_KEY = os.getenv('CM_KEY', "")
client = CoinMetricsClient(CM_KEY)

# %%
spot_catalog_df = client.catalog_exchange_asset_metrics_v2(metrics='volume_reported_spot_usd_1d').to_dataframe()
futures_catalog_df = client.catalog_exchange_asset_metrics_v2(metrics=['open_interest_reported_future_usd']).to_dataframe()
market_catalog_df = client.catalog_market_candles_v2().to_dataframe()
market_catalog_df.head()

# %%
fiat_to_country = {
    '-aud-': 'Australia',
    '-usd-': 'United States',
    '-jpy-': 'Japan',
    '-gbp-': 'United Kingdom',
    '-eur-': 'Eurozone',
    '-cad-': 'Canada',
    '-ars-': 'Argentina',
    '-brl-': 'Brazil',
    '-ngn-': 'Nigeria',
    '-pln-': 'Poland',
    '-rub-': 'Russia',
    '-zar-': 'South Africa',
    '-try-': 'Turkey',
    '-uah-': 'Ukraine',
    '-inr-': 'India',
    '-cny-': 'China',
    '-chf-': 'Switzerland',
    '-sek-': 'Sweden',
    '-nzd-': 'New Zealand',
    '-mxn-': 'Mexico',
    '-sgd-': 'Singapore',
    '-hkd-': 'Hong Kong',
    '-nok-': 'Norway',
    '-krw-': 'South Korea',
    '-thb-': 'Thailand',
    '-myr-': 'Malaysia',
    '-php-': 'Philippines',
    '-idr-': 'Indonesia',
    '-czk-': 'Czech Republic',
    '-dkk-': 'Denmark',
    '-huf-': 'Hungary',
    '-ils-': 'Israel',
    '-clp-': 'Chile',
    '-pkr-': 'Pakistan',
    '-egp-': 'Egypt',
    '-vnd-': 'Vietnam',
    '-bdt-': 'Bangladesh',
    '-lkr-': 'Sri Lanka',
    '-mad-': 'Morocco',
    '-twd-': 'Taiwan',
    '-sar-': 'Saudi Arabia',
    '-aed-': 'United Arab Emirates',
    '-qar-': 'Qatar',
    '-kwd-': 'Kuwait',
    '-omr-': 'Oman',
    '-bhd-': 'Bahrain',
    '-jod-': 'Jordan',
    '-kes-': 'Kenya',
    '-ghs-': 'Ghana',
    '-ugx-': 'Uganda',
    '-tzs-': 'Tanzania',
    '-zmw-': 'Zambia',
    '-mzn-': 'Mozambique',
    '-etb-': 'Ethiopia',
    '-xaf-': 'Central African CFA franc',
    '-xof-': 'West African CFA franc',
    '-mga-': 'Madagascar',
    '-rwf-': 'Rwanda',
    '-bwp-': 'Botswana',
    '-nad-': 'Namibia',
    '-szl-': 'Eswatini',
    '-lsl-': 'Lesotho',
    '-mru-': 'Mauritania',
    '-mvr-': 'Maldives',
    '-scr-': 'Seychelles',
    '-srd-': 'Suriname',
    '-gyd-': 'Guyana',
    '-jmd-': 'Jamaica',
    '-ttd-': 'Trinidad and Tobago',
    '-bzd-': 'Belize',
    '-htg-': 'Haiti',
    '-dop-': 'Dominican Republic',
    '-cup-': 'Cuba',
    '-bob-': 'Bolivia',
    '-pyg-': 'Paraguay',
    '-uyu-': 'Uruguay',
    '-pen-': 'Peru',
    '-vef-': 'Venezuela',
    '-cop-': 'Colombia',
    '-gtq-': 'Guatemala',
    '-hnl-': 'Honduras',
    '-nio-': 'Nicaragua',
    '-crc-': 'Costa Rica',
    '-pab-': 'Panama',
    '-svc-': 'El Salvador',
    '-bmd-': 'Bermuda',
    '-fjd-': 'Fiji',
    '-wst-': 'Samoa',
    '-top-': 'Tonga',
    '-vuv-': 'Vanuatu',
    '-pgk-': 'Papua New Guinea',
    '-sbd-': 'Solomon Islands',
    '-kyd-': 'Cayman Islands',
    '-bnd-': 'Brunei',
    '-btn-': 'Bhutan',
    '-npr-': 'Nepal',
    '-afn-': 'Afghanistan',
    '-amd-': 'Armenia',
    '-azn-': 'Azerbaijan',
    '-gel-': 'Georgia',
    '-kzt-': 'Kazakhstan',
    '-kgs-': 'Kyrgyzstan',
    '-tjs-': 'Tajikistan',
    '-uzs-': 'Uzbekistan',
    '-mnt-': 'Mongolia',
    '-mmk-': 'Myanmar',
    '-lak-': 'Laos',
    '-khr-': 'Cambodia',
    '-mop-': 'Macau',
    '-bgn-': 'Bulgaria',
    '-hrk-': 'Croatia',
    '-isk-': 'Iceland',
    '-mkd-': 'North Macedonia',
    '-rsd-': 'Serbia',
    '-bam-': 'Bosnia and Herzegovina',
    '-mdl-': 'Moldova',
    '-ron-': 'Romania',
    '-byn-': 'Belarus',
    '-all-': 'Albania',
    '-lek-': 'Albania',
}

# %%
filtered_df = market_catalog_df[market_catalog_df['market'].str.contains('|'.join(fiat_to_country.keys()))]

filtered_df['Country'] = filtered_df['market'].apply( # type: ignore
    lambda x: next((country for code, country in fiat_to_country.items() if code in x), None))

filtered_df


# %%
error_assets = []
ea_spot_df_list = []
for market in tqdm(filtered_df.market):
    try:
        data = client.get_market_candles(
            markets=market,
            frequency='1d',
            start_time='2024-01-01',
            end_time='2024-04-19'
        ).to_dataframe()
        ea_spot_df_list.append(data)
    except Exception as e:
        print(f"Error fetching data for asset: {market}, Error: {e}")
        error_assets.append(market)
ea_spot_df = pd.concat(ea_spot_df_list)

# %%
error_assets

# %%
(ea_spot_df
    .assign(
        paira = lambda df: df.market.str.split('-').str[1],
        pairb = lambda df: df.market.str.split('-').str[2],
        country = lambda df: df.apply(
            lambda row: fiat_to_country.get(f'-{row.paira.lower()}-', fiat_to_country.get(f'-{row.pairb.lower()}-', 0)), axis=1)
    )
    # .filter(['time', 'candle_usd_volume', 'country'])
    .pivot_table(index='time', columns='country', values='candle_trades_count', aggfunc='sum')
    .rolling(window=30)
    .mean()
    .iloc[-1,]
)
