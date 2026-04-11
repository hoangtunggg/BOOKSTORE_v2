from django.db import models

class StorageDevice(models.Model):
    STATUS_CHOICES = (('draft', 'Draft'), ('active', 'Active'), ('inactive', 'Inactive'))
    catalog_category_id = models.IntegerField(default=0)
    catalog_brand_id = models.IntegerField(null=True, blank=True)
    vendor_id = models.IntegerField(default=1)
    name = models.CharField(max_length=255)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True, null=True)
    base_price = models.DecimalField(max_digits=15, decimal_places=2)
    sale_price = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)
    stock = models.IntegerField(default=0)
    sku = models.CharField(max_length=100, unique=True, null=True, blank=True)
    specs = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'storage_device'
        ordering = ['-created_at']
