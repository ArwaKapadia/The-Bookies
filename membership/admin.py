from django.contrib import admin
from .models import MembershipPlan, UserMembership

@admin.register(MembershipPlan)
class MembershipPlanAdmin(admin.ModelAdmin):
    list_display = ("name", "key", "monthly_price", "yearly_price", "active", "sort_order")
    list_filter = ("active",)
    search_fields = ("name", "key")
    ordering = ("sort_order", "name")

@admin.register(UserMembership)
class UserMembershipAdmin(admin.ModelAdmin):
    list_display = ("user", "plan", "billing_period", "status", "start_date", "end_date")
    list_filter = ("billing_period", "status")
    search_fields = ("user__username", "user__email", "plan__name")
    autocomplete_fields = ("user", "plan")
