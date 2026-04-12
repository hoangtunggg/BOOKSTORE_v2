# 🧪 Hướng dẫn Test Tính Năng AI Mới - Từ Góc Người Dùng

> Đây là hướng dẫn chi tiết để bạn tự test hệ thống AI local (Deep Learning) như một người dùng thực tế trong store NovaMart.

---

## 📋 Chuẩn bị

### Bước 1: Khởi động hệ thống

```bash
cd /home/htung/kiemtra01_04.04_tunglh
docker compose up -d --build \
  postgres-db mysql-db redis \
  api-gateway product-service cart-service order-service \
  ai-service model-runtime rabbitmq neo4j ai-event-consumer
```

Chờ 2-3 phút để các service khởi động.

### Bước 2: Kiểm tra trạng thái

```bash
# Kiểm tra API Gateway
curl http://localhost:8000/health/

# Kiểm tra AI Service
curl http://localhost:8010/api/ai/health/

# Kiểm tra Model Runtime
curl http://localhost:8031/health
```

Kết quả: Tất cả trả về `200 OK` ✅

---

## 🚀 Test Quy Trình Người Dùng

### **Sơ đồ quy trình:**

```
1. Người dùng truy cập store
   ↓
2. Xem sản phẩm → sinh sự kiện view_item
   ↓
3. Thêm giỏ hàng → sinh sự kiện add_to_cart
   ↓
4. Mở chat AI
   ↓
5. Gửi câu hỏi tư vấn
   ↓
6. AI trả lời dựa trên hành vi + KB + Graph
```

---

## 🎯 Test Chi Tiết Từng Bước

### **BƯỚC 1: Đăng nhập Store**

Truy cập: **http://localhost:8000/store/**

- Click **"Đăng nhập"** hoặc **"Tạo tài khoản"** (nếu chưa có)
- Đăng nhập với tài khoản test
  - Email: `customer1@test.com`
  - Mật khẩu: `test123`

**Kết quả mong đợi:** Hiển thị trang chính store với grid sản phẩm

---

### **BƯỚC 2: Sinh Sự Kiện Hành Vi (View Items)**

Trong store, **click xem chi tiết 3-5 sản phẩm**:
- Laptop 
- Điện thoại Samsung
- Tai nghe
- Pin sạc dự phòng

**Mỗi click sinh 1 event:**
```json
{
  "event_type": "view_item",
  "product_id": 101,
  "user_id": 1,
  "session_id": "..."
}
```

Backend sẽ đưa event vào RabbitMQ → `ai-event-consumer` ghi vào DB.

✅ **Xác nhận:** Kiểm tra logs
```bash
docker compose logs -f ai-event-consumer | grep "Ingested"
```

---

### **BƯỚC 3: Thêm Giỏ Hàng**

Click **"Thêm vào giỏ"** cho 1-2 sản phẩm, ví dụ:
- Thêm 1x Laptop
- Thêm 2x Điện thoại Samsung

**Events sinh:**
- `add_to_cart` (weight cao = 1.0)

✅ **Xác nhận:** Giỏ hàng cập nhật số lượng

---

### **BƯỚC 4: Truy Cập Chat AI Tư Vấn**

Từ store, click vào **"💬 AI Tư vấn"** hoặc truy cập trực tiếp:

**URL:** http://localhost:8000/store/ai/chat/

**Giao diện:**
- Chat box 400px cao, scroll được
- Ô nhập tin nhắn phía dưới
- 3 câu hỏi gợi ý sẵn

---

### **BƯỚC 5: Test Chat AI**

#### **Test 5A: Câu hỏi gợi ý #1**

Click nút: **💻 Laptop cho sinh viên**

Hệ thống gửi: `"Tư vấn laptop cho sinh viên ngân sách 15 triệu"`

**Kết quả mong đợi:**
```
Trợ lý AI: 
"Dựa trên lịch sử xem của bạn và ngân sách, mình gợi ý:
- Laptop [tên] (14 triệu đ)
- Laptop [tên] (16 triệu đ)

Lý do: Phù hợp config sinh viên, giá vừa túi..."
```

