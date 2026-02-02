"""Naver Shopping scraper."""
import re
import json
from typing import Optional
import httpx
from bs4 import BeautifulSoup
from fake_useragent import UserAgent

from .base import BaseScraper, ScrapedProduct


class NaverScraper(BaseScraper):
    """Scraper for Naver Shopping products."""
    
    PLATFORM_NAME = "naver"
    URL_PATTERNS = [
        r"shopping\.naver\.com/",
        r"smartstore\.naver\.com/",
        r"brand\.naver\.com/",
        r"search\.shopping\.naver\.com/"
    ]
    
    HEADERS = {
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "ko-KR,ko;q=0.9,en;q=0.8",
        "Referer": "https://shopping.naver.com/",
    }
    
    @classmethod
    def can_handle(cls, url: str) -> bool:
        """Check if URL is from Naver Shopping."""
        return any(re.search(pattern, url) for pattern in cls.URL_PATTERNS)
    
    async def scrape(self, url: str) -> ScrapedProduct:
        """Scrape Naver Shopping product."""
        try:
            ua = UserAgent()
            headers = {**self.HEADERS, "User-Agent": ua.random}
            
            async with httpx.AsyncClient(follow_redirects=True, timeout=30.0) as client:
                response = await client.get(url, headers=headers)
                response.raise_for_status()
            
            soup = BeautifulSoup(response.text, "lxml")
            
            # Try to find JSON-LD data first
            product_data = self._extract_json_ld(soup)
            if product_data:
                return product_data
            
            # Fallback to HTML parsing
            name = None
            price = None
            original_price = None
            image_url = None
            
            # Product name - Smartstore
            name_selectors = [
                "._3oDjSvLwEZ",  # Smartstore
                ".product_title",
                "[class*='ProductTitle']",
                "h2._26MYZRgAbr",
                ".top_summary_title__15yAr",
                "h3._22kNQuEXmb"
            ]
            for selector in name_selectors:
                elem = soup.select_one(selector)
                if elem:
                    name = self._clean_text(elem.get_text())
                    break
            
            # Price
            price_selectors = [
                "._1LY7DqCnwR",  # Smartstore
                ".lowestPrice_num__3AlQ-",
                "[class*='totalPrice']",
                ".price_num__S2p_v",
                "._2pgHN-ntx6",
                ".lowestPrice_price__3HFfQ span"
            ]
            for selector in price_selectors:
                elem = soup.select_one(selector)
                if elem:
                    price = self._parse_price(elem.get_text())
                    if price:
                        break
            
            # Original price
            orig_selectors = [
                "._2DywKqMZIX",  # Smartstore original
                "[class*='originalPrice']",
                ".price_original__1bK1x"
            ]
            for selector in orig_selectors:
                elem = soup.select_one(selector)
                if elem:
                    original_price = self._parse_price(elem.get_text())
                    break
            
            # Image
            img_selectors = [
                "._3I66mABk7J img",
                ".product_thumb img",
                "[class*='ProductImage'] img",
                "._2CnJ2FsWPw img"
            ]
            for selector in img_selectors:
                elem = soup.select_one(selector)
                if elem and elem.get("src"):
                    image_url = elem["src"]
                    break
            
            return ScrapedProduct(
                url=url,
                name=name,
                price=price,
                original_price=original_price,
                image_url=image_url,
                currency="KRW"
            )
            
        except httpx.HTTPStatusError as e:
            self.logger.error(f"HTTP error scraping Naver: {e}")
            return ScrapedProduct(url=url, error=f"HTTP error: {e.response.status_code}")
        except Exception as e:
            self.logger.error(f"Error scraping Naver: {e}")
            return ScrapedProduct(url=url, error=str(e))
    
    def _extract_json_ld(self, soup: BeautifulSoup) -> Optional[ScrapedProduct]:
        """Extract product data from JSON-LD schema."""
        try:
            scripts = soup.find_all("script", type="application/ld+json")
            for script in scripts:
                data = json.loads(script.string)
                if isinstance(data, list):
                    data = data[0]
                
                if data.get("@type") == "Product":
                    name = data.get("name")
                    offers = data.get("offers", {})
                    if isinstance(offers, list):
                        offers = offers[0]
                    
                    price = offers.get("price")
                    if price:
                        price = float(price)
                    
                    image = data.get("image")
                    if isinstance(image, list):
                        image = image[0]
                    
                    return ScrapedProduct(
                        url=data.get("url", ""),
                        name=name,
                        price=price,
                        image_url=image,
                        currency=offers.get("priceCurrency", "KRW")
                    )
        except (json.JSONDecodeError, KeyError, TypeError):
            pass
        return None
