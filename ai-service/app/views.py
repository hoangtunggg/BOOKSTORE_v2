import uuid
import requests
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import CustomerBehavior, ConversationHistory, ProductRecommendation
from .serializers import (
    CustomerBehaviorSerializer,
    ChatRequestSerializer,
    AnalyzeBehaviorSerializer,
    RecommendSerializer,
    ProductRecommendationSerializer
)


class AnalyzeBehaviorView(APIView):
    """Analyze customer behavior and return insights"""
    
    def post(self, request):
        serializer = AnalyzeBehaviorSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        customer_id = serializer.validated_data['customer_id']
        
        # Get or create behavior record
        behavior, created = CustomerBehavior.objects.get_or_create(
            customer_id=customer_id
        )
        
        # Collect data from other services
        try:
            behavior = self._collect_and_analyze(behavior)
            behavior.save()
        except Exception as e:
            return Response({
                'error': f'Failed to analyze behavior: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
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
        })
    
    def _collect_and_analyze(self, behavior):
        """Collect data from services and run behavior analysis"""
        from behavior_model.inference import BehaviorAnalyzer
        
        # Collect order history
        orders = self._fetch_orders(behavior.customer_id)
        
        # Calculate statistics
        if orders:
            behavior.total_orders = len(orders)
            behavior.total_spent = sum(float(o.get('total', 0)) for o in orders)
            behavior.avg_order_value = behavior.total_spent / behavior.total_orders if behavior.total_orders > 0 else 0
        
        # Run deep learning model for advanced analysis
        analyzer = BehaviorAnalyzer()
        analysis = analyzer.analyze(behavior.customer_id, orders)
        
        behavior.segment = analysis.get('segment', 'new')
        behavior.purchase_intent_score = analysis.get('intent_score', 0.5)
        behavior.price_sensitivity = analysis.get('price_sensitivity', 0.5)
        behavior.favorite_categories = analysis.get('favorite_categories', [])
        behavior.favorite_brands = analysis.get('favorite_brands', [])
        behavior.preferred_price_range = analysis.get('preferred_price_range', {'min': 0, 'max': 0})
        
        return behavior
    
    def _fetch_orders(self, customer_id):
        """Fetch orders from order-service"""
        try:
            response = requests.get(
                f"{settings.ORDER_SERVICE_URL}/api/orders/",
                params={'customer_id': customer_id},
                timeout=5
            )
            if response.status_code == 200:
                return response.json().get('results', [])
        except Exception:
            pass
        return []


class RecommendView(APIView):
    """Get personalized product recommendations"""
    
    def post(self, request):
        serializer = RecommendSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        customer_id = serializer.validated_data['customer_id']
        category = serializer.validated_data.get('category')
        budget = serializer.validated_data.get('budget')
        limit = serializer.validated_data.get('limit', 5)
        
        # Get customer behavior
        try:
            behavior = CustomerBehavior.objects.get(customer_id=customer_id)
        except CustomerBehavior.DoesNotExist:
            behavior = None
        
        # Generate recommendations
        from behavior_model.inference import ProductRecommender
        recommender = ProductRecommender()
        
        recommendations = recommender.recommend(
            customer_id=customer_id,
            behavior=behavior,
            category=category,
            budget=budget,
            limit=limit
        )
        
        # Save recommendations
        for rec in recommendations:
            ProductRecommendation.objects.create(
                customer_id=customer_id,
                product_id=rec['product_id'],
                score=rec['score'],
                reason=rec.get('reason', '')
            )
        
        return Response({
            'customer_id': customer_id,
            'recommendations': recommendations
        })


class ChatView(APIView):
    """AI consultation chat endpoint"""
    
    def post(self, request):
        serializer = ChatRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        customer_id = serializer.validated_data['customer_id']
        message = serializer.validated_data['message']
        session_id = serializer.validated_data.get('session_id', str(uuid.uuid4()))
        
        # Save user message
        ConversationHistory.objects.create(
            customer_id=customer_id,
            session_id=session_id,
            role='user',
            content=message
        )
        
        # Get conversation history
        history = ConversationHistory.objects.filter(
            customer_id=customer_id,
            session_id=session_id
        ).order_by('created_at')[:20]  # Last 20 messages
        
        # Get customer behavior for context
        try:
            behavior = CustomerBehavior.objects.get(customer_id=customer_id)
        except CustomerBehavior.DoesNotExist:
            behavior = None
        
        # Generate response using RAG engine
        from rag_engine.chat_engine import ChatEngine
        engine = ChatEngine()
        
        response = engine.chat(
            message=message,
            history=[{'role': h.role, 'content': h.content} for h in history],
            behavior=behavior
        )
        
        # Save assistant response
        ConversationHistory.objects.create(
            customer_id=customer_id,
            session_id=session_id,
            role='assistant',
            content=response['message'],
            metadata={
                'retrieved_docs': response.get('sources', []),
                'behavior_context': response.get('behavior_context', {})
            }
        )
        
        return Response({
            'session_id': session_id,
            'message': response['message'],
            'sources': response.get('sources', []),
            'suggested_products': response.get('suggested_products', [])
        })


class KnowledgeSearchView(APIView):
    """Search knowledge base"""
    
    def get(self, request):
        query = request.query_params.get('q', '')
        if not query:
            return Response({'error': 'Query parameter "q" is required'}, status=status.HTTP_400_BAD_REQUEST)
        
        limit = int(request.query_params.get('limit', 5))
        
        from rag_engine.chat_engine import ChatEngine
        engine = ChatEngine()
        
        results = engine.search_knowledge(query, limit=limit)
        
        return Response({
            'query': query,
            'results': results
        })


class HealthCheckView(APIView):
    """Health check endpoint"""
    
    def get(self, request):
        return Response({'status': 'healthy', 'service': 'ai-service'})
