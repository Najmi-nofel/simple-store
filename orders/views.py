from django.shortcuts import redirect
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required
import json
from django.contrib import messages
from django.db import connection
from django.utils import timezone

from orders.discount import get_best_discount
from .models import Order
# Create your views here.


class PesananGagal(Exception):
    pass


class StokTidakCukup(PesananGagal):
    pass


class PesananTidakValid(PesananGagal):
    pass


@login_required
@require_POST
def create_order(request):
    try:
        json_data = request.POST.get('items', '')
        input_orders = json.loads(json_data)

    except json.JSONDecodeError:
        messages.error(request, "Pesanan gagal ditambahkan")
        return redirect('dashboard:cashier')

    if not isinstance(input_orders, list) or not input_orders:
        messages.error(request, "Pesanan tidak dapat diolah.")
        return redirect('dashboard:cashier')

    cart: dict[int, int] = {}

    for item in input_orders:
        if not isinstance(item, dict):
            messages.error(request, "Pesanan tidak dapat diolah.")
            return redirect('dashboard:cashier')
        produk = item.get('product')
        kuantiti = item.get('quantity')
        if type(produk) is not int or type(kuantiti) is not int or kuantiti <= 0:
            messages.error(request, "Pesanan tidak dapat diolah.")
            return redirect('dashboard:cashier')
        cart[produk] = cart.get(produk, 0) + kuantiti
    daftar_id: list[int] = sorted(cart.keys())

    with connection.cursor() as cursor:
        try:
            cursor.execute("BEGIN")
            cursor.execute("""
                            SELECT
	                            id, "name" , price ,stock  
                            FROM
                                products 
                            WHERE 
                                id = any(%s) AND
                                is_active = TRUE
                            ORDER BY 
                                id 
                            FOR UPDATE
                        """, [daftar_id])
            # mengambil perbaris dari hasil query diatas (bentuknya list of tuple)
            rows: list[tuple[int, str, int, int]] = cursor.fetchall()
            if len(rows) != len(cart):
                raise PesananTidakValid("Ada produk yang tidak tersedia.")

            harga_produk = {product_id: harga for product_id,
                            nama, harga, stok in rows}

            # pakai localtime karena waktunya pakai waktu server ini (indonesia)
            now_local = timezone.localtime()

            diskon_tertinggi = get_best_discount(
                cursor=cursor, products_price_by_id=harga_produk, local_time=now_local)

            # cek stok & ambil p.id,qty,subtotal supaya tidak perlu hitungan dari awal untuk order_items
            items: list[tuple[int, int, int, int, int, int | None]] = []
            harga_sebelum_diskon = 0
            diskon = 0
            for product_id, nama, harga, stok in rows:
                qty = cart[product_id]
                if stok < qty:
                    raise StokTidakCukup(
                        f"Stok untuk {nama} tersisa {stok}, diminta {qty}.")
                discount_id, potongan = diskon_tertinggi.get(
                    product_id, (None, 0))
                subtotal = (harga-potongan)*qty
                harga_sebelum_diskon += harga*qty
                diskon += potongan * qty
                items.append(
                    (product_id, harga, qty, subtotal, potongan, discount_id))

            harga_total = harga_sebelum_diskon - diskon

            # memasukan data order ke tabel orders
            # pakai now() karna pakai UTC format
            now = timezone.now()

            cursor.execute("""
                            INSERT INTO orders
                                (gmt_created, gmt_modified, status, discount, total_price, user_id, price_before_discount)
                            VALUES
                                (%s,%s,%s,%s,%s,%s,%s)
                            RETURNING id
                    """, [now, now, Order.Status.UNPAID, diskon, harga_total, request.user.id, harga_sebelum_diskon])
            # mengambil baris pertama pada column pertama (order_id) karena returning id hanya mengembalikan id
            order_id = cursor.fetchone()[0]
            # memasukan order per item ke tabel order_items
            # harus masukan order dulu baru nanti dapat order_id (fetchone()[0])
            for product_id, harga, qty, subtotal, potongan, discount_id in items:
                cursor.execute("""
                    INSERT INTO order_items 
                        (order_id, product_id, unit_price, quantity, subtotal, discount_amount, discount_id, gmt_created, gmt_modified)
                    VALUES 
                        (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, [order_id, product_id, harga, qty, subtotal, potongan, discount_id, now, now])
                cursor.execute(
                    "UPDATE products SET stock = stock - %s WHERE id = %s", [qty, product_id])

            cursor.execute("COMMIT")

        except PesananGagal as e:
            cursor.execute("ROLLBACK")
            messages.error(request, str(e))
            return redirect('dashboard:cashier')

        except Exception:
            cursor.execute("ROLLBACK")
            raise

    messages.success(request, "Pesanan telah berhasil dibuat.")
    return redirect("dashboard:cashier")
