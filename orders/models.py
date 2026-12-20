from django.db import models
from config.models import TimeGmtModels
from catalog.models import Product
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
    total_price = models.PositiveIntegerField()

    class Meta:
        db_table = 'orders'


class OrderItem(TimeGmtModels):
    order = models.ForeignKey(
        Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(
        Product, on_delete=models.PROTECT, related_name='order_items')
    unit_price = models.PositiveIntegerField()
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    subtotal = models.PositiveBigIntegerField()

    class Meta:
        db_table = 'order_items'
