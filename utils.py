import streamlit as st
def apply_custom_font():
    font_url = "https://fonts.googleapis.com/css2?family=Urbanist:wght@300;400;600;700&display=swap"
    font_link = f"<link href='{font_url}' rel='stylesheet'>"

    custom_css = f"""
    {font_link}
    <style>
        html, body, [class*="st-"] {{
            font-family: 'Urbanist', sans-serif;
        }}
    </style>
    """
    st.markdown(custom_css, unsafe_allow_html=True)