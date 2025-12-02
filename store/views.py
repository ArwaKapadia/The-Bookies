from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.http import HttpResponse
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from datetime import datetime, timedelta
import requests
import json
from django.conf import settings
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Avg, Count, Sum
import io
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
import json
from django.http import JsonResponse
from decimal import Decimal

from .models import Product, Category, Rental, Review, Note, Order, Cart, ReturnRequest, Notification, Address, Coupon, ReplacementRequest
from .forms import (
    RegisterForm,
    ProductForm,
    ReviewForm,
    NoteForm,
    RentalForm,
    UserUpdateForm,
    ProfileUpdateForm,
    AddressForm,
    CouponForm,
    CategoryForm,
)

# Import vendor and logistics utilities
from vendor.utils import get_nearest_vendor, calculate_delivery_time, get_delivery_message, extract_state_from_address
from vendor.models import Vendor
from logistics.models import LogisticsPartner, Shipment, DeliveryEstimate
from delivery.models import Delivery_Agents, Delivery_Assignments
from warehouse.models import Warehouse
from membership.models import UserMembership

# 🏠 Home View
def home_view(request):
    category_param = request.GET.get('category')
    query = request.GET.get('query')
    sort_by = request.GET.get('sort', 'title')  # Default sort by title
    
    products = Product.objects.all()
    categories = Category.objects.all()
    selected_category = None
    not_found = None

    # Support filtering by either category id (existing behavior) or category name (for footer links)
    if category_param:
        category_obj = None
        # Attempt numeric id first
        try:
            category_id_int = int(category_param)
            category_obj = Category.objects.filter(id=category_id_int).first()
        except (TypeError, ValueError):
            category_obj = Category.objects.filter(name__iexact=category_param).first()

        if category_obj:
            products = products.filter(category=category_obj)
            selected_category = category_obj.id

    if query:
        products = products.filter(title__icontains=query)
        if not products.exists():
            not_found = f'"{query}" is not available.'

    # Apply sorting
    if sort_by == 'title_asc':
        products = products.order_by('title')
    elif sort_by == 'title_desc':
        products = products.order_by('-title')
    elif sort_by == 'price_asc':
        products = products.order_by('price')
    elif sort_by == 'price_desc':
        products = products.order_by('-price')
    elif sort_by == 'popular':
        products = products.order_by('-view_count')
    elif sort_by == 'rating':
        products = products.annotate(avg_rating=Avg('reviews__rating')).order_by('-avg_rating')
    else:
        products = products.order_by('title')  # Default

    # Active coupons for homepage carousel
    active_coupons = Coupon.objects.filter(active=True).order_by('code')

    return render(request, 'store/home.html', {
        'products': products,
        'categories': categories,
        'selected_category': selected_category,
        'not_found': not_found,
        'current_sort': sort_by,
        'active_coupons': active_coupons,
    })

# 🧭 About Page
def about_view(request):
    return render(request, 'store/about.html')

# 📄 Policy Pages
def privacy_policy_view(request):
    return render(request, 'store/policy_privacy.html')

def terms_of_use_view(request):
    return render(request, 'store/policy_terms.html')

def shipping_policy_view(request):
    return render(request, 'store/policy_shipping.html')

def return_policy_view(request):
    return render(request, 'store/policy_return.html')

# 📘 Product Detail View
def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)
    
    # Increment view count
    product.view_count += 1
    product.save()
    
    reviews = Review.objects.filter(product=product).order_by('-created_at')
    notes = Note.objects.filter(product=product, user=request.user) if request.user.is_authenticated else None
    review_form = ReviewForm()
    note_form = NoteForm()

    in_wishlist = False
    if request.user.is_authenticated:
        in_wishlist = product.wishlist_users.filter(id=request.user.id).exists()
        # Compute active membership and remaining free rentals for Premium
        today = timezone.now().date()
        active_membership = (UserMembership.objects
                             .filter(user=request.user, status='active', end_date__gte=today)
                             .select_related('plan')
                             .order_by('-end_date')
                             .first())
        free_rentals_remaining = None
        if active_membership and active_membership.plan.key == 'premium':
            from datetime import date as _date
            if (not active_membership.free_rentals_period_start) or (active_membership.free_rentals_period_start.year != today.year):
                used = 0
            else:
                used = active_membership.free_rentals_used or 0
            free_rentals_remaining = max(0, 3 - used)
        else:
            active_membership = None
            free_rentals_remaining = None
    else:
        active_membership = None
        free_rentals_remaining = None

    if request.method == 'POST':
        if 'submit_review' in request.POST:
            if not request.user.is_authenticated:
                messages.error(request, "Please log in to submit a review.")
                return redirect('login')
            if Review.objects.filter(user=request.user, product=product).exists():
                messages.warning(request, "You have already reviewed this book.")
            else:
                review_form = ReviewForm(request.POST)
                if review_form.is_valid():
                    review = review_form.save(commit=False)
                    review.user = request.user
                    review.product = product
                    review.save()
                    messages.success(request, "Review added successfully.")
                    return redirect('product_detail', pk=pk)

        elif 'submit_note' in request.POST:
            if not request.user.is_authenticated:
                messages.error(request, "Please log in to write a note.")
                return redirect('login')
            note_form = NoteForm(request.POST)
            if note_form.is_valid():
                note = note_form.save(commit=False)
                note.user = request.user
                note.product = product
                note.save()
                messages.success(request, "Note added successfully.")
                return redirect('product_detail', pk=pk)

    return render(request, 'store/product_detail.html', {
        'product': product,
        'reviews': reviews,
        'notes': notes,
        'review_form': review_form,
        'note_form': note_form,
        'in_wishlist': in_wishlist,
        'has_reviewed': reviews.filter(user=request.user).exists() if request.user.is_authenticated else False,
        'active_membership': active_membership,
        'free_rentals_remaining': free_rentals_remaining,
    })

# ➕ Edit Product (ADMIN only)
@login_required
def edit_product(request, pk):
    if request.user.profile.user_type != "ADMIN":
        messages.error(request, "Only admins can edit products.")
        return redirect('home')

    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            form.save()
            messages.success(request, "Product updated successfully.")
            return redirect('product_detail', pk=pk)
    else:
        form = ProductForm(instance=product)
    return render(request, 'store/edit_product.html', {'form': form, 'product': product})

# ➕ Add Product (ADMIN only)
@login_required
def add_product_view(request):
    if request.user.profile.user_type != "ADMIN":
        messages.error(request, "Only admins can add products.")
        return redirect('home')

    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, "Product added successfully.")
            return redirect('home')
    else:
        form = ProductForm()

    return render(request, 'store/add_product.html', {'form': form})

