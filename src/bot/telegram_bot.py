"""Main Telegram bot class with scheduler."""
import asyncio
import logging
from datetime import datetime
from typing import Optional

from telegram import Bot
from telegram.ext import Application, ApplicationBuilder
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from ..config import settings
from ..database import get_db
from ..scrapers import get_scraper
from ..utils.formatter import format_price_change
from .handlers import setup_handlers

logger = logging.getLogger(__name__)


class PriceMonitorBot:
    """Price monitoring Telegram bot."""
    
    def __init__(self, token: str = None):
        self.token = token or settings.telegram_bot_token
        self.app: Optional[Application] = None
        self.scheduler: Optional[AsyncIOScheduler] = None
        self._running = False
    
    async def initialize(self):
        """Initialize bot and scheduler."""
        if not self.token:
            raise ValueError("Telegram bot token is required. Set TELEGRAM_BOT_TOKEN in .env")
        
        # Build application
        self.app = (
            ApplicationBuilder()
            .token(self.token)
            .build()
        )
        
        # Setup handlers
        setup_handlers(self.app)
        
        # Initialize database
        await get_db()
        
        # Setup scheduler
        self.scheduler = AsyncIOScheduler()
        self.scheduler.add_job(
            self._check_all_prices,
            trigger=IntervalTrigger(seconds=settings.check_interval),
            id="price_check",
            name="Check all product prices",
            replace_existing=True
        )
        
        logger.info("Bot initialized successfully")
    
    async def start(self):
        """Start bot and scheduler."""
        if not self.app:
            await self.initialize()
        
        self._running = True
        
        # Start scheduler
        if self.scheduler and not self.scheduler.running:
            self.scheduler.start()
            logger.info(f"Scheduler started (interval: {settings.check_interval}s)")
        
        # Start polling
        logger.info("Starting Telegram bot...")
        await self.app.initialize()
        await self.app.start()
        await self.app.updater.start_polling(drop_pending_updates=True)
        
        # Keep running
        while self._running:
            await asyncio.sleep(1)
    
    async def stop(self):
        """Stop bot and scheduler."""
        self._running = False
        
        if self.scheduler and self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("Scheduler stopped")
        
        if self.app:
            await self.app.updater.stop()
            await self.app.stop()
            await self.app.shutdown()
            logger.info("Bot stopped")
    
    async def _check_all_prices(self):
        """Check prices for all active products."""
        logger.info("Starting scheduled price check...")
        
        try:
            db = await get_db()
            products = await db.get_all_active_products()
            
            logger.info(f"Checking {len(products)} products")
            
            for product in products:
                try:
                    await self._check_product_price(product)
                    await asyncio.sleep(2)  # Rate limiting
                except Exception as e:
                    logger.error(f"Error checking product {product.id}: {e}")
            
            logger.info("Price check completed")
            
        except Exception as e:
            logger.error(f"Error in price check job: {e}")
    
    async def _check_product_price(self, product):
        """Check price for a single product and send notifications."""
        scraper = get_scraper(product.url)
        if not scraper:
            logger.warning(f"No scraper for product {product.id}")
            return
        
        result = await scraper.scrape(product.url)
        
        if not result.is_valid:
            logger.warning(f"Failed to scrape product {product.id}: {result.error}")
            return
        
        db = await get_db()
        old_price = product.current_price
        
        change_info = await db.update_product_price(
            product_id=product.id,
            price=result.price,
            name=result.name
        )
        
        if not change_info:
            return
        
        # Check if we should notify
        should_notify = False
        
        # Price dropped
        if change_info.get("dropped") and old_price:
            drop_percent = (old_price - result.price) / old_price * 100
            if drop_percent >= 5:  # Notify on 5%+ drops
                should_notify = True
                logger.info(f"Product {product.id} price dropped {drop_percent:.1f}%")
        
        # Target reached
        if change_info.get("target_reached"):
            should_notify = True
            logger.info(f"Product {product.id} reached target price")
        
        # Send notification
        if should_notify and self.app:
            await self._send_price_alert(product, old_price, result.price, change_info)
    
    async def _send_price_alert(self, product, old_price: float, new_price: float, change_info: dict):
        """Send price alert to user."""
        try:
            db = await get_db()
            result = await db.get_product_with_user(product.id)
            
            if not result:
                return
            
            product, user = result
            
            message = format_price_change(
                product=product,
                old_price=old_price,
                new_price=new_price,
                target_reached=change_info.get("target_reached", False)
            )
            
            await self.app.bot.send_message(
                chat_id=user.telegram_id,
                text=message,
                parse_mode="Markdown",
                disable_web_page_preview=True
            )
            
            logger.info(f"Sent price alert to user {user.telegram_id}")
            
        except Exception as e:
            logger.error(f"Failed to send alert: {e}")


async def run_bot():
    """Run the bot (convenience function)."""
    bot = PriceMonitorBot()
    
    try:
        await bot.start()
    except KeyboardInterrupt:
        pass
    finally:
        await bot.stop()
