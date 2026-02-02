"""Amazon scraper."""
import re
from typing import Optional
import httpx
from bs4 import BeautifulSoup
from fake_useragent import UserAgent

from .base import BaseScraper, ScrapedProduct


class AmazonScraper(BaseScraper):
    """Scraper for Amazon products."""
    
    PLATFORM_NAME = "amazon"
    URL_PATTERNS = [
        r"amazon\.(com|co\.jp|co\.uk|de|fr|it|es|ca|com\.au)",
        r"amzn\.(to|asia)"
    ]
    
    HEADERS = {
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9,ko;q=0.8",
        "Accept-Encoding": "gzip, deflate, br",
    }
    
    @classmethod
    def can_handle(cls, url: str) -> bool:
        """Check if URL is from Amazon."""
        return any(re.search(pattern, url) for pattern in cls.URL_PATTERNS)
    
    def _get_currency(self, url: str) -> str:
        """Detect currency from Amazon domain."""
        if "amazon.co.jp" in url:
            return "JPY"
        elif "amazon.com" in url:
            return "USD"
        elif any(d in url for d in [".co.uk"]):
            return "GBP"
        elif any(d in url for d in [".de", ".fr", ".it", ".es"]):
            return "EUR"
        return "USD"
    
    async def scrape(self, url: str) -> ScrapedProduct:
        """Scrape Amazon product."""
        try:
            ua = UserAgent()
            headers = {**self.HEADERS, "User-Agent": ua.random}
            
            async with httpx.AsyncClient(follow_redirects=True, timeout=30.0) as client:
                response = await client.get(url, headers=headers)
                response.raise_for_status()
            
            soup = BeautifulSoup(response.text, "lxml")
            
            # Check for CAPTCHA
            if "captcha" in response.text.lower() or soup.select_one("#captchacharacters"):
                return ScrapedProduct(url=url, error="CAPTCHA detected - try again later")
            
            # Product name
            name = None
            name_selectors = [
                "#productTitle",
                "#title span",
                ".product-title-word-break"
            ]
            for selector in name_selectors:
                elem = soup.select_one(selector)
                if elem:
                    name = self._clean_text(elem.get_text())
                    break
            
            # Price - Amazon has many price formats
            price = None
            price_selectors = [
                ".a-price .a-offscreen",
                "#priceblock_ourprice",
                "#priceblock_dealprice",
                "#priceblock_saleprice",
                ".a-price-whole",
                "#corePrice_feature_div .a-offscreen",
                "#corePriceDisplay_desktop_feature_div .a-offscreen",
                ".reinventPricePriceToPayMargin .a-offscreen"
            ]
            for selector in price_selectors:
                elem = soup.select_one(selector)
                if elem:
                    price = self._parse_price(elem.get_text())
                    if price:
                        break
            
            # Original price (list price)
            original_price = None
            orig_selectors = [
                ".a-text-price .a-offscreen",
                "#listPrice",
                ".priceBlockStrikePriceString",
                ".a-price[data-a-strike='true'] .a-offscreen"
            ]
            for selector in orig_selectors:
                elem = soup.select_one(selector)
                if elem:
                    original_price = self._parse_price(elem.get_text())
                    break
            
            # Image
            image_url = None
            img_selectors = [
                "#landingImage",
                "#imgBlkFront",
                "#main-image",
                ".a-dynamic-image"
            ]
            for selector in img_selectors:
                elem = soup.select_one(selector)
                if elem:
                    # Try data-old-hires first (higher quality)
                    image_url = elem.get("data-old-hires") or elem.get("src")
                    if image_url:
                        break
            
            # Stock status
            in_stock = True
            availability = soup.select_one("#availability span")
            if availability:
                avail_text = availability.get_text().lower()
                if "out of stock" in avail_text or "unavailable" in avail_text:
                    in_stock = False
            
            currency = self._get_currency(url)
            
            return ScrapedProduct(
                url=url,
                name=name,
                price=price,
                original_price=original_price,
                image_url=image_url,
                currency=currency,
                in_stock=in_stock
            )
            
        except httpx.HTTPStatusError as e:
            self.logger.error(f"HTTP error scraping Amazon: {e}")
            return ScrapedProduct(url=url, error=f"HTTP error: {e.response.status_code}")
        except Exception as e:
            self.logger.error(f"Error scraping Amazon: {e}")
            return ScrapedProduct(url=url, error=str(e))
