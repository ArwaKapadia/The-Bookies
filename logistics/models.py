from django.db import models
from store.models import Order
from vendor.models import Vendor
from django.contrib.auth.models import User
from datetime import datetime, timedelta
import re

class LogisticsPartner(models.Model):
    """Logistics partner information"""
    name = models.CharField(max_length=200, default="Amazon")
    contact_email = models.EmailField(blank=True, null=True)
    contact_phone = models.CharField(max_length=15, blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

class Shipment(models.Model):
    """Shipment information for orders"""
    SHIPMENT_STATUS = [
        ('PENDING', 'Pending'),
        ('IN_TRANSIT', 'In Transit'),
        ('DELIVERED', 'Delivered'),
        ('FAILED', 'Failed'),
    ]
    
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='shipments')
    vendor = models.ForeignKey(Vendor, on_delete=models.CASCADE, related_name='shipments')
    logistics_partner = models.ForeignKey(LogisticsPartner, on_delete=models.CASCADE, related_name='shipments')
    tracking_number = models.CharField(max_length=100, blank=True, null=True)
    status = models.CharField(max_length=20, choices=SHIPMENT_STATUS, default='PENDING')
    estimated_delivery_date = models.DateTimeField()
    actual_delivery_date = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Shipment {self.id} - {self.order.user.username}"

    def calculate_estimated_delivery(self, customer_address):
        """Calculate estimated delivery time based on vendor and customer addresses"""
        # Extract state from customer address
        customer_state = self.extract_state_from_address(customer_address)
        
        # Base delivery times (in hours) for different states
        delivery_times = {
            'MAHARASHTRA': 24,  # Same state - 1 day
            'GUJARAT': 48,      # Neighboring state - 2 days
            'PUNJAB': 72,       # Far state - 3 days
            'RAJASTHAN': 72,    # Far state - 3 days
        }
        
        # Get delivery time based on customer state
        hours = delivery_times.get(customer_state, 72)  # Default 3 days
        
        # Calculate estimated delivery date
        estimated_date = datetime.now() + timedelta(hours=hours)
        return estimated_date

    def extract_state_from_address(self, address):
        """Extract state from address string"""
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

class ShipmentStatus(models.Model):
    """Real-time shipment status updates"""
    shipment = models.ForeignKey(Shipment, on_delete=models.CASCADE, related_name='status_updates')
    status = models.CharField(max_length=50)
    location = models.CharField(max_length=200, blank=True, null=True)
    description = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.shipment} - {self.status} at {self.timestamp}"

    class Meta:
        ordering = ['-timestamp']

class DeliveryEstimate(models.Model):
    """Delivery estimates for orders"""
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name='delivery_estimate')
    vendor = models.ForeignKey(Vendor, on_delete=models.CASCADE, related_name='delivery_estimates')
    estimated_delivery_date = models.DateTimeField()
    estimated_delivery_time = models.CharField(max_length=100)  # e.g., "2-3 business days"
    distance_km = models.DecimalField(max_digits=8, decimal_places=2, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Delivery Estimate for Order {self.order.id}"

    def get_formatted_delivery_date(self):
        """Get formatted delivery date string"""
        return self.estimated_delivery_date.strftime("%B %d, %Y at %I:%M %p")

    def get_delivery_message(self):
        """Get user-friendly delivery message"""
        products = ", ".join([product.title for product in self.order.products.all()])
        return f"Your order containing '{products}' will be delivered on {self.get_formatted_delivery_date()} by {self.vendor.name} (Contact: {self.vendor.contact_no})"
