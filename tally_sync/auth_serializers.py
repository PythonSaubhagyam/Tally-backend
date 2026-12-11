from django.contrib.auth import get_user_model, authenticate
from rest_framework import serializers

def get_user():
    return get_user_model()

class UserSerializer(serializers.ModelSerializer):
    mobile_no = serializers.SerializerMethodField()

    class Meta:
        model = None
        fields = ('id', 'username', 'email', 'mobile_no', 'first_name', 'last_name', 'is_active', 'is_staff', 'date_joined')
        read_only_fields = ('id', 'is_active', 'is_staff', 'date_joined')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.Meta.model = get_user()

    def get_mobile_no(self, obj):
        if hasattr(obj, 'profile') and obj.profile:
            return obj.profile.mobile_no
        return ''


class RegisterSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150, required=True)
    email = serializers.EmailField(required=False, allow_blank=True, default='')
    password = serializers.CharField(write_only=True, required=True)
    mobile_no = serializers.CharField(max_length=20, required=False, allow_blank=True, default='')
    first_name = serializers.CharField(max_length=150, required=False, allow_blank=True, default='')
    last_name = serializers.CharField(max_length=150, required=False, allow_blank=True, default='')

    def validate_username(self, value):
        User = get_user()
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError("A user with that username already exists.")
        return value

    def validate_email(self, value):
        User = get_user()
        if value and User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("A user with that email already exists.")
        return value

    def create(self, validated_data):
        User = get_user()
        mobile_no = validated_data.pop('mobile_no', '')
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data.get('email', ''),
            password=validated_data['password'],
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', '')
        )
        from .models import UserProfile
        UserProfile.objects.create(user=user, mobile_no=mobile_no)
        return user


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField(required=True)
    password = serializers.CharField(write_only=True, required=True)

    def validate(self, attrs):
        User = get_user()
        username_or_email_or_mobile = attrs.get('username')
        password = attrs.get('password')

        user = None

        # 1. Check by mobile number
        from .models import UserProfile
        profile = UserProfile.objects.filter(mobile_no=username_or_email_or_mobile).first()
        if profile:
            user = authenticate(username=profile.user.username, password=password)

        # 2. Check by email
        if not user and '@' in username_or_email_or_mobile:
            try:
                found_user = User.objects.get(email__iexact=username_or_email_or_mobile)
                user = authenticate(username=found_user.username, password=password)
            except User.DoesNotExist:
                user = None

        # 3. Check by username
        if not user:
            user = authenticate(username=username_or_email_or_mobile, password=password)

        if not user:
            raise serializers.ValidationError("Invalid credentials. Please check your username/email/mobile and password.")

        if not user.is_active:
            raise serializers.ValidationError("User account is disabled.")

        attrs['user'] = user
        return attrs


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True, required=True)
    new_password = serializers.CharField(write_only=True, required=True)

    def validate_old_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError("Current password is incorrect.")
        return value
