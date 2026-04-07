from django.contrib import admin
from .models import CustomerBehavior, ConversationHistory, ProductRecommendation

@admin.register(CustomerBehavior)
class CustomerBehaviorAdmin(admin.ModelAdmin):
    list_display = ['customer_id', 'segment', 'total_orders', 'total_spent', 'purchase_intent_score', 'last_active']
    list_filter = ['segment']
    search_fields = ['customer_id']


@admin.register(ConversationHistory)
class ConversationHistoryAdmin(admin.ModelAdmin):
    list_display = ['customer_id', 'session_id', 'role', 'content_preview', 'created_at']
    list_filter = ['role']
    search_fields = ['customer_id', 'session_id', 'content']
    
    def content_preview(self, obj):
        return obj.content[:50] + '...' if len(obj.content) > 50 else obj.content


@admin.register(ProductRecommendation)
class ProductRecommendationAdmin(admin.ModelAdmin):
    list_display = ['customer_id', 'product_id', 'score', 'is_clicked', 'is_purchased', 'created_at']
    list_filter = ['is_clicked', 'is_purchased']
    search_fields = ['customer_id', 'product_id']
