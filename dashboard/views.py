from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from accounts.decorators import role_required
from accounts.models import User


@role_required(User.Role.MASTER)
def master_page(request):
    return render(request, 'dashboard/index.html')


@login_required
def cashier_page(request):
    return render(request, 'cashier/index.html')
