import os
import re
import hashlib
import requests
from typing import Dict, List, Optional
from pathlib import Path
from django.conf import settings
from utils.graph_client import GraphClient

try:
    import chromadb
    from chromadb.config import Settings as ChromaSettings
    CHROMA_AVAILABLE = True
except ImportError:
    CHROMA_AVAILABLE = False

try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False


class ChatEngine:
    def __init__(self):
        self.kb_path = Path(__file__).parent.parent / 'knowledge_base' / 'documents'
        self.chroma_path = os.environ.get('CHROMA_PERSIST_DIR', '/app/chroma_db')
        self.embedding_model_name = os.environ.get('EMBEDDING_MODEL', 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2')
        self.runtime_url = getattr(settings, 'MODEL_RUNTIME_URL', 'http://model-runtime:8001')
        self.runtime_timeout = getattr(settings, 'MODEL_RUNTIME_TIMEOUT', 6)

        self.embedding_model = None
        self.chroma_client = None
        self.collection = None
        self.graph_client = GraphClient()
        self._initialize()

    def _initialize(self):
        if SENTENCE_TRANSFORMERS_AVAILABLE:
            try:
                self.embedding_model = SentenceTransformer(self.embedding_model_name)
            except Exception:
                self.embedding_model = None

        if CHROMA_AVAILABLE:
            try:
                self.chroma_client = chromadb.Client(ChromaSettings(chroma_db_impl='duckdb+parquet', persist_directory=self.chroma_path, anonymized_telemetry=False))
                self.collection = self.chroma_client.get_or_create_collection(name='knowledge_base', metadata={'hnsw:space': 'cosine'})
                if self.collection.count() == 0:
                    self._index_documents()
            except Exception:
                self.collection = None

    def _index_documents(self):
        if not self.collection or not self.embedding_model:
            return
        documents, metadatas, ids = [], [], []
        for doc_file in self.kb_path.glob('*.md'):
            content = doc_file.read_text(encoding='utf-8')
            chunks = self._chunk_document(content)
            for i, chunk in enumerate(chunks):
                doc_id = hashlib.md5(f'{doc_file.stem}_{i}'.encode()).hexdigest()
                documents.append(chunk)
                metadatas.append({'source': doc_file.stem, 'chunk_index': i})
                ids.append(doc_id)
        if documents:
            embeddings = self.embedding_model.encode(documents).tolist()
            self.collection.add(embeddings=embeddings, documents=documents, metadatas=metadatas, ids=ids)

    def _chunk_document(self, content: str) -> List[str]:
        chunks, current = [], ''
        for line in content.split('\n'):
            current += line + '\n'
            if len(current) > 900:
                chunks.append(current.strip())
                current = ''
        if current.strip():
            chunks.append(current.strip())
        return chunks

    def search_knowledge(self, query: str, limit: int = 5) -> List[Dict]:
        if not self.collection or not self.embedding_model:
            return self._fallback_search(query, limit)
        query_embedding = self.embedding_model.encode([query]).tolist()
        results = self.collection.query(query_embeddings=query_embedding, n_results=limit, include=['documents', 'metadatas', 'distances'])
        formatted = []
        if results.get('documents') and results['documents'][0]:
            for i, doc in enumerate(results['documents'][0]):
                formatted.append({
                    'content': doc,
                    'source': results['metadatas'][0][i].get('source', ''),
                    'title': results['metadatas'][0][i].get('source', ''),
                    'score': 1 - results['distances'][0][i]
                })
        return formatted

    def _fallback_search(self, query: str, limit: int) -> List[Dict]:
        results = []
        q = query.lower()
        for doc_file in self.kb_path.glob('*.md'):
            content = doc_file.read_text(encoding='utf-8')
            score = sum(content.lower().count(w) for w in q.split())
            if score > 0:
                results.append({'content': content[:500], 'source': doc_file.stem, 'title': doc_file.stem, 'score': min(1.0, score / 10)})
        results.sort(key=lambda x: x['score'], reverse=True)
        return results[:limit]

    def chat(self, message: str, history: List[Dict] = None, behavior: Optional[object] = None, recent_events: Optional[List[Dict]] = None) -> Dict:
        history = history or []
        relevant_docs = self.search_knowledge(message, limit=3)
        entities = self._extract_entities(message)
        graph_candidates = self.graph_client.find_products(brand=entities.get('brand'), max_price=entities.get('max_price'), category_id=entities.get('category_id'), limit=8)

        context = self._build_context(relevant_docs, behavior, recent_events, graph_candidates)
        generated = self._generate_with_local_runtime(message, context, graph_candidates)
        if generated.get('mode') == 'fallback_cards':
            return {
                'message': generated['message'],
                'sources': [{'source': d['source'], 'title': d['title']} for d in relevant_docs],
                'behavior_context': self._serialize_behavior(behavior) if behavior else {},
                'suggested_products': graph_candidates[:5],
                'mode': 'fallback_cards'
            }

        return {
            'message': generated['message'],
            'sources': [{'source': d['source'], 'title': d['title']} for d in relevant_docs],
            'behavior_context': self._serialize_behavior(behavior) if behavior else {},
            'suggested_products': graph_candidates[:5],
            'mode': 'llm'
        }

    def _extract_entities(self, message: str) -> Dict:
        txt = message.lower()
        brand = None
        for b in ['samsung', 'apple', 'xiaomi', 'oppo', 'vivo', 'dell', 'hp', 'lenovo']:
            if b in txt:
                brand = b
                break
        max_price = None
        m = re.search(r'dưới\s*(\d+)\s*triệu', txt)
        if m:
            max_price = int(m.group(1)) * 1_000_000
        return {'brand': brand, 'max_price': max_price, 'category_id': None}

    def _build_context(self, docs: List[Dict], behavior: Optional[object], recent_events: Optional[List[Dict]], graph_candidates: List[Dict]) -> str:
        parts = []
        if behavior:
            parts.append(f"Phân khúc: {behavior.segment}; Ý định mua: {behavior.purchase_intent_score}")
        if recent_events:
            parts.append('Hành vi gần đây: ' + ', '.join([e.get('event_type', '') for e in recent_events[:8]]))
        if docs:
            parts.append('Knowledge: ' + ' | '.join([d['content'][:180] for d in docs[:2]]))
        if graph_candidates:
            parts.append('Graph candidates: ' + ' | '.join([f"{g.get('product_name')} ({g.get('price')})" for g in graph_candidates[:5]]))
        return '\n'.join(parts)

    def _generate_with_local_runtime(self, message: str, context: str, graph_candidates: List[Dict]) -> Dict:
        try:
            res = requests.post(
                f"{self.runtime_url}/generate",
                json={'message': message, 'context': context, 'max_tokens': 256},
                timeout=self.runtime_timeout
            )
            if res.status_code == 200:
                data = res.json()
                return {'mode': 'llm', 'message': data.get('text', '').strip() or self._simple_answer(message)}
        except Exception:
            pass

        cards = graph_candidates[:5]
        if cards:
            lines = [f"- {c.get('product_name')} ({int(c.get('price', 0))}đ)" for c in cards]
            return {'mode': 'fallback_cards', 'message': 'Hệ thống đang tối ưu tốc độ. Đây là gợi ý nhanh:\n' + '\n'.join(lines)}
        return {'mode': 'fallback_cards', 'message': self._simple_answer(message)}

    def _simple_answer(self, message: str) -> str:
        return 'Mình đã ghi nhận nhu cầu của bạn. Bạn cho mình thêm ngân sách và mục đích sử dụng để gợi ý chính xác hơn.'

    def _serialize_behavior(self, behavior) -> Dict:
        return {
            'segment': behavior.segment,
            'total_orders': behavior.total_orders,
            'favorite_categories': behavior.favorite_categories,
            'purchase_intent_score': behavior.purchase_intent_score,
        }
