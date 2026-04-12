# Kế hoạch tối ưu AI cho hệ thống bằng **Deep Learning local** (không gọi API ngoài)

## 1) Mục tiêu và nguyên tắc bắt buộc

- Không gọi API AI bên thứ ba (OpenAI/Cloud LLM).
- Toàn bộ năng lực AI chạy on-prem/self-hosted bằng mô hình Deep Learning local.
- Thiết kế theo kiến trúc microservice, ưu tiên event-driven để tránh nghẽn khi lưu lượng tăng.
- Có SLA rõ ràng cho chatbot: nhanh, ổn định, có fallback an toàn khi model runtime quá tải.

---

## 2) Tối ưu kiến trúc tổng thể theo hướng Event-Driven + Local AI

### 2.1 Thành phần cốt lõi

- `api-gateway`: tiếp nhận request người dùng.
- `django business services`: product/cart/order/customer/staff.
- `event broker`: RabbitMQ hoặc Kafka để truyền sự kiện hành vi.
- `ai-service`: điều phối AI (behavior, retrieval, orchestration, recommendation).
- `model-runtime`: container riêng chạy LLM local (`vLLM` nếu GPU, `llama.cpp` nếu CPU).
- `vector store`: ChromaDB cho semantic retrieval.
- `graph store`: Neo4j cho truy vấn quan hệ chính xác.

### 2.2 Nguyên tắc tích hợp

- Các service Django **không gọi trực tiếp** sang `ai-service` cho từng click event.
- Mọi hành vi người dùng được publish vào broker và `ai-service` consume bất đồng bộ.
- Tách `model-runtime` khỏi API logic để dễ scale và kiểm soát tài nguyên.
- Model weights/checkpoints bắt buộc mount qua persistent volume.

---

## 3) Xây dựng `model_behavior` bằng Deep Learning (Sequence Modeling)

## 3.1 Thu thập dữ liệu hành vi bằng Event Streaming

### Event cần phát sinh

- `search_query`
- `view_item`
- `add_to_cart`
- `remove_from_cart`
- (khuyến nghị thêm) `checkout_start`, `purchase_completed`

### Envelope event chuẩn

- `event_id`, `event_type`, `event_time`
- `user_id` (nullable), `session_id`
- `product_id`, `category_id`, `brand_id` (nếu có)
- `query_text` (cho search)
- `price_snapshot`, `device_type`, `channel`

### Luồng dữ liệu

1. Product/Cart/Order service publish event vào broker.
2. `ai-service` consumer đọc event, chuẩn hóa schema.
3. Ghi vào `behavior_event_store` (append-only) và build chuỗi theo user/session.

## 3.2 Thiết kế mô hình tuần tự

### Lựa chọn kiến trúc

- Baseline nhẹ: `RNN/LSTM/GRU` (train nhanh, dễ vận hành).
- Mục tiêu hiệu năng cao: `SASRec` (Transformer tự chú ý cho recommendation tuần tự).

### Input

- Chuỗi item/category gần nhất của user theo thời gian.
- Embedding loại hành vi + trọng số hành vi:
  - `add_to_cart` trọng số cao,
  - `view_item` thấp hơn,
  - `search_query` dùng như tín hiệu ý định.

### Output

- `user_intent_embedding` (vector sở thích hiện tại).
- Hoặc `Top-K next-item prediction` (sản phẩm kế tiếp có xác suất mua cao).

### Huấn luyện và đánh giá

- Loss: next-item cross entropy + contrastive auxiliary loss (khuyến nghị).
- Metrics: HitRate@K, NDCG@K, MRR, Add-to-cart uplift.
- Tách tập train/val/test theo thời gian để tránh leak dữ liệu tương lai.

---

## 4) Xây dựng Knowledge Base dạng Graph (Graph KB)

## 4.1 Lý do dùng Graph DB

- Truy vấn quan hệ người dùng-sản phẩm-danh mục nhanh và chính xác hơn join phức tạp trên relational DB trong ngữ cảnh RAG.

## 4.2 Ontology đề xuất

### Nodes

- `User`
- `Product`
- `Category`
- `Brand`
- `Attribute` (màu sắc, dung lượng, pin, RAM...)

### Edges

- `(:User)-[:VIEWED]->(:Product)`
- `(:User)-[:ADDED_TO_CART]->(:Product)`
- `(:Product)-[:BELONGS_TO]->(:Category)`
- `(:Product)-[:OF_BRAND]->(:Brand)`
- `(:Product)-[:HAS_ATTRIBUTE]->(:Attribute)`
- `(:Product)-[:BOUGHT_TOGETHER]->(:Product)` (khai thác từ order history)

## 4.3 Pipeline đồng bộ dữ liệu sang Graph

- Near-real-time: consume event từ broker để update graph edge.
- Batch daily: đồng bộ catalog đầy đủ (product/category/brand/attribute).
- Có job kiểm tra consistency giữa relational DB và graph snapshots.

---

## 5) Triển khai Hybrid RAG cho Chat tư vấn (GraphRAG)

Ví dụ truy vấn người dùng: *"Tôi muốn tìm điện thoại Samsung dưới 10 triệu, pin trâu giống cái tôi vừa xem."*

## 5.1 Luồng xử lý chuẩn

1. **Behavior Context**
   - Lấy `user_intent_embedding` từ `model_behavior` để xác định ngữ cảnh gần nhất ("cái vừa xem").

