"""Tests for scrapers."""
import pytest
from src.scrapers import detect_platform, get_scraper
from src.scrapers.base import ScrapedProduct
from src.database.models import Platform


class TestPlatformDetection:
    """Test platform detection from URLs."""
    
    def test_detect_coupang(self):
        urls = [
            "https://www.coupang.com/vp/products/7335597976",
            "https://link.coupang.com/something",
            "https://m.coupang.com/vm/products/123"
        ]
        for url in urls:
            assert detect_platform(url) == Platform.COUPANG
    
    def test_detect_naver(self):
        urls = [
            "https://shopping.naver.com/product/123",
            "https://smartstore.naver.com/store/products/456",
            "https://brand.naver.com/brand/products/789"
        ]
        for url in urls:
            assert detect_platform(url) == Platform.NAVER
    
    def test_detect_amazon(self):
        urls = [
            "https://www.amazon.com/dp/B08N5WRWNW",
            "https://www.amazon.co.jp/dp/B123456",
            "https://amzn.to/abc123"
        ]
        for url in urls:
            assert detect_platform(url) == Platform.AMAZON
    
    def test_detect_unknown(self):
        urls = [
            "https://www.google.com",
            "https://example.com/product",
            "https://11st.co.kr/products/123"
        ]
        for url in urls:
            assert detect_platform(url) == Platform.UNKNOWN


class TestScraperFactory:
    """Test scraper factory."""
    
    def test_get_coupang_scraper(self):
        scraper = get_scraper("https://www.coupang.com/vp/products/123")
        assert scraper is not None
        assert scraper.PLATFORM_NAME == "coupang"
    
    def test_get_naver_scraper(self):
        scraper = get_scraper("https://smartstore.naver.com/store/products/123")
        assert scraper is not None
        assert scraper.PLATFORM_NAME == "naver"
    
    def test_get_amazon_scraper(self):
        scraper = get_scraper("https://www.amazon.com/dp/B123")
        assert scraper is not None
        assert scraper.PLATFORM_NAME == "amazon"
    
    def test_unknown_url_returns_none(self):
        scraper = get_scraper("https://www.google.com")
        assert scraper is None


class TestScrapedProduct:
    """Test ScrapedProduct dataclass."""
    
    def test_is_valid_with_price(self):
        product = ScrapedProduct(
            url="https://example.com",
            name="Test Product",
            price=10000
        )
        assert product.is_valid is True
    
    def test_is_invalid_without_price(self):
        product = ScrapedProduct(
            url="https://example.com",
            name="Test Product"
        )
        assert product.is_valid is False
    
    def test_is_invalid_with_error(self):
        product = ScrapedProduct(
            url="https://example.com",
            price=10000,
            error="Some error"
        )
        assert product.is_valid is False
    
    def test_discount_percent(self):
        product = ScrapedProduct(
            url="https://example.com",
            price=8000,
            original_price=10000
        )
        assert product.discount_percent == 20.0
    
    def test_no_discount(self):
        product = ScrapedProduct(
            url="https://example.com",
            price=10000
        )
        assert product.discount_percent is None
