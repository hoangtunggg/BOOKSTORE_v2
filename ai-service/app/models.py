from django.db import models


class CustomerBehavior(models.Model):
    customer_id = models.IntegerField(unique=True)
    segment = models.CharField(max_length=50, choices=[('budget', 'Budget'), ('mid_range', 'Mid Range'), ('premium', 'Premium'), ('new', 'New Customer')], default='new')
    total_orders = models.IntegerField(default=0)
    total_spent = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    avg_order_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    favorite_categories = models.JSONField(default=list)
    favorite_brands = models.JSONField(default=list)
    preferred_price_range = models.JSONField(default=dict)
    purchase_intent_score = models.FloatField(default=0.5)
    price_sensitivity = models.FloatField(default=0.5)
    last_active = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'customer_behavior'


class BehaviorEvent(models.Model):
    EVENT_CHOICES = [
        ('search_query', 'Search Query'),
        ('view_item', 'View Item'),
        ('add_to_cart', 'Add To Cart'),
        ('remove_from_cart', 'Remove From Cart'),
        ('checkout_start', 'Checkout Start'),
        ('purchase_completed', 'Purchase Completed'),
    ]

    event_id = models.CharField(max_length=100, unique=True)
    event_type = models.CharField(max_length=32, choices=EVENT_CHOICES)
    event_time = models.DateTimeField()
    user_id = models.IntegerField(null=True, blank=True)
    session_id = models.CharField(max_length=100, db_index=True)
    product_id = models.IntegerField(null=True, blank=True)
    category_id = models.IntegerField(null=True, blank=True)
    brand_id = models.IntegerField(null=True, blank=True)
    query_text = models.CharField(max_length=512, blank=True)
    weight = models.FloatField(default=1.0)
    payload = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'behavior_event'
        ordering = ['-event_time']
        indexes = [
            models.Index(fields=['user_id', 'event_time']),
            models.Index(fields=['session_id', 'event_time']),
            models.Index(fields=['event_type', 'event_time']),
        ]


class ConversationHistory(models.Model):
    customer_id = models.IntegerField()
    session_id = models.CharField(max_length=100)
    role = models.CharField(max_length=20, choices=[('user', 'User'), ('assistant', 'Assistant'), ('system', 'System')])
    content = models.TextField()
    metadata = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'conversation_history'
        ordering = ['created_at']


class ProductRecommendation(models.Model):
    customer_id = models.IntegerField()
    product_id = models.IntegerField()
    score = models.FloatField()
    reason = models.TextField(blank=True)
    is_clicked = models.BooleanField(default=False)
    is_purchased = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'product_recommendation'
        ordering = ['-score']
