from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.utils import timezone
from django.urls import reverse
from decimal import Decimal
from datetime import timedelta
import requests, json
from django.conf import settings
from .models import MembershipPlan, UserMembership
from .models import MembershipPlan, UserMembership


def _seed_default_plans():
    if MembershipPlan.objects.exists():
        return
    defaults = [
        dict(
            key='basic', name='Bookies Basic',
            monthly_price=99, yearly_price=999,
            features='Entry-level access\nOccasional discounts\nStandard benefits', sort_order=1
        ),
        dict(
            key='plus', name='Bookies Plus',
            monthly_price=199, yearly_price=1999,
            features='Better discounts\nEarly access to offers\nSpecial event invites', sort_order=2
        ),
        dict(
            key='premium', name='Bookies Premium',
            monthly_price=399, yearly_price=3999,
            features='Priority delivery\nEnjoy 3 free rentals every year\nExclusive seasonal discounts\nFree delivery charge\nPriority support', sort_order=3
        ),
        dict(
            key='elite', name='Bookies Elite',
            monthly_price=699, yearly_price=6999,
            features='VIP benefits\nEarly releases of books\nFree shipping\nBonus reward points\nUnlimited rentals\nExclusive signed editions\nPriority support\n1 free book rental every 3 months', sort_order=4
        ),
    ]
    for d in defaults:
        MembershipPlan.objects.get_or_create(key=d['key'], defaults=d)


def membership_list_view(request):
    _seed_default_plans()
    plans = MembershipPlan.objects.filter(active=True).order_by('sort_order', 'monthly_price')
    return render(request, 'membership/membership_list.html', { 'plans': plans })


def membership_buy_view(request, key, period):
    plan = get_object_or_404(MembershipPlan, key=key, active=True)
    if period not in ('monthly', 'yearly'):
        messages.error(request, 'Invalid billing period.')
        return redirect('membership:list')

    if not request.user.is_authenticated:
        messages.info(request, 'Please login to purchase a membership.')
        next_url = reverse('membership:buy', args=[plan.key, period])
        return redirect(f"{reverse('login')}?next={next_url}")

    # Determine amount based on period
    amount = Decimal(plan.monthly_price if period == 'monthly' else plan.yearly_price)
    # Use same config as store: USD currency and Basic auth call
    auth = (settings.PAYPAL_CLIENT_ID, settings.PAYPAL_SECRET_KEY)
    headers = {"Content-Type": "application/json"}
    payload = {
        "intent": "CAPTURE",
        "purchase_units": [{
            "amount": {
                "currency_code": "USD",
                "value": f"{float(amount):.2f}"
            },
            "description": f"{plan.name} ({period}) membership"
        }],
        "application_context": {
            "return_url": settings.SITE_URL + "/membership/paypal/return/?plan=" + plan.key + "&period=" + period,
            "cancel_url": settings.SITE_URL + "/membership/paypal/cancel/"
        }
    }

    try:
        response = requests.post(
            "https://api-m.sandbox.paypal.com/v2/checkout/orders",
            headers=headers,
            auth=auth,
            data=json.dumps(payload)
        )
        data = response.json()
        approval_url = next(link['href'] for link in data['links'] if link['rel'] == 'approve')
        return redirect(approval_url)
    except Exception as e:
        messages.error(request, f"Payment initialization failed: {e}")
        return redirect('membership:list')


def paypal_return_view(request):
    order_id = request.GET.get('token')  # PayPal returns order ID as 'token'
    plan_key = request.GET.get('plan')
    period = request.GET.get('period')
    if not order_id or not plan_key or period not in ('monthly','yearly'):
        messages.error(request, 'Invalid PayPal return parameters.')
        return redirect('membership:list')

    plan = get_object_or_404(MembershipPlan, key=plan_key, active=True)

    # Activate membership
    today = timezone.now().date()
    end_date = today + (timedelta(days=30) if period == 'monthly' else timedelta(days=365))
    # Initialize free rental tracking if Premium
    kwargs = dict(
        user=request.user,
        plan=plan,
        billing_period=period,
        start_date=today,
        end_date=end_date,
        status='active',
    )
    if plan.key == 'premium':
        # Initialize to Jan 1 of current year
        from datetime import date as _date
        jan1 = _date(today.year, 1, 1)
        kwargs.update({
            'free_rentals_used': 0,
            'free_rentals_period_start': jan1,
        })
    UserMembership.objects.create(**kwargs)
    messages.success(request, f'Subscribed to {plan.name} ({period}).')
    return redirect('membership:list')


def paypal_cancel_view(request):
    messages.info(request, 'Payment was cancelled.')
    return redirect('membership:list')


# Note: Using the same PayPal creation pattern as store.buy_now for consistency with existing integration.

from django.contrib.auth.decorators import login_required


