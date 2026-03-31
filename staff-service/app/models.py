from django.db import models

class Staff(models.Model):
    ROLE_CHOICES = (
        ('sales', 'Sales Staff'),
        ('warehouse', 'Warehouse Staff'),
        ('admin', 'Administrator'),
    )

    name = models.CharField(max_length=255)
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=255)
    phone = models.CharField(max_length=20, blank=True, null=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='sales')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} ({self.get_role_display()})"

    class Meta:
        db_table = 'staff'