# 🎟️ Manage Coupons (ADMIN only)
@login_required
def manage_coupons_view(request):
    if request.user.profile.user_type != "ADMIN":
        messages.error(request, "Only admins can manage coupons.")
        return redirect('home')

    # Auto-seed standard coupons on first visit if no coupons exist yet
    if request.method == 'GET' and Coupon.objects.count() == 0:
        presets = [
            dict(code='READMORE25', type=Coupon.PERCENT, value=Decimal('25')),
            dict(code='FIRSTPAGE15', type=Coupon.PERCENT, value=Decimal('15')),
            dict(code='BIRTHDAYBOOK', type=Coupon.PERCENT, value=Decimal('20')),
            dict(code='BIOGRAPHY25', type=Coupon.PERCENT, value=Decimal('25')),
        ]
        for p in presets:
            Coupon.objects.get_or_create(code=p['code'], defaults={
                'type': p['type'],
                'value': p['value'],
                'active': True,
            })

    # Handle delete action
    if request.method == 'POST' and request.POST.get('action') == 'delete':
        coupon_id = request.POST.get('coupon_id')
        coupon = get_object_or_404(Coupon, id=coupon_id)
        code = coupon.code
        coupon.delete()
        messages.success(request, f"Coupon '{code}' deleted.")
        return redirect('manage_coupons')

    coupons = Coupon.objects.all().order_by('-id')
    return render(request, 'store/manage_coupons.html', {'coupons': coupons})

# 🗂️ Add Category (ADMIN only)
@login_required
def add_category_view(request):
    if request.user.profile.user_type != "ADMIN":
        messages.error(request, "Only admins can add categories.")
        return redirect('home')

    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            category = form.save()
            messages.success(request, f"Category '{category.name}' added.")
            return redirect('home')
    else:
        form = CategoryForm()
    return render(request, 'store/add_category.html', {'form': form})

# ➖ Delete Product (ADMIN only)
@login_required
def delete_product(request, pk):
    if request.user.profile.user_type != "ADMIN":
        messages.error(request, "Only admins can delete products.")
        return redirect('home')

    product = get_object_or_404(Product, pk=pk)
    product.delete()
    messages.success(request, "Product deleted successfully.")
    return redirect('home')

# 🛒 Cart Views
@login_required
def add_to_cart(request, product_id):
    if request.user.profile.user_type != "CUSTOMER":
        messages.error(request, "Only customers can add items to the cart.")
        return redirect('home')

    product = get_object_or_404(Product, id=product_id)
    # --- Membership gating: Signed editions are Elite-only ---
    tags_lower = (product.tags or '').lower()
    if 'signed' in tags_lower:
        today = timezone.now().date()
        active_membership = (UserMembership.objects
                             .filter(user=request.user, status='active', end_date__gte=today)
                             .select_related('plan')
                             .order_by('-end_date')
                             .first())
        if not (active_membership and active_membership.plan.key == 'elite'):
            messages.error(request, "Exclusive signed editions are available to Elite members only.")
            return redirect('product_detail', pk=product_id)
    
    # Check if item already exists in cart
    cart_item, created = Cart.objects.get_or_create(
        user=request.user,
        product=product,
        defaults={'quantity': 1}
    )
    
    if not created:
        cart_item.quantity += 1
        cart_item.save()
        messages.success(request, f"Quantity updated for '{product.title}'!")
    else:
        messages.success(request, f"'{product.title}' added to your cart!")
    
    return redirect(request.META.get('HTTP_REFERER', 'home'))

@login_required
def view_cart(request):
    cart_items = Cart.objects.filter(user=request.user)
    total_price = sum(item.product.price * item.quantity for item in cart_items)
    return render(request, 'store/cart.html', {
        'cart_items': cart_items,
        'total_price': total_price
    })

@login_required
def remove_from_cart(request, product_id):
    Cart.objects.filter(user=request.user, product_id=product_id).delete()
    messages.success(request, "Item removed from cart.")
    return redirect('view_cart')

@login_required
def save_for_later(request, product_id):
    """Move item from cart to wishlist"""
    try:
        # Get the cart item
        cart_item = Cart.objects.get(user=request.user, product_id=product_id)
        product = cart_item.product
        
        # Add to wishlist
        product.wishlist_users.add(request.user)
        
        # Remove from cart
        cart_item.delete()
        
        messages.success(request, f"'{product.title}' moved to wishlist!")
    except Cart.DoesNotExist:
        messages.error(request, "Item not found in cart.")
    except Exception as e:
        messages.error(request, "Something went wrong.")
    
    return redirect('view_cart')

@login_required
def update_cart_quantity(request, product_id):
    if request.method == 'POST':
        action = request.POST.get('action')
        cart_item = get_object_or_404(Cart, user=request.user, product_id=product_id)
        
        if action == 'increase':
            cart_item.quantity += 1
        elif action == 'decrease':
            cart_item.quantity -= 1
            if cart_item.quantity <= 0:
                cart_item.delete()
                messages.success(request, "Item removed from cart.")
                return redirect('view_cart')
        
        cart_item.save()
        messages.success(request, "Cart updated successfully.")
    
    return redirect('view_cart')

