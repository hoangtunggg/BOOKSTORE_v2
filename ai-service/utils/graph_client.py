from django.conf import settings

try:
    from neo4j import GraphDatabase
    NEO4J_AVAILABLE = True
except ImportError:
    NEO4J_AVAILABLE = False


class GraphClient:
    def __init__(self):
        self.driver = None
        if NEO4J_AVAILABLE:
            try:
                self.driver = GraphDatabase.driver(settings.NEO4J_URI, auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD))
            except Exception:
                self.driver = None

    def find_products(self, brand=None, max_price=None, category_id=None, limit=10):
        if not self.driver:
            return []
        query = """
        MATCH (p:Product)
        OPTIONAL MATCH (p)-[:OF_BRAND]->(b:Brand)
        OPTIONAL MATCH (p)-[:BELONGS_TO]->(c:Category)
        WHERE ($brand IS NULL OR toLower(b.name) CONTAINS toLower($brand))
          AND ($max_price IS NULL OR coalesce(p.price, 0) <= $max_price)
          AND ($category_id IS NULL OR c.id = $category_id)
        RETURN p.id AS product_id, p.name AS product_name, coalesce(p.price, 0) AS price,
               coalesce(b.name, '') AS brand, coalesce(c.name, '') AS category
        LIMIT $limit
        """
        with self.driver.session() as session:
            rs = session.run(query, brand=brand, max_price=max_price, category_id=category_id, limit=limit)
            return [dict(r) for r in rs]
