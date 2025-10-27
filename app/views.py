import json
import logging
from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.contrib.auth.hashers import make_password, check_password
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from django.utils import timezone
from datetime import datetime
from .models import Users, Product, ProductVariant, Cart, CartItem, Order, OrderItem, Category, Reviews
from .utils import generate_jwt, decode_jwt
from django.db import models


def home(request):
    token = request.COOKIES.get("jwt")
    user_data = decode_jwt(token) if token else None
    
    # Lấy query tìm kiếm và loại bỏ khoảng trắng thừa
    query = request.GET.get('q', '').strip()
    
    # Query cơ bản với prefetch để tối ưu performance - chỉ hiển thị sản phẩm nổi bật
    products = Product.objects.all().prefetch_related('variants')[:8]  # Giới hạn 8 sản phẩm cho trang chủ

    # Lấy thông tin cart nếu user đã đăng nhập
    cart = None
    if user_data:
        try:
            user = Users.objects.get(id=user_data.get('user_id'))
            cart = Cart.objects.prefetch_related('items').get(user=user)
        except (Users.DoesNotExist, Cart.DoesNotExist):
            pass

    context = {
        "user": user_data,
        "products": products,
        "query": query,
        "cart": cart,
    }
    return render(request, "app/home.html", context)



@csrf_exempt
def register(request):
    if request.method == "POST":
        username = request.POST.get("username")
        email = request.POST.get("email")
        password = request.POST.get("password")
        full_name = request.POST.get("full_name")
        phone = request.POST.get("phone")
        address = request.POST.get("address")

        # kiểm tra trùng username/email
        if Users.objects.filter(username=username).exists():
            return render(request, "registration/register.html", {"error": "Tên đăng nhập đã tồn tại!"})
        if Users.objects.filter(email=email).exists():
            return render(request, "registration/register.html", {"error": "Email đã tồn tại!"})

        # hash password
        hashed_password = make_password(password)

        user = Users.objects.create(
            username=username,
            email=email,
            password=hashed_password,
            full_name=full_name,
            phone=phone,
            address=address,
        )

        return redirect("login")  # sau khi đăng ký thành công thì chuyển qua trang login

    # GET request → render form
    return render(request, "registration/register.html")