@login_required
def manage_memberships_view(request):
    # Admin-only guard consistent with site conventions
    profile = getattr(request.user, 'profile', None)
    if not profile or getattr(profile, 'user_type', '') != 'ADMIN':
        messages.error(request, 'Unauthorized.')
        return redirect('home')

    # Allow admin to manage free rental counters
    if request.method == 'POST':
        action = request.POST.get('action')
        sub_id = request.POST.get('sub_id')
        sub = get_object_or_404(UserMembership, id=sub_id)
        if action == 'reset_free':
            sub.free_rentals_used = 0
            # Reset to Jan 1 of current year
            from datetime import date as _date
            today = timezone.now().date()
            sub.free_rentals_period_start = _date(today.year, 1, 1)
            sub.save()
            messages.success(request, f"Reset free rentals for {sub.user} ({sub.plan.name}).")
        elif action == 'inc_free':
            sub.free_rentals_used = (sub.free_rentals_used or 0) + 1
            sub.save()
            messages.success(request, f"Incremented free rentals for {sub.user} to {sub.free_rentals_used}.")
        elif action == 'dec_free':
            sub.free_rentals_used = max(0, (sub.free_rentals_used or 0) - 1)
            sub.save()
            messages.success(request, f"Decremented free rentals for {sub.user} to {sub.free_rentals_used}.")
        else:
            messages.error(request, 'Invalid action.')
        return redirect('membership:manage')

    subs = (UserMembership.objects
            .select_related('user', 'plan')
            .order_by('-created_at'))

    return render(request, 'membership/manage_memberships.html', {
        'subs': subs,
    })


@login_required
def manage_free_rentals_view(request):
    if request.user.profile.user_type != "ADMIN":
        messages.error(request, 'Unauthorized.')
        return redirect('home')

    # Reuse same POST actions as manage_memberships_view
    if request.method == 'POST':
        action = request.POST.get('action')
        sub_id = request.POST.get('sub_id')
        sub = get_object_or_404(UserMembership, id=sub_id)
        if action == 'reset_free':
            sub.free_rentals_used = 0
            from datetime import date as _date
            today = timezone.now().date()
            plan_key = getattr(sub.plan, 'key', '').lower()
            if plan_key == 'elite':
                # Set to current quarter start
                if today.month <= 3:
                    q_start = _date(today.year, 1, 1)
                elif today.month <= 6:
                    q_start = _date(today.year, 4, 1)
                elif today.month <= 9:
                    q_start = _date(today.year, 7, 1)
                else:
                    q_start = _date(today.year, 10, 1)
                sub.free_rentals_period_start = q_start
            else:
                # Default to calendar year start (Premium)
                sub.free_rentals_period_start = _date(today.year, 1, 1)
            sub.save()
            messages.success(request, f"Reset free rentals for {sub.user} ({sub.plan.name}).")
        elif action == 'inc_free':
            sub.free_rentals_used = (sub.free_rentals_used or 0) + 1
            sub.save()
            messages.success(request, f"Incremented free rentals for {sub.user} to {sub.free_rentals_used}.")
        elif action == 'dec_free':
            sub.free_rentals_used = max(0, (sub.free_rentals_used or 0) - 1)
            sub.save()
            messages.success(request, f"Decremented free rentals for {sub.user} to {sub.free_rentals_used}.")
        else:
            messages.error(request, 'Invalid action.')
        return redirect('membership:manage_free')

    today = timezone.now().date()
    subs = (UserMembership.objects
            .select_related('user', 'plan')
            .filter(status='active', end_date__gte=today, plan__key__in=['premium', 'elite'])
            .order_by('-created_at'))

    # Ensure calendar-year reset is applied automatically
    from datetime import date as _date
    for s in subs:
        plan_key = getattr(s.plan, 'key', '').lower()
        if plan_key == 'elite':
            # Quarter start for Elite
            if today.month <= 3:
                q_start = _date(today.year, 1, 1)
            elif today.month <= 6:
                q_start = _date(today.year, 4, 1)
            elif today.month <= 9:
                q_start = _date(today.year, 7, 1)
            else:
                q_start = _date(today.year, 10, 1)
            if (not s.free_rentals_period_start) or (s.free_rentals_period_start != q_start):
                s.free_rentals_used = 0
                s.free_rentals_period_start = q_start
                s.save(update_fields=['free_rentals_used', 'free_rentals_period_start'])
        else:
            # Yearly reset for Premium
            jan1 = _date(today.year, 1, 1)
            if (not s.free_rentals_period_start) or s.free_rentals_period_start.year != today.year:
                s.free_rentals_used = 0
                s.free_rentals_period_start = jan1
                s.save(update_fields=['free_rentals_used', 'free_rentals_period_start'])

    return render(request, 'membership/manage_memberships.html', {'subs': subs, 'free_mode': True})


@login_required
def my_membership_view(request):
    """Allow a logged-in user to view their memberships, deactivate, or renew."""
    user = request.user
    today = timezone.now().date()

    # Deactivate or Renew actions
    if request.method == 'POST':
        action = request.POST.get('action')
        sub_id = request.POST.get('sub_id')
        sub = get_object_or_404(UserMembership, id=sub_id, user=user)

        if action == 'deactivate' and sub.status == 'active':
            sub.status = 'cancelled'
            # End immediately
            sub.end_date = today
            sub.save()
            messages.success(request, f"Deactivated {sub.plan.name} ({sub.billing_period}).")
            return redirect('membership:my')

        if action == 'renew':
            # Redirect to buy flow with same plan & period
            return redirect('membership:buy', key=sub.plan.key, period=sub.billing_period)

        messages.error(request, 'Invalid action.')
        return redirect('membership:my')

    subs = (UserMembership.objects
            .filter(user=user)
            .select_related('plan')
            .order_by('-created_at'))

    active = subs.filter(status='active', end_date__gte=today).order_by('-end_date').first()
    expired = subs.filter(end_date__lt=today).order_by('-end_date')

    return render(request, 'membership/my_membership.html', {
        'subs': subs,
        'active_membership': active,
        'expired_memberships': expired,
        'today': today,
    })
