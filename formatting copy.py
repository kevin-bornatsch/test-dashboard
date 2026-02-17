import base64
from plotly import graph_objects as go
import streamlit as st

# Preload images in the global context
with open("./design_assets/cm-mid-wordmark@2x.png", "rb") as image_file:
    encoded_image = base64.b64encode(image_file.read()).decode()
wordmark_image = f"data:image/png;base64,{encoded_image}"

with open("./design_assets/cm-mid-symbol@2x.png", "rb") as image_file:
    encoded_image = base64.b64encode(image_file.read()).decode()
watermark_image = f"data:image/png;base64,{encoded_image}"

with open("./design_assets/cm-light-combination@2x.png", "rb") as image_file:
    encoded_image = base64.b64encode(image_file.read()).decode()
light_combo_image = f"data:image/png;base64,{encoded_image}"


def add_images_to_figure(fig:go.Figure, light=False):
    fig.add_layout_image(
        dict(
            source=wordmark_image,
            xref="x domain", yref="y domain",
            x=1, y=1.05,
            sizex=0.23, sizey=0.23,
            xanchor="right", yanchor="bottom",
            sizing='contain'
        )
    )
    if light:
        fig.add_layout_image(
            dict(
                source=light_combo_image,
                xref="x domain", yref="y domain",
                x=0.95, y=0.1,
                sizex=0.5, sizey=0.5,
                xanchor="right", yanchor="bottom",
                opacity=0.35
            )
        )
    else:
        fig.add_layout_image(
            dict(
                source=watermark_image,
                xref="x domain", yref="y domain",
                x=0.8, y=0.3,
                sizex=0.3, sizey=0.3,
                xanchor="center", yanchor="middle",
                opacity=0.35
            )
        )
    return fig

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