@csrf_exempt
def login_view(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        try:
            user = Users.objects.get(username=username)
        except Users.DoesNotExist:
            return render(request, "registration/login.html", {"error": "Sai tên đăng nhập hoặc mật khẩu!"})

        # kiểm tra password
        if not check_password(password, user.password):
            return render(request, "registration/login.html", {"error": "Sai tên đăng nhập hoặc mật khẩu!"})


        

        # tạo JWT
        token = generate_jwt(user)

        if user.role == "admin":
            response = redirect("admin_dashboard")  # admin vào dashboard
        else:
            response = redirect("home")

        # Lưu JWT vào cookie
        response.set_cookie(
            key="jwt",
            value=token,
            httponly=True,
            samesite="Strict",
            max_age=24 * 60 * 60,  # 24h
        )
        return response

    return render(request, "registration/login.html")


def logout_view(request):
    response = redirect("home")
    response.delete_cookie("jwt")  # xoá token khỏi cookie
    return response


def admin_dashboard(request):
    token = request.COOKIES.get("jwt")
    user_data = decode_jwt(token) if token else None

    if not user_data or user_data.get("role") != "admin":
        return redirect("login")  # Nếu không phải admin thì quay về login

    # Lấy thống kê
    total_products = Product.objects.count()
    total_users = Users.objects.filter(role='customer').count()
    total_variants = ProductVariant.objects.count()
    
    # Thống kê đơn hàng
    total_orders = Order.objects.count()
    pending_orders = Order.objects.filter(status='pending').count()
    processing_orders = Order.objects.filter(status='processing').count()
    shipped_orders = Order.objects.filter(status='shipped').count()
    delivered_orders = Order.objects.filter(status='delivered').count()
    cancelled_orders = Order.objects.filter(status='cancelled').count()
    
    # Tính tổng doanh thu
    total_revenue = sum(order.total_amount for order in Order.objects.filter(status='delivered'))
    
    context = {
        "user": user_data,
        "total_products": total_products,
        "total_users": total_users,
        "total_variants": total_variants,
        "total_orders": total_orders,
        "pending_orders": pending_orders,
        "processing_orders": processing_orders,
        "shipped_orders": shipped_orders,
        "delivered_orders": delivered_orders,
        "cancelled_orders": cancelled_orders,
        "total_revenue": total_revenue,
    }
    return render(request, "admin/dashboard.html", context)


def admin_products(request):
    """Trang quản lý sản phẩm cho admin"""
    token = request.COOKIES.get("jwt")
    user_data = decode_jwt(token) if token else None

    if not user_data or user_data.get("role") != "admin":
        return redirect("login")

    # Lấy tất cả sản phẩm với thông tin liên quan
    products = Product.objects.select_related('category').prefetch_related('variants').all()
    
    # Tính thống kê
    in_stock_count = products.filter(stock__gt=0).count()
    total_variants = sum(product.variants.count() for product in products)
    
    context = {
        "user": user_data,
        "products": products,
        "in_stock_count": in_stock_count,
        "total_variants_count": total_variants,
    }
    return render(request, "admin/admin_products.html", context)


def admin_customers(request):
    """Trang quản lý khách hàng cho admin"""
    token = request.COOKIES.get("jwt")
    user_data = decode_jwt(token) if token else None

    if not user_data or user_data.get("role") != "admin":
        return redirect("login")

    # Lấy tất cả customers (không bao gồm admin) với thông tin đơn hàng
    customers = Users.objects.filter(role='customer').prefetch_related('orders').order_by('-created_at')
    
    # Tính tổng chi tiêu cho mỗi khách hàng
    for customer in customers:
        # Tính tổng chi tiêu từ các đơn hàng đã giao (delivered)
        total_spent = sum(
            order.total_amount for order in customer.orders.filter(status='delivered')
        )
        customer.total_spent = total_spent
    
    # Thống kê
    total_customers = customers.count()
    active_customers = customers.filter(created_at__gte='2024-01-01').count()  # Customers năm nay
    new_customers = customers.filter(created_at__gte='2024-12-01').count()  # Customers tháng này
    
    # Tính tổng doanh thu từ tất cả đơn hàng đã giao
    total_revenue = sum(
        order.total_amount for customer in customers 
        for order in customer.orders.filter(status='delivered')
    )
    
    context = {
        "user": user_data,
        "customers": customers,
        "total_customers": total_customers,
        "active_customers": active_customers,
        "new_customers": new_customers,
        "total_revenue": total_revenue,
    }
    return render(request, "admin/admin_customers.html", context)



def search_results(request):
    """Trang kết quả tìm kiếm"""
    token = request.COOKIES.get("jwt")
    user_data = decode_jwt(token) if token else None
    
    # Lấy query tìm kiếm và các filter
    query = request.GET.get('q', '').strip()
    category_id = request.GET.get('category', '')
    price_range = request.GET.get('price', '')
    sort_by = request.GET.get('sort', 'relevance')
    
    # Query cơ bản với prefetch để tối ưu performance
    products = Product.objects.select_related('category').prefetch_related('variants').all()
    
    # Áp dụng filter theo category
    if category_id:
        try:
            products = products.filter(category_id=category_id)
        except ValueError:
            pass
    
    # Áp dụng filter theo giá
    if price_range:
        if price_range == "0-100000":
            products = products.filter(price__lte=100000)
        elif price_range == "100000-500000":
            products = products.filter(price__gte=100000, price__lte=500000)
        elif price_range == "500000-1000000":
            products = products.filter(price__gte=500000, price__lte=1000000)
        elif price_range == "1000000-":
            products = products.filter(price__gte=1000000)
    
    # Nếu có từ khóa tìm kiếm
    if query:
        products = products.filter(
            Q(name__icontains=query) | 
            Q(description__icontains=query) |
            Q(brand__icontains=query)
        ).distinct()
    
    # Sắp xếp kết quả
    if sort_by == "price_asc":
        products = products.order_by('price')
    elif sort_by == "price_desc":
        products = products.order_by('-price')
    elif sort_by == "name_asc":
        products = products.order_by('name')
    elif sort_by == "name_desc":
        products = products.order_by('-name')
    else:  # relevance - sắp xếp theo ID (mới nhất)
        products = products.order_by('-id')
    
    # Lấy tất cả categories để hiển thị trong filter
    categories = Category.objects.all()
    
    context = {
        "user": user_data,
        "products": products,
        "query": query,
        "categories": categories,
        "selected_category": category_id,
        "price_range": price_range,
        "sort_by": sort_by,
    }
    return render(request, "app/search_results.html", context)


@csrf_exempt
def search_suggestions(request):
    """API endpoint để lấy gợi ý tìm kiếm"""
    query = request.GET.get('q', '').strip()
    
    if len(query) < 2:  # Chỉ gợi ý khi có ít nhất 2 ký tự
        return JsonResponse({'suggestions': []})
    
    # Tìm kiếm sản phẩm phù hợp, giới hạn 5 kết quả để tối ưu
    products = Product.objects.filter(
        Q(name__icontains=query) | 
        Q(description__icontains=query) |
        Q(brand__icontains=query)
    ).distinct()[:5]
    
    suggestions = []
    for product in products:
        suggestions.append({
            'name': product.name,
            'price': float(product.price),
            'brand': product.brand or '',
            'category': product.category.name if product.category else '',
            'image': product.image_url if product.image_url else None,
            'id': product.id,
            'description': product.description[:100] + '...' if product.description and len(product.description) > 100 else product.description or ''
        })
    
    return JsonResponse({'suggestions': suggestions})

def profile(request):

    token = request.COOKIES.get("jwt")

    user_data = decode_jwt(token) if token else None
    
    if not user_data:
        print(">> Lỗi: Không có user_data. Chuyển về trang login.") # Thêm dòng này
        return redirect("login")
    
    try:
        user_id = user_data.get('user_id')  # Sửa từ 'id' thành 'user_id'
        user = Users.objects.get(id=user_id)
    except Users.DoesNotExist:
        print(f">> Lỗi: Không tìm thấy user với ID {user_id} trong database.") # Thêm dòng này
        return redirect("login")
    
    context = {
        "user": user_data,
        "user_details": user,
    }
    return render(request, "profile/profile.html", context)


@csrf_exempt
def edit_profile(request):
    """Trang chỉnh sửa thông tin profile"""
    token = request.COOKIES.get("jwt")
    user_data = decode_jwt(token) if token else None
    
    if not user_data:
        return redirect("login")
    
    # Lấy thông tin user từ database
    try:
        user = Users.objects.get(id=user_data.get('user_id'))
    except Users.DoesNotExist:
        return redirect("login")
    
    if request.method == "POST":
        # Lấy dữ liệu từ form
        full_name = request.POST.get("full_name", "").strip()
        phone = request.POST.get("phone", "").strip()
        address = request.POST.get("address", "").strip()
        
        # Cập nhật thông tin user
        user.full_name = full_name
        user.phone = phone
        user.address = address
        user.save()
        
        # Redirect về profile với thông báo thành công
        return redirect("profile")
    
    context = {
        "user": user_data,
        "user_details": user,
    }
    return render(request, "profile/edit_profile.html", context)


def product_detail(request, product_id):
    """Trang chi tiết sản phẩm"""
    token = request.COOKIES.get("jwt")
    user_data = decode_jwt(token) if token else None
    
    try:
        # Lấy sản phẩm với tất cả thông tin liên quan
        product = Product.objects.select_related('category').prefetch_related(
             'variants'
        ).get(id=product_id)
    except Product.DoesNotExist:
        # Nếu không tìm thấy sản phẩm, redirect về home
        return redirect("home")
    
    # Lấy các sản phẩm liên quan (cùng category)
    related_products = Product.objects.filter(
        category=product.category
    ).exclude(id=product_id).prefetch_related('variants')[:4]
    
    # Lấy dữ liệu reviews và rating stats
    reviews = Reviews.objects.filter(product=product).select_related('user')
    
    # Tính toán rating stats
    total_reviews = reviews.count()
    if total_reviews > 0:
        avg_rating = reviews.aggregate(avg=models.Avg('rating'))['avg']
        avg_rating = round(avg_rating, 1) if avg_rating else 0.0
        
        # Phân bố rating
        rating_distribution = {}
        for i in range(1, 6):
            rating_distribution[str(i)] = reviews.filter(rating=i).count()
        
        # Reviews có comment
        with_comment = reviews.exclude(comment='').count()
        
        # Reviews có media (tạm thời = 0 vì chưa có field media)
        with_media = 0
    else:
        avg_rating = 0.0
        rating_distribution = {'1': 0, '2': 0, '3': 0, '4': 0, '5': 0}
        with_comment = 0
        with_media = 0
    
    context = {
        "user": user_data,
        "product": product,
        "related_products": related_products,
        "reviews": reviews,
        "rating_stats": {
            "avg_rating": avg_rating,
            "total_reviews": total_reviews,
            "rating_distribution": rating_distribution,
            "with_comment": with_comment,
            "with_media": with_media,
        }
    }
    return render(request, "app/product_detail.html", context)


def cart_view(request):
    """Trang giỏ hàng"""


    token = request.COOKIES.get("jwt")
    user_data = decode_jwt(token) if token else None
    
    if not user_data:
        return redirect("login")
    
    try:
        user = Users.objects.get(id=user_data.get('user_id'))
    except Users.DoesNotExist:
        return redirect("login")
    
    # Lấy giỏ hàng của user
    try:
        cart = Cart.objects.prefetch_related('items__product', 'items').get(user=user)
    except Cart.DoesNotExist:
        cart = None
    
    context = {
        "user": user_data,
        "cart": cart,
    }
    return render(request, "app/cart.html", context)

logger = logging.getLogger(__name__)

@csrf_exempt
def add_to_cart(request):
    """Thêm sản phẩm vào giỏ hàng"""
    logger.info(f"add_to_cart called with method: {request.method}")
    
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)
    
    token = request.COOKIES.get("jwt")
    logger.info(f"JWT token from cookie: {token}")
    
    user_data = decode_jwt(token) if token else None
    logger.info(f"Decoded user data: {user_data}")
    
    if not user_data:
        return JsonResponse({"error": "Chưa đăng nhập"}, status=401)
    
    try:
        user = Users.objects.get(id=user_data.get('user_id'))
        logger.info(f"Found user: {user.username}")
    except Users.DoesNotExist:
        logger.error(f"User not found with ID: {user_data.get('user_id')}")
        return JsonResponse({"error": "User không tồn tại"}, status=404)
    
    # Lấy dữ liệu từ request
    product_id = request.POST.get('product_id')
    variant_id = request.POST.get('variant_id')  # Có thể null
    quantity = int(request.POST.get('quantity', 1))
    
    logger.info(f"Request data - product_id: {product_id}, variant_id: {variant_id}, quantity: {quantity}")
    
    if not product_id:
        return JsonResponse({"error": "Thiếu product_id"}, status=400)
    
    try:
        product = Product.objects.get(id=product_id)
        logger.info(f"Found product: {product.name}")
    except Product.DoesNotExist:
        logger.error(f"Product not found with ID: {product_id}")
        return JsonResponse({"error": "Sản phẩm không tồn tại"}, status=404)
    
    # Lấy hoặc tạo giỏ hàng
    cart, created = Cart.objects.get_or_create(user=user)
    logger.info(f"Cart {'created' if created else 'found'} for user: {user.username}")
    
    # Lấy variant nếu có
    variant = None
    if variant_id:
        try:
            variant = ProductVariant.objects.get(id=variant_id, product=product)
            logger.info(f"Found variant: {variant}")
        except ProductVariant.DoesNotExist:
            logger.error(f"Variant not found with ID: {variant_id}")
            return JsonResponse({"error": "Variant không tồn tại"}, status=404)
    
    # Kiểm tra stock
    if variant:
        if variant.stock < quantity:
            return JsonResponse({"error": f"Chỉ còn {variant.stock} sản phẩm"}, status=400)
    else:
        if product.stock < quantity:
            return JsonResponse({"error": f"Chỉ còn {product.stock} sản phẩm"}, status=400)
    
    try:
        # Thêm hoặc cập nhật item trong giỏ hàng
        cart_item, created = CartItem.objects.get_or_create(
            cart=cart,
            product=product,
            variant=variant,
            defaults={'quantity': quantity, 'price': product.price}
        )
        
        if not created:
            cart_item.quantity += quantity
            cart_item.price = product.price
            cart_item.save()
        
        logger.info(f"CartItem {'created' if created else 'updated'}: {cart_item}")
        
        return JsonResponse({
            "success": True,
            "message": "Đã thêm vào giỏ hàng",
            "cart_total": cart.total_items
        })
        
    except Exception as e:
        logger.error(f"Error adding to cart: {str(e)}")
        return JsonResponse({"error": "Có lỗi xảy ra khi thêm vào giỏ hàng"}, status=500)


