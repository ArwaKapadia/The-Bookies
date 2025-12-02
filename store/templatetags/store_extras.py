from django import template
from decimal import Decimal, ROUND_HALF_UP

register = template.Library()

@register.filter
def get_item(dictionary, key):
    """Get item from dictionary by key"""
    return dictionary.get(key)

@register.filter
def usd_to_inr(value, rate: str = '83'):
    """Convert a USD amount (Decimal/float/str) to INR using a fixed rate (default 83 INR per USD).
    Usage: {{ amount|usd_to_inr }} or {{ amount|usd_to_inr:"83.5" }}
    Returns a string with 2 decimal places (without currency symbol).
    """
    try:
        amt = Decimal(str(value))
        inr_rate = Decimal(str(rate))
        inr = (amt * inr_rate).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        # Format with thousands separator
        return f"{inr:,.2f}"
    except Exception:
        return value
