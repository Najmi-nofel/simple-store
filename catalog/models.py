from django.contrib.postgres.fields import ArrayField
from django.db import models
from django.db.models import F, Q
from config.models import TimeGmtModels


class Category(TimeGmtModels):
    name = models.CharField(max_length=100, unique=True)
    description = models.CharField(max_length=100, blank=True)

    class Meta:
        db_table = 'categories'

    def __str__(self):
        return self.name


class Product(TimeGmtModels):
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name='products')
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    price = models.PositiveIntegerField()
    image = models.ImageField(upload_to='products/', blank=True, null=True)
    is_active = models.BooleanField(default=True)
    stock = models.PositiveIntegerField()

    class Meta:
        db_table = 'products'
        constraints = [
            # Nama unik hanya di antara produk aktif.
            # Form tidak punya field is_active, jadi pengecekan di form dilakukan oleh
            # ProductForm.clean_name(); constraint ini pengaman terakhir di DB.
            models.UniqueConstraint(
                fields=['name'],
                condition=Q(is_active=True),
                name='product_name_unique_active',
                violation_error_message='Nama produk sudah dipakai.',
            ),
        ]

    def __str__(self):
        return self.name


class Discount(TimeGmtModels):
    class Type(models.TextChoices):
        PERCENT = 'percent', 'Persentase'
        NOMINAL = 'nominal', 'Nominal'

    class Weekday(models.IntegerChoices):
        # Sama dengan datetime.weekday(): Senin = 0 ... Minggu = 6
        SENIN = 0, 'Senin'
        SELASA = 1, 'Selasa'
        RABU = 2, 'Rabu'
        KAMIS = 3, 'Kamis'
        JUMAT = 4, 'Jumat'
        SABTU = 5, 'Sabtu'
        MINGGU = 6, 'Minggu'

    name = models.CharField(max_length=100)
    type = models.CharField(max_length=10, choices=Type.choices)
    # percent: 1-100 (persen), nominal: rupiah per unit
    value = models.PositiveIntegerField()

    # Target: boleh produk, kategori, atau keduanya
    products = models.ManyToManyField(
        Product, blank=True, related_name='discounts')
    categories = models.ManyToManyField(
        Category, blank=True, related_name='discounts')

    # Jadwal
    start_date = models.DateField()
    end_date = models.DateField()
    # Kosong = berlaku setiap hari
    weekdays = ArrayField(
        models.PositiveSmallIntegerField(choices=Weekday.choices),
        blank=True,
        default=list,
    )
    # Golden hour, jika dua-duanya kosong = sepanjang hari
    start_time = models.TimeField(null=True, blank=True)
    end_time = models.TimeField(null=True, blank=True)

    is_active = models.BooleanField(default=True)
    is_deleted = models.BooleanField(default=False)

    class Meta:
        db_table = 'discounts'
        constraints = [
            models.UniqueConstraint(
                fields=['name'],
                condition=Q(is_deleted=False),
                name='discount_name_unique_is_active',
                violation_error_message='Nama diskon sudah dipakai.'
            ),
            models.CheckConstraint(
                condition=Q(value__gt=0),
                name='discount_value_positive',
                violation_error_message='Nilai diskon harus lebih dari 0.',
            ),
            models.CheckConstraint(
                condition=~Q(type='percent') | Q(value__lte=100),
                name='discount_percent_max_100',
                violation_error_message='Diskon persentase maksimal 100%%.',
            ),
            models.CheckConstraint(
                condition=Q(start_date__lte=F('end_date')),
                name='discount_date_range_valid',
                violation_error_message='Tanggal selesai harus sama dengan atau setelah tanggal mulai.',
            ),
            models.CheckConstraint(
                condition=(
                    Q(start_time__isnull=True, end_time__isnull=True)
                    | Q(start_time__isnull=False, end_time__isnull=False,
                        start_time__lt=F('end_time'))
                ),
                name='discount_time_range_valid',
                violation_error_message=(
                    'Jam mulai dan jam selesai harus diisi keduanya '
                    '(atau dikosongkan keduanya), dan jam mulai harus lebih awal.'
                ),
            ),
        ]

    def __str__(self):
        return self.name
