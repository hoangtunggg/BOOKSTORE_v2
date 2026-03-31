from django.db import models

class Cart(models.Model):
    customer_id = models.IntegerField(unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Cart for customer {self.customer_id}"

    class Meta:
        db_table = 'cart'


class CartItem(models.Model):
    PRODUCT_TYPE_CHOICES = (
        ('laptop', 'Laptop'),
        ('mobile', 'Mobile'),
    )

    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    product_id = models.IntegerField()
    product_type = models.CharField(max_length=10, choices=PRODUCT_TYPE_CHOICES)
    quantity = models.IntegerField(default=1)
    added_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.product_type} {self.product_id} x {self.quantity}"

    class Meta:
        db_table = 'cart_item'
        unique_together = ['cart', 'product_id', 'product_type']
