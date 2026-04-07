from django.db import models


class CustomerBehavior(models.Model):
    """Store analyzed customer behavior data"""
    customer_id = models.IntegerField(unique=True)
    
    # Segment
    segment = models.CharField(max_length=50, choices=[
        ('budget', 'Budget'),
        ('mid_range', 'Mid Range'),
        ('premium', 'Premium'),
        ('new', 'New Customer'),
    ], default='new')
    
    # Purchase Statistics
    total_orders = models.IntegerField(default=0)
    total_spent = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    avg_order_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # Preferences (stored as JSON)
    favorite_categories = models.JSONField(default=list)  # List of category IDs
    favorite_brands = models.JSONField(default=list)      # List of brand IDs
    preferred_price_range = models.JSONField(default=dict)  # {"min": 0, "max": 0}
    
    # Behavior Scores
    purchase_intent_score = models.FloatField(default=0.5)  # 0-1
    price_sensitivity = models.FloatField(default=0.5)      # 0-1 (0=not sensitive, 1=very sensitive)
    
    # Activity
    last_active = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'customer_behavior'

    def __str__(self):
        return f"Customer {self.customer_id} - {self.segment}"


class ConversationHistory(models.Model):
    """Store chat conversation history"""
    customer_id = models.IntegerField()
    session_id = models.CharField(max_length=100)
    role = models.CharField(max_length=20, choices=[
        ('user', 'User'),
        ('assistant', 'Assistant'),
        ('system', 'System'),
    ])
    content = models.TextField()
    metadata = models.JSONField(default=dict)  # Store context, retrieved docs, etc.
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'conversation_history'
        ordering = ['created_at']

    def __str__(self):
        return f"[{self.role}] {self.content[:50]}..."


class ProductRecommendation(models.Model):
    """Store product recommendations for customers"""
    customer_id = models.IntegerField()
    product_id = models.IntegerField()
    score = models.FloatField()  # Recommendation score
    reason = models.TextField(blank=True)  # Why this product was recommended
    is_clicked = models.BooleanField(default=False)
    is_purchased = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'product_recommendation'
        ordering = ['-score']

    def __str__(self):
        return f"Customer {self.customer_id} -> Product {self.product_id} (score: {self.score})"
