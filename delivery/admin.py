from django.contrib import admin
from .models import Delivery_Agents, Delivery_Assignments


@admin.register(Delivery_Agents)
class DeliveryAgentsAdmin(admin.ModelAdmin):
    list_display = ['name', 'phone_number', 'email', 'availability_status', 'base_warehouse', 'assigned_vehicle']
    list_filter = ['availability_status', 'base_warehouse', 'created_at']
    search_fields = ['name', 'phone_number', 'email', 'username']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Personal Information', {
            'fields': ('name', 'phone_number', 'email')
        }),
        ('Account Details', {
            'fields': ('username', 'password_hash')
        }),
        ('Work Information', {
            'fields': ('availability_status', 'assigned_vehicle', 'base_warehouse')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Delivery_Assignments)
class DeliveryAssignmentsAdmin(admin.ModelAdmin):
    list_display = ['order', 'agent', 'delivery_status', 'assigned_at', 'estimated_delivery_time']
    list_filter = ['delivery_status', 'assigned_at', 'agent__base_warehouse']
    search_fields = ['order__id', 'agent__name', 'order__user__username']
    readonly_fields = ['assigned_at']
    date_hierarchy = 'assigned_at'
    
    fieldsets = (
        ('Assignment Details', {
            'fields': ('order', 'agent', 'assigned_at')
        }),
        ('Delivery Information', {
            'fields': ('delivery_status', 'estimated_delivery_time', 'actual_delivery_time')
        }),
        ('Additional Information', {
            'fields': ('delivery_notes', 'customer_rating'),
            'classes': ('collapse',)
        }),
    )
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('order', 'agent', 'agent__base_warehouse')