# ✅ RENT BOOK → select date → PayPal → store in rental table
@login_required
def rent_book_view(request, product_id):
    if request.user.profile.user_type != "CUSTOMER":
        messages.error(request, "Only customers can rent books.")
        return redirect('home')

    product = get_object_or_404(Product, id=product_id)
    already_rented = Rental.objects.filter(user=request.user, book=product, returned=False).exists()

    if already_rented:
        messages.warning(request, f"You already rented '{product.title}'.")
        return redirect('product_detail', pk=product_id)

    # Compute membership eligibility for both GET and POST
    today = timezone.now().date()
    active_membership = (UserMembership.objects
                         .filter(user=request.user, status='active', end_date__gte=today)
                         .select_related('plan')
                         .order_by('-end_date')
                         .first())
    free_rentals_remaining = None
    free_rentals_cap = None
    free_rentals_period_label = None
    if active_membership:
        plan_key = getattr(active_membership.plan, 'key', '').lower()
        from datetime import date as _date
        if plan_key == 'premium':
            # Calendar year reset, cap 3
            if (not active_membership.free_rentals_period_start) or (active_membership.free_rentals_period_start.year != today.year):
                used = 0
            else:
                used = active_membership.free_rentals_used or 0
            free_rentals_cap = 3
            free_rentals_remaining = max(0, free_rentals_cap - used)
            free_rentals_period_label = 'year'
        elif plan_key == 'elite':
            # Calendar quarter reset, cap 1
            # Determine current quarter start
            if today.month <= 3:
                q_start = _date(today.year, 1, 1)
            elif today.month <= 6:
                q_start = _date(today.year, 4, 1)
            elif today.month <= 9:
                q_start = _date(today.year, 7, 1)
            else:
                q_start = _date(today.year, 10, 1)
            if (not active_membership.free_rentals_period_start) or (active_membership.free_rentals_period_start != q_start):
                used = 0
            else:
                used = active_membership.free_rentals_used or 0
            free_rentals_cap = 1
            free_rentals_remaining = max(0, free_rentals_cap - used)
            free_rentals_period_label = 'quarter'

    if request.method == 'POST':
        form = RentalForm(request.POST)
        if form.is_valid():
            return_date = form.cleaned_data['return_date']
            # If user clicked "Use Free Rental" and is eligible, apply it
            use_free = request.POST.get('use_free')
            if use_free and active_membership:
                plan_key = getattr(active_membership.plan, 'key', '').lower()
                from datetime import date as _date
                if plan_key == 'premium':
                    jan1 = _date(today.year, 1, 1)
                    # Ensure current-year counters are set
                    if (not active_membership.free_rentals_period_start) or (active_membership.free_rentals_period_start.year != today.year):
                        active_membership.free_rentals_used = 0
                        active_membership.free_rentals_period_start = jan1
                    if (active_membership.free_rentals_used or 0) < 3:
                        Rental.objects.create(user=request.user, book=product, return_date=return_date)
                        active_membership.free_rentals_used = (active_membership.free_rentals_used or 0) + 1
                        if not active_membership.free_rentals_period_start:
                            active_membership.free_rentals_period_start = jan1
                        active_membership.save()
                        messages.success(request, f"Free rental applied ({active_membership.free_rentals_used}/3 this year). Enjoy your book!")
                        return redirect('profile')
                elif plan_key == 'elite':
                    # Quarter-based logic, cap 1
                    if today.month <= 3:
                        q_start = _date(today.year, 1, 1)
                    elif today.month <= 6:
                        q_start = _date(today.year, 4, 1)
                    elif today.month <= 9:
                        q_start = _date(today.year, 7, 1)
                    else:
                        q_start = _date(today.year, 10, 1)
                    if (not active_membership.free_rentals_period_start) or (active_membership.free_rentals_period_start != q_start):
                        active_membership.free_rentals_used = 0
                        active_membership.free_rentals_period_start = q_start
                    if (active_membership.free_rentals_used or 0) < 1:
                        Rental.objects.create(user=request.user, book=product, return_date=return_date)
                        active_membership.free_rentals_used = (active_membership.free_rentals_used or 0) + 1
                        if not active_membership.free_rentals_period_start:
                            active_membership.free_rentals_period_start = q_start
                        active_membership.save()
                        messages.success(request, "Free rental applied (Elite quarterly benefit). Enjoy your book!")
                        return redirect('profile')
            request.session['rental_product_id'] = product.id
            request.session['rental_return_date'] = return_date.strftime('%Y-%m-%d')
            request.session['is_rental'] = True
            return redirect('buy_now', product_id=product.id)
    else:
        form = RentalForm()
    
    return render(request, 'store/rent_book.html', {
        'product': product,
        'form': form,
        'active_membership': active_membership,
        'free_rentals_remaining': free_rentals_remaining,
        'free_rentals_cap': free_rentals_cap,
        'free_rentals_period_label': free_rentals_period_label,
    })

# ✅ CHECKOUT → Address selection, Coupon, Summary
@login_required
def checkout_view(request, product_id=None):
    # Determine items to checkout (single product or entire cart)
    if product_id:
        products = [get_object_or_404(Product, id=product_id)]
        cart_items = []
        subtotal = sum(p.price for p in products)
    else:
        cart_items = Cart.objects.filter(user=request.user)
        if not cart_items.exists():
            messages.warning(request, "Your cart is empty.")
            return redirect('view_cart')
        products = [item.product for item in cart_items]
        subtotal = sum((item.product.price * item.quantity) for item in cart_items)

    # Basic charges
    tax_rate = Decimal('0.18')
    delivery_charge = Decimal('20.00') if subtotal > 0 else Decimal('0.00')
    # --- Membership benefit: Free delivery for Premium and Elite ---
    today = timezone.now().date()
    active_membership = (UserMembership.objects
                         .filter(user=request.user, status='active', end_date__gte=today)
                         .select_related('plan')
                         .order_by('-end_date')
                         .first())
    if active_membership and active_membership.plan.key in ('premium', 'elite'):
        delivery_charge = Decimal('0.00')

    # Load addresses and preselect default. If none exist but profile has a legacy single address,
    # create a default Address so it appears here.
    addresses = Address.objects.filter(user=request.user)
    if not addresses.exists() and getattr(request.user, 'profile', None) and request.user.profile.address:
        try:
            addr = Address.objects.create(
                user=request.user,
                label='Profile',
                line1=request.user.profile.address[:255],
                line2='',
                city='',
                state='',
                postal_code='',
                country='India',
                is_default=True,
            )
            addresses = Address.objects.filter(user=request.user)
            messages.info(request, "We used your profile address for checkout. You can add detailed addresses in Profile > Update Profile.")
        except Exception:
            pass
    selected_address_id = request.POST.get('address_id') or request.GET.get('address')
    if not selected_address_id:
        default_addr = addresses.filter(is_default=True).first()
        selected_address_id = str(default_addr.id) if default_addr else ''

    # Coupon handling (with custom eligibility rules)
    applied_code = request.POST.get('coupon_code') or request.session.get('checkout_coupon', '')
    discount = Decimal('0.00')
    applied_coupon = None
    if applied_code:
        code_upper = applied_code.strip().upper()

        # Auto-seed predefined coupons if not present
        predefined = {
            'READMORE25': { 'type': Coupon.PERCENT, 'value': Decimal('25') },
            'FIRSTPAGE15': { 'type': Coupon.PERCENT, 'value': Decimal('15') },
            'BIRTHDAYBOOK': { 'type': Coupon.PERCENT, 'value': Decimal('20') },
            'BIOGRAPHY25': { 'type': Coupon.PERCENT, 'value': Decimal('25') },
        }
        if code_upper in predefined and not Coupon.objects.filter(code__iexact=code_upper).exists():
            Coupon.objects.create(
                code=code_upper,
                type=predefined[code_upper]['type'],
                value=predefined[code_upper]['value'],
                active=True,
            )

        coupon = Coupon.objects.filter(code__iexact=code_upper).first()
        if not (coupon and coupon.is_valid()):
            messages.error(request, "Invalid or expired coupon.")
            applied_code = ''
        else:
            # Compute eligibility context
            total_items = 0
            if cart_items:
                total_items = sum(ci.quantity for ci in cart_items)
            else:
                total_items = len(products)  # single-product checkout

            has_biography = any((getattr(p, 'category', None) and getattr(p.category, 'name', '') and p.category.name.lower() == 'biography') for p in products)

            is_first_time_buyer = not Order.objects.filter(user=request.user, status='PAID').exists()

            from django.utils import timezone as dj_tz
            now_month = dj_tz.now().month
            birth_matches = False
            try:
                if getattr(request.user, 'profile', None) and request.user.profile.birthdate:
                    birth_matches = (request.user.profile.birthdate.month == now_month)
            except Exception:
                birth_matches = False

            # Apply per-code rules
            eligible = True
            reason = None
            if code_upper == 'READMORE25':
                eligible = (total_items >= 3)
                if not eligible:
                    reason = 'Offer not applicable: requires 3 or more books.'
            elif code_upper == 'FIRSTPAGE15':
                eligible = is_first_time_buyer
                if not eligible:
                    reason = 'Offer not applicable: only for first-time buyers.'
            elif code_upper == 'BIRTHDAYBOOK':
                eligible = birth_matches
                if not eligible:
                    reason = 'Offer not applicable: only valid during your birthday month.'
            elif code_upper == 'BIOGRAPHY25':
                eligible = has_biography
                if not eligible:
                    reason = 'Offer not applicable: requires at least one Biography book.'

            if not eligible:
                messages.error(request, reason or 'Offer not applicable.')
                applied_code = ''
            else:
                applied_coupon = coupon
                discount = Decimal(str(coupon.apply(float(subtotal))))

    # Monetary calculations in Decimal
    tax = ( (subtotal - discount) * tax_rate ).quantize(Decimal('0.01'))
    grand_total = (subtotal - discount + tax + delivery_charge)
    if grand_total < 0:
        grand_total = Decimal('0.00')
    else:
        grand_total = grand_total.quantize(Decimal('0.01'))

    # On confirm, store selection and go to payment (buy_now)
    if request.method == 'POST' and request.POST.get('action') == 'confirm':
        if not selected_address_id:
            messages.error(request, "Please select an address.")
        else:
            request.session['checkout_address_id'] = int(selected_address_id)
            request.session['checkout_coupon'] = applied_code
            request.session['checkout_discount'] = float(discount)
            request.session['checkout_delivery'] = float(delivery_charge)
            request.session['checkout_tax'] = float(tax)
            # Redirect to payment
            if product_id:
                return redirect('buy_now', product_id=product_id)
            return redirect('buy_now')

    # Active coupons for the 'View Coupons' modal (read-only)
    active_coupons = Coupon.objects.filter(active=True).order_by('code')

    context = {
        'products': products,
        'cart_items': cart_items,
        'addresses': addresses,
        'selected_address_id': int(selected_address_id) if selected_address_id else None,
        'coupon_code': applied_code,
        'applied_coupon': applied_coupon,
        'subtotal': subtotal,
        'discount': discount,
        'tax': tax,
        'delivery': delivery_charge,
        'grand_total': grand_total,
        'tax_rate_percent': int((tax_rate * 100).quantize(Decimal('1'))),
        'active_coupons': active_coupons,
    }
    return render(request, 'store/checkout.html', context)

