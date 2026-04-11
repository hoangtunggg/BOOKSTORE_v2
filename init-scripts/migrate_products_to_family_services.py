#!/usr/bin/env python3
import os
import psycopg2


def conn(db):
    return psycopg2.connect(
        host=os.getenv('PG_HOST', 'localhost'),
        user=os.getenv('PG_USER', 'tunglh_user'),
        password=os.getenv('PG_PASSWORD', 'tunglh_pass'),
        dbname=db,
        port=int(os.getenv('PG_PORT', '5433')),
    )


def resolve_category_slug(base_slug):
    # product fixtures may use ascii or vietnamese slugs; try known options
    candidates = {
        'laptop': ['laptop', 'laptops'],
        'mobile': ['mobile', 'mobiles', 'dien-thoai', 'smartphone', 'phone'],
    }.get(base_slug, [base_slug])
    return tuple(dict.fromkeys(candidates))


def copy_family(category_key, target_table, target_db):
    src = conn(os.getenv('SRC_DB', 'product_db'))
    dst = conn(target_db)
    inserted = 0

    with src, src.cursor() as s_cur, dst, dst.cursor() as d_cur:
        slugs = resolve_category_slug(category_key)
        s_cur.execute(
            '''
            SELECT p.id, p.category_id, p.brand_id, p.vendor_id, p.name, p.slug,
                   p.description, p.base_price, p.sale_price, p.stock, p.sku,
                   p.status, p.created_at, p.updated_at
            FROM product p
            JOIN category c ON p.category_id = c.id
            WHERE c.slug = ANY(%s)
            ''',
            (list(slugs),),
        )
        rows = s_cur.fetchall()

        for row in rows:
            d_cur.execute(
                f'''
                INSERT INTO {target_table}
                    (id, catalog_category_id, catalog_brand_id, vendor_id, name, slug,
                     description, base_price, sale_price, stock, sku, specs, status,
                     created_at, updated_at)
                VALUES
                    (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, '{{}}'::jsonb, %s, %s, %s)
                ON CONFLICT (id) DO NOTHING
                ''',
                row,
            )
            inserted += d_cur.rowcount

    src.close()
    dst.close()
    print(f"{category_key}: inserted {inserted} row(s) into {target_table}")


if __name__ == '__main__':
    copy_family('laptop', 'laptop', os.getenv('LAPTOP_DB', 'laptop_db'))
    copy_family('mobile', 'mobile', os.getenv('MOBILE_DB', 'mobile_db'))
    print('Family service migration completed.')
