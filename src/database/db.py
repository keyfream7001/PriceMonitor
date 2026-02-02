"""Database connection and management."""
import asyncio
from contextlib import asynccontextmanager
from typing import AsyncGenerator, Optional
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import select, delete
from datetime import datetime, timedelta

from .models import Base, User, Product, PriceHistory, Platform
from ..config import settings


class DatabaseManager:
    """Async database manager."""
    
    def __init__(self, database_url: str = None):
        self.database_url = database_url or settings.database_url
        self.engine = create_async_engine(
            self.database_url,
            echo=False,
            future=True
        )
        self.async_session = async_sessionmaker(
            self.engine,
            class_=AsyncSession,
            expire_on_commit=False
        )
    
    async def init_db(self):
        """Initialize database tables."""
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    
    async def close(self):
        """Close database connection."""
        await self.engine.dispose()
    
    @asynccontextmanager
    async def session(self) -> AsyncGenerator[AsyncSession, None]:
        """Get database session."""
        async with self.async_session() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise
    
    # User operations
    async def get_or_create_user(self, telegram_id: int, username: str = None, first_name: str = None) -> User:
        """Get existing user or create new one."""
        async with self.session() as session:
            result = await session.execute(
                select(User).where(User.telegram_id == telegram_id)
            )
            user = result.scalar_one_or_none()
            
            if not user:
                user = User(
                    telegram_id=telegram_id,
                    username=username,
                    first_name=first_name
                )
                session.add(user)
                await session.commit()
                await session.refresh(user)
            
            return user
    
    # Product operations
    async def add_product(self, user_id: int, url: str, platform: Platform, name: str = None) -> Product:
        """Add a new product to track."""
        async with self.session() as session:
            product = Product(
                user_id=user_id,
                url=url,
                platform=platform,
                name=name
            )
            session.add(product)
            await session.commit()
            await session.refresh(product)
            return product
    
    async def get_user_products(self, telegram_id: int) -> list[Product]:
        """Get all products for a user."""
        async with self.session() as session:
            result = await session.execute(
                select(Product)
                .join(User)
                .where(User.telegram_id == telegram_id, Product.is_active == True)
            )
            return result.scalars().all()
    
    async def get_product_by_id(self, product_id: int) -> Optional[Product]:
        """Get product by ID."""
        async with self.session() as session:
            result = await session.execute(
                select(Product).where(Product.id == product_id)
            )
            return result.scalar_one_or_none()
    
    async def get_all_active_products(self) -> list[Product]:
        """Get all active products for price checking."""
        async with self.session() as session:
            result = await session.execute(
                select(Product).where(Product.is_active == True)
            )
            return result.scalars().all()
    
    async def update_product_price(self, product_id: int, price: float, name: str = None, image_url: str = None) -> dict:
        """Update product price and record history."""
        async with self.session() as session:
            result = await session.execute(
                select(Product).where(Product.id == product_id)
            )
            product = result.scalar_one_or_none()
            
            if not product:
                return None
            
            # Update product info
            if name:
                product.name = name
            if image_url:
                product.image_url = image_url
            
            # Update price
            change_info = product.update_price(price)
            
            # Record history
            history = PriceHistory(
                product_id=product_id,
                price=price
            )
            session.add(history)
            
            await session.commit()
            
            change_info["product"] = product
            return change_info
    
    async def set_target_price(self, product_id: int, target_price: float) -> Optional[Product]:
        """Set target price for alerts."""
        async with self.session() as session:
            result = await session.execute(
                select(Product).where(Product.id == product_id)
            )
            product = result.scalar_one_or_none()
            
            if product:
                product.target_price = target_price
                await session.commit()
                await session.refresh(product)
            
            return product
    
    async def delete_product(self, product_id: int) -> bool:
        """Delete a product."""
        async with self.session() as session:
            result = await session.execute(
                delete(Product).where(Product.id == product_id)
            )
            await session.commit()
            return result.rowcount > 0
    
    async def get_price_history(self, product_id: int, days: int = 30) -> list[PriceHistory]:
        """Get price history for a product."""
        async with self.session() as session:
            since = datetime.utcnow() - timedelta(days=days)
            result = await session.execute(
                select(PriceHistory)
                .where(
                    PriceHistory.product_id == product_id,
                    PriceHistory.recorded_at >= since
                )
                .order_by(PriceHistory.recorded_at.asc())
            )
            return result.scalars().all()
    
    async def get_product_with_user(self, product_id: int) -> Optional[tuple[Product, User]]:
        """Get product with its user."""
        async with self.session() as session:
            result = await session.execute(
                select(Product, User)
                .join(User)
                .where(Product.id == product_id)
            )
            row = result.first()
            return row if row else None


# Global database instance
_db: Optional[DatabaseManager] = None


async def get_db() -> DatabaseManager:
    """Get global database instance."""
    global _db
    if _db is None:
        _db = DatabaseManager()
        await _db.init_db()
    return _db
