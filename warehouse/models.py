from django.db import models
from store.models import Product

class Warehouse(models.Model):
    STATE_CHOICES = [
        ('MAHARASHTRA', 'Maharashtra'),
        ('PUNJAB', 'Punjab'),
        ('GUJARAT', 'Gujarat'),
        ('RAJASTHAN', 'Rajasthan'),
    ]

    name = models.CharField(max_length=200)
    address = models.TextField()
    state = models.CharField(max_length=20, choices=STATE_CHOICES)
    contact_email = models.EmailField(blank=True, null=True)
    contact_phone = models.CharField(max_length=15, blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} - {self.state}"

    class Meta:
        ordering = ['name']

class StorageLocation(models.Model):
    ZONE_CHOICES = [
        ('A', 'Zone A'),
        ('B', 'Zone B'),
        ('C', 'Zone C'),
        ('D', 'Zone D'),
    ]

    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE, related_name='storage_locations')
    zone_code = models.CharField(max_length=1, choices=ZONE_CHOICES)
    shelf_number = models.CharField(max_length=10)
    bin_number = models.CharField(max_length=10)
    description = models.TextField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.warehouse.name} - Zone {self.zone_code}, Shelf {self.shelf_number}, Bin {self.bin_number}"

    class Meta:
        unique_together = ('warehouse', 'zone_code', 'shelf_number', 'bin_number')
        ordering = ['warehouse__name', 'zone_code', 'shelf_number', 'bin_number']

class WarehouseInventory(models.Model):
    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE, related_name='inventory')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='warehouse_inventory')
    storage_location = models.ForeignKey(StorageLocation, on_delete=models.CASCADE, related_name='inventory_items')
    quantity = models.PositiveIntegerField(default=500)
    sku = models.CharField(max_length=50, unique=True, blank=True, null=True)
    reorder_level = models.PositiveIntegerField(default=50)
    last_updated = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.warehouse.name} - {self.product.title} (Qty: {self.quantity})"

    def save(self, *args, **kwargs):
        # Generate SKU if not provided
        if not self.sku:
            self.sku = f"WH-{self.warehouse.id:03d}-{self.product.id:05d}-{self.storage_location.zone_code}{self.storage_location.shelf_number}{self.storage_location.bin_number}"
        super().save(*args, **kwargs)

    class Meta:
        unique_together = ('warehouse', 'product', 'storage_location')
        ordering = ['warehouse__name', 'product__title']