# ✅ BUY NOW → PayPal setup
@login_required
def buy_now(request, product_id=None):
    # Get cart items from database
    cart_items = Cart.objects.filter(user=request.user)

    if request.session.get('is_rental'):
        product_id = request.session.get('rental_product_id')
        if product_id:
            products = [get_object_or_404(Product, id=product_id)]
            total_price = sum(product.price for product in products)
        else:
            messages.warning(request, "Rental product not found.")
            return redirect('view_cart')
    elif product_id:
        # Single product purchase
        product = get_object_or_404(Product, id=product_id)
        products = [product]
        total_price = sum(product.price for product in products)
    else:
        # Entire cart purchase
        products = [item.product for item in cart_items]
        total_price = sum(item.product.price * item.quantity for item in cart_items)

    # --- Membership gating: prevent checkout for signed editions unless Elite ---
    if products:
        has_signed = any(('signed' in (p.tags or '').lower()) for p in products)
        if has_signed:
            today = timezone.now().date()
            active_membership = (UserMembership.objects
                                 .filter(user=request.user, status='active', end_date__gte=today)
                                 .select_related('plan')
                                 .order_by('-end_date')
                                 .first())
            if not (active_membership and active_membership.plan.key == 'elite'):
                messages.error(request, "Exclusive signed editions are available to Elite members only.")
                return redirect('view_cart')
    else:
        messages.warning(request, "Your cart is empty.")
        return redirect('view_cart')
    # Apply discount from checkout, if present
    discount = float(request.session.pop('checkout_discount', 0.0) or 0.0)
    delivery = float(request.session.pop('checkout_delivery', 0.0) or 0.0)
    tax = float(request.session.pop('checkout_tax', 0.0) or 0.0)
    total_price = max(0.0, float(total_price) - discount + tax + delivery)

    auth = (settings.PAYPAL_CLIENT_ID, settings.PAYPAL_SECRET_KEY)
    headers = {"Content-Type": "application/json"}
    payload = {
        "intent": "CAPTURE",
        "purchase_units": [{
            "amount": {
                "currency_code": "USD",
                "value": f"{total_price:.2f}"
            }
        }],
        "application_context": {
            "return_url": settings.SITE_URL + "/payment-success/",
            "cancel_url": settings.SITE_URL + "/payment-cancel/"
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
        print("PayPal Error:", e)
        messages.error(request, "Something went wrong with the payment setup.")
        return redirect('view_cart')

# ✅ PAYPAL SUCCESS
@login_required
def payment_success(request):
    # --- Rental logic ---
    if request.session.get('is_rental'):
        product_id = request.session.pop('rental_product_id', None)
        return_date_str = request.session.pop('rental_return_date', None)
        request.session.pop('is_rental', None)

        if product_id and return_date_str:
            product = get_object_or_404(Product, id=product_id)
            already_rented = Rental.objects.filter(user=request.user, book=product, returned=False).exists()

            if not already_rented:
                return_date = datetime.strptime(return_date_str, "%Y-%m-%d").date()
                Rental.objects.create(
                    user=request.user,
                    book=product,
                    return_date=return_date,
                    issue_date=datetime.today(),
                    returned=False
                )
                messages.success(request, f"You rented '{product.title}' until {return_date}.")
            else:
                messages.warning(request, f"You have already rented '{product.title}' and not returned it yet.")
        else:
            messages.error(request, "Rental session data was missing.")

    # --- Buy Now (Order) logic ---
    cart_items = Cart.objects.filter(user=request.user)
    if cart_items.exists():
        products = [item.product for item in cart_items]
        total_price = sum(item.product.price * item.quantity for item in cart_items)

        order = Order.objects.create(
            user=request.user,
            total_amount=total_price,
            status="PAID",
            payment_id="paypal-" + str(datetime.now().timestamp())
        )
        order.products.set(products)
        
        # --- Assign Delivery Agent for the new order (for profile delivery info) ---
        try:
            # Prefer an agent from the same state as the customer's address
            try:
                profile_obj = request.user.profile
                address = getattr(profile_obj, 'address', '') or ''
            except Exception:
                address = ''
            state = extract_state_from_address(address) if address else None
            desired_state = (state or 'MAHARASHTRA').upper()
            agents_qs = Delivery_Agents.objects.filter(availability_status='Available')
            # Strictly pick from the customer's state when known
            if desired_state:
                agents_qs = agents_qs.filter(base_warehouse__state=desired_state)
            agent = agents_qs.first()

            # Seed a default warehouse/agent in the customer's state if none exist
            if not agent:
                wh = Warehouse.objects.filter(state=desired_state).first()
                if not wh:
                    wh = Warehouse.objects.create(
                        name=f"Central Warehouse ({desired_state.capitalize()})",
                        address=f"Default Address, {desired_state.capitalize()}",
                        state=desired_state,
                    )
                agent = Delivery_Agents.objects.create(
                    name='Ayaan Ali',
                    phone_number='7694859648',
                    email='ayaan@example.com',
                    username=f"agent_{int(datetime.now().timestamp())}",
                    password_hash='temp-password',
                    base_warehouse=wh,
                )

            if agent:
                eta = timezone.now() + timedelta(days=2)
                Delivery_Assignments.objects.create(
                    order=order,
                    agent=agent,
                    delivery_status='Assigned',
                    estimated_delivery_time=eta,
                )
                # Mark agent busy
                agent.availability_status = 'On Delivery'
                agent.save()
        except Exception as _e:
            # Non-fatal: keep order success even if assignment fails
            print("Delivery assignment error:", _e)
        
        # --- Vendor and Logistics Integration ---
        try:
            # Get customer address from profile
            customer_address = request.user.profile.address if hasattr(request.user, 'profile') and request.user.profile.address else None
            
            # Get nearest vendor
            vendor = get_nearest_vendor(customer_address)
            
            if vendor:
                # Get logistics partner (Amazon)
                logistics_partner = LogisticsPartner.objects.filter(name="Amazon", is_active=True).first()
                
                if logistics_partner:
                    # Calculate estimated delivery time
                    customer_state = 'MAHARASHTRA'  # Default
                    if customer_address:
                        from vendor.utils import extract_state_from_address
                        customer_state = extract_state_from_address(customer_address)
                    
                    estimated_delivery_date = calculate_delivery_time(vendor.state, customer_state)
                    
                    # Create shipment
                    shipment = Shipment.objects.create(
                        order=order,
                        vendor=vendor,
                        logistics_partner=logistics_partner,
                        status='PENDING',
                        estimated_delivery_date=estimated_delivery_date
                    )
                    
                    # Create delivery estimate
                    delivery_estimate = DeliveryEstimate.objects.create(
                        order=order,
                        vendor=vendor,
                        estimated_delivery_date=estimated_delivery_date,
                        estimated_delivery_time="2-3 business days"
                    )
                    
                    # Generate delivery message
                    delivery_message = get_delivery_message(vendor, products, estimated_delivery_date)
                    messages.success(request, delivery_message)
                    
                else:
                    messages.warning(request, "Logistics partner not available. Your order will be processed soon.")
            else:
                messages.warning(request, "No vendor available for your location. Your order will be processed soon.")
                
        except Exception as e:
            print(f"Error in vendor/logistics integration: {e}")
            messages.warning(request, "Your order was placed successfully! Delivery details will be provided soon.")
        
        cart_items.delete()  # Clear cart after successful order

    return render(request, 'store/payment_success.html')

@login_required
def payment_cancel(request):
    return render(request, 'store/payment_cancel.html')

# ✅ Return Book (ADMIN only)
@login_required
def return_book_view(request, rental_id):
    if request.user.profile.user_type != "ADMIN":
        messages.error(request, "Only admins can mark books as returned.")
        return redirect('home')

    rental = get_object_or_404(Rental, id=rental_id, returned=False)
    rental.returned = True
    rental.return_date = timezone.now()
    rental.save()
    messages.success(request, f"Returned '{rental.book.title}' successfully.")
    return redirect('user_rentals')

# 👤 Profile View
@login_required
def profile_view(request):
    user = request.user
    wishlist = user.wishlist.all()
    rentals = Rental.objects.filter(user=user).order_by('-issue_date')
    orders = Order.objects.filter(user=user).order_by('-created_at')
    # Active membership (if any)
    today = timezone.now().date()
    active_membership = (UserMembership.objects
                         .filter(user=user, status='active', end_date__gte=today)
                         .select_related('plan')
                         .order_by('-end_date')
                         .first())
    # Compute remaining free rentals (Premium: year reset; Elite: quarter reset)
    free_rentals_remaining = None
    free_rentals_period_start = None
    if active_membership:
        plan_key = getattr(active_membership.plan, 'key', '').lower()
        from datetime import date as _date
        if plan_key == 'premium':
            jan1 = _date(today.year, 1, 1)
            if (not active_membership.free_rentals_period_start) or (active_membership.free_rentals_period_start.year != today.year):
                used = 0
                free_rentals_period_start = jan1
            else:
                used = active_membership.free_rentals_used or 0
                free_rentals_period_start = active_membership.free_rentals_period_start
            free_rentals_remaining = max(0, 3 - used)
        elif plan_key == 'elite':
            # Determine quarter start
            if today.month <= 3:
                q_start = _date(today.year, 1, 1)
            elif today.month <= 6:
                q_start = _date(today.year, 4, 1)
            elif today.month <= 9:
                q_start = _date(today.year, 7, 1)
            else:
                q_start = _date(today.year, 10, 1)
            if (not active_membership.free_rentals_period_start) or (active_membership.free_rentals_period_start != q_start):
                used = 0
                free_rentals_period_start = q_start
            else:
                used = active_membership.free_rentals_used or 0
                free_rentals_period_start = active_membership.free_rentals_period_start
            free_rentals_remaining = max(0, 1 - used)

    # Get delivery assignments for orders (using delivery agents instead of vendors)
    delivery_assignments = {}
    actions_allowed = {}
    for order in orders:
        try:
            # Get the most recent delivery assignment for this order
            delivery_assignment = order.delivery_assignments.first()
            # If missing, auto-create an assignment for PAID orders so UI can show delivery info
            if not delivery_assignment and order.status == 'PAID':
                try:
                    try:
                        profile_obj = user.profile
                        address = getattr(profile_obj, 'address', '') or ''
                    except Exception:
                        address = ''
                    state = extract_state_from_address(address) if address else None
                    desired_state = (state or 'MAHARASHTRA').upper()
                    agents_qs = Delivery_Agents.objects.filter(availability_status='Available')
                    if desired_state:
                        agents_qs = agents_qs.filter(base_warehouse__state=desired_state)
                    agent = agents_qs.first()
                    # Seed default in the customer's state if none exist
                    if not agent:
                        wh = Warehouse.objects.filter(state=desired_state).first()
                        if not wh:
                            wh = Warehouse.objects.create(
                                name=f"Central Warehouse ({desired_state.capitalize()})",
                                address=f"Default Address, {desired_state.capitalize()}",
                                state=desired_state,
                            )
                        agent = Delivery_Agents.objects.create(
                            name='Ayaan Ali',
                            phone_number='7694859648',
                            email='ayaan@example.com',
                            username=f"agent_{int(datetime.now().timestamp())}",
                            password_hash='temp-password',
                            base_warehouse=wh,
                        )
                    if agent:
                        delivery_assignment = Delivery_Assignments.objects.create(
                            order=order,
                            agent=agent,
                            delivery_status='Assigned',
                            estimated_delivery_time=timezone.now() + timedelta(days=2),
                        )
                        agent.availability_status = 'On Delivery'
                        agent.save()
                except Exception as _e:
                    print('Profile backfill delivery assignment error:', _e)
            # If assignment exists but the agent's warehouse is NOT in customer's state, reassign
            try:
                profile_obj = user.profile
                addr = getattr(profile_obj, 'address', '') or ''
            except Exception:
                addr = ''
            cust_state = extract_state_from_address(addr) if addr else None
            desired_state = (cust_state or 'MAHARASHTRA').upper()
            if delivery_assignment and getattr(getattr(delivery_assignment.agent, 'base_warehouse', None), 'state', None) != desired_state:
                try:
                    agents_qs = Delivery_Agents.objects.filter(availability_status='Available', base_warehouse__state=desired_state)
                    new_agent = agents_qs.first()
                    if not new_agent:
                        wh = Warehouse.objects.filter(state=desired_state).first()
                        if not wh:
                            wh = Warehouse.objects.create(
                                name=f"Central Warehouse ({desired_state.capitalize()})",
                                address=f"Default Address, {desired_state.capitalize()}",
                                state=desired_state,
                            )
                        new_agent = Delivery_Agents.objects.create(
                            name='Ayaan Ali',
                            phone_number='7694859648',
                            email='ayaan@example.com',
                            username=f"agent_{int(datetime.now().timestamp())}",
                            password_hash='temp-password',
                            base_warehouse=wh,
                        )
                    # Free old agent if it was marked busy
                    try:
                        old_agent = delivery_assignment.agent
                        if old_agent and old_agent.availability_status == 'On Delivery':
                            old_agent.availability_status = 'Available'
                            old_agent.save()
                    except Exception:
                        pass
                    # Reassign
                    delivery_assignment.agent = new_agent
                    delivery_assignment.estimated_delivery_time = timezone.now() + timedelta(days=2)
                    delivery_assignment.delivery_status = 'Assigned'
                    delivery_assignment.save()
                    new_agent.availability_status = 'On Delivery'
                    new_agent.save()
                except Exception as _e:
                    print('Reassign to state error:', _e)

            delivery_assignments[order.id] = delivery_assignment
            # Allow actions as soon as order is placed (PAID)
            actions_allowed[order.id] = (order.status == 'PAID')
        except:
            delivery_assignments[order.id] = None
            actions_allowed[order.id] = False

    # Latest replacement requests per order
    replacement_requests = {}
    for order in orders:
        try:
            rr = order.replacement_requests.order_by('-created_at').first()
            replacement_requests[order.id] = rr
        except:
            replacement_requests[order.id] = None
    
    return render(request, 'store/profile.html', {
        'wishlist': wishlist,
        'rentals': rentals,
        'orders': orders,
        'delivery_assignments': delivery_assignments,
        'replacement_requests': replacement_requests,
        'actions_allowed': actions_allowed,
        'user': user,
        'active_membership': active_membership,
        'free_rentals_remaining': free_rentals_remaining,
        'free_rentals_period_start': free_rentals_period_start,
    })


# 📨 Create Return Request (CUSTOMER)
@login_required
def create_return_request_view(request, order_id: int):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    # Permit return for any PAID order immediately
    if order.status != 'PAID':
        messages.error(request, 'You can request a return once the order is placed and paid.')
        return redirect('profile')
    if request.method == 'POST':
        reason = request.POST.get('reason')
        other_reason_text = request.POST.get('other_reason_text', '').strip() or None
        if not reason:
            messages.error(request, 'Please select a reason for return.')
            return redirect('create_return_request', order_id=order.id)
        rr = ReturnRequest.objects.create(
            user=request.user,
            order=order,
            reason=reason,
            other_reason_text=other_reason_text
        )
        messages.success(request, f'Return request submitted for Order #{order.id}. You will be notified once it is reviewed.')
        return redirect('profile')
    return render(request, 'store/return_request_form.html', { 'order': order })


# 📨 Create Replacement Request (CUSTOMER)
@login_required
def create_replacement_request_view(request, order_id: int):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    # Permit replacement for any PAID order immediately
    if order.status != 'PAID':
        messages.error(request, 'You can request a replacement once the order is placed and paid.')
        return redirect('profile')
    if request.method == 'POST':
        reason = request.POST.get('reason', '').strip()
        if not reason:
            messages.error(request, 'Please provide a reason for replacement.')
            return redirect('create_replacement_request', order_id=order.id)

        rr = ReplacementRequest.objects.create(
            user=request.user,
            order=order,
            reason=reason,
            status=ReplacementRequest.Status.PENDING,
        )

        # Assign agent immediately (similar logic to returns)
        address = getattr(rr.user.profile, 'address', '') or ''
        state = extract_state_from_address(address) if address else None
        agents_qs = Delivery_Agents.objects.filter(availability_status='Available')
        if state:
            agents_qs = agents_qs.filter(base_warehouse__state=state)

        agent = None
        if agents_qs.exists():
            import random
            agent = random.choice(list(agents_qs))

        if agent:
            rr.status = ReplacementRequest.Status.PICKUP_ASSIGNED
            rr.assigned_agent_name = agent.name
            rr.assigned_agent_phone = agent.phone_number
            rr.pickup_eta = timezone.now() + timedelta(days=1)
            # Mark agent busy
            agent.availability_status = 'On Delivery'
            agent.save()
            rr.save()

        # Notify user
        Notification.objects.create(
            user=rr.user,
            title='Replacement Request Received',
            message=(
                f"Your replacement request for Order #{rr.order_id} has been received. "
                f"Pickup Agent: {rr.assigned_agent_name or 'TBD'} ({rr.assigned_agent_phone or 'N/A'}). "
                f"Estimated pickup: {rr.pickup_eta.strftime('%b %d, %Y %I:%M %p') if rr.pickup_eta else 'TBD'}."
            ),
        )

        messages.success(request, f'Replacement request created for Order #{order.id}. You will be notified about pickup updates.')
        return redirect('profile')

    return render(request, 'store/replacement_request_form.html', { 'order': order })


# ✅ Mark Replacement as Picked Up (ADMIN/STAFF)
@login_required
@staff_member_required
def mark_replacement_picked_up_view(request, replacement_id: int):
    rr = get_object_or_404(ReplacementRequest, id=replacement_id)
    if rr.status in [ReplacementRequest.Status.PENDING, ReplacementRequest.Status.PICKUP_ASSIGNED]:
        rr.status = ReplacementRequest.Status.PICKED_UP
    rr.save()

    # Assign a new delivery agent for delivering the replacement item
    address = getattr(rr.user.profile, 'address', '') or ''
    state = extract_state_from_address(address) if address else None
    agents_qs = Delivery_Agents.objects.filter(availability_status='Available')
    if state:
        agents_qs = agents_qs.filter(base_warehouse__state=state)
    deliver_agent = None
    if agents_qs.exists():
        import random
        deliver_agent = random.choice(list(agents_qs))

    if deliver_agent:
        # Create a new delivery assignment for replacement delivery
        Delivery_Assignments.objects.create(
            order=rr.order,
            agent=deliver_agent,
            delivery_status='Assigned',
            estimated_delivery_time=timezone.now() + timedelta(days=2),
        )
        deliver_agent.availability_status = 'On Delivery'
        deliver_agent.save()

    Notification.objects.create(
        user=rr.user,
        title='Replacement Pickup Completed',
        message=(
            f"We have picked up your item for replacement for Order #{rr.order_id}. "
            f"A delivery agent has been assigned to deliver your replacement and it will arrive soon."
        )
    )

    messages.success(request, f"Replacement #{rr.id} marked as picked up, delivery agent assigned, and user notified.")
    return redirect('manage_returns')


# 🔔 Notifications (CUSTOMER)
@login_required
def notifications_list_view(request):
    notifications = Notification.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'store/notifications.html', { 'notifications': notifications })


@login_required
def mark_notification_read_view(request, notification_id: int):
    notification = get_object_or_404(Notification, id=notification_id, user=request.user)
    notification.is_read = True
    notification.save()
    return redirect('notifications_list')

@login_required
def clear_notifications_view(request):
    """Delete all notifications for the current user."""
    if request.method == 'POST':
        Notification.objects.filter(user=request.user).delete()
        messages.success(request, 'All notifications have been cleared.')
    else:
        messages.info(request, 'Use the button to clear all notifications.')
    return redirect('notifications_list')

# 👤 Update Profile View
@login_required
def update_profile(request):
    if request.method == 'POST':
        user_form = UserUpdateForm(request.POST, instance=request.user)
        profile_form = ProfileUpdateForm(request.POST, request.FILES, instance=request.user.profile)
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, 'Your profile has been updated successfully!')
            return redirect('profile')
        else:
            messages.error(request, 'Please fix the errors in the form.')
    else:
        user_form = UserUpdateForm(instance=request.user)
        profile_form = ProfileUpdateForm(instance=request.user.profile)

    return render(request, 'store/update_profile.html', {
        'user_form': user_form,
        'profile_form': profile_form,
    })

