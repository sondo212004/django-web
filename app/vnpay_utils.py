import hashlib
import hmac
import urllib.parse
from datetime import datetime
from django import forms
from django.conf import settings


class VNPay:
    def __init__(self):
        self.requestData = {}
        self.responseData = {}

    def get_payment_url(self, vnpay_payment_url, secret_key):
        """Tạo URL thanh toán VNPay"""
        # Loại bỏ các tham số không cần thiết cho hash
        data_for_hash = {}
        for key, value in self.requestData.items():
            if key not in ['vnp_SecureHashType']:
                data_for_hash[key] = value
        
        # Sắp xếp tham số theo thứ tự alphabet
        sorted_data = dict(sorted(data_for_hash.items()))
        
        # Tạo query string
        query_string = urllib.parse.urlencode(sorted_data)
        
        # Tạo mã hash
        hash_data = query_string
        vnp_secure_hash = hmac.new(
            secret_key.encode('utf-8'),
            hash_data.encode('utf-8'),
            hashlib.sha512
        ).hexdigest()
        
        # Thêm hash vào query string
        payment_url = vnpay_payment_url + '?' + query_string + '&vnp_SecureHash=' + vnp_secure_hash
        
        return payment_url

    def verify_return(self, request_data, secret_key):
        """Xác thực kết quả thanh toán từ VNPay"""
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
            secret_key.encode('utf-8'),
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


class PaymentForm(forms.Form):
    """Form cho thanh toán VNPay"""
    order_type = forms.CharField(
        max_length=20,
        initial='other',
        widget=forms.HiddenInput()
    )
    order_id = forms.CharField(
        max_length=50,
        widget=forms.HiddenInput()
    )
    amount = forms.DecimalField(
        max_digits=10,
        decimal_places=0,
        widget=forms.HiddenInput()
    )
    order_desc = forms.CharField(
        max_length=255,
        widget=forms.HiddenInput()
    )
    bank_code = forms.CharField(
        max_length=20,
        required=False,
        widget=forms.HiddenInput()
    )
    language = forms.CharField(
        max_length=2,
        initial='vn',
        widget=forms.HiddenInput()
    )


def get_client_ip(request):
    """Lấy IP của client"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip
