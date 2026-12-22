from django.urls import path

from . import views

app_name = 'catalog'

urlpatterns = [
    path('', views.product_list, name='product_list'),
    path('product-form/', views.product_form, name='product_form'),
    path('category-form/', views.category_form, name='category_form')
]
