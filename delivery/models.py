from django.db import models
from django.contrib.auth.models import User
from django.contrib.auth.hashers import make_password
from warehouse.models import Warehouse
from store.models import Order


class Delivery_Agents(models.Model):
    AVAILABILITY_CHOICES = [
        ('Available', 'Available'),
        ('On Delivery', 'On Delivery'),
        ('Break', 'Break'),
    ]
    
    name = models.CharField(max_length=200)
    phone_number = models.CharField(max_length=15)
    email = models.EmailField()
    username = models.CharField(max_length=100, unique=True)
    password_hash = models.CharField(max_length=255)
    availability_status = models.CharField(
        max_length=15, 
        choices=AVAILABILITY_CHOICES, 
        default='Available'
    )
    assigned_vehicle = models.CharField(max_length=100, blank=True, null=True)
    base_warehouse = models.ForeignKey(
        Warehouse, 
        on_delete=models.CASCADE, 
        related_name='delivery_agents'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Delivery Agent"
        verbose_name_plural = "Delivery Agents"
    
    def __str__(self):
        return f"{self.name} - {self.base_warehouse.name}"
    
    def save(self, *args, **kwargs):
        # Hash password if it's not already hashed
        if self.password_hash and not self.password_hash.startswith('pbkdf2_'):
            self.password_hash = make_password(self.password_hash)
        super().save(*args, **kwargs)


class Delivery_Assignments(models.Model):
    DELIVERY_STATUS_CHOICES = [
        ('Assigned', 'Assigned'),
        ('Picked Up', 'Picked Up'),
        ('In Transit', 'In Transit'),
        ('Delivered', 'Delivered'),
        ('Failed', 'Failed'),
        ('Returned', 'Returned'),
    ]
    
    order = models.ForeignKey(
        Order, 
        on_delete=models.CASCADE, 
        related_name='delivery_assignments'
    )
    agent = models.ForeignKey(
        Delivery_Agents, 
        on_delete=models.CASCADE, 
        related_name='assignments'
    )
    assigned_at = models.DateTimeField(auto_now_add=True)
    delivery_status = models.CharField(
        max_length=15, 
        choices=DELIVERY_STATUS_CHOICES, 
        default='Assigned'
    )
    estimated_delivery_time = models.DateTimeField()
    actual_delivery_time = models.DateTimeField(blank=True, null=True)
    delivery_notes = models.TextField(blank=True, null=True)
    customer_rating = models.PositiveIntegerField(
        blank=True, 
        null=True,
        help_text="Customer rating from 1-5"
    )
    
    class Meta:
        verbose_name = "Delivery Assignment"
        verbose_name_plural = "Delivery Assignments"
        ordering = ['-assigned_at']
    
    def __str__(self):
        return f"Order #{self.order.id} - {self.agent.name} ({self.delivery_status})"