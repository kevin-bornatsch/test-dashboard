import datetime as dt
from datetime import datetime
import streamlit as st
import settings


@st.cache_data(ttl=settings.ttl)
def get_time():
    print("refreshing dashboard. Current ttl: "+str(settings.ttl))
    return datetime.now(dt.UTC).strftime('%H:%M:%S %Z')