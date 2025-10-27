from django.db import models

class Users(models.Model):
    id = models.AutoField(primary_key=True)
    username = models.CharField(max_length=100, unique=True)
    email = models.EmailField(max_length=150, unique=True)
    password = models.CharField(max_length=255)
    full_name = models.CharField(max_length=150, blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    role = models.CharField(max_length=20, choices=[('admin', 'admin'), ('customer', 'customer')], default='customer')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "Users"   # mapping đúng tên bảng trong MySQL



class Category(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)

    def __str__(self):
        return self.name
    
    class Meta:
        db_table = "Category"


class Product(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.IntegerField(default=0)
    brand = models.CharField(max_length=100, blank=True)
    category = models.ForeignKey(Category, null=True, blank=True, on_delete=models.SET_NULL)
    image_url = models.CharField(max_length=255, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name
    
    class Meta:
        db_table = "Product"




class ProductVariant(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='variants')
    size = models.CharField(max_length=10, blank=True)
    color = models.CharField(max_length=50, blank=True)
    stock = models.IntegerField(default=0)

    def __str__(self):
        return f"{self.product.name} - {self.size} - {self.color}"

    class Meta:
        db_table = "ProductVariant"


class Cart(models.Model):
    """Giỏ hàng của người dùng"""
    user = models.ForeignKey(Users, on_delete=models.CASCADE, related_name='carts')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "Cart"

    def __str__(self):
        return f"Cart của {self.user.username}"

    @property
    def total_items(self):
        """Tổng số lượng sản phẩm trong giỏ"""
        return sum(item.quantity for item in self.items.all())

    @property
    def total_price(self):
        """Tổng giá trị giỏ hàng"""
        return sum(item.total_price for item in self.items.all())


class CartItem(models.Model):
    """Sản phẩm trong giỏ hàng"""
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    variant = models.ForeignKey(ProductVariant, on_delete=models.CASCADE, null=True, blank=True)
    quantity = models.PositiveIntegerField(default=1)
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)

    class Meta:
        db_table = "CartItem"
        unique_together = ['cart', 'product', 'variant']

    def __str__(self):
        variant_info = f" - {self.variant.size} - {self.variant.color}" if self.variant else ""
        return f"{self.product.name}{variant_info} x{self.quantity}"

    @property
    def total_price(self):
        """Tổng giá của item này"""
        return self.price * self.quantity

class Order(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Chờ xử lý'),
        ('processing', 'Đang xử lý'),
        ('shipped', 'Đã giao vận'),
        ('delivered', 'Đã giao hàng'),
        ('cancelled', 'Đã hủy'),
    ]

    PAYMENT_METHOD_CHOICES = [
        ('COD', 'Thanh toán khi nhận hàng'),
        ('VNPAY', 'VNPay'),
        ('MOMO', 'MoMo'),
        ('PAYPAL', 'PayPal'),
        ('BANK_TRANSFER', 'Chuyển khoản ngân hàng'),
    ]

    PAYMENT_STATUS_CHOICES = [
        ('unpaid', 'Chưa thanh toán'),
        ('paid', 'Đã thanh toán'),
        ('refunded', 'Đã hoàn tiền'),
    ]

    user = models.ForeignKey(Users, on_delete=models.CASCADE, related_name="orders")
    order_date = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    shipping_address = models.TextField()
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, default="COD")
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default="unpaid")

    class Meta:
        db_table = "Orders"
        ordering = ['-order_date']  # Sắp xếp theo ngày tạo mới nhất

    def __str__(self):
        return f"Order #{self.id} by {self.user.username}"

    @property
    def total_items(self):
        """Tổng số lượng sản phẩm trong đơn hàng"""
        return sum(item.quantity for item in self.items.all())

    @property
    def can_cancel(self):
        """Kiểm tra có thể hủy đơn hàng không"""
        return self.status in ['pending', 'processing']

    @property
    def status_display(self):
        """Hiển thị trạng thái bằng tiếng Việt"""
        return dict(self.STATUS_CHOICES).get(self.status, self.status)

    @property
    def payment_method_display(self):
        """Hiển thị phương thức thanh toán bằng tiếng Việt"""
        return dict(self.PAYMENT_METHOD_CHOICES).get(self.payment_method, self.payment_method)

    @property
    def payment_status_display(self):
        """Hiển thị trạng thái thanh toán bằng tiếng Việt"""
        return dict(self.PAYMENT_STATUS_CHOICES).get(self.payment_status, self.payment_status)


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.IntegerField()
    price = models.DecimalField(max_digits=10, decimal_places=2)  # Giá tại thời điểm đặt hàng

    class Meta:
        db_table = "OrderItem"

    def __str__(self):
        variant_info = f" - {self.variant.size} - {self.variant.color}" if self.variant else ""
        return f"{self.product.name}{variant_info} x {self.quantity} (Order #{self.order.id})"

    @property
    def total_price(self):
        """Tổng giá của item này"""
        return self.price * self.quantity

class Reviews(models.Model):
    user = models.ForeignKey(Users, on_delete=models.CASCADE, related_name="reviews")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="reviews")
    rating = models.IntegerField()
    comment = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "Reviews"

    def __str__(self):
        return f"{self.user.username} - {self.product.name} ({self.rating}⭐)"