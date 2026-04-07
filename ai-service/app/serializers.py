from rest_framework import serializers
from .models import CustomerBehavior, ConversationHistory, ProductRecommendation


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