@csrf_exempt
def update_cart_item(request):
    """Cập nhật số lượng sản phẩm trong giỏ hàng"""
    logger.info(f"update_cart_item called with method: {request.method}")
    
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)
    
    token = request.COOKIES.get("jwt")
    user_data = decode_jwt(token) if token else None
    
    if not user_data:
        return JsonResponse({"error": "Chưa đăng nhập"}, status=401)
    
    try:
        user = Users.objects.get(id=user_data.get('user_id'))
    except Users.DoesNotExist:
        return JsonResponse({"error": "User không tồn tại"}, status=404)
    
    item_id = request.POST.get('item_id')
    quantity = int(request.POST.get('quantity', 1))
    
    logger.info(f"Update request - item_id: {item_id}, quantity: {quantity}")
    
    if not item_id or quantity < 1:
        return JsonResponse({"error": "Dữ liệu không hợp lệ"}, status=400)
    
    try:
        cart_item = CartItem.objects.select_related('cart', 'product', 'variant').get(
            id=item_id, 
            cart__user=user
        )
        logger.info(f"Found cart item: {cart_item}")
    except CartItem.DoesNotExist:
        logger.error(f"Cart item not found with ID: {item_id}")
        return JsonResponse({"error": "Sản phẩm không tồn tại trong giỏ hàng"}, status=404)

    if quantity < 1:
        cart_item.delete()
        return JsonResponse({
            "success": True,
            "message": "Đã xóa sản phẩm khỏi giỏ hàng",
            "cart_total": cart_item.cart.total_items
        })
    
    # Kiểm tra stock
    if cart_item.variant:
        if cart_item.variant.stock < quantity:
            return JsonResponse({"error": f"Chỉ còn {cart_item.variant.stock} sản phẩm"}, status=400)
    else:
        if cart_item.product.stock < quantity:
            return JsonResponse({"error": f"Chỉ còn {cart_item.product.stock} sản phẩm"}, status=400)
    
    cart_item.quantity = quantity
    cart_item.save()
    
    logger.info(f"Cart item updated successfully")
    
    return JsonResponse({
        "success": True,
        "message": "Đã cập nhật số lượng",
        "cart_total": cart_item.cart.total_items
    })


@csrf_exempt
def remove_cart_item(request):
    """Xóa sản phẩm khỏi giỏ hàng"""
    logger.info(f"remove_cart_item called with method: {request.method}")
    
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)

    token = request.COOKIES.get("jwt")
    user_data = decode_jwt(token) if token else None
    if not user_data:
        return JsonResponse({"error": "Chưa đăng nhập"}, status=401)

    try:
        user = Users.objects.get(id=user_data.get('user_id'))
    except Users.DoesNotExist:
        return JsonResponse({"error": "User không tồn tại"}, status=404)

    item_id = request.POST.get('item_id')
    logger.info(f"Remove request - item_id: {item_id}")
    
    if not item_id:
        return JsonResponse({"error": "Thiếu item_id"}, status=400)

    try:
        cart_item = CartItem.objects.select_related('cart').get(id=item_id, cart__user=user)
        cart_item.delete()
        logger.info(f"Cart item removed successfully")
        return JsonResponse({"success": True, "message": "Đã xóa sản phẩm khỏi giỏ hàng"})
    except CartItem.DoesNotExist:
        logger.error(f"Cart item not found with ID: {item_id}")
        return JsonResponse({"error": "Sản phẩm không tồn tại trong giỏ hàng"}, status=404)


def add_product(request):
    """Trang thêm sản phẩm mới cho admin"""
    token = request.COOKIES.get("jwt")
    user_data = decode_jwt(token) if token else None

    if not user_data or user_data.get("role") != "admin":
        return redirect("login")

    # Lấy tất cả categories để hiển thị trong dropdown
    from .models import Category
    categories = Category.objects.all()
    
    context = {
        "user": user_data,
        "categories": categories,
    }
    return render(request, "admin/add_product.html", context)


@csrf_exempt
def create_product(request):
    """Xử lý tạo sản phẩm mới"""
    token = request.COOKIES.get("jwt")
    user_data = decode_jwt(token) if token else None

    if not user_data or user_data.get("role") != "admin":
        return redirect("login")

    if request.method == "POST":
        try:
            # Lấy dữ liệu từ form
            name = request.POST.get("name", "").strip()
            description = request.POST.get("description", "").strip()
            price = request.POST.get("price", "0")
            stock = request.POST.get("stock", "0")
            brand = request.POST.get("brand", "").strip()
            category_id = request.POST.get("category")
            image_url = request.POST.get("image_url", "").strip()

            # Validation
            if not name:
                return render(request, "admin/add_product.html", {
                    "error": "Tên sản phẩm không được để trống!",
                    "categories": Category.objects.all(),
                    "user": user_data
                })

            try:
                price = float(price)
                stock = int(stock)
            except ValueError:
                return render(request, "admin/add_product.html", {
                    "error": "Giá và số lượng phải là số hợp lệ!",
                    "categories": Category.objects.all(),
                    "user": user_data
                })

            # Lấy category nếu có
            category = None
            if category_id:
                try:
                    category = Category.objects.get(id=category_id)
                except Category.DoesNotExist:
                    pass

            # Tạo sản phẩm mới
            product = Product.objects.create(
                name=name,
                description=description,
                price=price,
                stock=stock,
                brand=brand,
                category=category,
                image_url=image_url if image_url else None
            )

            # Xử lý variants nếu có
            variant_sizes = request.POST.getlist("variant_size")
            variant_colors = request.POST.getlist("variant_color")
            variant_stocks = request.POST.getlist("variant_stock")

            # Tạo variants nếu có dữ liệu
            if variant_sizes and variant_sizes[0]:  # Kiểm tra có variant không
                for i, size in enumerate(variant_sizes):
                    if size.strip():  # Chỉ tạo variant nếu size không rỗng
                        color = variant_colors[i] if i < len(variant_colors) else ""
                        variant_stock = variant_stocks[i] if i < len(variant_stocks) else "0"
                        
                        try:
                            variant_stock = int(variant_stock)
                        except ValueError:
                            variant_stock = 0

                        ProductVariant.objects.create(
                            product=product,
                            size=size.strip(),
                            color=color.strip(),
                            stock=variant_stock
                        )

            return redirect("admin_products")

        except Exception as e:
            logger.error(f"Error creating product: {str(e)}")
            return render(request, "admin/add_product.html", {
                "error": "Có lỗi xảy ra khi tạo sản phẩm!",
                "categories": Category.objects.all(),
                "user": user_data
            })

    return redirect("add_product")


@csrf_exempt
def delete_product(request):
    """Xóa sản phẩm (API endpoint)"""
    token = request.COOKIES.get("jwt")
    user_data = decode_jwt(token) if token else None

    if not user_data or user_data.get("role") != "admin":
        return JsonResponse({"error": "Không có quyền truy cập"}, status=403)

    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)

    try:
        product_id = request.POST.get('product_id')
        if not product_id:
            return JsonResponse({"error": "Thiếu product_id"}, status=400)

        # Lấy sản phẩm cần xóa
        product = Product.objects.get(id=product_id)
        product_name = product.name
        
        # Xóa sản phẩm (cascade sẽ tự động xóa variants và cart items)
        product.delete()
        
        logger.info(f"Product '{product_name}' (ID: {product_id}) deleted by admin {user_data.get('username')}")
        
        return JsonResponse({
            "success": True,
            "message": f"Đã xóa sản phẩm '{product_name}' thành công"
        })

    except Product.DoesNotExist:
        logger.error(f"Product not found with ID: {product_id}")
        return JsonResponse({"error": "Sản phẩm không tồn tại"}, status=404)
    except Exception as e:
        logger.error(f"Error deleting product: {str(e)}")
        return JsonResponse({"error": "Có lỗi xảy ra khi xóa sản phẩm"}, status=500)


