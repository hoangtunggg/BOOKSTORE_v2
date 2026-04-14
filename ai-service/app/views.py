import uuid
import logging
import time
from django.db import IntegrityError
import requests
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import CustomerBehavior, ConversationHistory, ProductRecommendation, BehaviorEvent
from .serializers import (
    ChatRequestSerializer,
    AnalyzeBehaviorSerializer,
    RecommendSerializer,
    EventIngestSerializer,
)
from behavior_model.sequential import SequenceBehaviorService

logger = logging.getLogger(__name__)


class AnalyzeBehaviorView(APIView):
    def post(self, request):
        serializer = AnalyzeBehaviorSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        customer_id = serializer.validated_data['customer_id']
        behavior, _ = CustomerBehavior.objects.get_or_create(customer_id=customer_id)

        try:
            behavior = self._collect_and_analyze(behavior)
            behavior.save()
        except Exception as e:
            return Response({'error': f'Failed to analyze behavior: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        return Response({
            'customer_id': customer_id,
            'segment': behavior.segment,
            'total_orders': behavior.total_orders,
            'total_spent': float(behavior.total_spent),
            'avg_order_value': float(behavior.avg_order_value),
            'favorite_categories': behavior.favorite_categories,
            'favorite_brands': behavior.favorite_brands,
            'preferred_price_range': behavior.preferred_price_range,
            'purchase_intent_score': behavior.purchase_intent_score,
            'price_sensitivity': behavior.price_sensitivity,
            'intent_embedding': behavior.preferred_price_range.get('intent_embedding', []),
        })

    def _collect_and_analyze(self, behavior):
        from behavior_model.inference import BehaviorAnalyzer

        orders = self._fetch_orders(behavior.customer_id)
        if orders:
            behavior.total_orders = len(orders)
            behavior.total_spent = sum(float(o.get('total', 0)) for o in orders)
            behavior.avg_order_value = behavior.total_spent / behavior.total_orders if behavior.total_orders > 0 else 0

        analysis = BehaviorAnalyzer().analyze(behavior.customer_id, orders)
        behavior.segment = analysis.get('segment', 'new')
        behavior.purchase_intent_score = analysis.get('intent_score', 0.5)
        behavior.price_sensitivity = analysis.get('price_sensitivity', 0.5)
        behavior.favorite_categories = analysis.get('favorite_categories', [])
        behavior.favorite_brands = analysis.get('favorite_brands', [])

        recent_events = list(
            BehaviorEvent.objects.filter(user_id=behavior.customer_id).order_by('-event_time').values(
                'event_type', 'product_id', 'category_id', 'brand_id', 'event_time'
            )[:100]
        )
        intent_embedding = SequenceBehaviorService().build_intent_embedding(recent_events)
        pref = analysis.get('preferred_price_range', {'min': 0, 'max': 0})
        pref['intent_embedding'] = intent_embedding
        behavior.preferred_price_range = pref
        return behavior

    def _fetch_orders(self, customer_id):
        try:
            response = requests.get(
                f"{settings.ORDER_SERVICE_URL}/api/orders/",
                params={'customer_id': customer_id},
                timeout=5,
            )
            if response.status_code == 200:
                return response.json().get('results', [])
        except Exception:
            pass
        return []


class EventIngestView(APIView):
    def post(self, request):
        serializer = EventIngestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        weight_map = {
            'search_query': 0.4,
            'view_item': 0.6,
            'add_to_cart': 1.0,
            'remove_from_cart': 0.7,
            'checkout_start': 1.2,
            'purchase_completed': 1.5,
        }

        try:
            event = BehaviorEvent.objects.create(
                event_id=data['event_id'],
                event_type=data['event_type'],
                event_time=data['event_time'],
                user_id=data.get('user_id'),
                session_id=data['session_id'],
                product_id=data.get('product_id'),
                category_id=data.get('category_id'),
                brand_id=data.get('brand_id'),
                query_text=data.get('query_text', ''),
                payload=data.get('payload', {}),
                weight=weight_map.get(data['event_type'], 1.0),
            )
        except IntegrityError:
            return Response({'status': 'duplicate', 'event_id': data['event_id']})

        return Response({'status': 'ingested', 'event_id': event.event_id}, status=status.HTTP_201_CREATED)


