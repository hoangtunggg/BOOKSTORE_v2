"""
RAG Chat Engine for AI Consultation
Uses ChromaDB for vector storage and LLM for generation
"""

import os
import json
import hashlib
from typing import Dict, List, Optional
from pathlib import Path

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

try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False


class ChatEngine:
    """
    RAG-based chat engine for customer consultation.
    """
    
    def __init__(self):
        self.kb_path = Path(__file__).parent.parent / 'knowledge_base' / 'documents'
        self.chroma_path = os.environ.get('CHROMA_PERSIST_DIR', '/app/chroma_db')
        self.embedding_model_name = os.environ.get(
            'EMBEDDING_MODEL',
            'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'
        )
        self.openai_api_key = os.environ.get('OPENAI_API_KEY', '')
        
        self.embedding_model = None
        self.chroma_client = None
        self.collection = None
        
        self._initialize()
    
    def _initialize(self):
        """Initialize embedding model and vector store."""
        # Initialize embedding model
        if SENTENCE_TRANSFORMERS_AVAILABLE:
            try:
                self.embedding_model = SentenceTransformer(self.embedding_model_name)
            except Exception as e:
                print(f"Warning: Could not load embedding model: {e}")
        
        # Initialize ChromaDB
        if CHROMA_AVAILABLE:
            try:
                self.chroma_client = chromadb.Client(ChromaSettings(
                    chroma_db_impl="duckdb+parquet",
                    persist_directory=self.chroma_path,
                    anonymized_telemetry=False
                ))
                self.collection = self.chroma_client.get_or_create_collection(
                    name="knowledge_base",
                    metadata={"hnsw:space": "cosine"}
                )
                # Index documents if collection is empty
                if self.collection.count() == 0:
                    self._index_documents()
            except Exception as e:
                print(f"Warning: Could not initialize ChromaDB: {e}")
        
        # Initialize OpenAI
        if OPENAI_AVAILABLE and self.openai_api_key:
            openai.api_key = self.openai_api_key
    
    def _index_documents(self):
        """Index knowledge base documents into vector store."""
        if not self.collection or not self.embedding_model:
            return
        
        documents = []
        metadatas = []
        ids = []
        
        # Read all markdown files from knowledge base
        for doc_file in self.kb_path.glob('*.md'):
            content = doc_file.read_text(encoding='utf-8')
            
            # Split content into chunks
            chunks = self._chunk_document(content, doc_file.stem)
            
            for i, chunk in enumerate(chunks):
                doc_id = hashlib.md5(f"{doc_file.stem}_{i}".encode()).hexdigest()
                documents.append(chunk['text'])
                metadatas.append({
                    'source': doc_file.stem,
                    'chunk_index': i,
                    'title': chunk.get('title', '')
                })
                ids.append(doc_id)
        
        if documents:
            # Generate embeddings
            embeddings = self.embedding_model.encode(documents).tolist()
            
            # Add to collection
            self.collection.add(
                embeddings=embeddings,
                documents=documents,
                metadatas=metadatas,
                ids=ids
            )
    
    def _chunk_document(self, content: str, source: str) -> List[Dict]:
        """Split document into chunks for better retrieval."""
        chunks = []
        current_chunk = ""
        current_title = ""
        
        for line in content.split('\n'):
            # Check if line is a header
            if line.startswith('## '):
                if current_chunk.strip():
                    chunks.append({
                        'text': current_chunk.strip(),
                        'title': current_title
                    })
                current_title = line.replace('## ', '').strip()
                current_chunk = line + '\n'
            elif line.startswith('# '):
                if current_chunk.strip():
                    chunks.append({
                        'text': current_chunk.strip(),
                        'title': current_title
                    })
                current_title = line.replace('# ', '').strip()
                current_chunk = line + '\n'
            else:
                current_chunk += line + '\n'
                
                # If chunk is getting too long, split it
                if len(current_chunk) > 1000:
                    chunks.append({
                        'text': current_chunk.strip(),
                        'title': current_title
                    })
                    current_chunk = ""
        
        # Add remaining content
        if current_chunk.strip():
            chunks.append({
                'text': current_chunk.strip(),
                'title': current_title
            })
        
        return chunks
    
    def search_knowledge(self, query: str, limit: int = 5) -> List[Dict]:
        """
        Search knowledge base for relevant documents.
        
        Args:
            query: Search query
            limit: Maximum number of results
        
        Returns:
            List of relevant documents with scores
        """
        if not self.collection or not self.embedding_model:
            return self._fallback_search(query, limit)
        
        # Generate query embedding
        query_embedding = self.embedding_model.encode([query]).tolist()
        
        # Search in ChromaDB
        results = self.collection.query(
            query_embeddings=query_embedding,
            n_results=limit,
            include=['documents', 'metadatas', 'distances']
        )
        
        formatted_results = []
        if results['documents'] and results['documents'][0]:
            for i, doc in enumerate(results['documents'][0]):
                formatted_results.append({
                    'content': doc,
                    'source': results['metadatas'][0][i].get('source', ''),
                    'title': results['metadatas'][0][i].get('title', ''),
                    'score': 1 - results['distances'][0][i]  # Convert distance to similarity
                })
        
        return formatted_results
    
    def _fallback_search(self, query: str, limit: int) -> List[Dict]:
        """Simple keyword-based search when vector search is unavailable."""
        results = []
        query_lower = query.lower()
        
        for doc_file in self.kb_path.glob('*.md'):
            content = doc_file.read_text(encoding='utf-8')
            
            # Simple keyword matching
            score = 0
            for word in query_lower.split():
                if word in content.lower():
                    score += content.lower().count(word)
            
            if score > 0:
                results.append({
                    'content': content[:500] + '...' if len(content) > 500 else content,
                    'source': doc_file.stem,
                    'title': doc_file.stem.replace('_', ' ').title(),
                    'score': min(1.0, score / 10)
                })
        
        # Sort by score and limit
        results.sort(key=lambda x: x['score'], reverse=True)
        return results[:limit]
    
    def chat(
        self,
        message: str,
        history: List[Dict] = None,
        behavior: Optional[object] = None
    ) -> Dict:
        """
        Generate a consultation response.
        
        Args:
            message: User message
            history: Conversation history
            behavior: CustomerBehavior object for context
        
        Returns:
            Response with message, sources, and suggestions
        """
        history = history or []
        
        # Search for relevant knowledge
        relevant_docs = self.search_knowledge(message, limit=3)
        
        # Build context
        context = self._build_context(relevant_docs, behavior)
        
        # Generate response
        if OPENAI_AVAILABLE and self.openai_api_key:
            response = self._generate_with_openai(message, context, history)
        else:
            response = self._generate_fallback(message, context, relevant_docs)
        
        # Extract product suggestions if any
        suggested_products = self._extract_product_suggestions(message, behavior)
        
        return {
            'message': response,
            'sources': [{'source': d['source'], 'title': d['title']} for d in relevant_docs],
            'behavior_context': self._serialize_behavior(behavior) if behavior else {},
            'suggested_products': suggested_products
        }
    
    def _build_context(self, docs: List[Dict], behavior: Optional[object]) -> str:
        """Build context string from documents and behavior."""
        context_parts = []
        
        # Add knowledge base context
        if docs:
            context_parts.append("=== Thông tin từ Knowledge Base ===")
            for doc in docs:
                context_parts.append(f"[{doc['source']}] {doc['content'][:300]}")
        
        # Add behavior context
        if behavior:
            context_parts.append("\n=== Thông tin khách hàng ===")
            context_parts.append(f"Phân khúc: {behavior.segment}")
            context_parts.append(f"Tổng đơn hàng: {behavior.total_orders}")
            if behavior.favorite_categories:
                context_parts.append(f"Danh mục yêu thích: {behavior.favorite_categories}")
            if behavior.preferred_price_range:
                context_parts.append(f"Khoảng giá ưa thích: {behavior.preferred_price_range}")
        
        return '\n'.join(context_parts)
    
    def _generate_with_openai(self, message: str, context: str, history: List[Dict]) -> str:
        """Generate response using OpenAI API."""
        system_prompt = """Bạn là trợ lý tư vấn mua sắm của một sàn thương mại điện tử.
Nhiệm vụ của bạn là:
1. Trả lời câu hỏi của khách hàng dựa trên thông tin được cung cấp
2. Tư vấn sản phẩm phù hợp với nhu cầu và ngân sách
3. Giải thích chính sách bảo hành, đổi trả, vận chuyển
4. Đưa ra gợi ý mua sắm thông minh

Luôn trả lời bằng tiếng Việt, thân thiện và chuyên nghiệp."""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "system", "content": f"Context:\n{context}"}
        ]
        
        # Add history (last 10 messages)
        for msg in history[-10:]:
            messages.append({"role": msg['role'], "content": msg['content']})
        
        messages.append({"role": "user", "content": message})
        
        try:
            response = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=messages,
                max_tokens=500,
                temperature=0.7
            )
            return response.choices[0].message.content
        except Exception as e:
            return self._generate_fallback(message, context, [])
    
    def _generate_fallback(self, message: str, context: str, docs: List[Dict]) -> str:
        """Generate a simple response when LLM is unavailable."""
        message_lower = message.lower()
        
        # Check for common queries
        if any(word in message_lower for word in ['bảo hành', 'warranty', 'hỏng', 'lỗi']):
            return """Về chính sách bảo hành của chúng tôi:
- Điện thoại: 12 tháng
- Laptop: 24 tháng
- Phụ kiện: 6 tháng

Điều kiện bảo hành: Sản phẩm còn hạn, có hóa đơn, tem bảo hành còn nguyên.
Liên hệ hotline 1900-xxxx-xx để được hỗ trợ!"""
        
        if any(word in message_lower for word in ['đổi', 'trả', 'return', 'hoàn tiền']):
            return """Về chính sách đổi trả:
- Đổi/trả trong 7 ngày kể từ ngày nhận hàng
- Sản phẩm còn nguyên tem mác, chưa sử dụng
- Hoàn tiền trong 3-5 ngày làm việc

Yêu cầu đổi trả tại mục "Đơn hàng của tôi" hoặc liên hệ hotline!"""
        
        if any(word in message_lower for word in ['ship', 'giao hàng', 'vận chuyển', 'phí']):
            return """Thông tin vận chuyển:
- Miễn phí ship cho đơn từ 300.000đ
- Nội thành HN/HCM: 1-2 ngày
- Tỉnh thành khác: 3-5 ngày

Bạn có thể theo dõi đơn hàng bằng mã tracking qua SMS/Email!"""
        
        if any(word in message_lower for word in ['laptop', 'máy tính']):
            return """Để tư vấn laptop phù hợp, bạn cho mình biết:
1. Nhu cầu sử dụng (văn phòng, gaming, đồ họa)?
2. Ngân sách dự kiến?
3. Có yêu cầu đặc biệt về kích thước, trọng lượng không?

Mình sẽ gợi ý những sản phẩm phù hợp nhất với bạn!"""
        
        if any(word in message_lower for word in ['điện thoại', 'phone', 'mobile']):
            return """Để tư vấn điện thoại phù hợp, bạn cho mình biết:
1. Ngân sách dự kiến?
2. Ưu tiên tính năng nào (camera, gaming, pin)?
3. Thích hệ điều hành nào (iOS hay Android)?

Mình sẽ gợi ý những model phù hợp nhất!"""
        
        # Default response
        if docs:
            return f"""Cảm ơn bạn đã liên hệ! Dựa trên câu hỏi của bạn, đây là một số thông tin liên quan:

{docs[0]['content'][:400]}...

Bạn có thể cho mình biết thêm chi tiết để được tư vấn cụ thể hơn không?"""
        
        return """Cảm ơn bạn đã liên hệ! Mình có thể hỗ trợ bạn về:
- Tư vấn chọn mua sản phẩm
- Thông tin bảo hành, đổi trả
- Theo dõi đơn hàng
- Các chương trình khuyến mãi

Bạn cần hỗ trợ vấn đề gì?"""
    
    def _extract_product_suggestions(self, message: str, behavior: Optional[object]) -> List[Dict]:
        """Extract product suggestions based on message and behavior."""
        # This would integrate with ProductRecommender in a full implementation
        return []
    
    def _serialize_behavior(self, behavior) -> Dict:
        """Serialize behavior object to dict."""
        return {
            'segment': behavior.segment,
            'total_orders': behavior.total_orders,
            'favorite_categories': behavior.favorite_categories,
            'purchase_intent_score': behavior.purchase_intent_score
        }
