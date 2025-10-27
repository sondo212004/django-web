from django.contrib import admin
from django.urls import path, include
from . import views

urlpatterns = [
    # Home
    path('', views.home, name='home'),
    path('search/', views.search_results, name='search_results'),
    path('register/',views.register,name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # Admin
    path("admin-dashboard/", views.admin_dashboard, name="admin_dashboard"),
    path("admin-products/", views.admin_products, name="admin_products"),
    path("admin-products/add/", views.add_product, name="add_product"),
    path("admin-products/create/", views.create_product, name="create_product"),
    path("admin-products/<int:product_id>/edit/", views.edit_product, name="edit_product"),
    path("admin-products/<int:product_id>/update/", views.update_product, name="update_product"),
    path("admin-products/delete/", views.delete_product, name="delete_product"),
    path("admin-customers/", views.admin_customers, name="admin_customers"),
    path("admin-orders/", views.admin_orders, name="admin_orders"),
    path("admin-orders/<int:order_id>/", views.admin_order_detail, name="admin_order_detail"),
    path("api/update-order-status/", views.update_order_status, name="update_order_status"),

    # Profile
    path('profile/', views.profile, name='profile'),
    path('profile/edit/', views.edit_profile, name='edit_profile'),

    # Product
    path('product/<int:product_id>/', views.product_detail, name='product_detail'),
    
    # Cart
    path('cart/', views.cart_view, name='cart'),
    path('cart/add/', views.add_to_cart, name='add_to_cart'),
    path('api/update-cart-item/', views.update_cart_item, name='update_cart_item'),
    path('api/remove-cart-item/', views.remove_cart_item, name='remove_cart_item'),
    path('api/search-suggestions/', views.search_suggestions, name='search_suggestions'),
    
    # Orders
    path('orders/', views.orders_list, name='orders_list'),
    path('orders/<int:order_id>/', views.order_detail, name='order_detail'),
    path('api/remove-order/', views.remove_order, name='remove_order'),
    path('api/create-order/', views.create_order, name='create_order'),
    
    # Payment
    path('payment/', views.payment, name='payment'),
    path('payment/vnpay-return/', views.vnpay_return, name='vnpay_return'),
    path('test-vnpay/', views.test_vnpay, name='test_vnpay'),
    path('debug-vnpay-hash/', views.debug_vnpay_hash, name='debug_vnpay_hash'),
    
    # Reviews
    path('api/add-review/', views.add_review, name='add_review'),
    path('api/update-review/', views.update_review, name='update_review'),
    path('api/delete-review/', views.delete_review, name='delete_review'),
    path('api/product/<int:product_id>/reviews/', views.get_product_reviews, name='get_product_reviews'),
    path('admin-reviews/', views.admin_reviews, name='admin_reviews'),
    path('api/admin/delete-review/', views.delete_review_admin, name='delete_review_admin'),
    ]