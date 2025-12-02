from django.db import models
from store.models import Product
from django.contrib.auth.models import User

class VendorStore(models.Model):
    """Main vendor store information"""
    name = models.CharField(max_length=200, default="The Bookies")
    address = models.TextField()
    contact_email = models.EmailField(blank=True, null=True)
    contact_phone = models.CharField(max_length=15, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} - {self.address}"

class Vendor(models.Model):
    """Individual vendor information"""
    STATE_CHOICES = [
        ('MAHARASHTRA', 'Maharashtra'),
        ('GUJARAT', 'Gujarat'),
        ('PUNJAB', 'Punjab'),
        ('RAJASTHAN', 'Rajasthan'),
    ]
    
    name = models.CharField(max_length=200)
    contact_no = models.CharField(max_length=15)
    gst_no = models.CharField(max_length=20, unique=True)
    address = models.TextField()
    state = models.CharField(max_length=20, choices=STATE_CHOICES)
    email = models.EmailField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} - {self.state}"

    class Meta:
        ordering = ['name']

class VendorProduct(models.Model):
    """Products that vendors can supply"""
    vendor = models.ForeignKey(Vendor, on_delete=models.CASCADE, related_name='products')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='vendors')
    is_available = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.vendor.name} - {self.product.title}"

    class Meta:
        unique_together = ('vendor', 'product')
        ordering = ['vendor__name', 'product__title']

class Brand(models.Model):
    """Brand information for products"""
    name = models.CharField(max_length=200, default="The Bookies")
    description = models.TextField(blank=True, null=True)
    logo = models.ImageField(upload_to='brand_logos/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name