# 🎟️ Add Coupon (ADMIN only)
@login_required
def add_coupon_view(request):
    if request.user.profile.user_type != "ADMIN":
        messages.error(request, "Only admins can add coupons.")
        return redirect('home')

    if request.method == 'POST':
        form = CouponForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Coupon added successfully!')
            return redirect('home')
    else:
        form = CouponForm()
    return render(request, 'store/add_coupon.html', {'form': form})

# 🎟️ Edit Coupon (ADMIN only)
@login_required
def edit_coupon_view(request, coupon_id: int):
    if request.user.profile.user_type != "ADMIN":
        messages.error(request, "Only admins can edit coupons.")
        return redirect('home')

    coupon = get_object_or_404(Coupon, id=coupon_id)
    if request.method == 'POST':
        form = CouponForm(request.POST, instance=coupon)
        if form.is_valid():
            form.save()
            messages.success(request, f"Coupon '{coupon.code}' updated successfully!")
            return redirect('manage_coupons')
    else:
        form = CouponForm(instance=coupon)
    return render(request, 'store/add_coupon.html', {'form': form})

# ➕ Add Address (separate page)
@login_required
def add_address_view(request):
    next_url = request.GET.get('next') or request.POST.get('next')
    if request.method == 'POST':
        form = AddressForm(request.POST)
        if form.is_valid():
            addr = form.save(commit=False)
            addr.user = request.user
            if addr.is_default:
                Address.objects.filter(user=request.user, is_default=True).update(is_default=False)
            addr.save()
            messages.success(request, 'Address added successfully!')
            if next_url:
                return redirect(next_url)
            return redirect('profile')
    else:
        form = AddressForm()
    return render(request, 'store/add_address.html', {'form': form, 'next': next_url})

