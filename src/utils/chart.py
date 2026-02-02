"""Price chart generation."""
import io
from datetime import datetime
from typing import Optional
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.figure import Figure

# Use Agg backend for non-GUI environments
plt.switch_backend('Agg')

# Korean font support (if available)
try:
    plt.rcParams['font.family'] = ['Malgun Gothic', 'DejaVu Sans', 'sans-serif']
except:
    pass
plt.rcParams['axes.unicode_minus'] = False


def create_price_chart(
    prices: list[tuple[datetime, float]],
    product_name: str = "Product",
    target_price: Optional[float] = None,
    currency: str = "KRW"
) -> Optional[bytes]:
    """
    Create price history chart.
    
    Args:
        prices: List of (datetime, price) tuples
        product_name: Product name for title
        target_price: Optional target price line
        currency: Currency for labels
        
    Returns:
        PNG image bytes or None if not enough data
    """
    if len(prices) < 2:
        return None
    
    dates = [p[0] for p in prices]
    values = [p[1] for p in prices]
    
    # Create figure
    fig, ax = plt.subplots(figsize=(10, 5), dpi=100)
    
    # Style
    fig.patch.set_facecolor('#1a1a2e')
    ax.set_facecolor('#16213e')
    
    # Plot price line
    ax.plot(dates, values, color='#00d4ff', linewidth=2, marker='o', markersize=4, label='Price')
    ax.fill_between(dates, values, alpha=0.3, color='#00d4ff')
    
    # Target price line
    if target_price:
        ax.axhline(y=target_price, color='#ff6b6b', linestyle='--', linewidth=1.5, label=f'Target: {target_price:,.0f}')
    
    # Min/Max markers
    min_idx = values.index(min(values))
    max_idx = values.index(max(values))
    
    ax.scatter([dates[min_idx]], [values[min_idx]], color='#4ecdc4', s=100, zorder=5, label=f'Min: {min(values):,.0f}')
    ax.scatter([dates[max_idx]], [values[max_idx]], color='#ff6b6b', s=100, zorder=5, label=f'Max: {max(values):,.0f}')
    
    # Labels and title
    currency_symbol = {"KRW": "₩", "USD": "$", "JPY": "¥", "EUR": "€"}.get(currency, "")
    
    title = product_name if len(product_name) <= 40 else product_name[:37] + "..."
    ax.set_title(f'📊 {title}', color='white', fontsize=12, fontweight='bold', pad=15)
    ax.set_xlabel('Date', color='#888')
    ax.set_ylabel(f'Price ({currency_symbol})', color='#888')
    
    # Format x-axis
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%m/%d'))
    ax.xaxis.set_major_locator(mdates.AutoDateLocator())
    plt.xticks(rotation=45)
    
    # Format y-axis with thousands separator
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'{x:,.0f}'))
    
    # Grid
    ax.grid(True, alpha=0.2, color='white')
    ax.tick_params(colors='#888')
    
    # Legend
    ax.legend(loc='upper left', facecolor='#1a1a2e', edgecolor='none', labelcolor='white')
    
    # Spine colors
    for spine in ax.spines.values():
        spine.set_color('#333')
    
    plt.tight_layout()
    
    # Save to bytes
    buf = io.BytesIO()
    fig.savefig(buf, format='png', facecolor=fig.get_facecolor(), edgecolor='none')
    buf.seek(0)
    plt.close(fig)
    
    return buf.getvalue()
