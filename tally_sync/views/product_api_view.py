from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404
from tally_sync.models import Product
from tally_sync.serializers import ProductSerializer
from .base_api_view import StandardAPIView


class ProductListCreateAPIView(StandardAPIView):
    """APIView for listing and creating Product records"""
    model = Product
    serializer_class = ProductSerializer
    search_fields = ['name', 'tally_guid', 'base_unit']
    ordering_fields = ['name', 'created_at', 'updated_at', 'standard_rate', 'opening_balance', 'alter_id']
    ordering = ['-created_at']

    def get_queryset(self):
        queryset = Product.objects.all().order_by(*self.ordering)
        unit_type = (
            self.request.query_params.get('type') or
            self.request.query_params.get('base_unit') or
            self.request.query_params.get('unit')
        )
        if unit_type:
            queryset = queryset.filter(base_unit__icontains=unit_type)

        name = self.request.query_params.get('name')
        if name:
            queryset = queryset.filter(name__icontains=name)

        return queryset

    def get(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        return self.get_paginated_response(queryset, self.serializer_class)

    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response({
                "message": "product created successfully.",
                "data": serializer.data
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ProductDetailAPIView(StandardAPIView):
    """APIView for retrieving, updating, and deleting a Product record"""
    model = Product
    serializer_class = ProductSerializer

    def get_object(self, pk):
        return get_object_or_404(Product, pk=pk)

    def get(self, request, pk, *args, **kwargs):
        product = self.get_object(pk)
        serializer = self.serializer_class(product)
        return Response({
            "message": "Product details fetched successfully.",
            "data": serializer.data
        }, status=status.HTTP_200_OK)

    def put(self, request, pk, *args, **kwargs):
        product = self.get_object(pk)
        product._old_name = product.name
        serializer = self.serializer_class(product, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response({
                "message": "product updated successfully.",
                "data": serializer.data
            }, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def patch(self, request, pk, *args, **kwargs):
        product = self.get_object(pk)
        product._old_name = product.name
        serializer = self.serializer_class(product, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response({
                "message": "product updated successfully.",
                "data": serializer.data
            }, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk, *args, **kwargs):
        product = self.get_object(pk)
        product_id = product.pk
        product.delete()
        return Response({
            "message": "product deleted successfully.",
            "data": {"id": product_id}
        }, status=status.HTTP_200_OK)
