"""Base scraper interface."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional
import logging

logger = logging.getLogger(__name__)


@dataclass
class ScrapedProduct:
    """Scraped product data."""
    url: str
    name: Optional[str] = None
    price: Optional[float] = None
    original_price: Optional[float] = None  # Before discount
    image_url: Optional[str] = None
    currency: str = "KRW"
    in_stock: bool = True
    error: Optional[str] = None
    
    @property
    def is_valid(self) -> bool:
        """Check if scraping was successful."""
        return self.price is not None and self.error is None
    
    @property
    def discount_percent(self) -> Optional[float]:
        """Calculate discount percentage."""
        if self.original_price and self.price and self.original_price > self.price:
            return round((1 - self.price / self.original_price) * 100, 1)
        return None


class BaseScraper(ABC):
    """Abstract base class for scrapers."""
    
    PLATFORM_NAME: str = "unknown"
    
    def __init__(self):
        self.logger = logging.getLogger(f"{__name__}.{self.PLATFORM_NAME}")
    
    @abstractmethod
    async def scrape(self, url: str) -> ScrapedProduct:
        """Scrape product information from URL."""
        pass
    
    @classmethod
    @abstractmethod
    def can_handle(cls, url: str) -> bool:
        """Check if this scraper can handle the given URL."""
        pass
    
    def _parse_price(self, price_str: str) -> Optional[float]:
        """Parse price string to float."""
        if not price_str:
            return None
        try:
            # Remove currency symbols, commas, spaces
            cleaned = price_str.replace(",", "").replace(" ", "")
            cleaned = ''.join(c for c in cleaned if c.isdigit() or c == '.')
            return float(cleaned) if cleaned else None
        except (ValueError, AttributeError):
            return None
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize text."""
        if not text:
            return ""
        return ' '.join(text.split()).strip()