class RecommendView(APIView):
    def post(self, request):
        serializer = RecommendSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        customer_id = serializer.validated_data['customer_id']
        category = serializer.validated_data.get('category')
        budget = serializer.validated_data.get('budget')
        limit = serializer.validated_data.get('limit', 5)

        try:
            behavior = CustomerBehavior.objects.get(customer_id=customer_id)
        except CustomerBehavior.DoesNotExist:
            behavior = None

        from behavior_model.inference import ProductRecommender
        recommendations = ProductRecommender().recommend(
            customer_id=customer_id,
            behavior=behavior,
            category=category,
            budget=budget,
            limit=limit,
        )

        for rec in recommendations:
            ProductRecommendation.objects.create(
                customer_id=customer_id,
                product_id=rec['product_id'],
                score=rec['score'],
                reason=rec.get('reason', ''),
            )

        return Response({'customer_id': customer_id, 'recommendations': recommendations})


class ChatView(APIView):
    def post(self, request):
        started_at = time.time()
        serializer = ChatRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        customer_id = serializer.validated_data['customer_id']
        message = serializer.validated_data['message']
        session_id = serializer.validated_data.get('session_id', str(uuid.uuid4()))
        logger.info(
            "ai_chat.request_received customer_id=%s session_id=%s message_len=%s",
            customer_id,
            session_id,
            len(message),
        )

        ConversationHistory.objects.create(customer_id=customer_id, session_id=session_id, role='user', content=message)

        history = ConversationHistory.objects.filter(customer_id=customer_id, session_id=session_id).order_by('created_at')[:20]
        try:
            behavior = CustomerBehavior.objects.get(customer_id=customer_id)
        except CustomerBehavior.DoesNotExist:
            behavior = None

        recent_events = list(
            BehaviorEvent.objects.filter(user_id=customer_id).order_by('-event_time').values(
                'event_type', 'product_id', 'category_id', 'brand_id', 'event_time'
            )[:30]
        )
        logger.info(
            "ai_chat.context_loaded customer_id=%s history_count=%s has_behavior=%s recent_events=%s",
            customer_id,
            len(history),
            bool(behavior),
            len(recent_events),
        )

        from rag_engine.chat_engine import ChatEngine
        response = ChatEngine().chat(
            message=message,
            history=[{'role': h.role, 'content': h.content} for h in history],
            behavior=behavior,
            recent_events=recent_events,
        )
        logger.info(
            "ai_chat.engine_completed customer_id=%s session_id=%s mode=%s suggested_products=%s sources=%s",
            customer_id,
            session_id,
            response.get('mode', 'llm'),
            len(response.get('suggested_products', [])),
            len(response.get('sources', [])),
        )

        ConversationHistory.objects.create(
            customer_id=customer_id,
            session_id=session_id,
            role='assistant',
            content=response['message'],
            metadata={'retrieved_docs': response.get('sources', []), 'behavior_context': response.get('behavior_context', {}), 'mode': response.get('mode', 'llm')},
        )
        logger.info(
            "ai_chat.response_sent customer_id=%s session_id=%s latency_ms=%.2f",
            customer_id,
            session_id,
            (time.time() - started_at) * 1000,
        )

        return Response({
            'session_id': session_id,
            'message': response['message'],
            'sources': response.get('sources', []),
            'suggested_products': response.get('suggested_products', []),
            'mode': response.get('mode', 'llm'),
        })


class KnowledgeSearchView(APIView):
    def get(self, request):
        query = request.query_params.get('q', '')
        if not query:
            return Response({'error': 'Query parameter "q" is required'}, status=status.HTTP_400_BAD_REQUEST)
        limit = int(request.query_params.get('limit', 5))
        from rag_engine.chat_engine import ChatEngine
        return Response({'query': query, 'results': ChatEngine().search_knowledge(query, limit=limit)})


class HealthCheckView(APIView):
    def get(self, request):
        return Response({'status': 'healthy', 'service': 'ai-service'})