def edit_product(request, product_id):
    """Trang chỉnh sửa sản phẩm cho admin"""
    token = request.COOKIES.get("jwt")
    user_data = decode_jwt(token) if token else None

    if not user_data or user_data.get("role") != "admin":
        return redirect("login")

    try:
        # Lấy sản phẩm cần chỉnh sửa
        product = Product.objects.select_related('category').prefetch_related('variants').get(id=product_id)
    except Product.DoesNotExist:
        return redirect("admin_products")

    # Lấy tất cả categories để hiển thị trong dropdown
    from .models import Category
    categories = Category.objects.all()
    
    context = {
        "user": user_data,
        "product": product,
        "categories": categories,
    }
    return render(request, "admin/edit_product.html", context)


@csrf_exempt
def update_product(request, product_id):
    """Xử lý cập nhật sản phẩm"""
    token = request.COOKIES.get("jwt")
    user_data = decode_jwt(token) if token else None

    if not user_data or user_data.get("role") != "admin":
        return redirect("login")

    try:
        product = Product.objects.get(id=product_id)
    except Product.DoesNotExist:
        return redirect("admin_products")

    if request.method == "POST":
        try:
            # Lấy dữ liệu từ form
            name = request.POST.get("name", "").strip()
            description = request.POST.get("description", "").strip()
            price = request.POST.get("price", "0")
            stock = request.POST.get("stock", "0")
            brand = request.POST.get("brand", "").strip()
            category_id = request.POST.get("category")
            image_url = request.POST.get("image_url", "").strip()

            # Validation
            if not name:
                return render(request, "admin/edit_product.html", {
                    "error": "Tên sản phẩm không được để trống!",
                    "product": product,
                    "categories": Category.objects.all(),
                    "user": user_data
                })

            try:
                price = float(price)
                stock = int(stock)
            except ValueError:
                return render(request, "admin/edit_product.html", {
                    "error": "Giá và số lượng phải là số hợp lệ!",
                    "product": product,
                    "categories": Category.objects.all(),
                    "user": user_data
                })

            # Lấy category nếu có
            category = None
            if category_id:
                try:
                    category = Category.objects.get(id=category_id)
                except Category.DoesNotExist:
                    pass

            # Cập nhật thông tin sản phẩm
            product.name = name
            product.description = description
            product.price = price
            product.stock = stock
            product.brand = brand
            product.category = category
            product.image_url = image_url if image_url else None
            product.save()

            # Xử lý cập nhật variants
            # Xóa tất cả variants cũ
            product.variants.all().delete()

            # Tạo variants mới nếu có dữ liệu
            variant_sizes = request.POST.getlist("variant_size")
            variant_colors = request.POST.getlist("variant_color")
            variant_stocks = request.POST.getlist("variant_stock")

            if variant_sizes and variant_sizes[0]:  # Kiểm tra có variant không
                for i, size in enumerate(variant_sizes):
                    if size.strip():  # Chỉ tạo variant nếu size không rỗng
                        color = variant_colors[i] if i < len(variant_colors) else ""
                        variant_stock = variant_stocks[i] if i < len(variant_stocks) else "0"
                        
                        try:
                            variant_stock = int(variant_stock)
                        except ValueError:
                            variant_stock = 0

                        ProductVariant.objects.create(
                            product=product,
                            size=size.strip(),
                            color=color.strip(),
                            stock=variant_stock
                        )

            logger.info(f"Product '{product.name}' (ID: {product_id}) updated by admin {user_data.get('username')}")
            return redirect("admin_products")

        except Exception as e:
            logger.error(f"Error updating product: {str(e)}")
            return render(request, "admin/edit_product.html", {
                "error": "Có lỗi xảy ra khi cập nhật sản phẩm!",
                "product": product,
                "categories": Category.objects.all(),
                "user": user_data
            })

    return redirect("edit_product", product_id=product_id)


def orders_list(request):
    """Danh sách đơn hàng của customer"""
    token = request.COOKIES.get("jwt")
    user_data = decode_jwt(token) if token else None
    
    if not user_data:
        return redirect("login")
    
    try:
        user = Users.objects.get(id=user_data.get('user_id'))
    except Users.DoesNotExist:
        return redirect("login")
    
    # Lấy tất cả đơn hàng của user, sắp xếp theo ngày mới nhất
    orders = Order.objects.filter(user=user).prefetch_related('items').order_by('-order_date')
    
    context = {
        "user": user_data,
        "user_details": user,
        "orders": orders,
    }
    return render(request, "orders/orders_list.html", context)


def order_detail(request, order_id):
    """Chi tiết đơn hàng của customer"""
    token = request.COOKIES.get("jwt")
    user_data = decode_jwt(token) if token else None
    
    if not user_data:
        return redirect("login")
    
    try:
        user = Users.objects.get(id=user_data.get('user_id'))
        # Chỉ cho phép xem đơn hàng của chính mình
        order = Order.objects.select_related('user').prefetch_related(
            'items__product', 'items'
        ).get(id=order_id, user=user)
    except (Users.DoesNotExist, Order.DoesNotExist):
        return redirect("orders_list")
    
    context = {
        "user": user_data,
        "user_details": user,
        "order": order,
    }
    return render(request, "orders/order_detail.html", context)


def admin_orders(request):
    """Trang quản lý đơn hàng cho admin"""
    token = request.COOKIES.get("jwt")
    user_data = decode_jwt(token) if token else None

    if not user_data or user_data.get("role") != "admin":
        return redirect("login")

    # Lấy tất cả đơn hàng với thông tin liên quan
    orders = Order.objects.select_related('user').prefetch_related('items__product').order_by('-order_date')
    
    # Thống kê
    total_orders = orders.count()
    pending_orders = orders.filter(status='pending').count()
    processing_orders = orders.filter(status='processing').count()
    shipped_orders = orders.filter(status='shipped').count()
    delivered_orders = orders.filter(status='delivered').count()
    cancelled_orders = orders.filter(status='cancelled').count()
    
    # Tính tổng doanh thu
    total_revenue = sum(order.total_amount for order in orders.filter(status='delivered'))
    
    context = {
        "user": user_data,
        "orders": orders,
        "total_orders": total_orders,
        "pending_orders": pending_orders,
        "processing_orders": processing_orders,
        "shipped_orders": shipped_orders,
        "delivered_orders": delivered_orders,
        "cancelled_orders": cancelled_orders,
        "total_revenue": total_revenue,
    }
    return render(request, "admin/admin_orders.html", context)


def admin_order_detail(request, order_id):
    """Chi tiết đơn hàng cho admin"""
    token = request.COOKIES.get("jwt")
    user_data = decode_jwt(token) if token else None

    if not user_data or user_data.get("role") != "admin":
        return redirect("login")

    try:
        order = Order.objects.select_related('user').prefetch_related(
            'items__product'
        ).get(id=order_id)
    except Order.DoesNotExist:
        return redirect("admin_orders")
    
    context = {
        "user": user_data,
        "order": order,
    }
    return render(request, "admin/admin_order_detail.html", context)

