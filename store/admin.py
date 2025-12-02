from django.contrib import admin
from django.utils import timezone
from .models import (
    Product, Category, Order, Cart, Review, Download, LicenseKey, Rental,
    ReturnRequest, Notification,
)
from delivery.models import Delivery_Agents

admin.site.register(Product)
admin.site.register(Category)
admin.site.register(Order)
admin.site.register(Cart)
admin.site.register(Review)
admin.site.register(Download)
admin.site.register(LicenseKey)
admin.site.register(Rental)


@admin.register(ReturnRequest)
class ReturnRequestAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'order', 'user', 'reason', 'status', 'assigned_agent_name', 'pickup_eta', 'created_at'
    ]
    list_filter = ['status', 'reason', 'created_at']
    search_fields = ['order__id', 'user__username', 'assigned_agent_name']
    actions = ['approve_selected', 'reject_selected']

    def approve_selected(self, request, queryset):
        # Assign a random available agent from user's state warehouse if possible
        from vendor.utils import extract_state_from_address
        import random
        approved = 0
        for rr in queryset.filter(status=ReturnRequest.Status.PENDING):
            # Pick an agent randomly from any warehouse; if address exists, prefer same-state warehouse
            address = getattr(rr.user.profile, 'address', '') or ''
            state = extract_state_from_address(address) if address else None
            agents_qs = Delivery_Agents.objects.filter(availability_status='Available')
            if state:
                agents_qs = agents_qs.filter(base_warehouse__state=state)
            agent = random.choice(list(agents_qs)) if agents_qs.exists() else None

            rr.status = ReturnRequest.Status.APPROVED
            if agent:
                rr.assigned_agent_name = agent.name
                rr.assigned_agent_phone = agent.phone_number
                rr.pickup_eta = timezone.now() + timezone.timedelta(days=1)
                agent.availability_status = 'On Delivery'
                agent.save()
            rr.save()

            Notification.objects.create(
                user=rr.user,
                title='Return Request Approved',
                message=(
                    f"Your return request for Order #{rr.order_id} has been approved. "
                    f"Pickup Agent: {rr.assigned_agent_name or 'TBD'} "
                    f"({rr.assigned_agent_phone or 'N/A'}). "
                    f"Estimated pickup time: {rr.pickup_eta.strftime('%b %d, %Y %I:%M %p') if rr.pickup_eta else 'TBD'}."
                ),
            )
            approved += 1
        self.message_user(request, f"Approved {approved} return request(s). Notifications sent.")
    approve_selected.short_description = "Approve selected return requests"

    def reject_selected(self, request, queryset):
        rejected = 0
        for rr in queryset.filter(status=ReturnRequest.Status.PENDING):
            rr.status = ReturnRequest.Status.REJECTED
            rr.save()
            Notification.objects.create(
                user=rr.user,
                title='Return Request Rejected',
                message=f"Your return request for Order #{rr.order_id} has been rejected.",
            )
            rejected += 1
        self.message_user(request, f"Rejected {rejected} return request(s). Notifications sent.")


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'title', 'is_read', 'created_at']
    list_filter = ['is_read', 'created_at']
    search_fields = ['user__username', 'title', 'message']