from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404
from tally_sync.models import FeatureModel
from tally_sync.serializers import FeatureModelSerializer
from .base_api_view import StandardAPIView

class FeatureListCreateAPIView(StandardAPIView):
    """APIView for listing and creating FeatureModel tree nodes"""
    model = FeatureModel
    serializer_class = FeatureModelSerializer

    def get(self, request, *args, **kwargs):
        root_nodes = FeatureModel.get_root_nodes()
        if not root_nodes.exists():
            root_nodes = FeatureModel.objects.filter(depth=1)
        serializer = self.serializer_class(root_nodes, many=True)
        return Response({
            "status": True,
            "message": "Feature modules list fetched successfully.",
            "count": FeatureModel.objects.count(),
            "data": serializer.data
        }, status=status.HTTP_200_OK)

    def post(self, request, *args, **kwargs):
        name = request.data.get('name')
        full_path = request.data.get('full_path', '')
        component = request.data.get('component', 'CNavItem')
        icon = request.data.get('icon', '')
        parent_id = request.data.get('parent_id')

        if not name:
            return Response({'error': 'Name is required.'}, status=status.HTTP_400_BAD_REQUEST)

        if parent_id:
            parent = get_object_or_404(FeatureModel, id=parent_id)
            node = parent.add_child(name=name, full_path=full_path, component=component, icon=icon)
        else:
            node = FeatureModel.add_root(name=name, full_path=full_path, component=component, icon=icon)

        serializer = self.serializer_class(node)
        return Response({
            "status": True,
            "message": "Feature module created successfully.",
            "data": serializer.data
        }, status=status.HTTP_201_CREATED)


class FeatureDetailAPIView(APIView):
    """APIView for retrieving, updating, and deleting a FeatureModel node"""

    def get_object(self, pk):
        return get_object_or_404(FeatureModel, pk=pk)

    def get(self, request, pk, *args, **kwargs):
        feature = self.get_object(pk)
        serializer = FeatureModelSerializer(feature)
        return Response({
            "status": True,
            "message": "Feature module fetched successfully.",
            "data": serializer.data
        }, status=status.HTTP_200_OK)

    def put(self, request, pk, *args, **kwargs):
        feature = self.get_object(pk)
        feature.name = request.data.get('name', feature.name)
        feature.full_path = request.data.get('full_path', feature.full_path)
        feature.component = request.data.get('component', feature.component)
        feature.icon = request.data.get('icon', feature.icon)
        feature.save()
        serializer = FeatureModelSerializer(feature)
        return Response({
            "status": True,
            "message": "Feature module updated successfully.",
            "data": serializer.data
        }, status=status.HTTP_200_OK)

    def delete(self, request, pk, *args, **kwargs):
        feature = self.get_object(pk)
        f_id = feature.id
        feature.delete()
        return Response({
            "status": True,
            "message": "Feature module deleted successfully.",
            "data": {"id": f_id}
        }, status=status.HTTP_200_OK)