@csrf_exempt
def update_order_status(request):
    """API endpoint để cập nhật trạng thái đơn hàng"""
    token = request.COOKIES.get("jwt")
    user_data = decode_jwt(token) if token else None

    if not user_data or user_data.get("role") != "admin":
        return JsonResponse({"error": "Không có quyền truy cập"}, status=403)

    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)

    try:
        order_id = request.POST.get('order_id')
        new_status = request.POST.get('status')
        new_payment_status = request.POST.get('payment_status')
        
        if not order_id:
            return JsonResponse({"error": "Thiếu order_id"}, status=400)

        # Lấy đơn hàng cần cập nhật
        order = Order.objects.get(id=order_id)
        
        # Cập nhật trạng thái đơn hàng nếu có
        if new_status and new_status in [choice[0] for choice in Order.STATUS_CHOICES]:
            old_status = order.status
            order.status = new_status
            order.save()
            
            # Nếu chuyển sang "delivered" và trước đó chưa phải "delivered", giảm tồn kho
            if new_status == 'delivered' and old_status != 'delivered':
                try:
                    # Lấy tất cả OrderItem của đơn hàng
                    order_items = order.items.all()
                    
                    for item in order_items:
                        # Giảm tồn kho của sản phẩm
                        if item.product.stock >= item.quantity:
                            item.product.stock -= item.quantity
                            item.product.save()
                            logger.info(f"Reduced stock for product {item.product.name} by {item.quantity}")
                        else:
                            logger.warning(f"Insufficient stock for product {item.product.name}")
                    
                    logger.info(f"Stock updated for order {order_id} when status changed to delivered")
                    
                except Exception as stock_error:
                    logger.error(f"Error updating stock for order {order_id}: {str(stock_error)}")
            
            logger.info(f"Order {order_id} status changed from {old_status} to {new_status} by admin {user_data.get('username')}")
            
            return JsonResponse({
                "success": True,
                "message": f"Đã cập nhật trạng thái đơn hàng từ '{dict(Order.STATUS_CHOICES).get(old_status)}' thành '{dict(Order.STATUS_CHOICES).get(new_status)}'"
            })
        
        # Cập nhật trạng thái thanh toán nếu có
        elif new_payment_status and new_payment_status in [choice[0] for choice in Order.PAYMENT_STATUS_CHOICES]:
            old_payment_status = order.payment_status
            logger.info(f"Updating payment status from '{old_payment_status}' to '{new_payment_status}' for order {order_id}")
            logger.info(f"Available payment status choices: {[choice[0] for choice in Order.PAYMENT_STATUS_CHOICES]}")
            
            try:
                order.payment_status = new_payment_status
                order.save()
                
                logger.info(f"Order {order_id} payment status changed from {old_payment_status} to {new_payment_status} by admin {user_data.get('username')}")
                
                return JsonResponse({
                    "success": True,
                    "message": f"Đã cập nhật trạng thái thanh toán từ '{dict(Order.PAYMENT_STATUS_CHOICES).get(old_payment_status)}' thành '{dict(Order.PAYMENT_STATUS_CHOICES).get(new_payment_status)}'"
                })
            except Exception as save_error:
                logger.error(f"Error saving order {order_id}: {str(save_error)}")
                return JsonResponse({"error": f"Lỗi khi lưu đơn hàng: {str(save_error)}"}, status=500)
        
        else:
            return JsonResponse({"error": "Trạng thái không hợp lệ"}, status=400)

    except Order.DoesNotExist:
        logger.error(f"Order not found with ID: {order_id}")
        return JsonResponse({"error": "Đơn hàng không tồn tại"}, status=404)
    except Exception as e:
        logger.error(f"Error updating order status: {str(e)}")
        return JsonResponse({"error": "Có lỗi xảy ra khi cập nhật đơn hàng"}, status=500)


@csrf_exempt
def create_order(request):
    """Tạo đơn hàng từ giỏ hàng"""
    token = request.COOKIES.get("jwt")
    user_data = decode_jwt(token) if token else None
    
    if not user_data:
        return JsonResponse({"error": "Chưa đăng nhập"}, status=401)
    
    try:
        user = Users.objects.get(id=user_data.get('user_id'))
    except Users.DoesNotExist:
        return JsonResponse({"error": "User không tồn tại"}, status=404)
    
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)
    
    try:
        # Lấy dữ liệu từ form
        shipping_address = request.POST.get('shipping_address', '').strip()
        payment_method = request.POST.get('payment_method', 'COD')
        
        if not shipping_address:
            return JsonResponse({"error": "Vui lòng nhập địa chỉ giao hàng"}, status=400)
        
        # Lấy giỏ hàng của user
        try:
            cart = Cart.objects.prefetch_related('items__product', 'items__variant').get(user=user)
        except Cart.DoesNotExist:
            return JsonResponse({"error": "Giỏ hàng trống"}, status=400)
        
        if not cart.items.exists():
            return JsonResponse({"error": "Giỏ hàng trống"}, status=400)
        
        # Kiểm tra stock cho tất cả sản phẩm
        for item in cart.items.all():
            if item.variant:
                if item.variant.stock < item.quantity:
                    return JsonResponse({
                        "error": f"Sản phẩm {item.product.name} chỉ còn {item.variant.stock} sản phẩm"
                    }, status=400)
            else:
                if item.product.stock < item.quantity:
                    return JsonResponse({
                        "error": f"Sản phẩm {item.product.name} chỉ còn {item.product.stock} sản phẩm"
                    }, status=400)
        
        # Tạo đơn hàng mới
        order = Order.objects.create(
            user=user,
            total_amount=cart.total_price,
            shipping_address=shipping_address,
            payment_method=payment_method,
            payment_status='unpaid' if payment_method == 'COD' else 'pending'
        )
        
        # Tạo OrderItem cho mỗi CartItem
        for item in cart.items.all():
            OrderItem.objects.create(
                order=order,
                product=item.product,
                quantity=item.quantity,
                price=item.product.price
            )
        
        # Xử lý theo phương thức thanh toán
        if payment_method == 'COD':
            # COD: Không giảm tồn kho ngay, sẽ giảm khi chuyển sang "delivered"
            cart.delete()
            
            logger.info(f"Order #{order.id} created by user {user.username} with {order.items.count()} items (COD)")
            
            return JsonResponse({
                "success": True,
                "message": f"Đặt hàng thành công! Mã đơn hàng: #{order.id}",
                "order_id": order.id,
                "payment_method": "COD"
            })
        
        elif payment_method == 'VNPAY':
            # VNPay: Tạo URL thanh toán và giữ nguyên giỏ hàng
            from .utils import vnpay_payment_url
            
            order_info = f"Thanh toan don hang #{order.id}"
            return_url = f"http://127.0.0.1:8000/payment/vnpay-return/"
            
            payment_url = vnpay_payment_url(
                order_id=order.id,
                amount=cart.total_price,
                order_info=order_info,
                return_url=return_url
            )
            
            logger.info(f"Order #{order.id} created by user {user.username} with {order.items.count()} items (VNPay)")
            
            return JsonResponse({
                "success": True,
                "message": "Chuyển hướng đến VNPay để thanh toán",
                "order_id": order.id,
                "payment_method": "VNPAY",
                "payment_url": payment_url
            })
        
        else:
            # Các phương thức khác: Không giảm tồn kho ngay, sẽ giảm khi chuyển sang "delivered"
            cart.delete()
            
            return JsonResponse({
                "success": True,
                "message": f"Đặt hàng thành công! Mã đơn hàng: #{order.id}",
                "order_id": order.id,
                "payment_method": payment_method
            })
        
    except Exception as e:
        logger.error(f"Error creating order: {str(e)}")
        return JsonResponse({"error": "Có lỗi xảy ra khi tạo đơn hàng"}, status=500)


