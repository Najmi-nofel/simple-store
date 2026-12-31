from django import forms
from .models import Product, Category, Discount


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

    def clean_name(self):
        name = self.cleaned_data['name']
        double = Product.objects.filter(
            name=name, is_active=True).exclude(pk=self.instance.pk)
        if double.exists():
            raise forms.ValidationError("Nama sudah dipakai.")
        return name


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name', 'description']
        labels = {
            'name': "Nama kategori",
            'description': 'Deskripsi kategori'
        }


class DiscountForm(forms.ModelForm):
    weekdays = forms.TypedMultipleChoiceField(
        choices=Discount.Weekday.choices, coerce=int, required=False)

    class Meta:
        model = Discount
        fields = ['name', 'type', 'value', 'products', 'categories', 'start_date',
                  'end_date', 'weekdays', 'start_time', 'end_time', 'is_active']
        labels = {
            'name': 'Nama',
            'type': 'Tipe',
            'value': 'Nilai',
            'products': 'Produk',
            'categories': 'Kategori',
            'start_date': 'Tanggal Mulai',
            'end_date': 'Tanggal Selesai',
            'weekdays': 'Hari',
            'start_time': 'Waktu Mulai',
            'end_time': 'Waktu Selesai',
            'is_active': 'Aktif'
        }

    def clean(self):
        cleaned = super().clean()
        produk = cleaned.get('products')
        kategori = cleaned.get('categories')
        if not produk and not kategori:
            self.add_error(field=None,
                           error='Pilih minimal 1 item.')
        return cleaned

    def clean_name(self):
        name = self.cleaned_data['name']
        double = Discount.objects.filter(
            name=name, is_deleted=False).exclude(pk=self.instance.pk)
        if double.exists():
            raise forms.ValidationError('Nama sudah dipakai.')
        return name
