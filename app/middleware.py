from django.shortcuts import redirect
from .utils import decode_jwt  # decode JWT từ cookie

class AdminRedirectMiddleware:
    """
    Middleware kiểm tra nếu user là admin và truy cập / (home),
    thì redirect thẳng tới /admin/dashboard/
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path

        # Chỉ áp dụng cho trang home
        if path == "/":
            token = request.COOKIES.get("jwt")
            if token:
                user_data = decode_jwt(token)
                if user_data and user_data.get("role") == "admin":
                    return redirect("admin_dashboard")

        response = self.get_response(request)
        return response
