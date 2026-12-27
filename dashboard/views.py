from django.contrib import messages
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from accounts.forms import KaryawanForm
from accounts.decorators import role_required
from accounts.models import User
from catalog.models import Product
from catalog.views import show_error_form
from django.views.decorators.http import require_POST
from orders.discount import get_best_discount
from django.db import connection
from django.utils import timezone


@role_required(User.Role.MASTER)
def master_page(request):
    return render(request, 'dashboard/index.html')


@login_required
def cashier_page(request):
    products = list(Product.objects.select_related('category').filter(
        is_active=True).order_by('gmt_created'))
    prices: dict[int, int] = {
        product.id: product.price for product in products}
    now = timezone.localtime()
    with connection.cursor() as cursor:
        best = get_best_discount(cursor, prices, now)
    for product in products:
        potongan = best.get(product.id, (None, 0))[1]
        product.discount_amount = potongan
        product.final_price = product.price - potongan
    return render(request, 'cashier/index.html', {'products': products})


@role_required(User.Role.MASTER)
def employee_list(request):
    if request.method == "POST":
        form = KaryawanForm(request.POST)
        if form.is_valid():
            karyawan = form.save()
            messages.success(
                request, f"{karyawan.name} dengan role {karyawan.get_role_display()} telah berhasil ditambahkan.")
            return redirect('dashboard:employee')
        else:
            show_error_form(request, form)
    else:
        form = KaryawanForm()

    employees = User.objects.filter(
        is_active=True).exclude(is_superuser=True).order_by('role', 'date_joined')

    return render(request, "dashboard/employee.html", {'form': form, 'employees': employees})


@role_required(User.Role.MASTER)
@require_POST
def employee_diactivate(request, primary_key):
    try:
        selected_employee = User.objects.get(pk=primary_key)

        if selected_employee.pk == request.user.pk:
            messages.error(
                request, "Tidak dapat non aktifkan diri sendiri.")
            return redirect("dashboard:employee")

        elif selected_employee.is_superuser:
            messages.error(request, "Tidak dapat non aktifkan superuser.")
            return redirect("dashboard:employee")

        selected_employee.is_active = False
        selected_employee.save(update_fields=['is_active'])
        messages.success(
            request, f"{selected_employee.name} telah berhasil dinonaktifkan.")
        return redirect("dashboard:employee")

    except User.DoesNotExist:
        messages.error(request, "Karyawan tidak ditemukan.")
        return redirect("dashboard:employee")
