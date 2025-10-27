# ShopWear - Hệ thống bán hàng quần áo trực tuyến

## 📋 Tổng quan

ShopWear là một hệ thống thương mại điện tử được xây dựng bằng Django, chuyên bán quần áo trực tuyến. Dự án cung cấp đầy đủ các tính năng từ quản lý sản phẩm, giỏ hàng, thanh toán đến hệ thống đánh giá và quản trị.

## 🚀 Tính năng chính

### 👤 Người dùng (Customer)
- **Đăng ký/Đăng nhập**: Hệ thống xác thực với JWT token
- **Duyệt sản phẩm**: Tìm kiếm, lọc theo danh mục, giá cả
- **Giỏ hàng**: Thêm/xóa/cập nhật sản phẩm
- **Đặt hàng**: Tạo đơn hàng với nhiều phương thức thanh toán
- **Quản lý đơn hàng**: Xem lịch sử và chi tiết đơn hàng
- **Đánh giá sản phẩm**: Rating và comment cho sản phẩm
- **Hồ sơ cá nhân**: Cập nhật thông tin cá nhân

### 👨‍💼 Quản trị viên (Admin)
- **Dashboard**: Thống kê tổng quan về doanh thu, đơn hàng, khách hàng
- **Quản lý sản phẩm**: Thêm/sửa/xóa sản phẩm và variants
- **Quản lý khách hàng**: Xem danh sách và thông tin khách hàng
- **Quản lý đơn hàng**: Cập nhật trạng thái đơn hàng và thanh toán
- **Quản lý đánh giá**: Xem và quản lý đánh giá sản phẩm

### 💳 Thanh toán
- **COD**: Thanh toán khi nhận hàng
- **VNPay**: Tích hợp thanh toán trực tuyến qua VNPay
- **MoMo, PayPal, Chuyển khoản**: Hỗ trợ nhiều phương thức

## 🛠️ Công nghệ sử dụng

### Backend
- **Django 4.2.1**: Framework web chính
- **MySQL**: Cơ sở dữ liệu
- **JWT**: Xác thực người dùng
- **VNPay API**: Tích hợp thanh toán

### Frontend
- **HTML5/CSS3**: Giao diện người dùng
- **JavaScript**: Tương tác động
- **Bootstrap**: Framework CSS (có thể)

### Database Models
- **Users**: Thông tin người dùng
- **Category**: Danh mục sản phẩm
- **Product**: Sản phẩm chính
- **ProductVariant**: Biến thể sản phẩm (size, màu)
- **Cart/CartItem**: Giỏ hàng
- **Order/OrderItem**: Đơn hàng
- **Reviews**: Đánh giá sản phẩm

## 📁 Cấu trúc dự án

```
webbanhang/
├── app/                          # Ứng dụng chính
│   ├── models.py                 # Các model database
│   ├── views.py                  # Logic xử lý request
│   ├── urls.py                   # Định tuyến URL
│   ├── utils.py                  # Tiện ích JWT và VNPay
│   ├── vnpay_utils.py           # Xử lý VNPay
│   ├── middleware.py            # Middleware tùy chỉnh
│   ├── templates/               # Templates HTML
│   │   ├── app/                 # Templates cho customer
│   │   ├── admin/               # Templates cho admin
│   │   ├── profile/             # Templates profile
│   │   ├── orders/              # Templates đơn hàng
│   │   └── registration/       # Templates đăng ký/đăng nhập
│   ├── static/                  # CSS, JS, Images
│   └── media/                   # Upload files
├── webbanhang/                  # Cấu hình Django
│   ├── settings.py              # Cài đặt dự án
│   ├── urls.py                  # URL chính
│   └── wsgi.py                  # WSGI config
├── manage.py                    # Django management script
└── db.sqlite3                   # Database SQLite (development)
```

## ⚙️ Cài đặt và chạy dự án

### Yêu cầu hệ thống
- Python 3.8+
- MySQL 5.7+
- Django 4.2.1

### Cài đặt

1. **Clone repository**
```bash
git clone <repository-url>
cd webbanhang
```

2. **Tạo virtual environment**
```bash
python -m venv venv
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate
```