# 🥮 Wishlist Toggle
@login_required
def toggle_wishlist(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    if request.user in product.wishlist_users.all():
        product.wishlist_users.remove(request.user)
    else:
        product.wishlist_users.add(request.user)
    return redirect('product_detail', pk=product.id)

# 📄 Download Invoice
@login_required
def download_invoice(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    
    # Create PDF
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    story = []
    styles = getSampleStyleSheet()
    
    # Title
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        spaceAfter=30,
        alignment=TA_CENTER,
        textColor=colors.darkblue
    )
    story.append(Paragraph("INVOICE", title_style))
    story.append(Spacer(1, 20))
    
    # Company Info
    company_info = """
    <b>The Bookies</b><br/>
    Digital Books & E-Learning Platform<br/>
    Email: info@thebookies.com<br/>
    Phone: +1 (555) 123-4567
    """
    story.append(Paragraph(company_info, styles['Normal']))
    story.append(Spacer(1, 20))
    
    # Customer Info
    customer_info = f"""
    <b>Bill To:</b><br/>
    {order.user.first_name} {order.user.last_name}<br/>
    {order.user.email}<br/>
    """
    if order.user.profile.address:
        customer_info += f"{order.user.profile.address}<br/>"
    if order.user.profile.phone_number:
        customer_info += f"Phone: {order.user.profile.phone_number}<br/>"
    story.append(Paragraph(customer_info, styles['Normal']))
    story.append(Spacer(1, 20))
    
    # Order Info
    order_info = f"""
    <b>Invoice Number:</b> INV-{order.id:06d}<br/>
    <b>Order Date:</b> {order.created_at.strftime('%B %d, %Y')}<br/>
    <b>Payment ID:</b> {order.payment_id}<br/>
    <b>Status:</b> {order.get_status_display()}
    """
    story.append(Paragraph(order_info, styles['Normal']))
    story.append(Spacer(1, 30))
    
    # Products Table
    data = [['Product', 'Price (₹)']]
    total = 0
    for product in order.products.all():
        data.append([product.title, f"₹{product.price:.2f}"])
        total += product.price
    data.append(['', ''])
    data.append(['Total Amount', f"₹{total:.2f}"])
    
    table = Table(data, colWidths=[4*inch, 2*inch])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 14),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -3), colors.beige),
        ('BACKGROUND', (0, -2), (-1, -1), colors.lightgrey),
        ('FONTNAME', (0, -2), (-1, -1), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
    ]))
    story.append(table)
    story.append(Spacer(1, 30))
    
    # Footer
    footer_text = """
    <b>Thank you for your business!</b><br/>
    This is a computer-generated invoice. No signature required.<br/>
    For any queries, please contact us at support@thebookies.com
    """
    story.append(Paragraph(footer_text, styles['Normal']))
    
    doc.build(story)
    pdf = buffer.getvalue()
    buffer.close()
    
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="invoice_{order.id}.pdf"'
    response.write(pdf)
    return response

