import streamlit as st
def apply_custom_font():
    font_url = "https://fonts.googleapis.com/css2?family=Lato:ital,wght@0,100;0,300;0,400;0,700;0,900;1,100;1,300;1,400;1,700;1,900&display=swap"
    font_link = f"<link href='{font_url}' rel='stylesheet'>"

    custom_css = f"""
    {font_link}
    <style>
        html, body, [class*="st-"] {{
            font-family: 'Lato', sans-serif;
        }}
    </style>
    """
    st.markdown(custom_css, unsafe_allow_html=True)