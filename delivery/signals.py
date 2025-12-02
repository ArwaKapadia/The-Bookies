from django.db.models.signals import post_save
from django.dispatch import receiver
from store.models import Order
from .models import Delivery_Agents, Delivery_Assignments
from warehouse.models import Warehouse
from datetime import datetime, timedelta
import random


@receiver(post_save, sender=Order)
def auto_assign_delivery_agent(sender, instance, created, **kwargs):
    """
    Automatically assign an available delivery agent when a new order is created
    """
    if created and instance.status == 'PAID':
        # Get customer address from user profile
        customer_address = getattr(instance.user.profile, 'address', '') if hasattr(instance.user, 'profile') else ''
        
        # Find the nearest warehouse based on customer address
        nearest_warehouse = find_nearest_warehouse(customer_address)
        
        # Find available delivery agents from the nearest warehouse and select randomly
        available_agents = Delivery_Agents.objects.filter(
            base_warehouse=nearest_warehouse,
            availability_status='Available'
        )
        
        if available_agents.exists():
            # Randomly select one agent from available agents
            available_agent = random.choice(list(available_agents))
        else:
            available_agent = None
        
        if available_agent:
            # Calculate estimated delivery time (1-3 days from now)
            estimated_delivery = datetime.now() + timedelta(days=random.randint(1, 3))
            
            # Create delivery assignment
            assignment = Delivery_Assignments.objects.create(
                order=instance,
                agent=available_agent,
                estimated_delivery_time=estimated_delivery,
                delivery_status='Assigned'
            )
            
            # Update agent status to 'On Delivery'
            available_agent.availability_status = 'On Delivery'
            available_agent.save()
            
            print(f"Order #{instance.id} assigned to {available_agent.name}")
        else:
            print(f"No available delivery agents found for order #{instance.id}")


def find_nearest_warehouse(customer_address):
    """
    Find the nearest warehouse based on customer address
    For now, this is a simple implementation based on state matching
    """
    if not customer_address:
        # Default to first available warehouse
        return Warehouse.objects.filter(is_active=True).first()
    
    address_upper = customer_address.upper()
    
    # State-based warehouse selection
    state_warehouse_mapping = {
        'MAHARASHTRA': 'MAHARASHTRA',
        'MUMBAI': 'MAHARASHTRA',
        'GUJARAT': 'GUJARAT',
        'PUNJAB': 'PUNJAB',
        'RAJASTHAN': 'RAJASTHAN',
    }
    
    for location_keyword, warehouse_state in state_warehouse_mapping.items():
        if location_keyword in address_upper:
            warehouse = Warehouse.objects.filter(
                state=warehouse_state,
                is_active=True
            ).first()
            if warehouse:
                return warehouse
    
    # Default to Maharashtra warehouse if no match found
    return Warehouse.objects.filter(
        state='MAHARASHTRA',
        is_active=True
    ).first() or Warehouse.objects.filter(is_active=True).first()


@receiver(post_save, sender=Delivery_Assignments)
def update_agent_status(sender, instance, created, **kwargs):
    """
    Update agent availability status based on delivery assignment status
    """
    if not created:  # Only for updates, not new assignments
        agent = instance.agent
        
        # If delivery is completed, failed, or returned, make agent available again
        if instance.delivery_status in ['Delivered', 'Failed', 'Returned']:
            agent.availability_status = 'Available'
            agent.save()
        elif instance.delivery_status in ['Assigned', 'Picked Up', 'In Transit']:
            agent.availability_status = 'On Delivery'
            agent.save()

