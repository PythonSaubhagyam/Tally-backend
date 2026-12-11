import logging
from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Customer, Product, SalesOrder, RoleModel, FeatureModel, FeaturePermissionModel
from .tally_client import TallyClient

logger = logging.getLogger(__name__)

@receiver(post_save, sender=Product)
def push_product_to_tally(sender, instance, **kwargs):
    if getattr(instance, '_skip_tally_push', False):
        return
    try:
        client = TallyClient()
        result = client.push_stock_item(instance)
        logger.info(f"Pushed Product '{instance.name}' to Tally: {result}")
    except Exception as e:
        logger.error(f"Failed pushing Product '{instance.name}' to Tally: {e}")

@receiver(post_save, sender=Customer)
def push_customer_to_tally(sender, instance, **kwargs):
    if getattr(instance, '_skip_tally_push', False):
        return
    try:
        client = TallyClient()
        result = client.push_ledger(instance)
        logger.info(f"Pushed Customer '{instance.name}' to Tally: {result}")
    except Exception as e:
        logger.error(f"Failed pushing Customer '{instance.name}' to Tally: {e}")

@receiver(post_save, sender=SalesOrder)
def push_sales_order_to_tally(sender, instance, **kwargs):
    if getattr(instance, '_skip_tally_push', False):
        return
    try:
        client = TallyClient()
        result = client.push_sales_order(instance)
        logger.info(f"Pushed SalesOrder '{instance.voucher_number}' to Tally: {result}")
    except Exception as e:
        logger.error(f"Failed pushing SalesOrder '{instance.voucher_number}' to Tally: {e}")


@receiver(post_save, sender=RoleModel)
def auto_assign_admin_permissions(sender, instance, **kwargs):
    """Auto assign all feature permissions to Admin roles upon creation or save."""
    if instance.type == 'Admin' or 'admin' in (instance.name or '').lower():
        all_features = FeatureModel.objects.all()
        instance.features.set(all_features)
        for feature in all_features:
            FeaturePermissionModel.objects.get_or_create(
                role=instance,
                feature=feature,
                defaults={
                    'is_viewed': True,
                    'is_read': True,
                    'is_write': True,
                    'is_delete': True
                }
            )


@receiver(post_save, sender=FeatureModel)
def auto_assign_new_feature_to_admin_roles(sender, instance, **kwargs):
    """Auto assign any newly created feature module to all Admin roles."""
    admin_roles = RoleModel.objects.filter(type='Admin') | RoleModel.objects.filter(name__icontains='Admin')
    for role in admin_roles.distinct():
        role.features.add(instance)
        FeaturePermissionModel.objects.get_or_create(
            role=role,
            feature=instance,
            defaults={
                'is_viewed': True,
                'is_read': True,
                'is_write': True,
                'is_delete': True
            }
        )

