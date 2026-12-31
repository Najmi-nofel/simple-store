from django.shortcuts import render, redirect, get_object_or_404
import json
from .models import Product, Category, Discount
from accounts.decorators import role_required
from .forms import ProductForm, CategoryForm, DiscountForm
from django.contrib import messages
from typing import Literal
from django.db.models import Q
from django.views.decorators.http import require_POST
from config.permission import ADMIN
from django.utils import timezone
# Create your views here.


def show_error_form(request, form):
    for field, errors in form.errors.items():
        label = form.fields[field].label if field in form.fields else ''
        for error in errors:
            messages.error(request, f"{label} : {error}" if label else error)


def save_form(request, submit_form: Literal["produk", "kategori"]):
    if submit_form == "produk":
        form = ProductForm(request.POST, request.FILES)
    else:
        form = CategoryForm(request.POST)
    if form.is_valid():
        obj = form.save()
        messages.success(
            request, f"{'Produk' if submit_form == "produk" else "Kategori"} {obj.name} telah berhasil ditambahkan.")
        return form, True
    show_error_form(request, form)
    return form, False


def parse_json_tolist(val):
    try:
        values = json.loads(val) if val else []
    except json.JSONDecodeError:
        return []
    if not isinstance(values, list):
        values = [values]
    return [str(v) for v in values if str(v).isdigit()]


@role_required(*ADMIN)
def product_list(request):
    if request.method == 'POST':
        form, ok = save_form(request, "produk")
        if ok:
            return redirect('catalog:product_list')
    else:
        form = ProductForm()

    # search filter
    search = request.GET.get('q', '').strip()
    # combobox filter
    selected_category = parse_json_tolist(request.GET.get('ctg', ''))

    products = Product.objects.select_related(
        'category').order_by('gmt_created')

    categories = Category.objects.order_by('name')
    if search:
        products = products.filter(
            Q(name__icontains=search) | Q(category__name__icontains=search))
    if list(selected_category):
        products = products.filter(category__id__in=selected_category)
    return render(request, 'catalog/index.html', {'products': products, 'categories': categories, 'form': form, "search": search, "selected_category": selected_category})


@role_required(*ADMIN)
def product_form(request):
    if request.method == "POST":
        form, ok = save_form(request, "produk")
        if ok:
            return redirect('catalog:product_list')
    else:
        form = ProductForm()

    categories = Category.objects.order_by('name')
    return render(request, "catalog/form.html", {'categories': categories, 'form': form})


@role_required(*ADMIN)
@require_POST
def category_form(request):
    if request.method == "POST":
        form, ok = save_form(request, "kategori")
        if ok:
            return redirect('catalog:product_list')
    else:
        form = CategoryForm()

    categories = Category.objects.order_by('name')
    return render(request, 'catalog/form.html', {'categories': categories, 'form': form})


@role_required(*ADMIN)
def discount_list(request):
    discounts = Discount.objects.prefetch_related('products', 'categories').filter(
        is_deleted=False).order_by('-is_active', '-gmt_created', 'id')
    return render(request, "dashboard/discount.html", {"discounts": discounts, 'today': timezone.localdate()})


@role_required(*ADMIN)
def create_discount(request):
    if request.method == "POST":
        form = DiscountForm(request.POST)
        if form.is_valid():
            discount = form.save()
            messages.success(
                request, f"Diskon {discount.name} telah berhasil ditambahkan.")
            return redirect('catalog:discount_list')
        show_error_form(request, form)
    else:
        form = DiscountForm()
    products = Product.objects.select_related(
        'category').filter(is_active=True).order_by('name')
    categories = Category.objects.order_by('name')
    return render(request, "dashboard/discount-form.html", {"form": form, "products": products, "categories": categories})


@role_required(*ADMIN)
def update_discount(request, pk):
    selected_discount = get_object_or_404(
        Discount, pk=pk, is_deleted=False)
    if request.method == "POST":
        form = DiscountForm(request.POST, instance=selected_discount)
        if form.is_valid():
            discount = form.save()
            messages.success(
                request, f"Diskon {discount.name} telah berhasil diubah.")
            return redirect('catalog:discount_list')
        show_error_form(request, form)
    else:
        form = DiscountForm(instance=selected_discount)

    products = Product.objects.select_related(
        'category').filter(is_active=True).order_by('name')
    categories = Category.objects.order_by('name')
    return render(request, "dashboard/discount-form.html", {"form": form, "products": products, "categories": categories})


@role_required(*ADMIN)
@require_POST
def discount_toggle(request, pk):
    try:
        selected_discount = Discount.objects.get(pk=pk, is_deleted=False)
        selected_discount.is_active = not selected_discount.is_active
        selected_discount.save(update_fields=['is_active', 'gmt_modified'])
        messages.success(
            request, f"Diskon {selected_discount.name} telah berhasil {'diaktifkan' if selected_discount.is_active else 'dinonaktifkan'}.")
        return redirect('catalog:discount_list')

    except Discount.DoesNotExist:
        messages.error(request, "Diskon tidak ditemukan")
        return redirect('catalog:discount_list')


@role_required(*ADMIN)
@require_POST
def discount_delete(request, pk):
    try:
        selected_discount = Discount.objects.get(pk=pk, is_deleted=False)
        selected_discount.is_deleted = True
        selected_discount.save(
            update_fields=['is_deleted', 'gmt_modified'])
        messages.success(
            request, f"Diskon {selected_discount.name} telah berhasil didihapus.")
        return redirect('catalog:discount_list')

    except Discount.DoesNotExist:
        messages.error(request, "Diskon tidak ditemukan")
        return redirect('catalog:discount_list')
