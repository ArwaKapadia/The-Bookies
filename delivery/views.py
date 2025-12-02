from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from .models import Delivery_Agents, Delivery_Assignments
from store.models import Order
import json


@login_required
def delivery_agents_list(request):
    """
    View to list all delivery agents and their availability status
    """
    agents = Delivery_Agents.objects.select_related('base_warehouse').all()
    
    context = {
        'agents': agents,
        'title': 'Delivery Agents'
    }
    return render(request, 'delivery/agents_list.html', context)


@login_required
def delivery_assignments_list(request):
    """
    View to list all delivery assignments
    """
    assignments = Delivery_Assignments.objects.select_related(
        'order', 'agent', 'agent__base_warehouse', 'order__user'
    ).all()
    
    context = {
        'assignments': assignments,
        'title': 'Delivery Assignments'
    }
    return render(request, 'delivery/assignments_list.html', context)


@login_required
def delivery_assignment_detail(request, assignment_id):
    """
    View to show detailed information about a specific delivery assignment
    """
    assignment = get_object_or_404(
        Delivery_Assignments.objects.select_related(
            'order', 'agent', 'agent__base_warehouse', 'order__user'
        ),
        id=assignment_id
    )
    
    context = {
        'assignment': assignment,
        'title': f'Delivery Assignment #{assignment.id}'
    }
    return render(request, 'delivery/assignment_detail.html', context)


@login_required
@require_http_methods(["POST"])
def update_delivery_status(request, assignment_id):
    """
    AJAX view to update delivery status
    """
    assignment = get_object_or_404(Delivery_Assignments, id=assignment_id)
    
    try:
        data = json.loads(request.body)
        new_status = data.get('status')
        
        if new_status in dict(Delivery_Assignments.DELIVERY_STATUS_CHOICES):
            assignment.delivery_status = new_status
            assignment.save()
            
            return JsonResponse({
                'success': True,
                'message': f'Delivery status updated to {new_status}',
                'new_status': new_status
            })
        else:
            return JsonResponse({
                'success': False,
                'message': 'Invalid status'
            })
            
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        })


@login_required
def my_deliveries(request):
    """
    View for customers to see their delivery assignments
    """
    assignments = Delivery_Assignments.objects.filter(
        order__user=request.user
    ).select_related('order', 'agent', 'agent__base_warehouse').order_by('-assigned_at')
    
    context = {
        'assignments': assignments,
        'title': 'My Deliveries'
    }
    return render(request, 'delivery/my_deliveries.html', context)


def track_delivery(request, assignment_id):
    """
    Public view to track delivery status (no login required)
    """
    assignment = get_object_or_404(
        Delivery_Assignments.objects.select_related(
            'order', 'agent', 'agent__base_warehouse'
        ),
        id=assignment_id
    )
    
    context = {
        'assignment': assignment,
        'title': f'Track Delivery #{assignment.id}'
    }
    return render(request, 'delivery/track_delivery.html', context)