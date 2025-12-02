from django.urls import path
from .views import (
    home_view,
    product_detail,
    add_to_cart,
    view_cart,
    remove_from_cart,
    save_for_later,
    update_cart_quantity,
    buy_now,
    checkout_view,
    signup_view,
    login_view,
    logout_view,
    edit_product,
    delete_product,
    search_book,
    contact_view,
    payment_success,
    payment_cancel,
    rent_book_view,
    return_book_view,
    profile_view,
    update_profile,
    toggle_wishlist,
    add_product_view,
    manage_orders,
    manage_rentals,
    manage_returns_view,
    download_invoice,
    about_view,
    privacy_policy_view,
    terms_of_use_view,
    shipping_policy_view,
    return_policy_view,
    create_return_request_view,
    notifications_list_view,
    mark_notification_read_view,
    clear_notifications_view,
    add_coupon_view,
    edit_coupon_view,
    add_address_view,
    manage_coupons_view,
    add_category_view,
    create_replacement_request_view,
    mark_replacement_picked_up_view,
)

urlpatterns = [
    # 🏠 Home & Product
    path('', home_view, name='home'),
    path('product/<int:pk>/', product_detail, name='product_detail'),

    # 🛒 Cart Operations
    path('add-to-cart/<int:product_id>/', add_to_cart, name='add_to_cart'),
    path('view-cart/', view_cart, name='view_cart'),
    path('remove-from-cart/<int:product_id>/', remove_from_cart, name='remove_from_cart'),
    path('save-for-later/<int:product_id>/', save_for_later, name='save_for_later'),
    path('update-cart-quantity/<int:product_id>/', update_cart_quantity, name='update_cart_quantity'),
    path('cart/', view_cart, name='cart'),

    # 💳 Buy Now + PayPal
    path('checkout/', checkout_view, name='checkout'),
    path('checkout/<int:product_id>/', checkout_view, name='checkout_single'),
    path('buy-now/', buy_now, name='buy_now'),
    path('buy-now/<int:product_id>/', buy_now, name='buy_now'),

    # 🔐 Authentication
    path('signup/', signup_view, name='signup'),
    path('login/', login_view, name='login'),
    path('logout/', logout_view, name='logout'),

    # 📚 Product Management (Admin Only)
    path('product/<int:pk>/edit/', edit_product, name='edit_product'),
    path('product/<int:pk>/delete/', delete_product, name='delete_product'),

    # 🔍 Search & 📩 Contact
    path('search/', search_book, name='search_book'),
    path('contact/', contact_view, name='contact'),

    # ✅ PayPal Callback URLs
    path('payment-success/', payment_success, name='payment_success'),
    path('payment-cancel/', payment_cancel, name='payment_cancel'),

    # 📘 Book Rentals
    path('rent/<int:product_id>/', rent_book_view, name='rent_book'),
    path('return/<int:rental_id>/', return_book_view, name='return_book'),

    # 👤 User Profile
    path('profile/', profile_view, name='profile'),
    path('profile/update/', update_profile, name='update_profile'),
    path('wishlist/<int:product_id>/toggle/', toggle_wishlist, name='toggle_wishlist'),
    path('invoice/<int:order_id>/download/', download_invoice, name='download_invoice'),
    path('orders/<int:order_id>/return/', create_return_request_view, name='create_return_request'),
    path('orders/<int:order_id>/replacement/', create_replacement_request_view, name='create_replacement_request'),
    path('replacements/<int:replacement_id>/picked-up/', mark_replacement_picked_up_view, name='mark_replacement_picked_up'),

    path('product/<int:pk>/edit/', edit_product, name='edit_product'),
    path('product/<int:pk>/delete/', delete_product, name='delete_product'),
    path('add-book/', add_product_view, name='add_product'),
    path('add-coupon/', add_coupon_view, name='add_coupon'),
    path('coupons/<int:coupon_id>/edit/', edit_coupon_view, name='edit_coupon'),
    path('manage-coupons/', manage_coupons_view, name='manage_coupons'),
    path('add-category/', add_category_view, name='add_category'),
    path('addresses/add/', add_address_view, name='add_address'),

    path('manage-orders/', manage_orders, name='manage_orders'),
    path('manage_rentals/', manage_rentals, name='manage_rentals'),
    path('manage_returns/', manage_returns_view, name='manage_returns'),

    # 🔔 Notifications
    path('notifications/', notifications_list_view, name='notifications_list'),
    path('notifications/clear/', clear_notifications_view, name='notifications_clear'),
    path('notifications/<int:notification_id>/read/', mark_notification_read_view, name='notification_mark_read'),

    # 🧭 About Page
    path('about/', about_view, name='about'),

    # 📄 Policy Pages
    path('privacy-policy/', privacy_policy_view, name='privacy_policy'),
    path('terms-of-use/', terms_of_use_view, name='terms_of_use'),
    path('shipping-policy/', shipping_policy_view, name='shipping_policy'),
    path('return-policy/', return_policy_view, name='return_policy'),
]
