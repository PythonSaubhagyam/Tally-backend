import uuid
from django.db import models
from django.conf import settings
from treebeard.mp_tree import MP_Node

class UserProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='profile')
    mobile_no = models.CharField(max_length=20, blank=True, default='')
    role = models.ForeignKey('RoleModel', on_delete=models.SET_NULL, null=True, blank=True, related_name='user_profiles')

    def __str__(self):
        return f"{self.user.username} ({self.role.name if self.role else 'No Role'})"



class Customer(models.Model):
    tally_guid = models.CharField(max_length=255, unique=True, db_index=True, blank=True)
    alter_id = models.BigIntegerField(default=0, db_index=True)
    name = models.CharField(max_length=255)
    parent_group = models.CharField(max_length=255, blank=True, default='Sundry Debtors')
    opening_balance = models.DecimalField(max_digits=15, decimal_places=2, default=0.00)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.tally_guid:
            self.tally_guid = f"CRM-CUST-{uuid.uuid4()}"
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

class Product(models.Model):
    tally_guid = models.CharField(max_length=255, unique=True, db_index=True, blank=True)
    alter_id = models.BigIntegerField(default=0, db_index=True)
    name = models.CharField(max_length=255)
    base_unit = models.CharField(max_length=50, blank=True, default='Nos')
    standard_rate = models.DecimalField(max_digits=15, decimal_places=2, default=0.00)
    opening_balance = models.DecimalField(max_digits=15, decimal_places=3, default=0.000)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.tally_guid:
            self.tally_guid = f"CRM-PROD-{uuid.uuid4()}"
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

class SalesOrder(models.Model):
    tally_guid = models.CharField(max_length=255, unique=True, db_index=True, blank=True)
    alter_id = models.BigIntegerField(default=0, db_index=True)
    voucher_number = models.CharField(max_length=100)
    voucher_type = models.CharField(max_length=100, default='Sales Order')
    voucher_date = models.DateField(null=True, blank=True)
    customer = models.ForeignKey(Customer, on_delete=models.SET_NULL, null=True, blank=True, related_name='sales_orders')
    customer_name_raw = models.CharField(max_length=255, blank=True)
    total_amount = models.DecimalField(max_digits=15, decimal_places=2, default=0.00)
    narration = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @classmethod
    def get_next_voucher_number(cls):
        """Finds highest integer voucher_number and returns max + 1 as string"""
        vouchers = cls.objects.values_list('voucher_number', flat=True)
        max_num = 0
        for v in vouchers:
            if v:
                v_clean = str(v).strip()
                if v_clean.isdigit():
                    max_num = max(max_num, int(v_clean))
        return str(max_num + 1)

    def save(self, *args, **kwargs):
        if not self.tally_guid:
            self.tally_guid = f"CRM-SO-{uuid.uuid4()}"
        if not self.voucher_number or str(self.voucher_number).strip() == "" or str(self.voucher_number).startswith('SO-'):
            self.voucher_number = self.get_next_voucher_number()
        super().save(*args, **kwargs)



    def __str__(self):
        return f"{self.voucher_number} - {self.customer_name_raw}"

class SalesOrderItem(models.Model):
    sales_order = models.ForeignKey(SalesOrder, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, blank=True, related_name='order_items')
    product_name_raw = models.CharField(max_length=255, blank=True)
    quantity = models.DecimalField(max_digits=15, decimal_places=3, default=0.000)
    rate = models.DecimalField(max_digits=15, decimal_places=2, default=0.00)
    amount = models.DecimalField(max_digits=15, decimal_places=2, default=0.00)

    def save(self, *args, **kwargs):
        if not self.amount and self.quantity and self.rate:
            self.amount = float(self.quantity) * float(self.rate)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.product_name_raw} x {self.quantity} @ {self.rate}"

class SyncLog(models.Model):
    STATUS_CHOICES = (
        ('SUCCESS', 'Success'),
        ('FAILED', 'Failed'),
        ('IN_PROGRESS', 'In Progress'),
    )
    sync_type = models.CharField(max_length=50)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='IN_PROGRESS')
    customers_synced = models.IntegerField(default=0)
    products_synced = models.IntegerField(default=0)
    orders_synced = models.IntegerField(default=0)
    details = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Sync ({self.sync_type}) - {self.status} at {self.created_at}"


class FeatureModel(MP_Node):
    name = models.CharField(
        max_length=50,
    )
    full_path = models.CharField(max_length=100,blank=True,null=True)
    component = models.CharField(max_length=100,blank=True,null=True)
    icon = models.CharField(max_length=100,blank=True,null=True)

    def __str__(self):
        return self.name
    
    class Meta:
        indexes = [
            models.Index(fields=['name'], name='idx_feature_name'),
            models.Index(fields=['path'], name='idx_feature_path'),
        ]


class RoleModel(models.Model):
    role_type_choices = [
        ('Admin', 'Admin'),
    ]
    
    name = models.CharField(max_length=150)
    type = models.CharField(choices=role_type_choices, max_length=100, null=True, blank=True)
    features = models.ManyToManyField(FeatureModel, blank=True, related_name='roles')
    is_delete = models.BooleanField(default=False, db_index=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    objects = models.Manager()
    all_objects = models.Manager()

    def __str__(self):
        return self.name if self.name else (self.type or "Role")
    
    class Meta:
        base_manager_name = 'all_objects'
        indexes = [
            models.Index(fields=['name'], name='idx_role_name'),
            models.Index(fields=['type'], name='idx_role_type'),
        ]


class FeaturePermissionModel(models.Model):
    role = models.ForeignKey(RoleModel, on_delete=models.CASCADE, related_name='feature_permissions')
    feature = models.ForeignKey(FeatureModel, on_delete=models.CASCADE, related_name='permissions')
    is_viewed = models.BooleanField(default=True)
    is_read = models.BooleanField(default=True)
    is_write = models.BooleanField(default=True)
    is_delete = models.BooleanField(default=True)

    class Meta:
        unique_together = ('role', 'feature')
        verbose_name = 'Feature Permission'
        verbose_name_plural = 'Feature Permissions'

    def __str__(self):
        return f"{self.role.name} - {self.feature.name}"


