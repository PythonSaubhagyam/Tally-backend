from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.authtoken.models import Token
from tally_sync.auth_serializers import (
    UserSerializer,
    RegisterSerializer,
    LoginSerializer,
    ChangePasswordSerializer
)


@api_view(['POST'])
@permission_classes([AllowAny])
def register_user(request):
    """Register a new CRM user."""
    serializer = RegisterSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.save()
        token, _ = Token.objects.get_or_create(user=user)
        return Response({
            'message': 'User registered successfully.',
            'user': UserSerializer(user).data,
            'token': token.key
        }, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([AllowAny])
def login_user(request):
    """Authenticate a user with username/email and password."""
    serializer = LoginSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.validated_data['user']
        token, _ = Token.objects.get_or_create(user=user)

        from tally_sync.serializers import FeaturePermissionSerializer, FeatureModelSerializer
        from tally_sync.models import FeatureModel
        root_nodes = FeatureModel.get_root_nodes()
        if not root_nodes.exists():
            root_nodes = FeatureModel.objects.all()

        role = getattr(user.profile, 'role', None) if hasattr(user, 'profile') else None
        role_name = role.name if (role and role.name) else ("Super Admin" if (user.is_superuser or user.is_staff) else "User")
        context = {'user': user, 'role': role, 'role_name': role_name}

        feature_permissions = FeaturePermissionSerializer(root_nodes, many=True, context=context).data
        features_data = FeatureModelSerializer(root_nodes, many=True).data

        return Response({
            'message': 'Login successful.',
            'user': UserSerializer(user).data,
            'token': token.key,
            'feature_permissions': feature_permissions,
            'features': features_data
        }, status=status.HTTP_200_OK)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)



@api_view(['POST'])
@permission_classes([IsAuthenticated])
def logout_user(request):
    """Logout the authenticated user by deleting their auth token."""
    try:
        request.user.auth_token.delete()
        return Response({'message': 'Logout successful.'}, status=status.HTTP_200_OK)
    except Exception:
        return Response({'message': 'Successfully logged out.'}, status=status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def change_password(request):
    """Change password for the logged-in user."""
    serializer = ChangePasswordSerializer(data=request.data, context={'request': request})
    if serializer.is_valid():
        user = request.user
        user.set_password(serializer.validated_data['new_password'])
        user.save()

        Token.objects.filter(user=user).delete()
        new_token = Token.objects.create(user=user)

        return Response({
            'message': 'Password changed successfully.',
            'token': new_token.key
        }, status=status.HTTP_200_OK)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_user_profile(request):
    """Get current logged-in user profile with role & feature permissions."""
    user = request.user

    from tally_sync.serializers import FeaturePermissionSerializer, FeatureModelSerializer
    from tally_sync.models import FeatureModel
    root_nodes = FeatureModel.get_root_nodes()
    if not root_nodes.exists():
        root_nodes = FeatureModel.objects.all()

    role = getattr(user.profile, 'role', None) if hasattr(user, 'profile') else None
    role_name = role.name if (role and role.name) else ("Super Admin" if (user.is_superuser or user.is_staff) else "User")
    context = {'user': user, 'role': role, 'role_name': role_name}

    feature_permissions = FeaturePermissionSerializer(root_nodes, many=True, context=context).data
    features_data = FeatureModelSerializer(root_nodes, many=True).data

    return Response({
        'status': True,
        'message': 'User profile retrieved successfully.',
        'user': UserSerializer(user).data,
        'role': role_name,
        # 'feature_permissions': feature_permissions,
        # 'features': features_data
    }, status=status.HTTP_200_OK)

