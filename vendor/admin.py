from django.contrib import admin
from .models import VendorStore, Vendor, VendorProduct, Brand

@admin.register(VendorStore)
class VendorStoreAdmin(admin.ModelAdmin):
    list_display = ['name', 'address', 'contact_phone', 'created_at']
    search_fields = ['name', 'address']
    readonly_fields = ['created_at', 'updated_at']

@admin.register(Vendor)
class VendorAdmin(admin.ModelAdmin):
    list_display = ['name', 'contact_no', 'gst_no', 'state', 'is_active', 'created_at']
    list_filter = ['state', 'is_active', 'created_at']
    search_fields = ['name', 'contact_no', 'gst_no', 'address']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'contact_no', 'email')
        }),
        ('Business Details', {
            'fields': ('gst_no', 'address', 'state')
        }),
        ('Status', {
            'fields': ('is_active',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

@admin.register(VendorProduct)
class VendorProductAdmin(admin.ModelAdmin):
    list_display = ['vendor', 'product', 'is_available', 'created_at']
    list_filter = ['vendor', 'is_available', 'created_at']
    search_fields = ['vendor__name', 'product__title']
    readonly_fields = ['created_at', 'updated_at']

@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ['name', 'created_at']
    search_fields = ['name', 'description']
    readonly_fields = ['created_at']
