"""Telegram bot command handlers."""
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler, 
    MessageHandler, filters, ContextTypes
)

from ..database import get_db, Product
from ..database.models import Platform
from ..scrapers import get_scraper, detect_platform
from ..utils.formatter import (
    format_product_message, format_product_list, format_price
)
from ..utils.chart import create_price_chart

logger = logging.getLogger(__name__)


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command."""
    db = await get_db()
    user = await db.get_or_create_user(
        telegram_id=update.effective_user.id,
        username=update.effective_user.username,
        first_name=update.effective_user.first_name
    )
    
    welcome_msg = f"""
👋 안녕하세요, **{user.first_name or '사용자'}**님!

🛒 **가격 모니터링 봇**에 오신 것을 환영합니다!

쿠팡, 네이버쇼핑, 아마존의 상품 가격을 추적하고
가격이 떨어지면 즉시 알려드립니다.

📌 **명령어 안내**
• `/add <URL>` - 상품 추가
• `/list` - 내 상품 목록
• `/check <ID>` - 가격 즉시 확인
• `/target <ID> <가격>` - 목표가 설정
• `/chart <ID>` - 가격 변동 차트
• `/delete <ID>` - 상품 삭제
• `/help` - 도움말

지원 쇼핑몰: 🚀 쿠팡 | 🟢 네이버 | 📦 아마존
    """
    await update.message.reply_text(welcome_msg, parse_mode="Markdown")


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /help command."""
    help_msg = """
📖 **도움말**

**상품 추가**
`/add https://www.coupang.com/...`
상품 URL을 입력하면 자동으로 가격 추적을 시작합니다.

**목표 가격 설정**
`/target 1 50000`
상품 ID 1번의 목표가를 50,000원으로 설정합니다.
가격이 목표 이하로 떨어지면 알림을 보내드립니다.

**가격 차트**
`/chart 1`
상품 ID 1번의 가격 변동 그래프를 보여줍니다.

**수동 가격 확인**
`/check 1`
상품 ID 1번의 현재 가격을 즉시 확인합니다.

**지원 쇼핑몰**
• 🚀 쿠팡 (coupang.com)
• 🟢 네이버 쇼핑/스마트스토어
• 📦 아마존 (amazon.com, .co.jp 등)

⏰ 가격은 **1시간마다** 자동으로 확인됩니다.
    """
    await update.message.reply_text(help_msg, parse_mode="Markdown")


async def cmd_add(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /add command - add product to track."""
    if not context.args:
        await update.message.reply_text(
            "❌ 사용법: `/add <상품 URL>`\n\n예: `/add https://www.coupang.com/vp/products/12345`",
            parse_mode="Markdown"
        )
        return
    
    url = context.args[0]
    
    # Detect platform
    platform = detect_platform(url)
    if platform == Platform.UNKNOWN:
        await update.message.reply_text(
            "❌ 지원하지 않는 쇼핑몰입니다.\n\n지원: 쿠팡, 네이버쇼핑, 아마존"
        )
        return
    
    # Get scraper
    scraper = get_scraper(url)
    if not scraper:
        await update.message.reply_text("❌ 스크래퍼를 찾을 수 없습니다.")
        return
    
    # Send "working" message
    msg = await update.message.reply_text("🔍 상품 정보를 가져오는 중...")
    
    try:
        # Scrape product
        result = await scraper.scrape(url)
        
        if not result.is_valid:
            await msg.edit_text(f"❌ 상품 정보를 가져올 수 없습니다.\n오류: {result.error or '알 수 없음'}")
            return
        
        # Get user and add product
        db = await get_db()
        user = await db.get_or_create_user(
            telegram_id=update.effective_user.id,
            username=update.effective_user.username
        )
        
        product = await db.add_product(
            user_id=user.id,
            url=url,
            platform=platform,
            name=result.name
        )
        
        # Update with scraped data
        await db.update_product_price(
            product_id=product.id,
            price=result.price,
            name=result.name,
            image_url=result.image_url
        )
        
        # Refresh product
        product = await db.get_product_by_id(product.id)
        
        success_msg = f"""
✅ **상품 등록 완료!**

{format_product_message(product)}

💡 `/target {product.id} <가격>` 으로 목표가를 설정하세요!
        """
        await msg.edit_text(success_msg, parse_mode="Markdown", disable_web_page_preview=True)
        
    except Exception as e:
        logger.error(f"Error adding product: {e}")
        await msg.edit_text(f"❌ 오류가 발생했습니다: {str(e)}")


async def cmd_list(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /list command - show user's products."""
    db = await get_db()
    products = await db.get_user_products(update.effective_user.id)
    
    message = format_product_list(products)
    await update.message.reply_text(message, parse_mode="Markdown")


async def cmd_check(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /check command - check price now."""
    if not context.args:
        await update.message.reply_text("❌ 사용법: `/check <상품 ID>`", parse_mode="Markdown")
        return
    
    try:
        product_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text("❌ 올바른 상품 ID를 입력하세요.")
        return
    
    db = await get_db()
    product = await db.get_product_by_id(product_id)
    
    if not product:
        await update.message.reply_text("❌ 상품을 찾을 수 없습니다.")
        return
    
    msg = await update.message.reply_text("🔍 가격 확인 중...")
    
    try:
        scraper = get_scraper(product.url)
        if not scraper:
            await msg.edit_text("❌ 스크래퍼를 찾을 수 없습니다.")
            return
        
        result = await scraper.scrape(product.url)
        
        if not result.is_valid:
            await msg.edit_text(f"❌ 가격을 가져올 수 없습니다.\n오류: {result.error}")
            return
        
        old_price = product.current_price
        change_info = await db.update_product_price(
            product_id=product.id,
            price=result.price,
            name=result.name
        )
        
        product = await db.get_product_by_id(product.id)
        
        # Format response
        lines = [format_product_message(product)]
        
        if old_price and old_price != result.price:
            change = result.price - old_price
            emoji = "📉" if change < 0 else "📈"
            lines.append(f"\n{emoji} 변동: {format_price(abs(change))} ({'하락' if change < 0 else '상승'})")
        
        await msg.edit_text("\n".join(lines), parse_mode="Markdown", disable_web_page_preview=True)
        
    except Exception as e:
        logger.error(f"Error checking product: {e}")
        await msg.edit_text(f"❌ 오류: {str(e)}")


async def cmd_target(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /target command - set target price."""
    if len(context.args) < 2:
        await update.message.reply_text(
            "❌ 사용법: `/target <상품 ID> <목표가>`\n\n예: `/target 1 50000`",
            parse_mode="Markdown"
        )
        return
    
    try:
        product_id = int(context.args[0])
        target_price = float(context.args[1].replace(",", ""))
    except ValueError:
        await update.message.reply_text("❌ 올바른 값을 입력하세요.")
        return
    
    db = await get_db()
    product = await db.set_target_price(product_id, target_price)
    
    if not product:
        await update.message.reply_text("❌ 상품을 찾을 수 없습니다.")
        return
    
    await update.message.reply_text(
        f"✅ 목표가 설정 완료!\n\n"
        f"🎯 **{product.name or '상품'}**\n"
        f"목표가: {format_price(target_price)}\n"
        f"현재가: {format_price(product.current_price) if product.current_price else '정보 없음'}\n\n"
        f"가격이 목표 이하로 떨어지면 알려드릴게요!",
        parse_mode="Markdown"
    )


async def cmd_chart(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /chart command - show price history chart."""
    if not context.args:
        await update.message.reply_text("❌ 사용법: `/chart <상품 ID>`", parse_mode="Markdown")
        return
    
    try:
        product_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text("❌ 올바른 상품 ID를 입력하세요.")
        return
    
    db = await get_db()
    product = await db.get_product_by_id(product_id)
    
    if not product:
        await update.message.reply_text("❌ 상품을 찾을 수 없습니다.")
        return
    
    history = await db.get_price_history(product_id)
    
    if len(history) < 2:
        await update.message.reply_text("📊 가격 기록이 충분하지 않습니다.\n최소 2개 이상의 기록이 필요합니다.")
        return
    
    msg = await update.message.reply_text("📊 차트 생성 중...")
    
    try:
        prices = [(h.recorded_at, h.price) for h in history]
        chart_bytes = create_price_chart(
            prices=prices,
            product_name=product.name or "Product",
            target_price=product.target_price
        )
        
        if chart_bytes:
            await update.message.reply_photo(
                photo=chart_bytes,
                caption=f"📊 **{product.name or '상품'}** 가격 변동\n\n"
                       f"현재가: {format_price(product.current_price) if product.current_price else 'N/A'}\n"
                       f"최저가: {format_price(product.lowest_price) if product.lowest_price else 'N/A'}\n"
                       f"최고가: {format_price(product.highest_price) if product.highest_price else 'N/A'}",
                parse_mode="Markdown"
            )
            await msg.delete()
        else:
            await msg.edit_text("❌ 차트를 생성할 수 없습니다.")
            
    except Exception as e:
        logger.error(f"Error creating chart: {e}")
        await msg.edit_text(f"❌ 차트 생성 오류: {str(e)}")


async def cmd_delete(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /delete command - remove product."""
    if not context.args:
        await update.message.reply_text("❌ 사용법: `/delete <상품 ID>`", parse_mode="Markdown")
        return
    
    try:
        product_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text("❌ 올바른 상품 ID를 입력하세요.")
        return
    
    db = await get_db()
    product = await db.get_product_by_id(product_id)
    
    if not product:
        await update.message.reply_text("❌ 상품을 찾을 수 없습니다.")
        return
    
    # Create confirmation buttons
    keyboard = [
        [
            InlineKeyboardButton("✅ 삭제", callback_data=f"delete_confirm_{product_id}"),
            InlineKeyboardButton("❌ 취소", callback_data="delete_cancel")
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        f"🗑️ 정말 삭제하시겠습니까?\n\n**{product.name or '상품'}**",
        reply_markup=reply_markup,
        parse_mode="Markdown"
    )


async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle callback queries from inline buttons."""
    query = update.callback_query
    await query.answer()
    
    if query.data.startswith("delete_confirm_"):
        product_id = int(query.data.split("_")[2])
        db = await get_db()
        success = await db.delete_product(product_id)
        
        if success:
            await query.edit_message_text("✅ 상품이 삭제되었습니다.")
        else:
            await query.edit_message_text("❌ 삭제에 실패했습니다.")
    
    elif query.data == "delete_cancel":
        await query.edit_message_text("취소되었습니다.")


async def handle_url_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle messages containing URLs - auto-add products."""
    text = update.message.text
    
    # Check if it looks like a shopping URL
    shopping_domains = ["coupang.com", "naver.com", "amazon."]
    
    if any(domain in text.lower() for domain in shopping_domains):
        # Extract URL
        import re
        urls = re.findall(r'https?://[^\s]+', text)
        
        if urls:
            # Pretend it was an /add command
            context.args = [urls[0]]
            await cmd_add(update, context)


def setup_handlers(app: Application):
    """Setup all command handlers."""
    # Commands
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("add", cmd_add))
    app.add_handler(CommandHandler("list", cmd_list))
    app.add_handler(CommandHandler("check", cmd_check))
    app.add_handler(CommandHandler("target", cmd_target))
    app.add_handler(CommandHandler("chart", cmd_chart))
    app.add_handler(CommandHandler("delete", cmd_delete))
    
    # Callbacks
    app.add_handler(CallbackQueryHandler(callback_handler))
    
    # URL detection (lower priority)
    app.add_handler(MessageHandler(
        filters.TEXT & ~filters.COMMAND & filters.Regex(r'https?://'),
        handle_url_message
    ))
