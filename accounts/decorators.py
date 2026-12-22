from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect


def role_required(*roles):
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def wrapper(request, *args, **kwargs):
            if request.user.role not in roles:
                messages.error(
                    request, 'Anda tidak punya akses ke halaman itu.')
                return redirect('dashboard:cashier')
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator
