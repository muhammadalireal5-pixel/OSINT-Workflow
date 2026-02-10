import time
import random
import json
from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS
import random
from duckduckgo_search import DDGS
from playwright.sync_api import sync_playwright


def yandex_image_search(image_path: str) -> list:
    """
    Uploads image to Yandex Images and scrapes results.
    Yandex is often better for OSINT, especially faces and Eastern European content.
    """
    print(f"🕵️  Uploading {image_path} to Yandex Images...")
    
    found_links = []
    
    USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False) # Headless=False to see the magic
        context = browser.new_context(
            user_agent=USER_AGENT,
            viewport={"width": 1280, "height": 720}
        )
        page = context.new_page()

        try:
            #1. goto yandex
            page.goto("https://yandex.com/images/", timeout=60000)
            
            # 2. Click the "Camera" icon (Search by Image)
            print("checking....")
            page.wait_for_selector("button.HeaderDesktopActions-CbirButton", timeout=30000) 
            page.click("button.HeaderDesktopActions-CbirButton")
            
            # 3. Upload the file
            print("📂 Selecting file...")
            page.wait_for_selector("input.CbirCore-FileInput", state="attached", timeout=30000)
            
            page.set_input_files("input.CbirCore-FileInput", image_path)
            
            print("🚀 File uploaded, waiting for Yandex results...")
            
            # 4. Wait for results
            page.wait_for_selector(".CbirSites-Item", timeout=30000) 
            
            # 5. Extract Links
            links = page.evaluate("""
                () => {
                    // Yandex stores site links in .CbirSites-ItemTitle a, or .CbirSites-Item a
                    // Let's grab all anchors in the result area
                    const anchors = Array.from(document.querySelectorAll('.CbirSites-Item a'));
                    return anchors
                        .map(a => a.href)
                        .filter(href => href.startsWith('http') && !href.includes('yandex.com'));
                }
            """)
            
            # top 10 unique links
            found_links = list(set(links))[:10]
            print(f"✅ Found {len(found_links)} links on Yandex.")

        except Exception as e:
            print(f"⚠️  Yandex Search Error: {e}")
    

        finally:
            browser.close()

    return found_links

def text_search_tool(query: str) -> str:
    """
    Searches DuckDuckGo for usernames or text found on websites.
    """
    print(f"🔎  Searching Web for: {query}")
    results = []
    try:
        with DDGS() as ddgs:
            # Get top 5 results
            for r in ddgs.text(query, max_results=5):
                results.append(f"Title: {r['title']}\nLink: {r['href']}\nSnippet: {r['body']}")
    except Exception as e:
        return f"Search Error: {e}"
        
    return "\n\n".join(results)

#do we remove this
def get_image_metadata(image_path: str) -> str:
    try:
        """Extracts EXIF and GPS data from the image to give the LLM context."""
        image = Image.open(image_path)
        exif_data = {}
        info = image.getexif()
        if not info:
                return "No metadata found in image."

        for tag, value in info.items():
            decoded = TAGS.get(tag, tag)
            #filtering binary data
            if isinstance(value, (bytes, bytearray)) or len(str(value)) > 500:
                    continue
            exif_data[decoded] = value

        if "GPSInfo" in exif_data:
            gps_data = {}
            for t in exif_data["GPSInfo"]:
                sub_tag = GPSTAGS.get(t, t)
                gps_data[sub_tag] = exif_data["GPSInfo"][t]
            exif_data["GPSInfo"] = gps_data

        return json.dumps(exif_data, indent=2, default=str)
        
    except Exception as e:
        return f"Error reading metadata: {str(e)}"