def debug_vnpay_hash(request):
    """Debug VNPay hash generation"""
    from .vnpay_utils import VNPay, get_client_ip
    
    # Test data giống như trong payment
    vnp = VNPay()
    vnp.requestData['vnp_Version'] = '2.1.0'
    vnp.requestData['vnp_Command'] = 'pay'
    vnp.requestData['vnp_TmnCode'] = settings.VNPAY_TMN_CODE
    vnp.requestData['vnp_Amount'] = 19900000  # 199,000 VND
    vnp.requestData['vnp_CurrCode'] = 'VND'
    vnp.requestData['vnp_TxnRef'] = '10'
    vnp.requestData['vnp_OrderInfo'] = 'Thanh toan don hang 1 san pham - Ha Noi'
    vnp.requestData['vnp_OrderType'] = 'other'
    vnp.requestData['vnp_Locale'] = 'vn'
    vnp.requestData['vnp_CreateDate'] = datetime.now().strftime('%Y%m%d%H%M%S')
    vnp.requestData['vnp_IpAddr'] = get_client_ip(request)
    vnp.requestData['vnp_ReturnUrl'] = settings.VNPAY_RETURN_URL
    
    # Thời gian hết hạn
    from datetime import timedelta
    expire_date = datetime.now() + timedelta(minutes=15)
    vnp.requestData['vnp_ExpireDate'] = expire_date.strftime('%Y%m%d%H%M%S')
    
    # Tạo hash
    import urllib.parse
    import hashlib
    import hmac
    
    # Loại bỏ vnp_SecureHashType
    data_for_hash = {k: v for k, v in vnp.requestData.items() if k != 'vnp_SecureHashType'}
    
    # Sắp xếp theo alphabet
    sorted_data = dict(sorted(data_for_hash.items()))
    
    # Tạo query string
    query_string = urllib.parse.urlencode(sorted_data)
    
    # Tạo hash
    hash_data = query_string
    vnp_secure_hash = hmac.new(
        settings.VNPAY_HASH_SECRET_KEY.encode('utf-8'),
        hash_data.encode('utf-8'),
        hashlib.sha512
    ).hexdigest()
    
    # Tạo URL
    payment_url = settings.VNPAY_PAYMENT_URL + '?' + query_string + '&vnp_SecureHash=' + vnp_secure_hash
    
    return JsonResponse({
        'request_data': vnp.requestData,
        'sorted_data': sorted_data,
        'query_string': query_string,
        'hash_data': hash_data,
        'vnp_secure_hash': vnp_secure_hash,
        'payment_url': payment_url,
        'settings': {
            'VNPAY_TMN_CODE': settings.VNPAY_TMN_CODE,
            'VNPAY_HASH_SECRET_KEY': settings.VNPAY_HASH_SECRET_KEY[:10] + '...',  # Chỉ hiển thị 10 ký tự đầu
            'VNPAY_PAYMENT_URL': settings.VNPAY_PAYMENT_URL,
            'VNPAY_RETURN_URL': settings.VNPAY_RETURN_URL,
        }
    })


def test_vnpay(request):
    """Test VNPay integration"""
    from .vnpay_utils import VNPay, get_client_ip
    
    # Test data
    vnp = VNPay()
    vnp.requestData['vnp_Version'] = '2.1.0'
    vnp.requestData['vnp_Command'] = 'pay'
    vnp.requestData['vnp_TmnCode'] = settings.VNPAY_TMN_CODE
    vnp.requestData['vnp_Amount'] = 100000  # 100,000 VND
    vnp.requestData['vnp_CurrCode'] = 'VND'
    vnp.requestData['vnp_TxnRef'] = 'TEST_' + str(int(datetime.now().timestamp()))
    vnp.requestData['vnp_OrderInfo'] = 'Test payment'
    vnp.requestData['vnp_OrderType'] = 'other'
    vnp.requestData['vnp_Locale'] = 'vn'
    vnp.requestData['vnp_CreateDate'] = datetime.now().strftime('%Y%m%d%H%M%S')
    vnp.requestData['vnp_IpAddr'] = get_client_ip(request)
    vnp.requestData['vnp_ReturnUrl'] = settings.VNPAY_RETURN_URL
    
    # Thêm các tham số bắt buộc khác
    from datetime import timedelta
    expire_date = datetime.now() + timedelta(minutes=15)
    vnp.requestData['vnp_ExpireDate'] = expire_date.strftime('%Y%m%d%H%M%S')
    vnp.requestData['vnp_SecureHashType'] = 'SHA512'
    
    vnpay_payment_url = vnp.get_payment_url(settings.VNPAY_PAYMENT_URL, settings.VNPAY_HASH_SECRET_KEY)
    
    return JsonResponse({
        'vnpay_url': vnpay_payment_url,
        'request_data': vnp.requestData,
        'settings': {
            'VNPAY_TMN_CODE': settings.VNPAY_TMN_CODE,
            'VNPAY_PAYMENT_URL': settings.VNPAY_PAYMENT_URL,
            'VNPAY_RETURN_URL': settings.VNPAY_RETURN_URL,
        }
    })


def payment(request):
    """View xử lý thanh toán VNPay"""
    if request.method == 'POST':
        # Process input data and build url payment
        from .vnpay_utils import PaymentForm, VNPay, get_client_ip
        
        form = PaymentForm(request.POST)
        if form.is_valid():
            order_type = form.cleaned_data['order_type']
            order_id = form.cleaned_data['order_id']
            amount = form.cleaned_data['amount']
            order_desc = form.cleaned_data['order_desc']
            bank_code = form.cleaned_data['bank_code']
            language = form.cleaned_data['language']
            ipaddr = get_client_ip(request)
            
            # Lấy thông tin user từ token
            token = request.COOKIES.get("jwt")
            user_data = decode_jwt(token) if token else None
            
            if not user_data:
                return JsonResponse({"error": "Chưa đăng nhập"}, status=401)
            
            try:
                user = Users.objects.get(id=user_data.get('user_id'))
            except Users.DoesNotExist:
                return JsonResponse({"error": "User không tồn tại"}, status=404)
            
            # Tạo đơn hàng trước khi redirect đến VNPay
            try:
                # Lấy giỏ hàng
                cart = Cart.objects.prefetch_related('items__product', 'items__variant').get(user=user)
                
                if not cart.items.exists():
                    return JsonResponse({"error": "Giỏ hàng trống"}, status=400)
                
                # Kiểm tra stock
                for item in cart.items.all():
                    if item.variant:
                        if item.variant.stock < item.quantity:
                            return JsonResponse({
                                "error": f"Sản phẩm {item.product.name} chỉ còn {item.variant.stock} sản phẩm"
                            }, status=400)
                    else:
                        if item.product.stock < item.quantity:
                            return JsonResponse({
                                "error": f"Sản phẩm {item.product.name} chỉ còn {item.product.stock} sản phẩm"
                            }, status=400)
                
                # Tạo đơn hàng với status pending
                order = Order.objects.create(
                    user=user,
                    total_amount=amount,
                    shipping_address=order_desc.split(' - ')[-1] if ' - ' in order_desc else 'Địa chỉ không xác định',
                    payment_method='VNPAY',
                    payment_status='unpaid',  # Sử dụng 'unpaid' thay vì 'pending'
                    status='pending'
                )
                
                # Tạo OrderItem
                for item in cart.items.all():
                    OrderItem.objects.create(
                        order=order,
                        product=item.product,
                        quantity=item.quantity,
                        price=item.product.price
                    )
                
                # Cập nhật order_id để sử dụng ID thật của đơn hàng
                order_id = str(order.id)
                
                logger.info(f"Order #{order.id} created for VNPay payment by user {user.username}")
                
            except Cart.DoesNotExist:
                return JsonResponse({"error": "Giỏ hàng trống"}, status=400)
            except Exception as e:
                logger.error(f"Error creating order for VNPay: {str(e)}")
                return JsonResponse({"error": "Có lỗi xảy ra khi tạo đơn hàng"}, status=500)
            
            # Build URL Payment theo đúng chuẩn VNPay
            vnp = VNPay()
            
            # Tham số bắt buộc
            vnp.requestData['vnp_Version'] = '2.1.0'
            vnp.requestData['vnp_Command'] = 'pay'
            vnp.requestData['vnp_TmnCode'] = settings.VNPAY_TMN_CODE
            vnp.requestData['vnp_Amount'] = int(amount) * 100  # Chuyển sang xu
            vnp.requestData['vnp_CurrCode'] = 'VND'
            vnp.requestData['vnp_TxnRef'] = order_id
            vnp.requestData['vnp_OrderInfo'] = order_desc
            vnp.requestData['vnp_OrderType'] = order_type
            vnp.requestData['vnp_Locale'] = language if language else 'vn'
            vnp.requestData['vnp_CreateDate'] = datetime.now().strftime('%Y%m%d%H%M%S')
            vnp.requestData['vnp_IpAddr'] = ipaddr
            vnp.requestData['vnp_ReturnUrl'] = settings.VNPAY_RETURN_URL
            
            # Tham số tùy chọn
            if bank_code and bank_code.strip():
                vnp.requestData['vnp_BankCode'] = bank_code
            
            # Thời gian hết hạn (15 phút)
            from datetime import timedelta
            expire_date = datetime.now() + timedelta(minutes=15)
            vnp.requestData['vnp_ExpireDate'] = expire_date.strftime('%Y%m%d%H%M%S')
            
            vnpay_payment_url = vnp.get_payment_url(settings.VNPAY_PAYMENT_URL, settings.VNPAY_HASH_SECRET_KEY)
            print(vnpay_payment_url)
            
            # Redirect to VNPAY
            return redirect(vnpay_payment_url)
        else:
            print("Form input not validate")
            return JsonResponse({"error": "Form không hợp lệ"}, status=400)
    else:
        return render(request, "app/payment.html", {"title": "Thanh toán"})


