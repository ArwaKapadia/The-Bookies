from django.db import models
from django.contrib.auth.models import User
from datetime import timedelta, date
import uuid
from django.db.models.signals import post_save
from django.dispatch import receiver

# 👉 Helper function for dynamic return date
def default_return_date():
    return date.today() + timedelta(days=7)

# 🏷️ Category (for filtering products)
class Category(models.Model):
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name

# 🎨 Product (the digital item)
class Product(models.Model):
    PRODUCT_TYPE_CHOICES = [
        ('FREE', 'Free'),
        ('PAID', 'One-time Purchase'),
        ('SUB', 'Subscription Only'),
    ]
    title = models.CharField(max_length=200)
    author = models.CharField(max_length=200, blank=True, null=True)
    description = models.TextField()
    preview_image = models.ImageField(upload_to='previews/', blank=True, null=True)
    digital_file = models.FileField(upload_to='files/', blank=True, null=True)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True)
    price = models.DecimalField(max_digits=8, decimal_places=2, default=0.00)
    product_type = models.CharField(max_length=10, choices=PRODUCT_TYPE_CHOICES, default='PAID')
    tags = models.CharField(max_length=200, help_text="Comma-separated tags", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    wishlist_users = models.ManyToManyField(User, related_name='wishlist', blank=True)
    view_count = models.PositiveIntegerField(default=0, help_text="Number of times this product has been viewed")

    def __str__(self):
        return self.title

    def average_rating(self):
        """Calculate average rating for this product"""
        reviews = self.reviews.all()
        if reviews:
            return sum(review.rating for review in reviews) / len(reviews)
        return 0

    def total_reviews(self):
        """Get total number of reviews"""
        return self.reviews.count()

# 🛍️ Cart (temporary basket before purchase)
class Cart(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    added_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username}'s cart item: {self.product.title}"

# 💳 Order (after successful payment)
class Order(models.Model):
    ORDER_STATUS = [
        ('PENDING', 'Pending'),
        ('PAID', 'Paid'),
        ('FAILED', 'Failed'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    products = models.ManyToManyField(Product)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=10, choices=ORDER_STATUS, default='PENDING')
    created_at = models.DateTimeField(auto_now_add=True)
    payment_id = models.CharField(max_length=100, blank=True, null=True)

    def __str__(self):
        return f"Order #{self.id} by {self.user.username}"

# 🔑 License Key (generated for each digital file)
class LicenseKey(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    key = models.CharField(max_length=100, unique=True, default=uuid.uuid4)

    def __str__(self):
        return f"License for {self.product.title} - {self.key}"

# 📥 Download (tracks downloads after purchase)
class Download(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    download_time = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(blank=True, null=True)

    def __str__(self):
        return f"{self.user.username} downloaded {self.product.title}"

# ⭐ Review (user feedback)
class Review(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='reviews')
    rating = models.PositiveIntegerField(default=5)
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'product')  

    def __str__(self):
        return f"{self.user.username}'s review on {self.product.title}"

# 📝 Note (user's private notes)
class Note(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='notes')
    note = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username}'s note on {self.product.title}"

# 📚 Rental (tracks book rentals with issue/return date)
class Rental(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    book = models.ForeignKey(Product, on_delete=models.CASCADE)
    issue_date = models.DateField(auto_now_add=True)
    return_date = models.DateField()
    returned = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.user.username} rented {self.book.title}"


class Profile(models.Model):
    USER_TYPES = [
        ('ADMIN', 'Admin'),
        ('CUSTOMER', 'Customer'),
    ]
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    user_type = models.CharField(max_length=10, choices=USER_TYPES, default='CUSTOMER')
    profile_picture = models.ImageField(upload_to='profile_pics/', blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    birthdate = models.DateField(blank=True, null=True)
    phone_number = models.CharField(max_length=15, blank=True, null=True)

    def __str__(self):
        return f"{self.user.username} - {self.user_type}"
    

# --- Checkout Helpers: Address & Coupon ---

class Address(models.Model):
    """User delivery addresses with a default flag."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="addresses")
    label = models.CharField(max_length=50, blank=True, help_text="e.g., Home, Office")
    line1 = models.CharField(max_length=255)
    line2 = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=20)
    country = models.CharField(max_length=100, default="India")
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-is_default", "-created_at"]

    def __str__(self) -> str:
        label = f" ({self.label})" if self.label else ""
        return f"{self.user.username}{label} - {self.line1}, {self.city}"


class Coupon(models.Model):
    """Simple coupon model supporting percent or fixed discounts."""
    PERCENT = "PERCENT"
    FIXED = "FIXED"
    TYPES = [
        (PERCENT, "Percent %"),
        (FIXED, "Fixed Amount"),
    ]

    code = models.CharField(max_length=30, unique=True)
    type = models.CharField(max_length=10, choices=TYPES, default=PERCENT)
    value = models.DecimalField(max_digits=8, decimal_places=2, help_text="Percentage (e.g., 10) or fixed amount")
    active = models.BooleanField(default=True)
    expires_at = models.DateTimeField(blank=True, null=True)
    max_uses = models.PositiveIntegerField(default=0, help_text="0 means unlimited")
    uses = models.PositiveIntegerField(default=0)
    reason = models.TextField(blank=True, null=True, help_text="Reason/criteria for using this coupon (admin note)")
    recurring_yearly = models.BooleanField(default=False, help_text="If true, coupon is valid every year on the Expires At month/day")

    def is_valid(self) -> bool:
        from django.utils import timezone
        if not self.active:
            return False
        # Expiry handling with optional yearly recurrence
        if self.expires_at:
            if self.recurring_yearly:
                now = timezone.now()
                # Valid only on the same month/day as expires_at
                if not (self.expires_at.month == now.month and self.expires_at.day == now.day):
                    return False
            else:
                if self.expires_at < timezone.now():
                    return False
        if self.max_uses and self.uses >= self.max_uses:
            return False
        return True

    def apply(self, subtotal: float) -> float:
        """Return discount amount for a given subtotal."""
        if not self.is_valid():
            return 0.0
        if self.type == self.PERCENT:
            return round(float(subtotal) * float(self.value) / 100.0, 2)
        return float(self.value)

    def __str__(self) -> str:
        return f"{self.code} ({self.type} {self.value})"

# --- Returns & Notifications ---

class ReturnRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"
        CANCELLED = "CANCELLED", "Cancelled"

    class Reason(models.TextChoices):
        WRONG_ITEM = "WRONG_ITEM", "Wrong item received"
        DAMAGED = "DAMAGED", "Damaged item received (e.g., torn pages, broken spine, dented cover)"
        DEFECTIVE = "DEFECTIVE", "Defective product (e.g., misprinted pages, missing content)"
        MISSING = "MISSING", "Item missing from package"
        CANCELLED_BEFORE_DISPATCH = "CANCELLED_BEFORE_DISPATCH", "Order cancelled before dispatch"
        REJECTED_AT_DELIVERY = "REJECTED_AT_DELIVERY", "Order rejected at delivery"
        OUT_OF_STOCK_AFTER_CONFIRM = "OUT_OF_STOCK_AFTER_CONFIRM", "Product out of stock after order confirmation"
        SHIPMENT_LOST = "SHIPMENT_LOST", "Shipment lost in transit"
        DIFFERENT_ITEM = "DIFFERENT_ITEM", "Received a different item than ordered"
        OTHER = "OTHER", "Other"

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="return_requests")
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="return_requests")
    reason = models.CharField(max_length=64, choices=Reason.choices)
    other_reason_text = models.TextField(blank=True, null=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    assigned_agent_name = models.CharField(max_length=200, blank=True, null=True)
    assigned_agent_phone = models.CharField(max_length=20, blank=True, null=True)
    pickup_eta = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"Return {self.id} - Order #{self.order_id} - {self.status}"


class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="notifications")
    title = models.CharField(max_length=200)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Notification to {self.user.username}: {self.title}"

# --- Replacements ---

class ReplacementRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        PICKUP_ASSIGNED = "PICKUP_ASSIGNED", "Pickup Assigned"
        PICKED_UP = "PICKED_UP", "Picked Up"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="replacement_requests")
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="replacement_requests")
    reason = models.TextField(help_text="Reason for replacement")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    assigned_agent_name = models.CharField(max_length=200, blank=True, null=True)
    assigned_agent_phone = models.CharField(max_length=20, blank=True, null=True)
    pickup_eta = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"Replacement {self.id} - Order #{self.order_id} - {self.status}"