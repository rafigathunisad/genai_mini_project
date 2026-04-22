import requests
from bs4 import BeautifulSoup

def scrape_website(url):
    headers = {
        "User-Agent": "Mozilla/5.0",
        "Accept-Language": "en-US,en;q=0.9"
    }

    try:
        response = requests.get(url, headers=headers, timeout=10)
        soup = BeautifulSoup(response.text, "html.parser")

        texts = []

        # 🔥 AMAZON HANDLING
        if "amazon" in url:
            # Title
            title = soup.select_one("#productTitle")
            if title:
                texts.append("Product: " + title.get_text(strip=True))

            # Price (multiple fallbacks)
            price = soup.select_one(".a-price-whole") or soup.select_one(".a-offscreen")
            if price:
                texts.append("Price: " + price.get_text(strip=True))

            # Features
            features = soup.select("#feature-bullets li span")
            for f in features[:10]:
                txt = f.get_text(strip=True)
                if len(txt) > 10:
                    texts.append(txt)

        # 🌐 GENERAL WEBSITE
        else:
            for tag in soup.find_all(["p", "h1", "h2", "h3", "li"]):
                txt = tag.get_text(strip=True)
                if len(txt) > 30:
                    texts.append(txt)

        final_text = " ".join(texts)

        # 🔥 SAFETY CHECK
        if len(final_text) < 50:
            return "Limited data extracted from page."

        return final_text

    except Exception as e:
        return f"Error: {e}"