def get_best_discount(cursor, products_price_by_id: dict[int, int], local_time) -> dict[int, tuple[int, int]]:
    # cek diskon untuk setiap produk yang masuk keranjang dan
    # cek kalau produk tersebut memiliki diskon dari produk atau diskon turunan kategori
    # lalu mengambil diskon yang tercatat kalau ada dan masih aktif
    cursor.execute(
        """
                            SELECT
                                p.id, d.id, d."type" ,d.value
                            FROM
                                products p
                            JOIN
                                discounts d ON d.is_active AND
                                NOT d.is_deleted AND
                                (%s BETWEEN d.start_date AND d.end_date) AND
                                (CARDINALITY(d.weekdays) = 0 OR %s = ANY(d.weekdays)) AND
                                (d.start_time IS NULL OR (%s >= d.start_time AND %s < d.end_time))
                            LEFT JOIN
                                discounts_products dp ON dp.product_id = p.id AND dp.discount_id = d.id
                            LEFT JOIN
                                discounts_categories dc ON dc.category_id = p.category_id AND dc.discount_id = d.id
                            WHERE
                                p.id = ANY(%s) AND
                                (dc.discount_id IS NOT NULL OR dp.discount_id IS NOT NULL)
                        """, [local_time.date(), local_time.weekday(), local_time.time(), local_time.time(), list(products_price_by_id)])
    discount_rows: list[tuple[int, int, str, int]] = cursor.fetchall()

    # diskon yang di apply adalah diskon tertinggi
    diskon_tertinggi: dict[int, tuple[int, int]] = {}
    # membandingkan potongan diskon jika terdapat lebih dari 1 diskon
    for p_id, discount_id, discount_type, discount_value in discount_rows:
        if discount_type == 'percent':
            potongan = (products_price_by_id[p_id] * discount_value) // 100
        else:
            # supaya tidak lebih besar dari harga asli
            potongan = min(products_price_by_id[p_id], discount_value)

        if potongan > diskon_tertinggi.get(p_id, (None, 0))[1]:
            diskon_tertinggi[p_id] = (discount_id, potongan)

    return diskon_tertinggi
