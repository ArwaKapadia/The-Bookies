from django.contrib import admin
from .models import Warehouse, StorageLocation, WarehouseInventory

@admin.register(Warehouse)
class WarehouseAdmin(admin.ModelAdmin):
    list_display = ['name', 'state', 'contact_phone', 'is_active', 'created_at']
    list_filter = ['state', 'is_active', 'created_at']
    search_fields = ['name', 'address', 'contact_email', 'contact_phone']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'address', 'state')
        }),
        ('Contact Information', {
            'fields': ('contact_email', 'contact_phone')
        }),
        ('Status', {
            'fields': ('is_active',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

@admin.register(StorageLocation)
class StorageLocationAdmin(admin.ModelAdmin):
    list_display = ['warehouse', 'zone_code', 'shelf_number', 'bin_number', 'description', 'is_active']
    list_filter = ['warehouse', 'zone_code', 'is_active', 'created_at']
    search_fields = ['warehouse__name', 'description']
    readonly_fields = ['created_at']
    fieldsets = (
        ('Location Details', {
            'fields': ('warehouse', 'zone_code', 'shelf_number', 'bin_number')
        }),
        ('Description', {
            'fields': ('description',)
        }),
        ('Status', {
            'fields': ('is_active',)
        }),
        ('Timestamps', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )

@admin.register(WarehouseInventory)
class WarehouseInventoryAdmin(admin.ModelAdmin):
    list_display = ['warehouse', 'product', 'storage_location', 'quantity', 'sku', 'reorder_level', 'last_updated']
    list_filter = ['warehouse', 'storage_location__zone_code', 'last_updated', 'created_at']
    search_fields = ['warehouse__name', 'product__title', 'sku']
    readonly_fields = ['sku', 'last_updated', 'created_at']
    fieldsets = (
        ('Inventory Details', {
            'fields': ('warehouse', 'product', 'storage_location')
        }),
        ('Stock Information', {
            'fields': ('quantity', 'reorder_level', 'sku')
        }),
        ('Timestamps', {
            'fields': ('last_updated', 'created_at'),
            'classes': ('collapse',)
        }),
    )
