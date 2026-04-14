import requests
from django.conf import settings
from django.core.management.base import BaseCommand
from utils.graph_client import GraphClient


class Command(BaseCommand):
    help = 'Sync product catalog from product-service into Neo4j Graph KB.'

    def handle(self, *args, **options):
        graph = GraphClient()
        if not graph.driver:
            self.stdout.write(self.style.ERROR('Neo4j connection is unavailable'))
            return

        try:
            response = requests.get(f"{settings.PRODUCT_SERVICE_URL}/products/", timeout=8)
            response.raise_for_status()
            products = response.json().get('results', response.json())
        except Exception as exc:
            self.stdout.write(self.style.ERROR(f'Cannot fetch products: {exc}'))
            return

        synced = 0
        with graph.driver.session() as session:
            for p in products:
                pid = p.get('id')
                if not pid:
                    continue
                category_raw = p.get('category')
                brand_raw = p.get('brand')
                attrs = p.get('attributes') or {}
                category_id = category_raw if isinstance(category_raw, int) else (category_raw or {}).get('id', 0)
                category_name = p.get('category_name', '')
                if not category_name and isinstance(category_raw, dict):
                    category_name = category_raw.get('name', '')
                brand_id = brand_raw if isinstance(brand_raw, int) else (brand_raw or {}).get('id', 0)
                brand_name = p.get('brand_name', '')
                if not brand_name and isinstance(brand_raw, dict):
                    brand_name = brand_raw.get('name', '')

                session.run(
                    """
                    MERGE (prod:Product {id: $product_id})
                    SET prod.name = $name, prod.price = $price
                    MERGE (cat:Category {id: $category_id})
                    SET cat.name = $category_name
                    MERGE (brand:Brand {id: $brand_id})
                    SET brand.name = $brand_name
                    MERGE (prod)-[:BELONGS_TO]->(cat)
                    MERGE (prod)-[:OF_BRAND]->(brand)
                    """,
                    product_id=pid,
                    name=p.get('name', ''),
                    price=float(p.get('price') or 0),
                    category_id=category_id,
                    category_name=category_name or 'unknown',
                    brand_id=brand_id,
                    brand_name=brand_name or 'unknown',
                )

                for k, v in attrs.items() if isinstance(attrs, dict) else []:
                    session.run(
                        """
                        MERGE (a:Attribute {name: $attr_name, value: $attr_value})
                        WITH a
                        MATCH (prod:Product {id: $product_id})
                        MERGE (prod)-[:HAS_ATTRIBUTE]->(a)
                        """,
                        attr_name=str(k),
                        attr_value=str(v),
                        product_id=pid,
                    )
                synced += 1

        self.stdout.write(self.style.SUCCESS(f'Synced {synced} products to graph'))
