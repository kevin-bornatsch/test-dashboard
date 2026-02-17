# Define the config file path
CONFIG_FILE=~/.streamlit/config.toml

# Check if config file exists and delete it
if [ -f "$CONFIG_FILE" ]; then
    echo "Debug - Existing config file found, deleting it"
    rm "$CONFIG_FILE"
fi


python google_analytics.py