3. **Cài đặt dependencies**
```bash
pip install django==4.2.1
pip install PyMySQL
pip install PyJWT
```

4. **Cấu hình database**
- Tạo database MySQL tên `clothing_store`
- Cập nhật thông tin database trong `webbanhang/settings.py`:
```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'clothing_store',
        'USER': 'root',
        'PASSWORD': '123456',  # Thay đổi theo cài đặt của bạn
        'HOST': 'localhost',
    }
}
```

5. **Chạy migrations**
```bash
python manage.py makemigrations
python manage.py migrate
```

6. **Tạo superuser (tùy chọn)**
```bash
python manage.py createsuperuser
```

7. **Chạy server**
```bash
python manage.py runserver
```

Truy cập: http://127.0.0.1:8000

## 🔧 Cấu hình VNPay

Để sử dụng tính năng thanh toán VNPay, cần cấu hình trong `webbanhang/settings.py`:

```python
VNPAY_CONFIG = {
    'vnp_TmnCode': 'YOUR_TMN_CODE',
    'vnp_HashSecret': 'YOUR_HASH_SECRET',
    'vnp_Url': 'https://sandbox.vnpayment.vn/paymentv2/vpcpay.html',
    'vnp_ReturnUrl': 'http://127.0.0.1:8000/payment/vnpay-return/',
    # ... các cấu hình khác
}
```

## 📊 API Endpoints

### Authentication
- `POST /register/` - Đăng ký tài khoản
- `POST /login/` - Đăng nhập
- `GET /logout/` - Đăng xuất

### Products
- `GET /` - Trang chủ với sản phẩm nổi bật
- `GET /search/` - Tìm kiếm sản phẩm
- `GET /product/<id>/` - Chi tiết sản phẩm
- `GET /api/search-suggestions/` - Gợi ý tìm kiếm

### Cart
- `GET /cart/` - Xem giỏ hàng
- `POST /cart/add/` - Thêm vào giỏ hàng
- `POST /api/update-cart-item/` - Cập nhật số lượng
- `POST /api/remove-cart-item/` - Xóa khỏi giỏ hàng

### Orders
- `GET /orders/` - Danh sách đơn hàng
- `GET /orders/<id>/` - Chi tiết đơn hàng
- `POST /api/create-order/` - Tạo đơn hàng
- `POST /api/remove-order/` - Xóa đơn hàng

### Reviews
- `POST /api/add-review/` - Thêm đánh giá
- `POST /api/update-review/` - Cập nhật đánh giá
- `POST /api/delete-review/` - Xóa đánh giá
- `GET /api/product/<id>/reviews/` - Lấy đánh giá sản phẩm

### Admin
- `GET /admin-dashboard/` - Dashboard admin
- `GET /admin-products/` - Quản lý sản phẩm
- `GET /admin-customers/` - Quản lý khách hàng
- `GET /admin-orders/` - Quản lý đơn hàng
- `GET /admin-reviews/` - Quản lý đánh giá

## 🔐 Bảo mật

- **JWT Authentication**: Xác thực người dùng bằng JWT token
- **CSRF Protection**: Bảo vệ khỏi tấn công CSRF
- **Password Hashing**: Mã hóa mật khẩu bằng Django's built-in hashers
- **Input Validation**: Kiểm tra và validate dữ liệu đầu vào
- **SQL Injection Protection**: Sử dụng Django ORM để tránh SQL injection

## 🎨 Giao diện

- **Responsive Design**: Tương thích với mọi thiết bị
- **Modern UI**: Giao diện hiện đại, thân thiện với người dùng
- **Search Suggestions**: Gợi ý tìm kiếm thông minh
- **Shopping Cart**: Giỏ hàng với cập nhật real-time
- **Product Reviews**: Hệ thống đánh giá với rating và comment

## 📈 Tính năng nâng cao

- **Product Variants**: Hỗ trợ nhiều size và màu sắc
- **Stock Management**: Quản lý tồn kho tự động
- **Order Status Tracking**: Theo dõi trạng thái đơn hàng
- **Payment Integration**: Tích hợp thanh toán VNPay
- **Review System**: Hệ thống đánh giá với phân tích rating
- **Admin Dashboard**: Dashboard với thống kê chi tiết


