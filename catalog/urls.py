from django.urls import path

from . import views

app_name = 'catalog'

urlpatterns = [
    path('', views.product_list, name='product_list'),
    path('product-form/', views.product_form, name='product_form'),
    path('category-form/', views.category_form, name='category_form'),
    path('discount/', views.discount_list, name='discount_list'),
    path('discount/create/', views.create_discount, name='create_discount'),
    path('discount/<int:pk>/update/', views.update_discount, name='update_discount'),
    path('discount/<int:pk>/toggle/', views.discount_toggle, name='discount_toggle'),
    path('discount/<int:pk>/delete/', views.discount_delete, name='discount_delete'),
]
