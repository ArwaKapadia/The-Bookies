from django.urls import path
from .views import (
    membership_list_view,
    membership_buy_view,
    paypal_return_view,
    paypal_cancel_view,
    manage_memberships_view,
    manage_free_rentals_view,
    my_membership_view,
)

app_name = 'membership'

urlpatterns = [
    path('', membership_list_view, name='list'),
    path('buy/<slug:key>/<str:period>/', membership_buy_view, name='buy'),
    path('paypal/return/', paypal_return_view, name='paypal_return'),
    path('paypal/cancel/', paypal_cancel_view, name='paypal_cancel'),
    path('manage/', manage_memberships_view, name='manage'),
    path('manage/free-rentals/', manage_free_rentals_view, name='manage_free'),
    path('my/', my_membership_view, name='my'),
]
