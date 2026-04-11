from django.db import models

class UserProfile(models.Model):
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=255)
    roles = models.JSONField(default=list)
    status = models.CharField(max_length=20, choices=[('active','Active'),('inactive','Inactive')], default='active')
    profile = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'user_profile'

class UserRoleAssignment(models.Model):
    user = models.ForeignKey(UserProfile, on_delete=models.CASCADE, related_name='role_assignments')
    role = models.CharField(max_length=20, choices=[('admin','Admin'),('staff','Staff'),('customer','Customer')])
    assigned_by = models.IntegerField(null=True, blank=True)
    reason = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'user_role_assignment'
