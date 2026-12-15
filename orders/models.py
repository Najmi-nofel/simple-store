from django.db import models
from config.models import TimeGmtModels
from catalog.models import Products
from django.core.validators import MinValueValidator


class Orders(TimeGmtModels):
    discount = models.PositiveIntegerField(blank=True, default=0)
    total_price = models.PositiveIntegerField()

    class Meta:
        db_table = 'orders'


class OrderItems(TimeGmtModels):
    order = models.ForeignKey(
        Orders, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(
        Products, on_delete=models.PROTECT, related_name='order_items')
    unit_price = models.PositiveIntegerField()
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    subtotal = models.PositiveBigIntegerField()

    class Meta:
        db_table = 'order_items'