2. **Entity Extraction**
   - Dùng local LLM hoặc NLP model nhẹ để bóc tách:
   - `brand=Samsung`, `price<10M`, `feature=pin trâu`.

3. **Graph Retrieval (chính xác)**
   - Dùng Cypher query trên Neo4j để lọc Product đúng brand/price/category/quan hệ hành vi.

4. **Vector Retrieval (ngữ nghĩa)**
   - Dùng ChromaDB tìm mô tả/review có semantic tương đồng với nhu cầu "pin trâu".

5. **Fusion + Rerank**
   - Hợp nhất tập ứng viên từ Graph + Vector.
   - Rerank bằng score tổng hợp (intent similarity + graph constraints + business rules).

6. **Generation bằng local LLM**
   - Truyền context đã hợp nhất vào prompt.
   - Sinh câu trả lời tự nhiên + lý do đề xuất + danh sách sản phẩm ưu tiên.

## 5.2 Cơ chế fallback khi quá tải

- Nếu LLM timeout/quá tải:
  - Trả về `product cards` + bullet reason từ kết quả Graph/Vector.
  - Không cố sinh đoạn text dài để bảo toàn SLA.

---

## 6) Deploy và tích hợp trong hệ Microservice

## 6.1 Định hình service

- Giữ backend nghiệp vụ Django như hiện tại.
- `ai-service` nên chuyển dần sang FastAPI (async, hiệu quả cho ML inference orchestration).
- `model-runtime` độc lập:
  - GPU: `vLLM`
  - CPU: `llama.cpp`

## 6.2 Docker/K8s và volume

- Dùng Docker Compose giai đoạn đầu, nâng lên Kubernetes khi scale.
- Mount persistent volumes:
  - LLM weights
  - behavior/recommendation checkpoints
  - Chroma persistence
  - Neo4j data

## 6.3 SLA và vận hành

- Timeout chặt khi gọi `model-runtime` (ví dụ 2-4s cho first token, hard timeout tổng).
- Circuit breaker + retry có giới hạn.
- Autoscale tách biệt cho `ai-service` và `model-runtime`.

---

## 7) Lộ trình triển khai theo phase

## Phase A — Event Streaming Foundation

1. Chọn broker (RabbitMQ/Kafka).
2. Chuẩn hóa event schema + topic naming.
3. Publish event từ Product/Cart/Order services.
4. Tạo consumer trong `ai-service` + event store.

**Deliverable:** Pipeline hành vi real-time ổn định, không call sync gây nghẽn.

## Phase B — `model_behavior` tuần tự

1. Build dataset chuỗi hành vi theo user/session.
2. Train baseline LSTM.
3. Train SASRec và so sánh metrics.
4. Chọn model production + xuất `user_intent_embedding` service.

**Deliverable:** Model hành vi tuần tự có metric tốt hơn baseline rule-based/collaborative filtering.

## Phase C — Graph KB

1. Dựng Neo4j + schema ontology.
2. Batch sync catalog + streaming sync interactions.
3. Tạo bộ Cypher query templates cho recommendation/chat.

**Deliverable:** Graph truy vấn được các ràng buộc quan hệ phức tạp.

## Phase D — Hybrid GraphRAG

1. Entity extraction pipeline local.
2. Graph retrieval + vector retrieval + fusion/rerank.
3. Generation qua local LLM runtime.
4. Fallback product-cards khi timeout.

**Deliverable:** Chat tư vấn có ngữ cảnh hành vi + truy vấn chính xác + trả lời tự nhiên.

## Phase E — Production Hardening

1. Observability đầy đủ (latency, quality, queue lag).
2. Canary rollout theo traffic.
3. A/B test so với baseline cũ.
4. Tối ưu tài nguyên Linux/GPU/CPU.

**Deliverable:** Hệ AI local đạt SLA và quality mục tiêu.

---

## 8) Thay đổi kỹ thuật cụ thể theo mã nguồn

- `docker-compose.yml`
  - Thêm `rabbitmq|kafka`, `neo4j`, `model-runtime`.
  - Bỏ `OPENAI_API_KEY`.
- `ai-service/rag_engine/chat_engine.py`
  - Xóa nhánh OpenAI.
  - Thêm orchestration GraphRAG + local runtime client.
- `ai-service/app/views.py`
  - Bổ sung timeout, circuit breaker, response fallback card mode.
- `ai-service/behavior_model/*`
  - Thêm pipeline train/infer cho LSTM/SASRec.
- (khuyến nghị) Tạo service/module `event-consumer` trong `ai-service`
  - Consume broker và ghi sequence store.

---

## 9) Definition of Done

- [ ] Không còn import/call OpenAI trong runtime.
- [ ] Event streaming chạy ổn định cho `search/view/add/remove`.
- [ ] Có `model_behavior` tuần tự (LSTM hoặc SASRec) chạy production inference.
- [ ] Graph KB (Neo4j) có đủ node/edge theo ontology.
- [ ] Chat GraphRAG chạy local end-to-end (Graph + Vector + Local LLM).
- [ ] Fallback product-cards hoạt động khi LLM timeout.
- [ ] `run_tests.sh` và smoke test AI pass.
- [ ] Metric vận hành đạt ngưỡng SLA đã định.

---

## 10) KPI theo dõi sau triển khai

- p95 chat latency
- Queue lag (broker) và consumer throughput
- HitRate@K/NDCG@K của recommendation
- CTR recommendation và conversion uplift
- Tỷ lệ fallback do timeout
- Error rate theo từng thành phần (ai-service, model-runtime, graph db)
