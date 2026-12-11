from rest_framework import serializers
from .models import Customer, Product, SalesOrder, SalesOrderItem, SyncLog, FeatureModel

class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = '__all__'
        extra_kwargs = {
            'tally_guid': {'required': False, 'allow_blank': True}
        }

class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = '__all__'
        extra_kwargs = {
            'tally_guid': {'required': False, 'allow_blank': True}
        }

class SalesOrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = SalesOrderItem
        fields = '__all__'
        extra_kwargs = {
            'sales_order': {'required': False}
        }

class SalesOrderSerializer(serializers.ModelSerializer):
    items = SalesOrderItemSerializer(many=True, required=False)
    customer_name = serializers.ReadOnlyField(source='customer.name')

    class Meta:
        model = SalesOrder
        fields = '__all__'
        extra_kwargs = {
            'tally_guid': {'required': False, 'allow_blank': True},
            'voucher_number': {'required': False, 'allow_blank': True}
        }

    def validate_voucher_number(self, value):
        if not value or str(value).strip() == "" or str(value).startswith("SO-"):
            return SalesOrder.get_next_voucher_number()
        return value

    def create(self, validated_data):
        if not validated_data.get('voucher_number'):
            validated_data['voucher_number'] = SalesOrder.get_next_voucher_number()
        items_data = validated_data.pop('items', [])
        order = SalesOrder.objects.create(**validated_data)
        for item_data in items_data:
            SalesOrderItem.objects.create(sales_order=order, **item_data)
        return order


    def update(self, instance, validated_data):
        items_data = validated_data.pop('items', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if items_data is not None:
            instance.items.all().delete()
            for item_data in items_data:
                SalesOrderItem.objects.create(sales_order=instance, **item_data)
        return instance

class SyncLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = SyncLog
        fields = '__all__'

class FeatureModelSerializer(serializers.ModelSerializer):
    children = serializers.SerializerMethodField()

    class Meta:
        model = FeatureModel
        fields = ('id', 'name', 'full_path', 'component', 'icon', 'depth', 'children')

    def get_children(self, obj):
        children = obj.get_children()
        return FeatureModelSerializer(children, many=True).data if children.exists() else []


class FeaturePermissionSerializer(serializers.ModelSerializer):
    feature_module = serializers.CharField(source='name')
    path = serializers.SerializerMethodField()
    children = serializers.SerializerMethodField()
    is_viewed = serializers.SerializerMethodField()
    is_read = serializers.SerializerMethodField()
    is_write = serializers.SerializerMethodField()
    is_delete = serializers.SerializerMethodField()
    component = serializers.SerializerMethodField()
    icon = serializers.SerializerMethodField()
    role = serializers.SerializerMethodField()
    feature = serializers.IntegerField(source='id')

    class Meta:
        model = FeatureModel
        fields = (
            'feature_module',
            'path',
            'children',
            'is_viewed',
            'is_read',
            'is_write',
            'is_delete',
            'component',
            'icon',
            'role',
            'feature'
        )

    def get_path(self, obj):
        path = obj.full_path or ''
        if path.startswith('/'):
            path = path[1:]
        if path and not path.endswith('/'):
            path = path + '/'
        return path

    def get_component(self, obj):
        return obj.component or 'CNavItem'

    def get_icon(self, obj):
        icon = obj.icon or ''
        if icon and not icon.startswith('<'):
            icon_name = icon.replace('Fa', '') if icon.startswith('Fa') else icon
            return f'<Fa{icon_name} className="nav-icon" />'
        return icon

    def get_role(self, obj):
        role_name = self.context.get('role_name')
        if not role_name:
            user = self.context.get('user')
            if user:
                if hasattr(user, 'profile') and user.profile and user.profile.role:
                    role_name = user.profile.role.name
                elif user.is_superuser or user.is_staff:
                    role_name = 'Super Admin'
                else:
                    role_name = 'User'
            else:
                role_name = 'Super Admin'
        return role_name

    def _get_perm(self, obj, perm_field):
        role = self.context.get('role')
        user = self.context.get('user')

        # Super Admin / Staff / Admin Role -> Always FULL permissions
        if (user and (user.is_superuser or user.is_staff)) or (role and (role.type == 'Admin' or 'admin' in (role.name or '').lower())):
            return True

        if role:
            from .models import FeaturePermissionModel
            perm = FeaturePermissionModel.objects.filter(role=role, feature=obj).first()
            if perm:
                return getattr(perm, perm_field, False)
            if role.features.filter(id=obj.id).exists():
                return True
            return False

        return True


    def get_is_viewed(self, obj):
        return self._get_perm(obj, 'is_viewed')

    def get_is_read(self, obj):
        return self._get_perm(obj, 'is_read')

    def get_is_write(self, obj):
        return self._get_perm(obj, 'is_write')

    def get_is_delete(self, obj):
        return self._get_perm(obj, 'is_delete')

    def get_children(self, obj):
        children = obj.get_children()
        if children.exists():
            return FeaturePermissionSerializer(children, many=True, context=self.context).data
        return []

