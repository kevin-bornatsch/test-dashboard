import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

ttl = 60*5
API_KEY = os.getenv('CM_API_KEY')
DB_PW = os.getenv('PRECOG_DB_PW')
DB_HOST = os.getenv('PRECOG_DB_HOST')
DB_NAME = os.getenv('PRECOG_DB_NAME')
DB_USER = os.getenv('PRECOG_DB_USER')

# Add error checking for required environment variables
if DB_PW is None:
    raise ValueError("PRECOG_DB_PW environment variable is not set")
if API_KEY is None:
    raise ValueError("CM_API_KEY environment variable is not set")
if DB_HOST is None:
    raise ValueError("PRECOG_DB_HOST environment variable is not set")
if DB_NAME is None:
    raise ValueError("PRECOG_DB_NAME environment variable is not set")
if DB_USER is None:
    raise ValueError("PRECOG_DB_USER environment variable is not set")