from bs4 import BeautifulSoup
import pathlib
import shutil
import streamlit as st

GA_ID = "google_analytics"
GA_SCRIPT = """
<!-- Usercentrics CMP -->
<script src="https://web.cmp.usercentrics.eu/modules/autoblocker.js"></script>
<script id="usercentrics-cmp" src="https://web.cmp.usercentrics.eu/ui/loader.js" data-settings-id="PJLLbgpRTnOkWH" async></script>

<!-- Google Tags: GA4 + Google Ads -->
<script async src="https://www.googletagmanager.com/gtag/js?id=G-G2YZHL7TF0"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){dataLayer.push(arguments);}
  gtag('js', new Date());

  gtag('config', 'G-G2YZHL7TF0');
  gtag('config', 'AW-10926336092');
</script>
"""

def inject_ga():
    """Inject GA into Streamlit's index.html before app starts"""
    try:
        # Find streamlit package location
        import streamlit
        index_path = pathlib.Path(streamlit.__file__).parent / "static" / "index.html"

        if not index_path.exists():
            print(f"Index file not found at {index_path}")
            return

        # Read and parse the HTML
        html_content = index_path.read_text(encoding='utf-8')
        soup = BeautifulSoup(html_content, 'html.parser')

        # Check if already injected
        if soup.find(id=GA_ID):
            print("Google Analytics already injected, skipping...")
            return

        # Create backup if it doesn't exist
        bck_index = index_path.with_suffix('.bck')
        if not bck_index.exists():
            shutil.copy(index_path, bck_index)
            print(f"Created backup at {bck_index}")

        # Find the head tag
        head = soup.find('head')
        if not head:
            print("No <head> tag found in index.html")
            return

        # Create marker tag
        marker = soup.new_tag('div', id=GA_ID, style='display:none;')

        # Parse GA script
        ga_soup = BeautifulSoup(GA_SCRIPT, 'html.parser')

        # Insert at the end of head (so Streamlit's scripts load first)
        head.append(marker)
        for tag in ga_soup:
            if tag.name:
                head.append(tag)

        # Write back
        index_path.write_text(str(soup), encoding='utf-8')
        print(f"Successfully injected Google Analytics into {index_path}")

    except Exception as e:
        print(f"Error injecting GA: {e}")

if __name__ == "__main__":
    inject_ga()