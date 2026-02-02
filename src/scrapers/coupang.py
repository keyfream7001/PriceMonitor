"""Coupang scraper."""
import re
from typing import Optional
import httpx
from bs4 import BeautifulSoup
from fake_useragent import UserAgent

from .base import BaseScraper, ScrapedProduct


class CoupangScraper(BaseScraper):
    """Scraper for Coupang products."""
    
    PLATFORM_NAME = "coupang"
    URL_PATTERNS = [
        r"coupang\.com/vp/products/(\d+)",
        r"coupang\.com/np/search",
        r"link\.coupang\.com"
    ]
    
    HEADERS = {
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
    }
    
    @classmethod
    def can_handle(cls, url: str) -> bool:
        """Check if URL is from Coupang."""
        return any(re.search(pattern, url) for pattern in cls.URL_PATTERNS)
    
    async def scrape(self, url: str) -> ScrapedProduct:
        """Scrape Coupang product."""
        try:
            ua = UserAgent()
            headers = {**self.HEADERS, "User-Agent": ua.random}
            
            async with httpx.AsyncClient(follow_redirects=True, timeout=30.0) as client:
                response = await client.get(url, headers=headers)
                response.raise_for_status()
            
            soup = BeautifulSoup(response.text, "lxml")
            
            # Product name
            name = None
            name_selectors = [
                "h1.prod-buy-header__title",
                ".prod-buy-header__title",
                "h2.prod-buy-header__title",
                "[class*='title']"
            ]
            for selector in name_selectors:
                elem = soup.select_one(selector)
                if elem:
                    name = self._clean_text(elem.get_text())
                    break
            
            # Price
            price = None
            price_selectors = [
                ".total-price strong",
                ".prod-sale-price .total-price",
                ".prod-price .total-price",
                "[class*='final-price']",
                ".prod-coupon-price .total-price"
            ]
            for selector in price_selectors:
                elem = soup.select_one(selector)
                if elem:
                    price = self._parse_price(elem.get_text())
                    if price:
                        break
            
            # Original price (before discount)
            original_price = None
            orig_selectors = [
                ".prod-origin-price",
                ".origin-price",
                "[class*='original-price']"
            ]
            for selector in orig_selectors:
                elem = soup.select_one(selector)
                if elem:
                    original_price = self._parse_price(elem.get_text())
                    if original_price:
                        break
            
            # Image
            image_url = None
            img_selectors = [
                ".prod-image__detail img",
                ".prod-image img",
                "[class*='product-image'] img"
            ]
            for selector in img_selectors:
                elem = soup.select_one(selector)
                if elem and elem.get("src"):
                    image_url = elem["src"]
                    if image_url.startswith("//"):
                        image_url = "https:" + image_url
                    break
            
            # Stock status
            in_stock = True
            if soup.select_one(".oos-label") or soup.select_one("[class*='sold-out']"):
                in_stock = False
            
            return ScrapedProduct(
                url=url,
                name=name,
                price=price,
                original_price=original_price,
                image_url=image_url,
                currency="KRW",
                in_stock=in_stock
            )
            
        except httpx.HTTPStatusError as e:
            self.logger.error(f"HTTP error scraping Coupang: {e}")
            return ScrapedProduct(url=url, error=f"HTTP error: {e.response.status_code}")
        except Exception as e:
            self.logger.error(f"Error scraping Coupang: {e}")
            return ScrapedProduct(url=url, error=str(e))
