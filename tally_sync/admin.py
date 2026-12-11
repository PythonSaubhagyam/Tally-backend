from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth import get_user_model
from treebeard.admin import TreeAdmin
from treebeard.forms import movenodeform_factory
from .models import Customer, Product, SalesOrder, SalesOrderItem, SyncLog, UserProfile, FeatureModel, RoleModel, FeaturePermissionModel
from .tally_client import TallyClient

User = get_user_model()


# Define UserProfile inline for Django User admin
class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name_plural = 'Profile'

class UserAdmin(BaseUserAdmin):
    inlines = (UserProfileInline,)
    list_display = BaseUserAdmin.list_display + ('get_mobile_no', 'get_role')

    def get_mobile_no(self, instance):
        return instance.profile.mobile_no if hasattr(instance, 'profile') else ''
    get_mobile_no.short_description = 'Mobile No'

    def get_role(self, instance):
        return instance.profile.role if hasattr(instance, 'profile') else ''
    get_role.short_description = 'Role'

try:
    admin.site.unregister(User)
except admin.sites.NotRegistered:
    pass
admin.site.register(User, UserAdmin)

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'mobile_no', 'role')
    search_fields = ('user__username', 'user__email', 'mobile_no', 'role__name')
    list_filter = ('role',)

@admin.register(RoleModel)
class RoleModelAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'type', 'is_delete', 'deleted_at')
    search_fields = ('name', 'type')
    list_filter = ('type', 'is_delete')
    filter_horizontal = ('features',)



@admin.action(description="Push selected Products to Tally Prime")
def push_products_to_tally_action(modeladmin, request, queryset):
    client = TallyClient()
    success_count = 0
    fail_count = 0
    for product in queryset:
        res = client.push_stock_item(product)
        if res.get('success'):
            success_count += 1
        else:
            fail_count += 1
            messages.error(request, f"Failed pushing '{product.name}': {res.get('message')}")
    if success_count:
        messages.success(request, f"Successfully pushed {success_count} product(s) to Tally Prime.")

@admin.action(description="Push selected Customers to Tally Prime")
def push_customers_to_tally_action(modeladmin, request, queryset):
    client = TallyClient()
    success_count = 0
    fail_count = 0
    for customer in queryset:
        res = client.push_ledger(customer)
        if res.get('success'):
            success_count += 1
        else:
            fail_count += 1
            messages.error(request, f"Failed pushing '{customer.name}': {res.get('message')}")
    if success_count:
        messages.success(request, f"Successfully pushed {success_count} customer(s) to Tally Prime.")

@admin.action(description="Push selected Sales Orders to Tally Prime")
def push_orders_to_tally_action(modeladmin, request, queryset):
    client = TallyClient()
    success_count = 0
    fail_count = 0
    for order in queryset:
        res = client.push_sales_order(order)
        if res.get('success'):
            success_count += 1
        else:
            fail_count += 1
            messages.error(request, f"Failed pushing order '{order.voucher_number}': {res.get('message')}")
    if success_count:
        messages.success(request, f"Successfully pushed {success_count} sales order(s) to Tally Prime.")

@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('name', 'tally_guid', 'parent_group', 'opening_balance', 'alter_id', 'updated_at')
    search_fields = ('name', 'tally_guid')
    list_filter = ('parent_group',)
    actions = [push_customers_to_tally_action]

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'tally_guid', 'base_unit', 'standard_rate', 'opening_balance', 'alter_id', 'updated_at')
    search_fields = ('name', 'tally_guid')
    actions = [push_products_to_tally_action]

class SalesOrderItemInline(admin.TabularInline):
    model = SalesOrderItem
    extra = 0

@admin.register(SalesOrder)
class SalesOrderAdmin(admin.ModelAdmin):
    list_display = ('voucher_number', 'customer_name_raw', 'voucher_date', 'total_amount', 'alter_id', 'updated_at')
    search_fields = ('voucher_number', 'customer_name_raw')
    inlines = [SalesOrderItemInline]
    actions = [push_orders_to_tally_action]

@admin.register(SalesOrderItem)
class SalesOrderItemAdmin(admin.ModelAdmin):
    list_display = ('id', 'sales_order', 'product_name_raw', 'product', 'quantity', 'rate', 'amount')
    search_fields = ('sales_order__voucher_number', 'product_name_raw', 'product__name')
    list_filter = ('product',)

@admin.register(SyncLog)
class SyncLogAdmin(admin.ModelAdmin):
    list_display = ('sync_type', 'status', 'customers_synced', 'products_synced', 'orders_synced', 'created_at')
    list_filter = ('status', 'sync_type')


@admin.register(FeatureModel)
class FeatureModelAdmin(TreeAdmin):
    form = movenodeform_factory(FeatureModel)
    list_display = ('name', 'full_path', 'component', 'icon')
    search_fields = ('name', 'full_path', 'component')


@admin.register(FeaturePermissionModel)
class FeaturePermissionAdmin(admin.ModelAdmin):
    list_display = ('role', 'feature', 'is_viewed', 'is_read', 'is_write', 'is_delete')
    list_filter = ('role', 'is_viewed', 'is_read', 'is_write', 'is_delete')
    search_fields = ('role__name', 'feature__name')



