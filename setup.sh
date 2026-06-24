mkdir -p ~/.streamlit/

source .venv/bin/activate || {
    echo "Error: Failed to activate virtual environment"
    exit 1
}

echo "Virtual environment activated"

pip install -r requirements.txt

echo "\
[general]\n\
email = \"matthias.funke@coinmetrics.io\"\n\
" > ~/.streamlit/credentials.toml

echo "\
[server]\n\
headless = true\n\
enableCORS=false\n\
port = $PORT\n\
" > ~/.streamlit/config.toml

python3 google_analytics.py
