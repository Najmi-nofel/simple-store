from django import forms
from .models import Product, Category


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ['category', 'name', 'description', 'price', 'stock', 'image']
        labels = {'category': 'Kategori',
                  'name': 'Nama',
                  'description': 'Deskripsi',
                  'price': 'Harga',
                  'stock': 'Stok',
                  'image': 'Gambar', }


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name', 'description']
        labels = {
            'name': "Nama kategori",
            'description': 'Deskripsi kategori'
        }