**Luồng xử lý bên dưới:**
1. `ai-service` lấy `user_intent_embedding` từ behavior events bạn vừa sinh
2. Trích xuất entity: `brand`, `price<15M`, `category=laptop`
3. Query Neo4j: Tìm laptop ≤ 15M
4. Query ChromaDB: Tìm các doc về "laptop sinh viên"
5. Gọi `model-runtime` để sinh câu trả lời local

✅ **Xác nhận:** Trả lời nhanh (~2-6s) + có sản phẩm gợi ý

---

#### **Test 5B: Câu hỏi tư vấn tùy chỉnh**

Nhập trong ô chat:
```
Tôi cần điện thoại pin trâu, camera tốt, dưới 10 triệu, ngôn ngữ Tiếng Việt
```

**Kết quả mong đợi:**
- Trả về danh sách điện thoại phù hợp
- Kèm lý do tư vấn

**Nếu quá lâu (timeout > 6s):**
- Hệ thống fallback về chế độ **product cards** (không sinh text dài)
- Trả về: `"Hệ thống đang tối ưu tốc độ. Đây là gợi ý nhanh: [danh sách thẻ sản phẩm]"`

✅ **Xác nhận:** Luôn có phản hồi (không bao giờ error) - đảm bảo SLA

---

#### **Test 5C: Câu hỏi tri thức (KB)**

Nhập:
```
Chính sách bảo hành của NovaMart như thế nào?
```

**Kết quả mong đợi:**
- AI trả lời từ Knowledge Base (ChromaDB)
- Có nhắc nguồn: "Theo tài liệu bảo hành..."

✅ **Xác nhận:** RAG hoạt động

---

#### **Test 5D: Fallback Mode**

Để test fallback khi LLM quá tải:

```bash
# Dừng model-runtime
docker compose stop model-runtime
```

Nhập chat: `"Tư vấn gì đó"`

**Kết quả mong đợi:**
```
"Hệ thống đang tối ưu tốc độ. Đây là gợi ý nhanh:
- Sản phẩm A (5M đ)
- Sản phẩm B (6M đ)
```

**Không phải full text**, chỉ product cards + ngắn gọn.

✅ **Xác nhận:** SLA được bảo vệ (trả lời < 1s)

```bash
# Bật model-runtime lại
docker compose start model-runtime
```

---

## 📊 Test Advanced (Backend View)

### **Test 6A: Kiểm tra Behavior Event Store**

```bash
docker compose exec -T ai-service python manage.py shell <<'EOF'
from app.models import BehaviorEvent
events = BehaviorEvent.objects.all()[:10]
for e in events:
    print(f"{e.event_type}: user={e.user_id}, product={e.product_id}, time={e.event_time}")
EOF
```

**Kết quả:** Liệt kê 10 event gần nhất được ghi

---

### **Test 6B: Kiểm tra Graph KB (Neo4j)**

```bash
docker compose exec -T neo4j cypher-shell -u neo4j -p neo4jpass <<'EOF'
MATCH (p:Product) RETURN COUNT(p) AS total_products;
MATCH (c:Category) RETURN COUNT(c) AS total_categories;
MATCH (b:Brand) RETURN COUNT(b) AS total_brands;
EOF
```

**Kết quả:** Số lượng nodes trong Graph

---

### **Test 6C: Kiểm tra ChromaDB**

```bash
docker compose exec -T ai-service python manage.py shell <<'EOF'
from rag_engine.chat_engine import ChatEngine
engine = ChatEngine()
print(f"ChromaDB collection count: {engine.collection.count() if engine.collection else 'N/A'}")
EOF
```

---

### **Test 6D: Sync Catalog sang Graph**

```bash
docker compose exec -T ai-service python manage.py sync_graph_catalog
```

**Kết quả:**
```
Synced 50 products to graph
```

---

## 🔍 Test Hiệu Năng (Metrics)

### **Đo Latency Chat**

```bash
time curl -X POST http://localhost:8010/api/ai/chat/ \
  -H 'Content-Type: application/json' \
  -d '{"customer_id":1,"message":"test"}'
```

**Kỳ vọng:**
- Latency < 6s (SLA hard timeout)
- Thường 1-3s nếu model-runtime khỏe

