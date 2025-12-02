from django.contrib import admin
from .models import LogisticsPartner, Shipment, ShipmentStatus, DeliveryEstimate

@admin.register(LogisticsPartner)
class LogisticsPartnerAdmin(admin.ModelAdmin):
    list_display = ['name', 'contact_phone', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['name', 'contact_email', 'contact_phone']
    readonly_fields = ['created_at', 'updated_at']

@admin.register(Shipment)
class ShipmentAdmin(admin.ModelAdmin):
    list_display = ['order', 'vendor', 'logistics_partner', 'status', 'estimated_delivery_date', 'created_at']
    list_filter = ['status', 'vendor', 'logistics_partner', 'created_at']
    search_fields = ['order__user__username', 'vendor__name', 'tracking_number']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = (
        ('Order Information', {
            'fields': ('order', 'vendor', 'logistics_partner')
        }),
        ('Shipment Details', {
            'fields': ('tracking_number', 'status', 'estimated_delivery_date', 'actual_delivery_date')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

@admin.register(ShipmentStatus)
class ShipmentStatusAdmin(admin.ModelAdmin):
    list_display = ['shipment', 'status', 'location', 'timestamp']
    list_filter = ['status', 'timestamp']
    search_fields = ['shipment__order__user__username', 'status', 'location']
    readonly_fields = ['timestamp']

@admin.register(DeliveryEstimate)
class DeliveryEstimateAdmin(admin.ModelAdmin):
    list_display = ['order', 'vendor', 'estimated_delivery_date', 'estimated_delivery_time', 'created_at']
    list_filter = ['vendor', 'created_at']
    search_fields = ['order__user__username', 'vendor__name']
    readonly_fields = ['created_at']
