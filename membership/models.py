from django.db import models
from django.conf import settings


class MembershipPlan(models.Model):
    key = models.SlugField(unique=True, max_length=50)
    name = models.CharField(max_length=100)
    monthly_price = models.DecimalField(max_digits=8, decimal_places=2)
    yearly_price = models.DecimalField(max_digits=8, decimal_places=2)
    features = models.TextField(help_text='One feature per line')
    active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def feature_list(self):
        return [line.strip() for line in self.features.splitlines() if line.strip()]

    def __str__(self):
        return self.name


class UserMembership(models.Model):
    PERIOD_CHOICES = (
        ('monthly', 'Monthly'),
        ('yearly', 'Yearly'),
    )

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='memberships')
    plan = models.ForeignKey(MembershipPlan, on_delete=models.PROTECT, related_name='subscriptions')
    billing_period = models.CharField(max_length=10, choices=PERIOD_CHOICES)
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, default='active')
    # Premium benefit tracking: 3 free rentals per rolling 12 months
    free_rentals_used = models.PositiveIntegerField(default=0, help_text="Number of free rentals used in the current benefit period")
    free_rentals_period_start = models.DateField(null=True, blank=True, help_text="Start date of the current free-rental benefit period")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user} → {self.plan.name} ({self.billing_period})"
