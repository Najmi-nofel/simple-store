from django.contrib import messages
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from accounts.forms import KaryawanForm
from accounts.decorators import role_required
from accounts.models import User
from catalog.models import Product
from orders.models import Order, OrderItem
from catalog.views import show_error_form
from django.views.decorators.http import require_POST
from orders.discount import get_best_discount
from django.db.models import Sum, Count, F, Q, ExpressionWrapper, FloatField
from django.db.models.functions import TruncHour, TruncDay, TruncMonth
from django.db import connection
from django.utils import timezone
from django.utils.formats import date_format
from datetime import timedelta, time, datetime
from config.permission import ADMIN


DASHBOARD_RANGES = [
    ('today', 'Hari ini'),
    ('yesterday', 'Kemarin'),
    ('7d', 'Minggu terakhir'),
    ('1m', '1 Bulan terakhir'),
    ('3m', '3 Bulan terakhir'),
    ('6m', '6 Bulan terakhir'),
    ('1y', '1 Tahun terakhir'),
]

DAYS_RANGE = {
    'today': 0,
    '7d': 6,
    '1m': 29,
    '3m': 89,
    '6m': 179,
    '1y': 364
}

BUCKET = {
    'today': (TruncHour, 'H:i', 'hours'),
    'yesterday': (TruncHour, 'H:i', 'hours'),
    '7d': (TruncDay, 'j M', 'days'),
    '1m': (TruncDay, 'j M', 'days'),
    '3m': (TruncDay, 'j M', 'days'),
    '6m': (TruncMonth, 'M Y', 'month'),
    '1y': (TruncMonth, 'M Y', 'month')
}


def increment_time(value, moment: datetime):
    if value == 'hours':
        moment += timedelta(hours=1)
        return moment
    elif value == 'days':
        moment += timedelta(days=1)
        return moment
    elif value == 'month':
        if moment.month == 12:
            return moment.replace(year=moment.year+1, month=1)
        return moment.replace(month=moment.month+1)


def get_range_date(date):
    today = datetime.combine(timezone.localdate(), time.min)
    if date == 'yesterday':
        yesterday = timezone.make_aware(today - timedelta(days=1))
        return yesterday, timezone.make_aware(today)
    days = DAYS_RANGE.get(date, 0)
    start_time = timezone.make_aware(today - timedelta(days=days))
    end_time = timezone.make_aware(today + timedelta(days=1))
    return start_time, end_time


@role_required(*ADMIN)
def master_page(request):
    selected_range = request.GET.get('range', 'today')
    if selected_range not in dict(DASHBOARD_RANGES):
        selected_range = 'today'
    start_time, end_time = get_range_date(selected_range)
    items = OrderItem.objects.filter(
        order__gmt_created__gte=start_time, order__gmt_created__lt=end_time).exclude(order__status=Order.Status.CANCELLED)
    # order summary model
    order_summary = items.aggregate(
        total_price=Sum(F('quantity') * F('unit_price'), default=0),
        net_sales=Sum('subtotal', default=0),
        disount=Sum(F('discount_amount') * F('quantity'), default=0),
        qty_sold=Sum('quantity', default=0),
        product_sold=Count('product', distinct=True),
        orders=Count('order', distinct=True)
    )

    # top 5 models
    top_product = list(items.values('product',
                                    name=F('product__name'),
                                    is_active=F('product__is_active')
                                    ).annotate(quantity=Sum('quantity')).order_by('-quantity', 'product__name')[:5])
    top_revenue_product = list(items
                               .values('product',
                                       name=F('product__name'),
                                       is_active=F('product__is_active')
                                       )
                               .annotate(revenue=Sum('subtotal'))
                               .order_by('-revenue', 'product__name')[:5]
                               )
    net_sales = order_summary['net_sales']
    for revenue_product in top_revenue_product:
        revenue_product['share'] = (
            revenue_product['revenue'] / net_sales * 100) if net_sales else 0

    top_stock = list(Product.objects.select_related('category').filter(
        is_active=True).order_by('stock', 'name')[:5])

    # charts model
    trunc, label_format, moment = BUCKET[selected_range]
    chart = list(items
                 .annotate(bucket=trunc('order__gmt_created'))
                 .values('bucket')
                 .annotate(
                     net=Sum('subtotal', default=0),
                     gross=Sum(F('unit_price') * F('quantity'), default=0)
                 )
                 .order_by('bucket'))
    # chart data
    data = {row['bucket']: row for row in chart}
    if moment == 'month':
        chart_start_time = start_time.replace(day=1)
    else:
        chart_start_time = start_time
    t = chart_start_time
    chart_data = []
    while t < end_time:
        row = data.get(t, {'net': 0, 'gross': 0})
        chart_data.append(
            {'label': date_format(t, label_format),
             'net': row['net'],
             'gross': row['gross']
             }
        )
        t = increment_time(moment, t)

    # label
    if start_time == end_time-timedelta(days=1):
        label_str = date_format(start_time, 'j M Y')
    else:
        label_str = f"{date_format(start_time, 'j M Y')} sampai {date_format(end_time-timedelta(days=1), 'j M Y')}"

    context = {
        'range_options': DASHBOARD_RANGES,
        'selected_range': selected_range,
        'period_label': label_str,
        'summary': {
            'net_sales': order_summary['net_sales'],
            'gross_sales': order_summary['total_price'],
            'discount': order_summary['disount'],
            'quantity_sold': order_summary['qty_sold'],
            'products_sold': order_summary['product_sold'],
            'orders': order_summary['orders'],
            'changes': {},
        },
        'chart_data': chart_data,
        'top_quantity': top_product,
        'top_revenue': top_revenue_product,
        'low_stock': top_stock,
    }
    return render(request, 'dashboard/index.html', context)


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
