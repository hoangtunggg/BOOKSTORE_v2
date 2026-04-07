from django.db import models


class Vendor(models.Model):
    """Vendor/Shop model"""
    STATUS_CHOICES = (
        ('pending', 'Pending Approval'),
        ('active', 'Active'),
        ('suspended', 'Suspended'),
        ('closed', 'Closed'),
    )
    
    # Link to auth user
    user_id = models.IntegerField(unique=True)  # Reference to auth-service user
    
    # Shop info
    shop_name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True)
    description = models.TextField(blank=True, null=True)
    
    # Branding
    logo_url = models.URLField(blank=True, null=True)
    banner_url = models.URLField(blank=True, null=True)
    
    # Contact
    phone = models.CharField(max_length=20, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    city = models.CharField(max_length=100, blank=True, null=True)
    
    # Stats
    rating_avg = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    rating_count = models.IntegerField(default=0)
    total_products = models.IntegerField(default=0)
    total_sales = models.IntegerField(default=0)
    total_revenue = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    follower_count = models.IntegerField(default=0)
    
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    is_verified = models.BooleanField(default=False)
    verified_at = models.DateTimeField(null=True, blank=True)
    
    # Commission
    commission_rate = models.DecimalField(max_digits=5, decimal_places=2, default=5.00)  # Default 5%
    
    # Business info
    business_license = models.CharField(max_length=100, blank=True, null=True)
    tax_code = models.CharField(max_length=50, blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'vendor'

    def __str__(self):
        return self.shop_name


class VendorFollower(models.Model):
    """Track vendor followers"""
    vendor = models.ForeignKey(Vendor, on_delete=models.CASCADE, related_name='followers')
    customer_id = models.IntegerField()  # Reference to customer-service
    followed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'vendor_follower'
        unique_together = ['vendor', 'customer_id']


class VendorBankAccount(models.Model):
    """Vendor bank account for payouts"""
    vendor = models.ForeignKey(Vendor, on_delete=models.CASCADE, related_name='bank_accounts')
    bank_name = models.CharField(max_length=100)
    account_number = models.CharField(max_length=50)
    account_holder = models.CharField(max_length=255)
    branch = models.CharField(max_length=255, blank=True, null=True)
    is_primary = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'vendor_bank_account'