def vnpay_return(request):
    """Xử lý callback từ VNPay"""
    try:
        # Log tất cả tham số từ VNPay
        logger.info(f"VNPay callback received: {dict(request.GET)}")
        
        # Xác thực kết quả thanh toán
        from .vnpay_utils import VNPay
        
        vnp = VNPay()
        result = vnp.verify_return(request.GET, settings.VNPAY_HASH_SECRET_KEY)
        
        logger.info(f"VNPay verification result: {result}")
        
        if not result['success']:
            logger.error(f"VNPay verification failed: {result.get('error')}")
            return render(request, 'app/payment_result.html', {
                'success': False,
                'message': 'Giao dịch không hợp lệ',
                'error': result.get('error', 'Unknown error')
            })
        
        order_id = result['order_id']
        response_code = result['response_code']
        
        # Kiểm tra mã phản hồi
        if response_code == '00':  # Thành công
            try:
                # Lấy đơn hàng
                order = Order.objects.get(id=order_id)
                
                # Cập nhật trạng thái thanh toán
                order.payment_status = 'paid'
                order.status = 'processing'  # Chuyển sang đang xử lý
                order.save()
                
                # Không giảm tồn kho ở đây, sẽ giảm khi chuyển sang "delivered"
                try:
                    cart = Cart.objects.get(user=order.user)
                    cart.delete()
                except Cart.DoesNotExist:
                    # Giỏ hàng đã bị xóa, không sao
                    pass
                
                logger.info(f"Order #{order_id} payment successful via VNPay")
                
                return render(request, 'app/payment_result.html', {
                    'success': True,
                    'message': f'Thanh toán thành công! Mã đơn hàng: #{order_id}',
                    'order_id': order_id,
                    'transaction_id': result['transaction_id'],
                    'amount': result['amount']
                })
                
            except Order.DoesNotExist:
                logger.error(f"Order not found with ID: {order_id}")
                return render(request, 'app/payment_result.html', {
                    'success': False,
                    'message': 'Không tìm thấy đơn hàng',
                    'error': f'Order ID {order_id} not found'
                })
        else:
            # Thanh toán thất bại
            return render(request, 'app/payment_result.html', {
                'success': False,
                'message': 'Thanh toán thất bại',
                'error': f'Mã lỗi: {response_code}'
            })
            
    except Exception as e:
        logger.error(f"Error processing VNPay return: {str(e)}")
        return render(request, 'app/payment_result.html', {
            'success': False,
            'message': 'Có lỗi xảy ra khi xử lý thanh toán',
            'error': str(e)
        })


@csrf_exempt
def remove_order(request):
    """Xóa đơn hàng của customer"""
    logger.info(f"remove_order called with method: {request.method}")

    # Lấy token JWT
    token = request.COOKIES.get("jwt")
    user_data = decode_jwt(token) if token else None
    if not user_data:
        return JsonResponse({"error": "Chưa đăng nhập"}, status=401)

    # Kiểm tra user
    try:
        user = Users.objects.get(id=user_data.get('user_id'))
    except Users.DoesNotExist:
        return JsonResponse({"error": "User không tồn tại"}, status=404)

    # Lấy order_id từ POST
    order_id = request.POST.get('order_id')
    logger.info(f"Remove request - order_id: {order_id}")
    
    if not order_id:
        return JsonResponse({"error": "Thiếu order_id"}, status=400)

    # Tìm và xóa đơn hàng
    try:
        order = Order.objects.get(id=order_id, user=user)
        # Đếm số OrderItem sẽ bị xóa
        items_count = order.items.count()
        order.delete()  # Cascade delete sẽ xóa cả OrderItem
        return JsonResponse({"success": True, "message": f"Đã xóa đơn hàng và {items_count} sản phẩm thành công"})
    except Order.DoesNotExist:
        logger.error(f"Order not found with ID: {order_id}")
        return JsonResponse({"error": "Đơn hàng không tồn tại"}, status=404)


@csrf_exempt
def add_review(request):
    """Thêm đánh giá sản phẩm"""
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)
    
    token = request.COOKIES.get("jwt")
    user_data = decode_jwt(token) if token else None
    
    if not user_data:
        return JsonResponse({"error": "Chưa đăng nhập"}, status=401)
    
    try:
        user = Users.objects.get(id=user_data.get('user_id'))
    except Users.DoesNotExist:
        return JsonResponse({"error": "User không tồn tại"}, status=404)
    
    # Lấy dữ liệu từ request
    product_id = request.POST.get('product_id')
    rating = request.POST.get('rating')
    comment = request.POST.get('comment', '').strip()
    
    if not product_id or not rating:
        return JsonResponse({"error": "Thiếu thông tin bắt buộc"}, status=400)
    
    try:
        product = Product.objects.get(id=product_id)
        rating = int(rating)
        
        # Kiểm tra rating hợp lệ
        if rating < 1 or rating > 5:
            return JsonResponse({"error": "Đánh giá phải từ 1 đến 5 sao"}, status=400)
        
        # Kiểm tra xem user đã đánh giá sản phẩm này chưa
        existing_review = Reviews.objects.filter(user=user, product=product).first()
        if existing_review:
            return JsonResponse({"error": "Bạn đã đánh giá sản phẩm này rồi"}, status=400)
        
        # Tạo review mới
        review = Reviews.objects.create(
            user=user,
            product=product,
            rating=rating,
            comment=comment
        )
        
        # Tính lại điểm trung bình của sản phẩm
        product_rating = Reviews.objects.filter(product=product).aggregate(
            avg_rating=models.Avg('rating'),
            total_reviews=models.Count('id')
        )
        
        logger.info(f"Review added by user {user.username} for product {product.name}")
        
        return JsonResponse({
            "success": True,
            "message": "Đánh giá thành công",
            "review": {
                "id": review.id,
                "rating": review.rating,
                "comment": review.comment,
                "created_at": review.created_at.strftime("%d/%m/%Y %H:%M"),
                "user_name": user.full_name or user.username
            },
            "product_stats": {
                "avg_rating": round(product_rating['avg_rating'] or 0, 1),
                "total_reviews": product_rating['total_reviews']
            }
        })
        
    except Product.DoesNotExist:
        return JsonResponse({"error": "Sản phẩm không tồn tại"}, status=404)
    except ValueError:
        return JsonResponse({"error": "Đánh giá phải là số"}, status=400)
    except Exception as e:
        logger.error(f"Error adding review: {str(e)}")
        return JsonResponse({"error": "Có lỗi xảy ra khi thêm đánh giá"}, status=500)


