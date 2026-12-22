from django.shortcuts import render, redirect
import json
from .models import Product, Category
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from .forms import ProductForm, CategoryForm
from django.contrib import messages
from typing import Literal
from django.db.models import Q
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
        [values]
        values = [values]
    return [str(v) for v in values if str(v).isdigit()]


@login_required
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


@login_required
def product_form(request):
    if request.method == "POST":
        form, ok = save_form(request, "produk")
        if ok:
            return redirect('catalog:product_list')
    else:
        form = ProductForm()

    categories = Category.objects.order_by('name')
    return render(request, "catalog/form.html", {'categories': categories, 'form': form})


@login_required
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
