from rest_framework import serializers
from .models import CustomerBehavior, ConversationHistory, ProductRecommendation, BehaviorEvent


class CustomerBehaviorSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomerBehavior
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class ConversationHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ConversationHistory
        fields = '__all__'
        read_only_fields = ['created_at']


class ProductRecommendationSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductRecommendation
        fields = '__all__'
        read_only_fields = ['created_at']


class BehaviorEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = BehaviorEvent
        fields = '__all__'
        read_only_fields = ['created_at']


class ChatRequestSerializer(serializers.Serializer):
    customer_id = serializers.IntegerField()
    message = serializers.CharField()
    session_id = serializers.CharField(required=False)


class AnalyzeBehaviorSerializer(serializers.Serializer):
    customer_id = serializers.IntegerField()


class RecommendSerializer(serializers.Serializer):
    customer_id = serializers.IntegerField()
    category = serializers.IntegerField(required=False)
    budget = serializers.DecimalField(max_digits=15, decimal_places=2, required=False)
    limit = serializers.IntegerField(default=5, min_value=1, max_value=20)


class EventIngestSerializer(serializers.Serializer):
    event_id = serializers.CharField(max_length=100)
    event_type = serializers.ChoiceField(choices=[
        'search_query', 'view_item', 'add_to_cart', 'remove_from_cart', 'checkout_start', 'purchase_completed'
    ])
    event_time = serializers.DateTimeField()
    user_id = serializers.IntegerField(required=False, allow_null=True)
    session_id = serializers.CharField(max_length=100)
    product_id = serializers.IntegerField(required=False, allow_null=True)
    category_id = serializers.IntegerField(required=False, allow_null=True)
    brand_id = serializers.IntegerField(required=False, allow_null=True)
    query_text = serializers.CharField(required=False, allow_blank=True)
    payload = serializers.JSONField(required=False)
