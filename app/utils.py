import jwt
import datetime
from django.conf import settings
import hashlib
import hmac
import urllib.parse
import json


def generate_jwt(user):
    payload = {
        "user_id": user.id,
        "username": user.username,
        "role": user.role,
        "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=24),  # Đồng bộ với cookie
        "iat": datetime.datetime.utcnow(),
    }
    token = jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")
    return token

def decode_jwt(token):
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


def vnpay_payment_url(order_id, amount, order_info, return_url):
    """Tạo URL thanh toán VNPay"""
    vnpay_config = settings.VNPAY_CONFIG
    
    # Chuẩn bị dữ liệu
    vnp_data = {
        'vnp_Version': vnpay_config['vnp_Version'],
        'vnp_Command': vnpay_config['vnp_Command'],
        'vnp_TmnCode': vnpay_config['vnp_TmnCode'],
        'vnp_Amount': int(amount) * 100,  # VNPay yêu cầu số tiền tính bằng xu
        'vnp_CurrCode': vnpay_config['vnp_CurrCode'],
        'vnp_TxnRef': str(order_id),
        'vnp_OrderInfo': order_info,
        'vnp_OrderType': 'other',
        'vnp_Locale': vnpay_config['vnp_Locale'],
        'vnp_ReturnUrl': return_url,
        'vnp_IpAddr': '127.0.0.1',  # IP của khách hàng
        'vnp_CreateDate': datetime.datetime.now().strftime('%Y%m%d%H%M%S'),
    }
    
    # Sắp xếp tham số theo thứ tự alphabet
    vnp_data = dict(sorted(vnp_data.items()))
    
    # Tạo query string
    query_string = urllib.parse.urlencode(vnp_data)
    
    # Tạo mã hash
    hash_data = query_string
    vnp_secure_hash = hmac.new(
        vnpay_config['vnp_HashSecret'].encode('utf-8'),
        hash_data.encode('utf-8'),
        hashlib.sha512
    ).hexdigest()
    
    # Thêm hash vào query string
    vnp_url = vnpay_config['vnp_Url'] + '?' + query_string + '&vnp_SecureHash=' + vnp_secure_hash
    
    return vnp_url


def vnpay_verify_return(request_data):
    """Xác thực kết quả thanh toán từ VNPay"""
    vnpay_config = settings.VNPAY_CONFIG
    
    # Lấy các tham số từ VNPay
    vnp_data = {}
    for key, value in request_data.items():
        if key.startswith('vnp_'):
            vnp_data[key] = value
    
    # Loại bỏ vnp_SecureHashType và vnp_SecureHash
    vnp_secure_hash = vnp_data.pop('vnp_SecureHash', '')
    vnp_data.pop('vnp_SecureHashType', '')
    
    # Sắp xếp lại tham số
    vnp_data = dict(sorted(vnp_data.items()))
    
    # Tạo query string
    query_string = urllib.parse.urlencode(vnp_data)
    
    # Tạo mã hash để so sánh
    hash_data = query_string
    secure_hash = hmac.new(
        vnpay_config['vnp_HashSecret'].encode('utf-8'),
        hash_data.encode('utf-8'),
        hashlib.sha512
    ).hexdigest()
    
    # So sánh hash
    if secure_hash == vnp_secure_hash:
        return {
            'success': True,
            'order_id': vnp_data.get('vnp_TxnRef'),
            'amount': int(vnp_data.get('vnp_Amount', 0)) / 100,  # Chuyển từ xu về đồng
            'transaction_id': vnp_data.get('vnp_TransactionNo'),
            'response_code': vnp_data.get('vnp_ResponseCode'),
            'bank_code': vnp_data.get('vnp_BankCode'),
        }
    else:
        return {
            'success': False,
            'error': 'Invalid hash'
        }
