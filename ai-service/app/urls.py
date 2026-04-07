from django.urls import path
from .views import (
    AnalyzeBehaviorView,
    RecommendView,
    ChatView,
    KnowledgeSearchView,
    HealthCheckView
)

urlpatterns = [
    path('api/ai/analyze-behavior/', AnalyzeBehaviorView.as_view(), name='analyze-behavior'),
    path('api/ai/recommend/', RecommendView.as_view(), name='recommend'),
    path('api/ai/chat/', ChatView.as_view(), name='chat'),
    path('api/ai/knowledge/search/', KnowledgeSearchView.as_view(), name='knowledge-search'),
    path('api/ai/health/', HealthCheckView.as_view(), name='health'),
]
