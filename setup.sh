mkdir -p ~/.streamlit/

echo "\
[general]\n\
email = \"matias.andrade@coinmetrics.io\"\n\
" > ~/.streamlit/credentials.toml

echo "\
[server]\n\
headless = true\n\
enableCORS=false\n\
port = $PORT\n\
" > ~/.streamlit/config.toml

python google_analytics.py
