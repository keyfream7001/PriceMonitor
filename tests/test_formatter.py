"""Tests for formatters."""
import pytest
from src.utils.formatter import format_price, get_platform_emoji
from src.database.models import Platform


class TestFormatPrice:
    """Test price formatting."""
    
    def test_krw(self):
        assert format_price(50000, "KRW") == "₩50,000"
        assert format_price(1234567, "KRW") == "₩1,234,567"
    
    def test_usd(self):
        assert format_price(99.99, "USD") == "$99.99"
        assert format_price(1234.56, "USD") == "$1,234.56"
    
    def test_jpy(self):
        assert format_price(1000, "JPY") == "¥1,000"
    
    def test_eur(self):
        assert format_price(49.99, "EUR") == "€49.99"


class TestPlatformEmoji:
    """Test platform emoji."""
    
    def test_coupang(self):
        assert get_platform_emoji(Platform.COUPANG) == "🚀"
    
    def test_naver(self):
        assert get_platform_emoji(Platform.NAVER) == "🟢"
    
    def test_amazon(self):
        assert get_platform_emoji(Platform.AMAZON) == "📦"
    
    def test_unknown(self):
        assert get_platform_emoji(Platform.UNKNOWN) == "🛒"
