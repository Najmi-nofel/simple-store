from django.db import models
from config.models import TimeGmtModels


class Categories(TimeGmtModels):
    name = models.CharField(max_length=100, unique=True)
    description = models.CharField(max_length=100, blank=True)

    class Meta:
        db_table = 'categories'

    def __str__(self):
        return self.name


class Products(TimeGmtModels):
    category = models.ForeignKey(
        Categories, on_delete=models.CASCADE, related_name='products')
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    price = models.PositiveIntegerField()
    image = models.ImageField(upload_to='products/', blank=True, null=True)
    is_active = models.BooleanField(default=True)
    stock = models.PositiveIntegerField()

    class Meta:
        db_table = 'products'

    def __str__(self):
        return self.name
