from django.urls import path
from . import views

app_name = 'delivery'

urlpatterns = [
    # Admin/Staff views
    path('agents/', views.delivery_agents_list, name='agents_list'),
    path('assignments/', views.delivery_assignments_list, name='assignments_list'),
    path('assignment/<int:assignment_id>/', views.delivery_assignment_detail, name='assignment_detail'),
    path('assignment/<int:assignment_id>/update-status/', views.update_delivery_status, name='update_status'),
    
    # Customer views
    path('my-deliveries/', views.my_deliveries, name='my_deliveries'),
    path('track/<int:assignment_id>/', views.track_delivery, name='track_delivery'),
]

