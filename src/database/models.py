"""Database models for Price Monitor Bot."""
from datetime import datetime
from typing import Optional
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Boolean, Enum as SQLEnum
from sqlalchemy.orm import relationship, declarative_base
import enum

Base = declarative_base()


class Platform(enum.Enum):
    """Supported shopping platforms."""
    COUPANG = "coupang"
    NAVER = "naver"
    AMAZON = "amazon"
    UNKNOWN = "unknown"


class User(Base):
    """Telegram user model."""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True)
    telegram_id = Column(Integer, unique=True, nullable=False, index=True)
    username = Column(String(100), nullable=True)
    first_name = Column(String(100), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    products = relationship("Product", back_populates="user", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<User(telegram_id={self.telegram_id}, username={self.username})>"


class Product(Base):
    """Product tracking model."""
    __tablename__ = "products"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Product info
    url = Column(String(2000), nullable=False)
    platform = Column(SQLEnum(Platform), default=Platform.UNKNOWN)
    name = Column(String(500), nullable=True)
    image_url = Column(String(2000), nullable=True)
    
    # Price tracking
    current_price = Column(Float, nullable=True)
    lowest_price = Column(Float, nullable=True)
    highest_price = Column(Float, nullable=True)
    target_price = Column(Float, nullable=True)  # Alert when price drops below
    
    # Status
    is_active = Column(Boolean, default=True)
    last_checked = Column(DateTime, nullable=True)
    last_error = Column(String(500), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="products")
    price_history = relationship("PriceHistory", back_populates="product", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Product(id={self.id}, name={self.name[:30] if self.name else 'Unknown'})>"
    
    def update_price(self, new_price: float) -> dict:
        """Update price and return change info."""
        old_price = self.current_price
        price_changed = old_price is not None and old_price != new_price
        
        self.current_price = new_price
        self.last_checked = datetime.utcnow()
        
        # Update min/max
        if self.lowest_price is None or new_price < self.lowest_price:
            self.lowest_price = new_price
        if self.highest_price is None or new_price > self.highest_price:
            self.highest_price = new_price
        
        return {
            "old_price": old_price,
            "new_price": new_price,
            "changed": price_changed,
            "dropped": price_changed and new_price < old_price,
            "target_reached": self.target_price and new_price <= self.target_price
        }


class PriceHistory(Base):
    """Price history for tracking changes over time."""
    __tablename__ = "price_history"
    
    id = Column(Integer, primary_key=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    price = Column(Float, nullable=False)
    recorded_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Relationships
    product = relationship("Product", back_populates="price_history")
    
    def __repr__(self):
        return f"<PriceHistory(product_id={self.product_id}, price={self.price})>"
