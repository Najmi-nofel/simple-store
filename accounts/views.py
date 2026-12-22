from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.views.decorators.http import require_POST
from django.contrib import messages
from .models import User
# Create your views here.


def redirect_by_role(user):
    if user.role == User.Role.MASTER:
        return redirect('dashboard:master')
    return redirect('dashboard:cashier')


def login_user(request):
    if request.user.is_authenticated:
        return redirect_by_role(request.user)

    if request.method == "POST":
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            messages.success(request, f'Selamat datang, {request.user.name}')
            return redirect_by_role(request.user)
        messages.error(request, 'Password atau username salah.')
    else:
        form = AuthenticationForm(request)
    return render(request, 'auth/base.html', {"form": form})


@require_POST
def logout_user(request):
    logout(request)
    messages.success(request, 'Anda berhasil keluar.')
    return redirect('accounts:login')
