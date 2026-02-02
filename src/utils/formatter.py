"""Message formatting utilities."""
from typing import Optional
from ..database.models import Product, Platform


def format_price(price: float, currency: str = "KRW") -> str:
    """Format price with currency symbol."""
    if currency == "KRW":
        return f"₩{price:,.0f}"
    elif currency == "USD":
        return f"${price:,.2f}"
    elif currency == "JPY":
        return f"¥{price:,.0f}"
    elif currency == "EUR":
        return f"€{price:,.2f}"
    elif currency == "GBP":
        return f"£{price:,.2f}"
    return f"{price:,.2f} {currency}"


def get_platform_emoji(platform: Platform) -> str:
    """Get emoji for platform."""
    return {
        Platform.COUPANG: "🚀",
        Platform.NAVER: "🟢", 
        Platform.AMAZON: "📦",
        Platform.UNKNOWN: "🛒"
    }.get(platform, "🛒")


def format_product_message(product: Product, include_history: bool = False) -> str:
    """Format product information for Telegram message."""
    emoji = get_platform_emoji(product.platform)
    platform_name = product.platform.value.capitalize() if product.platform else "Unknown"
    
    lines = [
        f"{emoji} **{product.name or '상품명 없음'}**",
        f"",
        f"💰 현재가: **{format_price(product.current_price) if product.current_price else '가격 정보 없음'}**"
    ]
    
    # Target price
    if product.target_price:
        lines.append(f"🎯 목표가: {format_price(product.target_price)}")
        if product.current_price and product.target_price:
            diff = product.current_price - product.target_price
            if diff > 0:
                lines.append(f"   (목표까지 {format_price(diff)} 남음)")
            else:
                lines.append(f"   ✅ 목표 달성!")
    
    # Price range
    if product.lowest_price and product.highest_price:
        lines.append(f"📊 가격 범위: {format_price(product.lowest_price)} ~ {format_price(product.highest_price)}")
    
    # Platform and link
    lines.extend([
        f"",
        f"🏪 {platform_name}",
        f"🔗 [상품 링크]({product.url})"
    ])
    
    # ID for reference
    lines.append(f"\n📝 ID: `{product.id}`")
    
    return "\n".join(lines)


def format_price_change(
    product: Product,
    old_price: float,
    new_price: float,
    target_reached: bool = False
) -> str:
    """Format price change notification."""
    emoji = get_platform_emoji(product.platform)
    
    change = new_price - old_price
    change_percent = (change / old_price) * 100 if old_price else 0
    
    if change < 0:
        direction = "📉 가격 하락"
        change_emoji = "⬇️"
    elif change > 0:
        direction = "📈 가격 상승"
        change_emoji = "⬆️"
    else:
        direction = "➡️ 가격 유지"
        change_emoji = "="
    
    lines = [
        f"🔔 **{direction}!**",
        f"",
        f"{emoji} {product.name or '상품'}",
        f"",
        f"💰 {format_price(old_price)} → **{format_price(new_price)}**",
        f"{change_emoji} {format_price(abs(change))} ({change_percent:+.1f}%)"
    ]
    
    if target_reached:
        lines.insert(0, "🎯 **목표 가격 달성!**")
    
    if product.lowest_price == new_price:
        lines.append("🏆 **역대 최저가!**")
    
    lines.extend([
        f"",
        f"🔗 [바로가기]({product.url})"
    ])
    
    return "\n".join(lines)


def format_product_list(products: list[Product]) -> str:
    """Format list of products."""
    if not products:
        return "📭 등록된 상품이 없습니다.\n\n`/add <URL>` 명령으로 상품을 추가하세요!"
    
    lines = [f"📋 **등록된 상품 ({len(products)}개)**", ""]
    
    for i, p in enumerate(products, 1):
        emoji = get_platform_emoji(p.platform)
        name = (p.name[:25] + "...") if p.name and len(p.name) > 28 else (p.name or "상품명 없음")
        price_str = format_price(p.current_price) if p.current_price else "가격 없음"
        
        lines.append(f"{i}. {emoji} {name}")
        lines.append(f"   💰 {price_str} | ID: `{p.id}`")
        
        if p.target_price:
            lines.append(f"   🎯 목표: {format_price(p.target_price)}")
        lines.append("")
    
    return "\n".join(lines)
