# CM Stablecoins Dashboard
- Matías Andrade Cabieses
- 2024-10-29

## Overview
This project is a stablecoin dashboard that augments Coin Metrics data with custom collectors to gather stablecoin information from new sources. It displays plots and statistics built on this enhanced dataset. The dashboard is hosted on Heroku and utilizes a Postgres database, also hosted on Heroku.

## Prerequisites
- Python 3.x
- Heroku CLI
- PostgreSQL

## Installation
1. Set up Heroku:
   ```
   heroku login
   ```

2. Clone the repository:
   ```
   heroku git:clone -a cm-stablecoins
   cd cm-stablecoins
   ```

3. Set up Python environment and install dependencies:
    ```
    pyenv install 3.x.x  # Replace with desired Python version
    pyenv local 3.x.x
    ```
4. Install `uv` to manage Python packages and install requirements for project.
    ```
    curl -sSL https://github.com/astral-sh/uv/releases/latest/download/uv-installer.sh | sh
    uv venv
    uv pip install -r requirements.txt
    ```

## Usage
1. Set up environment variables for database connection
2. Run the data collection scripts to populate the database
3. Deploy the Streamlit app to Heroku:
   ```
   git push heroku master
   ```

## Project Structure
- `stablecoin_db.py`: Main Streamlit application
- `adoption.py`: world map chart, unimplemented as of right now
- `/assets`: design assets, logos, wordmark etc.
- `requirements.txt`: Project dependencies
- `Procfile`: Heroku deployment configuration
- `setup.sh`: Set up Streamlit directories and run Google Analytics on `google_analytics.py`
