from .models import Vendor
from datetime import datetime, timedelta

def get_nearest_vendor(customer_address):
    """
    Get the nearest vendor based on customer address
    """
    if not customer_address:
        # Default to Maharashtra vendor if no address
        return Vendor.objects.filter(state='MAHARASHTRA', is_active=True).first()
    
    # Extract state from customer address
    customer_state = extract_state_from_address(customer_address)
    
    # Find vendor in the same state
    vendor = Vendor.objects.filter(state=customer_state, is_active=True).first()
    
    if vendor:
        return vendor
    
    # If no vendor in same state, return Maharashtra vendor as default
    return Vendor.objects.filter(state='MAHARASHTRA', is_active=True).first()

def extract_state_from_address(address):
    """
    Extract state from address string
    """
    address_upper = address.upper()
    
    if 'MAHARASHTRA' in address_upper or 'MUMBAI' in address_upper:
        return 'MAHARASHTRA'
    elif 'GUJARAT' in address_upper:
        return 'GUJARAT'
    elif 'PUNJAB' in address_upper:
        return 'PUNJAB'
    elif 'RAJASTHAN' in address_upper:
        return 'RAJASTHAN'
    else:
        return 'MAHARASHTRA'  # Default to Maharashtra

def calculate_delivery_time(vendor_state, customer_state):
    """
    Calculate delivery time based on vendor and customer states
    """
    # Base delivery times (in hours) for different state combinations
    delivery_times = {
        'MAHARASHTRA': {
            'MAHARASHTRA': 24,  # Same state - 1 day
            'GUJARAT': 48,      # Neighboring state - 2 days
            'PUNJAB': 72,       # Far state - 3 days
            'RAJASTHAN': 72,    # Far state - 3 days
        },
        'GUJARAT': {
            'MAHARASHTRA': 48,
            'GUJARAT': 24,
            'PUNJAB': 72,
            'RAJASTHAN': 48,
        },
        'PUNJAB': {
            'MAHARASHTRA': 72,
            'GUJARAT': 72,
            'PUNJAB': 24,
            'RAJASTHAN': 48,
        },
        'RAJASTHAN': {
            'MAHARASHTRA': 72,
            'GUJARAT': 48,
            'PUNJAB': 48,
            'RAJASTHAN': 24,
        }
    }
    
    # Get delivery time based on vendor and customer states
    hours = delivery_times.get(vendor_state, {}).get(customer_state, 72)  # Default 3 days
    
    # Calculate estimated delivery date
    estimated_date = datetime.now() + timedelta(hours=hours)
    return estimated_date

def get_delivery_message(vendor, products, estimated_date):
    """
    Generate user-friendly delivery message
    """
    product_names = ", ".join([product.title for product in products])
    formatted_date = estimated_date.strftime("%B %d, %Y at %I:%M %p")
    
    message = f"Your order containing '{product_names}' will be delivered on {formatted_date} by {vendor.name} (Contact: {vendor.contact_no})"
    return message
