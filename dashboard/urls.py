from django.urls import path

from . import views

app_name = 'dashboard'

urlpatterns = [
    path('dashboard/', views.master_page, name='master'),
    path('kasir/', views.cashier_page, name='cashier'),
    path('karyawan/', views.employee_list, name='employee'),
    path('karyawan/hapus/<int:primary_key>/', views.employee_diactivate,
         name='diactivate_employee')
]