@csrf_exempt
def update_review(request):
    """Cập nhật đánh giá sản phẩm"""
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)
    
    token = request.COOKIES.get("jwt")
    user_data = decode_jwt(token) if token else None
    
    if not user_data:
        return JsonResponse({"error": "Chưa đăng nhập"}, status=401)
    
    try:
        user = Users.objects.get(id=user_data.get('user_id'))
    except Users.DoesNotExist:
        return JsonResponse({"error": "User không tồn tại"}, status=404)
    
    # Lấy dữ liệu từ request
    review_id = request.POST.get('review_id')
    rating = request.POST.get('rating')
    comment = request.POST.get('comment', '').strip()
    
    if not review_id or not rating:
        return JsonResponse({"error": "Thiếu thông tin bắt buộc"}, status=400)
    
    try:
        review = Reviews.objects.get(id=review_id, user=user)
        rating = int(rating)
        
        # Kiểm tra rating hợp lệ
        if rating < 1 or rating > 5:
            return JsonResponse({"error": "Đánh giá phải từ 1 đến 5 sao"}, status=400)
        
        # Cập nhật review
        review.rating = rating
        review.comment = comment
        review.save()
        
        # Tính lại điểm trung bình của sản phẩm
        product_rating = Reviews.objects.filter(product=review.product).aggregate(
            avg_rating=models.Avg('rating'),
            total_reviews=models.Count('id')
        )
        
        logger.info(f"Review updated by user {user.username} for product {review.product.name}")
        
        return JsonResponse({
            "success": True,
            "message": "Cập nhật đánh giá thành công",
            "review": {
                "id": review.id,
                "rating": review.rating,
                "comment": review.comment,
                "updated_at": review.updated_at.strftime("%d/%m/%Y %H:%M"),
                "user_name": user.full_name or user.username
            },
            "product_stats": {
                "avg_rating": round(product_rating['avg_rating'] or 0, 1),
                "total_reviews": product_rating['total_reviews']
            }
        })
        
    except Reviews.DoesNotExist:
        return JsonResponse({"error": "Đánh giá không tồn tại hoặc không có quyền sửa"}, status=404)
    except ValueError:
        return JsonResponse({"error": "Đánh giá phải là số"}, status=400)
    except Exception as e:
        logger.error(f"Error updating review: {str(e)}")
        return JsonResponse({"error": "Có lỗi xảy ra khi cập nhật đánh giá"}, status=500)


@csrf_exempt
def delete_review(request):
    """Xóa đánh giá sản phẩm"""
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)
    
    token = request.COOKIES.get("jwt")
    user_data = decode_jwt(token) if token else None
    
    if not user_data:
        return JsonResponse({"error": "Chưa đăng nhập"}, status=401)
    
    try:
        user = Users.objects.get(id=user_data.get('user_id'))
    except Users.DoesNotExist:
        return JsonResponse({"error": "User không tồn tại"}, status=404)
    
    # Lấy dữ liệu từ request
    review_id = request.POST.get('review_id')
    
    if not review_id:
        return JsonResponse({"error": "Thiếu review_id"}, status=400)
    
    try:
        review = Reviews.objects.get(id=review_id, user=user)
        product = review.product
        review.delete()
        
        # Tính lại điểm trung bình của sản phẩm
        product_rating = Reviews.objects.filter(product=product).aggregate(
            avg_rating=models.Avg('rating'),
            total_reviews=models.Count('id')
        )
        
        logger.info(f"Review deleted by user {user.username} for product {product.name}")
        
        return JsonResponse({
            "success": True,
            "message": "Xóa đánh giá thành công",
            "product_stats": {
                "avg_rating": round(product_rating['avg_rating'] or 0, 1),
                "total_reviews": product_rating['total_reviews']
            }
        })
        
    except Reviews.DoesNotExist:
        return JsonResponse({"error": "Đánh giá không tồn tại hoặc không có quyền xóa"}, status=404)
    except Exception as e:
        logger.error(f"Error deleting review: {str(e)}")
        return JsonResponse({"error": "Có lỗi xảy ra khi xóa đánh giá"}, status=500)


def get_product_reviews(request, product_id):
    """Lấy danh sách đánh giá của sản phẩm"""
    try:
        product = Product.objects.get(id=product_id)
    except Product.DoesNotExist:
        return JsonResponse({"error": "Sản phẩm không tồn tại"}, status=404)
    
    # Lấy tham số phân trang
    page = int(request.GET.get('page', 1))
    per_page = int(request.GET.get('per_page', 5))
    
    # Lấy reviews với thông tin user
    reviews = Reviews.objects.filter(product=product).select_related('user').order_by('-created_at')
    
    # Tính tổng số reviews
    total_reviews = reviews.count()
    
    # Phân trang
    start = (page - 1) * per_page
    end = start + per_page
    reviews_page = reviews[start:end]
    
    # Tính thống kê rating
    rating_stats = Reviews.objects.filter(product=product).aggregate(
        avg_rating=models.Avg('rating'),
        total_reviews=models.Count('id'),
        rating_5=models.Count('id', filter=models.Q(rating=5)),
        rating_4=models.Count('id', filter=models.Q(rating=4)),
        rating_3=models.Count('id', filter=models.Q(rating=3)),
        rating_2=models.Count('id', filter=models.Q(rating=2)),
        rating_1=models.Count('id', filter=models.Q(rating=1))
    )
    
    # Format reviews data
    reviews_data = []
    for review in reviews_page:
        reviews_data.append({
            "id": review.id,
            "rating": review.rating,
            "comment": review.comment,
            "created_at": review.created_at.strftime("%d/%m/%Y %H:%M"),
            "updated_at": review.updated_at.strftime("%d/%m/%Y %H:%M"),
            "user_name": review.user.full_name or review.user.username,
            "user_id": review.user.id
        })
    
    return JsonResponse({
        "success": True,
        "reviews": reviews_data,
        "pagination": {
            "current_page": page,
            "per_page": per_page,
            "total_reviews": total_reviews,
            "total_pages": (total_reviews + per_page - 1) // per_page,
            "has_next": end < total_reviews,
            "has_prev": page > 1
        },
        "rating_stats": {
            "avg_rating": round(rating_stats['avg_rating'] or 0, 1),
            "total_reviews": rating_stats['total_reviews'],
            "rating_distribution": {
                "5": rating_stats['rating_5'],
                "4": rating_stats['rating_4'],
                "3": rating_stats['rating_3'],
                "2": rating_stats['rating_2'],
                "1": rating_stats['rating_1']
            }
        }
    })


def admin_reviews(request):
    """Trang quản lý đánh giá cho admin"""
    token = request.COOKIES.get("jwt")
    user_data = decode_jwt(token) if token else None

    if not user_data or user_data.get("role") != "admin":
        return redirect("login")

    # Lấy tất cả reviews với thông tin liên quan
    reviews = Reviews.objects.select_related('user', 'product').order_by('-created_at')
    
    # Thống kê
    total_reviews = reviews.count()
    avg_rating = Reviews.objects.aggregate(avg=models.Avg('rating'))['avg'] or 0
    recent_reviews = reviews[:10]  # 10 reviews gần nhất
    
    # Thống kê theo rating
    rating_stats = Reviews.objects.aggregate(
        rating_5=models.Count('id', filter=models.Q(rating=5)),
        rating_4=models.Count('id', filter=models.Q(rating=4)),
        rating_3=models.Count('id', filter=models.Q(rating=3)),
        rating_2=models.Count('id', filter=models.Q(rating=2)),
        rating_1=models.Count('id', filter=models.Q(rating=1))
    )
    
    context = {
        "user": user_data,
        "reviews": reviews,
        "total_reviews": total_reviews,
        "avg_rating": round(avg_rating, 1),
        "recent_reviews": recent_reviews,
        "rating_stats": rating_stats,
    }
    return render(request, "admin/admin_reviews.html", context)


@csrf_exempt
def delete_review_admin(request):
    """Xóa đánh giá (API endpoint cho admin)"""
    token = request.COOKIES.get("jwt")
    user_data = decode_jwt(token) if token else None

    if not user_data or user_data.get("role") != "admin":
        return JsonResponse({"error": "Không có quyền truy cập"}, status=403)

    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)

    try:
        review_id = request.POST.get('review_id')
        if not review_id:
            return JsonResponse({"error": "Thiếu review_id"}, status=400)

        # Lấy review cần xóa
        review = Reviews.objects.get(id=review_id)
        review_info = f"{review.user.username} - {review.product.name} ({review.rating}⭐)"
        review.delete()
        
        logger.info(f"Review '{review_info}' (ID: {review_id}) deleted by admin {user_data.get('username')}")
        
        return JsonResponse({
            "success": True,
            "message": f"Đã xóa đánh giá thành công"
        })

    except Reviews.DoesNotExist:
        logger.error(f"Review not found with ID: {review_id}")
        return JsonResponse({"error": "Đánh giá không tồn tại"}, status=404)
    except Exception as e:
        logger.error(f"Error deleting review: {str(e)}")
        return JsonResponse({"error": "Có lỗi xảy ra khi xóa đánh giá"}, status=500)