# 🔐 Auth
def signup_view(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Account created! Please log in.")
            return redirect('login')
    else:
        form = RegisterForm()
    return render(request, 'store/signup.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            messages.success(request, "Logged in successfully.")
            return redirect('home')
        messages.error(request, "Invalid credentials.")
    else:
        form = AuthenticationForm()
    return render(request, 'store/login.html', {'form': form})

def logout_view(request):
    logout(request)
    messages.success(request, "Logged out successfully.")
    return redirect('login')

# 🔍 Search
def search_book(request):
    return home_view(request)

# 📩 Contact
def contact_view(request):
    return render(request, 'store/contact.html')

@staff_member_required  # Only allows superusers/staff
def manage_orders(request):
    orders = Order.objects.all().order_by('-created_at')  # Change to match your field
    total_revenue = Order.objects.filter(status='PAID').aggregate(total=Sum('total_amount'))['total'] or Decimal('0.00')
    return render(request, 'store/manage_orders.html', {'orders': orders, 'total_revenue': total_revenue})


@login_required
def manage_rentals(request):
    # Allow only ADMINs
    if request.user.profile.user_type != "ADMIN":
        messages.error(request, "You are not authorized to view this page.")
        return redirect('home')

    rentals = Rental.objects.select_related('user', 'book').all().order_by('-issue_date')
    pending_returns_count = ReturnRequest.objects.filter(status=ReturnRequest.Status.PENDING).count()

    if request.method == "POST":
        rental_id = request.POST.get("rental_id")
        action = request.POST.get("action")
        try:
            rental = Rental.objects.get(id=rental_id)
            if action == "mark_returned":
                rental.returned = True
                rental.save()
                messages.success(request, f"Marked '{rental.book.title}' as returned.")
        except Rental.DoesNotExist:
            messages.error(request, "Rental not found.")

        return redirect('manage_rentals')

    return render(request, "store/manage_rentals.html", {"rentals": rentals, "pending_returns_count": pending_returns_count})


# 🗂️ Manage Returns (ADMIN only)
@login_required
def manage_returns_view(request):
    if request.user.profile.user_type != "ADMIN":
        messages.error(request, "You are not authorized to view this page.")
        return redirect('home')

    returns_qs = ReturnRequest.objects.select_related('order', 'user').order_by('-created_at')
    replacements_qs = ReplacementRequest.objects.select_related('order', 'user').order_by('-created_at')

    if request.method == 'POST':
        entity_type = request.POST.get('type', 'return')  # 'return' or 'replacement'
        action = request.POST.get('action')
        if entity_type == 'return':
            rr_id = request.POST.get('rr_id')
            rr = get_object_or_404(ReturnRequest, id=rr_id)

        if action == 'approve' and rr.status == ReturnRequest.Status.PENDING:
            # Assign agent (prefer same-state)
            address = getattr(rr.user.profile, 'address', '') or ''
            state = extract_state_from_address(address) if address else None
            agents_qs = Delivery_Agents.objects.filter(availability_status='Available')
            if state:
                agents_qs = agents_qs.filter(base_warehouse__state=state)

            agent = None
            if agents_qs.exists():
                import random
                agent = random.choice(list(agents_qs))

            rr.status = ReturnRequest.Status.APPROVED
            if agent:
                rr.assigned_agent_name = agent.name
                rr.assigned_agent_phone = agent.phone_number
                rr.pickup_eta = timezone.now() + timedelta(days=1)
                agent.availability_status = 'On Delivery'
                agent.save()
            rr.save()

            Notification.objects.create(
                user=rr.user,
                title='Return Request Approved',
                message=(
                    f"Your return request for Order #{rr.order_id} has been approved. "
                    f"Pickup Agent: {rr.assigned_agent_name or 'TBD'} ({rr.assigned_agent_phone or 'N/A'}). "
                    f"Estimated pickup time: {rr.pickup_eta.strftime('%b %d, %Y %I:%M %p') if rr.pickup_eta else 'TBD'}."
                )
            )
            messages.success(request, f"Approved return #{rr.id} and notified the user.")

        elif action == 'reject' and rr.status == ReturnRequest.Status.PENDING:
            rr.status = ReturnRequest.Status.REJECTED
            rr.save()
            Notification.objects.create(
                user=rr.user,
                title='Return Request Rejected',
                message=f"Your return request for Order #{rr.order_id} has been rejected.",
            )
            messages.warning(request, f"Rejected return #{rr.id} and notified the user.")
        else:
            # Replacement management
            rep_id = request.POST.get('rep_id')
            rep = get_object_or_404(ReplacementRequest, id=rep_id)
            if action == 'approve' and rep.status == ReplacementRequest.Status.PENDING:
                # assign pickup agent
                address = getattr(rep.user.profile, 'address', '') or ''
                state = extract_state_from_address(address) if address else None
                agents_qs = Delivery_Agents.objects.filter(availability_status='Available')
                if state:
                    agents_qs = agents_qs.filter(base_warehouse__state=state)
                agent = None
                if agents_qs.exists():
                    import random
                    agent = random.choice(list(agents_qs))
                rep.status = ReplacementRequest.Status.PICKUP_ASSIGNED
                if agent:
                    rep.assigned_agent_name = agent.name
                    rep.assigned_agent_phone = agent.phone_number
                    rep.pickup_eta = timezone.now() + timedelta(days=1)
                    agent.availability_status = 'On Delivery'
                    agent.save()
                rep.save()
                Notification.objects.create(
                    user=rep.user,
                    title='Replacement Request Approved',
                    message=(
                        f"Your replacement request for Order #{rep.order_id} has been approved. "
                        f"Pickup Agent: {rep.assigned_agent_name or 'TBD'} ({rep.assigned_agent_phone or 'N/A'}). "
                        f"Estimated pickup time: {rep.pickup_eta.strftime('%b %d, %Y %I:%M %p') if rep.pickup_eta else 'TBD'}."
                    )
                )
                messages.success(request, f"Approved replacement #{rep.id} and notified the user.")
            elif action == 'reject' and rep.status == ReplacementRequest.Status.PENDING:
                rep.status = ReplacementRequest.Status.CANCELLED
                rep.save()
                Notification.objects.create(
                    user=rep.user,
                    title='Replacement Request Rejected',
                    message=f"Your replacement request for Order #{rep.order_id} has been rejected.",
                )
                messages.warning(request, f"Rejected replacement #{rep.id} and notified the user.")

        return redirect('manage_returns')

    return render(request, 'store/manage_returns.html', { 'return_requests': returns_qs, 'replacement_requests': replacements_qs })

