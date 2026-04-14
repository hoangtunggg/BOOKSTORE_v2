# Kế Hoạch Tổng Thể: E-Commerce Platform + AI Consultation

---

## MỤC LỤC

- [PHẦN A: REFACTOR HỆ THỐNG E-COMMERCE](#phần-a-refactor-hệ-thống-e-commerce)
- [PHẦN B: XÂY DỰNG AI CONSULTATION](#phần-b-xây-dựng-ai-consultation)

---

# PHẦN A: REFACTOR HỆ THỐNG E-COMMERCE

## A1. Tổng Quan

### Mục tiêu
Chuyển đổi từ hệ thống bán laptop/mobile sang nền tảng e-commerce đa dạng sản phẩm như Amazon với:
- Hệ thống **Category** phân cấp (hierarchical categories)
- **Unified Product Service** thay vì laptop-service + mobile-service riêng lẻ
- Hỗ trợ **attributes động** cho từng loại sản phẩm
- **Search & Filter** nâng cao
- **Review & Rating** system
- **Wishlist** functionality

### Kiến trúc Hiện tại vs Mới

```
HIỆN TẠI:                              MỚI:
┌──────────────────────┐              ┌──────────────────────────────────┐
│   laptop-service     │              │         product-service          │
│   (chỉ bán laptop)   │              │  ┌────────────────────────────┐  │
├──────────────────────┤      =>      │  │ Categories (hierarchical)  │  │
│   mobile-service     │              │  │ Products (flexible attrs)  │  │
│   (chỉ bán mobile)   │              │  │ Reviews & Ratings          │  │
└──────────────────────┘              │  │ Inventory Management       │  │
                                      │  └────────────────────────────┘  │
                                      └──────────────────────────────────┘
```

---

## A2. Database Schema Mới

### Category Model (Hierarchical)
```python
class Category(models.Model):
    name = models.CharField(max_length=255)
    slug = models.SlugField(unique=True)
    parent = models.ForeignKey('self', null=True, blank=True, 
                               on_delete=models.CASCADE, related_name='children')
    description = models.TextField(blank=True)
    image_url = models.URLField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    display_order = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    
    # Ví dụ cây categories:
    # Electronics
    #   ├── Laptops
    #   │   ├── Gaming Laptops
    #   │   ├── Business Laptops
    #   │   └── Ultrabooks
    #   ├── Phones
    #   │   ├── Smartphones
    #   │   └── Feature Phones
    #   ├── Tablets
    #   └── Accessories
    # Fashion
    #   ├── Men
    #   ├── Women
    #   └── Kids
    # Home & Kitchen
    # ...
```

### Brand Model
```python
class Brand(models.Model):
    name = models.CharField(max_length=255)
    slug = models.SlugField(unique=True)
    logo_url = models.URLField(blank=True, null=True)
    description = models.TextField(blank=True)
    website = models.URLField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
```

### Product Model (Unified)
```python
class Product(models.Model):
    # Basic Info
    name = models.CharField(max_length=255)
    slug = models.SlugField(unique=True)
    sku = models.CharField(max_length=50, unique=True)
    
    # Relationships
    category = models.ForeignKey(Category, on_delete=models.PROTECT)
    brand = models.ForeignKey(Brand, on_delete=models.SET_NULL, null=True)
    
    # Pricing
    price = models.DecimalField(max_digits=12, decimal_places=2)
    compare_price = models.DecimalField(max_digits=12, decimal_places=2, null=True)  # Giá gốc (để hiển thị giảm giá)
    cost_price = models.DecimalField(max_digits=12, decimal_places=2, null=True)     # Giá vốn
    
    # Inventory
    stock = models.IntegerField(default=0)
    low_stock_threshold = models.IntegerField(default=10)
    
    # Content
    short_description = models.TextField(blank=True)
    description = models.TextField(blank=True)
    
    # SEO
    meta_title = models.CharField(max_length=255, blank=True)
    meta_description = models.TextField(blank=True)
    
    # Status
    is_active = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    
    # Stats (denormalized for performance)
    avg_rating = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    review_count = models.IntegerField(default=0)
    sold_count = models.IntegerField(default=0)
    view_count = models.IntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
```

### ProductImage Model
```python
class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='images')
    image_url = models.URLField()
    alt_text = models.CharField(max_length=255, blank=True)
    is_primary = models.BooleanField(default=False)
    display_order = models.IntegerField(default=0)
```

### ProductAttribute Model (Dynamic Attributes)
```python
class AttributeType(models.Model):
    """Định nghĩa các loại attribute (RAM, CPU, Color, Size, ...)"""
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    data_type = models.CharField(max_length=20, choices=[
        ('text', 'Text'),
        ('number', 'Number'),
        ('boolean', 'Boolean'),
        ('select', 'Select'),
    ])
    unit = models.CharField(max_length=20, blank=True)  # GB, inch, kg, ...
    is_filterable = models.BooleanField(default=True)
    is_comparable = models.BooleanField(default=True)

class CategoryAttribute(models.Model):
    """Liên kết attribute với category"""
    category = models.ForeignKey(Category, on_delete=models.CASCADE)
    attribute_type = models.ForeignKey(AttributeType, on_delete=models.CASCADE)
    is_required = models.BooleanField(default=False)
    display_order = models.IntegerField(default=0)

class ProductAttribute(models.Model):
    """Giá trị attribute của từng sản phẩm"""
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='attributes')
    attribute_type = models.ForeignKey(AttributeType, on_delete=models.CASCADE)
    value = models.CharField(max_length=500)
    
    # Ví dụ:
    # Laptop: RAM=16GB, CPU=Intel i7, Screen=15.6 inch
    # Phone: RAM=8GB, Camera=108MP, Battery=5000mAh
    # Shirt: Size=L, Color=Blue, Material=Cotton
```

### ProductVariant Model (Optional - for products with variants)
```python
class ProductVariant(models.Model):
    """Biến thể sản phẩm (màu sắc, size, ...)"""
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='variants')
    name = models.CharField(max_length=255)  # "Red - 128GB"
    sku = models.CharField(max_length=50, unique=True)
    price = models.DecimalField(max_digits=12, decimal_places=2)
    stock = models.IntegerField(default=0)
    image_url = models.URLField(blank=True, null=True)
    attributes = models.JSONField(default=dict)  # {"color": "red", "storage": "128GB"}
    is_active = models.BooleanField(default=True)
```

### Review Model
```python
class Review(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='reviews')
    customer_id = models.IntegerField()
    rating = models.IntegerField(choices=[(i, i) for i in range(1, 6)])
    title = models.CharField(max_length=255, blank=True)
    comment = models.TextField()
    is_verified_purchase = models.BooleanField(default=False)
    is_approved = models.BooleanField(default=True)
    helpful_count = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
```

### Wishlist Model
```python
class Wishlist(models.Model):
    customer_id = models.IntegerField()
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['customer_id', 'product']
```

---

## A3. Cấu Trúc Thư Mục Mới

```
kiemtra01_04.04_tunglh/
├── api-gateway/                    # UPDATED
├── auth-service/                   # UNCHANGED
├── customer-service/               # UNCHANGED
├── staff-service/                  # UNCHANGED
├── product-service/                # NEW (replaces laptop-service + mobile-service)
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── manage.py
│   ├── product_service/
│   │   ├── settings.py
│   │   └── urls.py
│   └── app/
│       ├── models.py              # Category, Brand, Product, Attribute, Review, Wishlist
│       ├── serializers.py
│       ├── views/
│       │   ├── category_views.py
│       │   ├── product_views.py
│       │   ├── review_views.py
│       │   └── wishlist_views.py
│       ├── filters.py             # Advanced filtering
│       ├── search.py              # Search logic
│       └── fixtures/
│           ├── categories.json
│           ├── brands.json
│           └── products.json
├── cart-service/                   # UPDATED (remove product_type logic)
├── order-service/                  # UPDATED (remove product_type logic)
├── vendor-service/                 # For multi-vendor support (optional)
├── ai-service/                     # Phase 2
├── doc/
└── docker-compose.yml              # UPDATED
```

---

## A4. API Endpoints Mới

### Category APIs
```
GET    /api/categories/                    # List all categories (tree structure)
GET    /api/categories/{slug}/             # Category detail
GET    /api/categories/{slug}/products/    # Products in category
GET    /api/categories/{slug}/attributes/  # Filterable attributes for category
```

### Brand APIs
```
GET    /api/brands/                        # List all brands
GET    /api/brands/{slug}/                 # Brand detail
GET    /api/brands/{slug}/products/        # Products by brand
```

### Product APIs
```
GET    /api/products/                      # List products (with filters, search, pagination)
GET    /api/products/{slug}/               # Product detail
GET    /api/products/{slug}/reviews/       # Product reviews
POST   /api/products/{slug}/reviews/       # Add review
GET    /api/products/{id}/related/         # Related products
GET    /api/products/featured/             # Featured products
GET    /api/products/best-sellers/         # Best selling products
GET    /api/products/new-arrivals/         # New arrivals
POST   /api/products/{id}/reduce-stock/    # Reduce stock (internal)
POST   /api/products/{id}/restore-stock/   # Restore stock (internal)
```

### Search & Filter
```
GET /api/products/?q=iphone                           # Search
GET /api/products/?category=smartphones               # Filter by category
GET /api/products/?brand=apple,samsung                # Filter by brands
GET /api/products/?min_price=1000&max_price=5000      # Price range
GET /api/products/?rating=4                           # Min rating
GET /api/products/?attrs=ram:16gb,screen:15.6         # Dynamic attributes
GET /api/products/?sort=price_asc|price_desc|newest|popular|rating
GET /api/products/?page=1&page_size=20                # Pagination
```

### Wishlist APIs
```
GET    /api/wishlist/{customer_id}/        # Get wishlist
POST   /api/wishlist/                      # Add to wishlist
DELETE /api/wishlist/{customer_id}/{product_id}/  # Remove from wishlist
```

---

## A5. Sample Categories

```json
[
  {
    "name": "Electronics",
    "slug": "electronics",
    "children": [
      {
        "name": "Computers & Laptops",
        "slug": "computers-laptops",
        "children": [
          {"name": "Gaming Laptops", "slug": "gaming-laptops"},
          {"name": "Business Laptops", "slug": "business-laptops"},
          {"name": "Ultrabooks", "slug": "ultrabooks"},
          {"name": "Desktop PCs", "slug": "desktop-pcs"}
        ]
      },
      {
        "name": "Phones & Tablets",
        "slug": "phones-tablets",
        "children": [
          {"name": "Smartphones", "slug": "smartphones"},
          {"name": "Tablets", "slug": "tablets"},
          {"name": "Feature Phones", "slug": "feature-phones"}
        ]
      },
      {
        "name": "Audio & Video",
        "slug": "audio-video",
        "children": [
          {"name": "Headphones", "slug": "headphones"},
          {"name": "Speakers", "slug": "speakers"},
          {"name": "TVs", "slug": "tvs"}
        ]
      },
      {
        "name": "Cameras", "slug": "cameras"
      },
      {
        "name": "Accessories", "slug": "accessories"
      }
    ]
  },
  {
    "name": "Fashion",
    "slug": "fashion",
    "children": [
      {"name": "Men's Fashion", "slug": "mens-fashion"},
      {"name": "Women's Fashion", "slug": "womens-fashion"},
      {"name": "Kids' Fashion", "slug": "kids-fashion"},
      {"name": "Shoes", "slug": "shoes"},
      {"name": "Watches", "slug": "watches"}
    ]
  },
  {
    "name": "Home & Kitchen",
    "slug": "home-kitchen",
    "children": [
      {"name": "Furniture", "slug": "furniture"},
      {"name": "Kitchen Appliances", "slug": "kitchen-appliances"},
      {"name": "Home Decor", "slug": "home-decor"}
    ]
  },
  {
    "name": "Sports & Outdoors",
    "slug": "sports-outdoors"
  },
  {
    "name": "Books", "slug": "books"
  },
  {
    "name": "Health & Beauty",
    "slug": "health-beauty"
  }
]
```

---

## A6. Migration Plan

### Step 1: Tạo product-service mới
- [ ] Tạo Django project với cấu trúc mới
- [ ] Implement models (Category, Brand, Product, Attribute, Review)
- [ ] Implement serializers và views
- [ ] Tạo fixtures với sample data

### Step 2: Migrate dữ liệu từ laptop-service và mobile-service
```python
# Migration script
def migrate_laptops():
    laptops = fetch_from_laptop_service()
    category = Category.objects.get(slug='computers-laptops')
    
    for laptop in laptops:
        product = Product.objects.create(
            name=laptop['name'],
            category=category,
            brand=Brand.objects.get_or_create(name=laptop['brand']),
            price=laptop['price'],
            stock=laptop['stock'],
            description=laptop['description'],
        )
        # Migrate attributes
        ProductAttribute.objects.create(
            product=product,
            attribute_type=AttributeType.objects.get(slug='ram'),
            value=laptop['ram']
        )
        # ... more attributes
```

### Step 3: Update cart-service
- [ ] Remove `product_type` field
- [ ] Update API calls to use unified product-service

### Step 4: Update order-service
- [ ] Remove `product_type` logic
- [ ] Update API calls

### Step 5: Update api-gateway
- [ ] Update frontend templates
- [ ] Add category navigation
- [ ] Update product listing/detail pages

### Step 6: Remove old services
- [ ] Remove laptop-service
- [ ] Remove mobile-service
- [ ] Update docker-compose.yml

---

## A7. Updated docker-compose.yml

```yaml
services:
  # ... databases unchanged ...
  
  product-service:
    build: ./product-service
    ports:
      - "8003:8000"
    environment:
      - DB_ENGINE=django.db.backends.postgresql
      - DB_NAME=product_db
      - DB_HOST=postgres-db
      - ELASTICSEARCH_URL=http://elasticsearch:9200  # Optional: for advanced search
    depends_on:
      postgres-db:
        condition: service_healthy
  
  # Remove laptop-service and mobile-service
  
  cart-service:
    # ... updated PRODUCT_SERVICE_URL
    environment:
      - PRODUCT_SERVICE_URL=http://product-service:8000
  
  order-service:
    # ... updated
    environment:
      - PRODUCT_SERVICE_URL=http://product-service:8000
  
  # Optional: Elasticsearch for advanced search
  elasticsearch:
    image: elasticsearch:8.11.0
    environment:
      - discovery.type=single-node
      - xpack.security.enabled=false
    ports:
      - "9200:9200"
```

---

# PHẦN B: XÂY DỰNG AI CONSULTATION

**(Thực hiện SAU khi hoàn thành PHẦN A)**

## B1. Tổng Quan

### Mục tiêu
Xây dựng hệ thống AI phân tích hành vi khách hàng và tư vấn dịch vụ tự động cho nền tảng e-commerce đa dạng.

### Kiến trúc AI Service
```
┌─────────────────────────────────────────────────────────────────┐
│                        API Gateway (:8000)                       │
├─────────────────────────────────────────────────────────────────┤
│   ┌─────────────────────────────────────────────────────────┐   │
│   │           AI CONSULTATION SERVICE (:8010)                │   │
│   │  ┌─────────────┐  ┌──────────────┐  ┌───────────────┐   │   │
│   │  │ Behavior    │  │ Knowledge    │  │ RAG Chat      │   │   │
│   │  │ Model (DL)  │  │ Base (KB)    │  │ Engine        │   │   │
│   │  └─────────────┘  └──────────────┘  └───────────────┘   │   │
│   └─────────────────────────────────────────────────────────┘   │
├─────────────────────────────────────────────────────────────────┤
│          ChromaDB (Vector Store)  │  Redis (Cache)               │
└─────────────────────────────────────────────────────────────────┘
```

---

## B2. Behavior Model (Deep Learning)

### Input Features
```python
behavior_features = {
    # Demographic
    'customer_segment': categorical,        # new, returning, vip
    
    # Purchase History
    'total_orders': numeric,
    'total_spent': numeric,
    'avg_order_value': numeric,
    'favorite_categories': list,            # Top 3 categories
    'favorite_brands': list,                # Top 3 brands
    'purchase_frequency_days': numeric,
    
    # Browsing Behavior
    'recently_viewed_products': list,
    'recently_viewed_categories': list,
    'cart_items': list,
    'wishlist_items': list,
    'search_queries': list,
    
    # Engagement
    'avg_session_duration': numeric,
    'pages_per_session': numeric,
    'cart_abandonment_rate': numeric,
    
    # Price Sensitivity
    'avg_product_price_purchased': numeric,
    'discount_usage_rate': numeric,
}
```

### Model Architecture
```
┌──────────────────────────────────────────────────────────────┐
│                    BEHAVIOR MODEL (PyTorch)                   │
├──────────────────────────────────────────────────────────────┤
│  Inputs:                                                      │
│  ├── Customer Embedding (64-dim)                              │
│  ├── Product Sequence Embedding (LSTM/Transformer)            │
│  ├── Category Embedding (32-dim)                              │
│  └── Numerical Features (normalized)                          │
├──────────────────────────────────────────────────────────────┤
│  Fusion Layer: Concat + Dense(512) + ReLU                     │
├──────────────────────────────────────────────────────────────┤
│  Hidden: Dense(256) → Dense(128) → Dense(64)                  │
├──────────────────────────────────────────────────────────────┤
│  Output Heads:                                                │
│  ├── Next Category Prediction (Softmax over categories)       │
│  ├── Next Product Recommendation (Softmax over products)      │
│  ├── Price Range Preference (Regression)                      │
│  ├── Purchase Intent Score (Sigmoid 0-1)                      │
│  └── Customer Segment (Softmax: budget/mid/premium)           │
└──────────────────────────────────────────────────────────────┘
```

---

## B3. Knowledge Base (KB)

### Structure
```
knowledge_base/
├── products/
│   └── (Sync từ product-service - auto-generated)
├── categories/
│   └── category_guides.md           # Hướng dẫn chọn theo category
├── policies/
│   ├── warranty.md
│   ├── return_policy.md
│   ├── shipping.md
│   └── payment.md
├── faqs/
│   ├── general_faqs.md
│   ├── ordering_faqs.md
│   └── product_faqs.md
├── buying_guides/
│   ├── how_to_choose_laptop.md
│   ├── how_to_choose_smartphone.md
│   ├── electronics_buying_tips.md
│   └── ...
└── promotions/
    └── current_deals.json
```

---

## B4. RAG Engine

### Components
```python
rag_config = {
    'embedding_model': 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2',
    'vector_store': 'ChromaDB',
    'llm': 'Local model-runtime (vLLM / llama.cpp / Ollama)',
    'chunk_size': 500,
    'chunk_overlap': 50,
    'top_k_retrieval': 5,
}
```

### Chat Flow
```
1. User: "Tôi muốn mua laptop cho công việc văn phòng, ngân sách 15 triệu"

2. Behavior Context Enhancement:
   - Lấy thông tin khách hàng từ behavior model
   - Past purchases, preferences, segment

3. Query Processing:
   - Extract intent: product_recommendation
   - Extract entities: category=laptop, use_case=office, budget=15M

4. Retrieval:
   - Search KB for laptop buying guide
   - Search products matching criteria
   - Get relevant policies

5. Generation:
   - Combine behavior context + retrieved info
   - Generate personalized recommendation

6. Response:
   "Dựa trên nhu cầu văn phòng của bạn, tôi đề xuất:
    1. Dell Inspiron 15 - 14.5 triệu (phù hợp nhất)
    2. HP 15s - 13.8 triệu (tiết kiệm)
    3. Lenovo IdeaPad 3 - 14.9 triệu
    
    Cả 3 đều có: Core i5, 8GB RAM, SSD 256GB - đủ cho Word, Excel, browsing.
    Bạn muốn xem chi tiết sản phẩm nào?"
```

---

## B5. API Endpoints

```
POST /api/ai/analyze-behavior/
- Input: customer_id
- Output: customer segment, preferences, recommendations

POST /api/ai/recommend/
- Input: customer_id, category (optional), budget (optional)
- Output: personalized product recommendations

POST /api/ai/chat/
- Input: customer_id, message, conversation_history
- Output: AI consultation response

GET /api/ai/similar-products/{product_id}/
- Output: Similar products based on attributes

POST /api/ai/compare/
- Input: product_ids[]
- Output: Detailed comparison
```

---

## B6. Checklist Nâng Cấp AI Đầy Đủ (Production + Research)

### B6.1 Event Streaming & Data Foundation

- [x] Chuẩn hóa event schema cơ bản (`search_query`, `view_item`, `add_to_cart`, `remove_from_cart`, `checkout_start`, `purchase_completed`)
- [ ] Bổ sung versioning cho event schema
- [ ] Thiết lập DL-ready dataset builder theo chuỗi user/session (time-order, deduplicate, sessionization)
- [ ] Tách train/val/test theo thời gian (time-based split) để tránh data leakage
- [ ] Data quality checks: null-rate, duplicate rate, schema drift, queue lag monitor
- [ ] Feature store cho recency/frequency/monetary + category affinity + action weights

### B6.2 Deep Learning for Behavior Analysis

- [x] Baseline tuần tự nâng cấp (SASRec-like Transformer + sequence intent embedding service)
- [x] Inference service xuất `user_intent_embedding` realtime cho chat/recommend (MVP heuristic)
- [ ] Đánh giá model bằng HitRate@K, NDCG@K, MRR, AUC, add-to-cart uplift
- [ ] Hyperparameter tracking + model registry (version, dataset window, metrics)

### B6.3 Graph Neural Network (Recommended Track)

- [ ] Snapshot graph từ Neo4j sang format huấn luyện (PyG/DGL)
- [ ] Train GNN (GraphSAGE/GAT/LightGCN) để học user/product embeddings
- [ ] Fusion embedding: sequence embedding + graph embedding cho ranking
- [ ] Online serving strategy: batch refresh + incremental update

### B6.4 SPD + Trust Modeling (Advanced Research Track)

- [ ] Thiết kế biểu diễn `X_u in SPD(d)` cho user uncertainty/interaction structure
- [ ] Áp dụng Affine-Invariant Riemannian Metric (AIRM) cho similarity/clustering
- [ ] Trust propagation trên user-product-user graph với edge weights
- [ ] Benchmark với baseline Euclidean embeddings để chứng minh cải thiện

### B6.5 Graph Knowledge Base Hardening

- [x] Ontology nền tảng: `Product`, `Category`, `Brand`, `Attribute` (cần mở rộng thêm `User`, `Query`)
- [ ] Weighted edges: `w(u,p)=a*click + b*cart + c*purchase`
- [x] Daily graph sync job (`sync_graph_catalog`) đã có
- [ ] Near-real-time graph update từ broker
- [ ] Full reconciliation job giữa relational DB và graph snapshots
- [ ] `BOUGHT_TOGETHER`, `SIMILAR_TO`, `VIEWED_AFTER` edges cho recommendation nâng cao

### B6.6 GraphRAG + Chat Quality

- [x] Entity extraction cơ bản (brand, budget)
- [x] Hybrid retrieval: Graph (precision) + Vector (semantic) + behavior context
- [ ] Fusion/rerank scoring (intent similarity + graph constraints + business rules)
- [x] Generation qua local runtime nội bộ, không gọi API ngoài (hiện tại runtime còn dạng stub)
- [x] Fallback card mode khi timeout/overload để bảo toàn SLA
- [x] UI chat hiển thị sources và product cards

### B6.7 MLOps, Observability, Rollout

- [ ] Training pipeline tự động (schedule + reproducibility + artifact storage)
- [ ] Canary rollout, A/B test giữa rule-based vs LSTM vs GNN
- [ ] Runtime metrics: p50/p95 latency, timeout rate, fallback rate, queue lag, error rate
- [ ] Business metrics: CTR recommendation, conversion uplift, repeat purchase uplift
- [ ] Alerting + SLO/SLA dashboard cho `ai-service`, `model-runtime`, `neo4j`, `broker`

---

## DANH SÁCH CÔNG VIỆC (TODOS)

### PHASE A: E-Commerce Refactor

| ID | Task | Status |
|----|------|--------|
| A1 | Tạo product-service mới (models, views, serializers) | pending |
| A2 | Tạo fixtures cho categories, brands, sample products | pending |
| A3 | Update cart-service (remove product_type) | pending |
| A4 | Update order-service (remove product_type) | pending |
| A5 | Update api-gateway frontend | pending |
| A6 | Migrate dữ liệu từ laptop/mobile service | pending |
| A7 | Remove laptop-service, mobile-service | pending |
| A8 | Testing & bug fixes | pending |

### PHASE B: AI Consultation

| ID | Task | Status |
|----|------|--------|
| B1 | Setup ai-service (Django project) | done |
| B2 | Data collection module | done |
| B3 | Behavior model development (PyTorch) | in_progress |
| B4 | Knowledge base creation | done |
| B5 | RAG engine implementation | done |
| B6 | API development | done |
| B7 | Integration với hệ thống | in_progress |
| B8 | Testing & deployment | in_progress |
| B9 | Sequential DL (LSTM/GRU) train + inference service | in_progress |
| B10 | GNN embedding pipeline (PyG/DGL) | pending |
| B11 | SPD trust modeling prototype | pending |
| B12 | Graph edge weighting + trust propagation | pending |
| B13 | GraphRAG fusion/rerank + UI product cards | in_progress |
| B14 | Local model-runtime productionization (vLLM/llama.cpp/Ollama) | pending |
| B15 | MLOps + registry + A/B + observability | pending |

---

## Công Nghệ Sử Dụng

| Component | Technology |
|-----------|------------|
| Backend Framework | Django REST Framework |
| Database | PostgreSQL |
| Search (optional) | Elasticsearch / OpenSearch |
| Event Streaming | RabbitMQ / Kafka |
| Graph Database | Neo4j |
| Deep Learning | PyTorch |
| Graph Learning | PyTorch Geometric (PyG) / DGL |
| Embedding | Sentence-Transformers (local) |
| Vector Store | ChromaDB / FAISS |
| LLM Runtime | vLLM / llama.cpp / Ollama (local only) |
| Trust Geometry | SPD manifold + AIRM |
| Caching | Redis |
| Containerization | Docker |

---

*Document created: April 2026*  
*Project: kiemtra01_04.04_tunglh*  
*Version: 2.0 - Full E-Commerce + AI Platform*
