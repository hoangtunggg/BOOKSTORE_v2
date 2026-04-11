from django.db import models

class CategoryMetadata(models.Model):
    name = models.CharField(max_length=255)
    slug = models.SlugField(unique=True)
    parent = models.ForeignKey('self', null=True, blank=True, on_delete=models.CASCADE, related_name='children')
    metadata = models.JSONField(default=dict, blank=True)
    version = models.IntegerField(default=1)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'category_metadata'
        ordering = ['name']

    def __str__(self):
        return self.name

class Brand(models.Model):
    name = models.CharField(max_length=255, unique=True)
    slug = models.SlugField(unique=True)
    metadata = models.JSONField(default=dict, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'catalog_brand'
        ordering = ['name']

    def __str__(self):
        return self.name

class AttributeDefinition(models.Model):
    category = models.ForeignKey(CategoryMetadata, on_delete=models.CASCADE, related_name='attributes')
    name = models.CharField(max_length=100)
    data_type = models.CharField(max_length=20, choices=[('string','Text'),('number','Number'),('list','List')])
    allowed_values = models.JSONField(default=list, blank=True)
    is_required = models.BooleanField(default=False)
    sort_order = models.IntegerField(default=0)

    class Meta:
        db_table = 'attribute_definition'
        unique_together = ['category', 'name']
        ordering = ['sort_order', 'name']
