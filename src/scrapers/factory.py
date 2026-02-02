"""Scraper factory and platform detection."""
from typing import Optional, Type
from ..database.models import Platform
from .base import BaseScraper
from .coupang import CoupangScraper
from .naver import NaverScraper
from .amazon import AmazonScraper


# Registry of all scrapers
SCRAPERS: list[Type[BaseScraper]] = [
    CoupangScraper,
    NaverScraper,
    AmazonScraper,
]


def detect_platform(url: str) -> Platform:
    """Detect platform from URL."""
    url_lower = url.lower()
    
    if "coupang.com" in url_lower or "link.coupang.com" in url_lower:
        return Platform.COUPANG
    elif any(p in url_lower for p in ["shopping.naver.com", "smartstore.naver.com", "brand.naver.com"]):
        return Platform.NAVER
    elif "amazon." in url_lower or "amzn." in url_lower:
        return Platform.AMAZON
    
    return Platform.UNKNOWN


def get_scraper(url: str) -> Optional[BaseScraper]:
    """Get appropriate scraper for URL."""
    for scraper_class in SCRAPERS:
        if scraper_class.can_handle(url):
            return scraper_class()
    return None


async def scrape_url(url: str):
    """Convenience function to scrape a URL."""
    scraper = get_scraper(url)
    if scraper:
        return await scraper.scrape(url)
    return None
