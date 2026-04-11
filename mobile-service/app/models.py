from django.db import models

class Mobile(models.Model):
    name = models.CharField(max_length=255)
    brand = models.CharField(max_length=100)
    processor = models.CharField(max_length=100)
    ram = models.CharField(max_length=50)
    storage = models.CharField(max_length=100)
    screen_size = models.CharField(max_length=50)
    camera = models.CharField(max_length=100)
    battery = models.CharField(max_length=50)
    price = models.DecimalField(max_digits=12, decimal_places=2)
    stock = models.IntegerField(default=0)
    description = models.TextField(blank=True, null=True)
    image_url = models.URLField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'mobile'
        ordering = ['-created_at']

    @property
    def base_price(self):
        return self.price

    @property
    def sale_price(self):
        return None

    @property
    def status(self):
        return 'active' if self.stock > 0 else 'inactive'