### **Đo Queue Lag (RabbitMQ)**

```bash
docker compose logs ai-event-consumer | grep "Listening" | head -1
# Nếu thấy "Listening queue" → consumer chạy OK
```

### **Đo Model Inference Time**

```bash
curl -X POST http://localhost:8031/generate \
  -H 'Content-Type: application/json' \
  -d '{"message":"test query","context":"context here","max_tokens":200}'
```

**Kỳ vọng:**
- Response time < 2s (model-runtime CPU)
- Nếu có GPU sẽ nhanh hơn

---

## ✅ Checklist Test

- [ ] Store hiển thị sản phẩm
- [ ] Click sản phẩm sinh event (logs)
- [ ] Giỏ hàng update đúng
- [ ] Vào chat AI được
- [ ] Gửi câu hỏi gợi ý → có phản hồi
- [ ] Gửi câu hỏi tùy chỉnh → có phản hồi
- [ ] Gửi KB question → trích xuất từ documents
- [ ] Dừng model-runtime → fallback cards (< 1s)
- [ ] Neo4j có products
- [ ] ChromaDB indexed documents
- [ ] Chat latency < 6s
- [ ] Không có 500 error

---

## 🐛 Troubleshooting

| Vấn đề | Nguyên nhân | Cách khắc phục |
|--------|-----------|----------------|
| Chat không phản hồi | ai-service chưa ready | `docker compose logs ai-service` |
| Câu trả lời quá lâu | model-runtime quá tải | Fallback tự động, hoặc scale model-runtime |
| Neo4j không có data | sync_graph_catalog chưa chạy | `python manage.py sync_graph_catalog` |
| Event không được ghi | consumer chưa chạy | `docker compose logs ai-event-consumer` |
| ChromaDB empty | Chưa index KB | Restart ai-service |

---

## 📚 File Tài Liệu KB

Vị trí: `ai-service/knowledge_base/documents/`

Các file có sẵn:
- `faqs.md` - Câu hỏi thường gặp
- `warranty.md` - Chính sách bảo hành
- `return_policy.md` - Chính sách đổi trả
- `shipping.md` - Vận chuyển
- `buying_guide.md` - Hướng dẫn mua

**Thêm KB mới:**
1. Tạo file `.md` mới trong folder `documents/`
2. Restart `ai-service`
3. Chat sẽ tự index lại

---

## 🎓 Ví dụ Test Script (Tự động)

Tạo file `test_ai_user_flow.sh`:

```bash
#!/bin/bash
cd /home/htung/kiemtra01_04.04_tunglh

echo "1️⃣ Health checks"
curl -s http://localhost:8000/health/ && echo " ✅ API Gateway"
curl -s http://localhost:8010/api/ai/health/ && echo " ✅ AI Service"
curl -s http://localhost:8031/health && echo " ✅ Model Runtime"

echo ""
echo "2️⃣ Ingest events"
for i in {1..5}; do
  curl -s -X POST http://localhost:8010/api/ai/events/ingest/ \
    -H 'Content-Type: application/json' \
    -d "{\"event_id\":\"evt-$i\",\"event_type\":\"view_item\",\"event_time\":\"2026-04-12T12:00:00Z\",\"user_id\":1,\"session_id\":\"s1\",\"product_id\":$((100+i))}" \
    && echo " ✅ Event $i"
done

echo ""
echo "3️⃣ Chat query"
curl -s -X POST http://localhost:8010/api/ai/chat/ \
  -H 'Content-Type: application/json' \
  -d '{"customer_id":1,"message":"Tư vấn laptop"}' | jq .message

echo ""
echo "✅ All tests done!"
```

Chạy:
```bash
chmod +x test_ai_user_flow.sh
./test_ai_user_flow.sh
```

---

## 📞 Hỗ trợ

Nếu gặp lỗi:
1. Kiểm tra logs: `docker compose logs -f [service-name]`
2. Xem status container: `docker compose ps`
3. Restart stack: `docker compose restart`

**Thành công!** 🎉 Bạn vừa test hệ thống AI local (Deep Learning) without external API calls.
