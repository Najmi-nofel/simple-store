from django.db import models
from django.db.models import F, Q
from config.models import TimeGmtModels
from catalog.models import Product, Discount
from django.core.validators import MinValueValidator
from django.conf import settings


class Order(TimeGmtModels):
    class Status(models.TextChoices):
        UNPAID = 'unpaid', 'Belum Dibayar'
        PAID = 'paid', 'Sudah Dibayar'
        READY = 'ready', 'Siap Diambil'
        COMPLETED = 'completed', 'Selesai'
        CANCELLED = 'cancelled', 'Dibatalkan'
    user = models.ForeignKey(settings.AUTH_USER_MODEL,
                             on_delete=models.PROTECT, related_name='orders')
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.UNPAID)
    discount = models.PositiveIntegerField(blank=True, default=0)
    price_before_discount = models.PositiveIntegerField()
    total_price = models.PositiveIntegerField()

    class Meta:
        db_table = 'orders'
        constraints = [
            models.CheckConstraint(
                condition=Q(total_price=F(
                    'price_before_discount') - F('discount')),
                name='order_total_price_valid',
                violation_error_message='Total harga tidak sesuai harga sebelum diskon dan potongan.',
            ),
        ]


class OrderItem(TimeGmtModels):
    order = models.ForeignKey(
        Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(
        Product, on_delete=models.PROTECT, related_name='order_items')
    discount = models.ForeignKey(
        Discount, on_delete=models.PROTECT, related_name='order_items', null=True, blank=True)
    unit_price = models.PositiveIntegerField()
    discount_amount = models.PositiveIntegerField(blank=True, default=0)
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])

    subtotal = models.PositiveBigIntegerField()

    class Meta:
        db_table = 'order_items'
        constraints = [
            models.CheckConstraint(
                condition=Q(discount_amount__lte=F('unit_price')),
                name='order_item_discount_lte_price',
                violation_error_message='Potongan melebihi harga satuan.',
            ),
            models.CheckConstraint(
                condition=Q(subtotal=(F('unit_price') -
                            F('discount_amount')) * F('quantity')),
                name='order_item_subtotal_valid',
                violation_error_message='Subtotal tidak sesuai harga, potongan, dan jumlah.',
            ),
        ]
