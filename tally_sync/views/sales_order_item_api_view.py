from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404
from tally_sync.models import SalesOrderItem
from tally_sync.serializers import SalesOrderItemSerializer
from .base_api_view import StandardAPIView


class SalesOrderItemListCreateAPIView(StandardAPIView):
    """APIView for listing and creating Sales Order Items"""
    model = SalesOrderItem
    serializer_class = SalesOrderItemSerializer
    search_fields = ['product_name_raw', 'sales_order__voucher_number']
    ordering_fields = ['id', 'quantity', 'rate', 'amount']
    ordering = ['-id']

    def get_queryset(self):
        queryset = SalesOrderItem.objects.all().order_by(*self.ordering)
        sales_order = self.request.query_params.get('sales_order')
        if sales_order:
            queryset = queryset.filter(sales_order_id=sales_order)

        product = self.request.query_params.get('product')
        if product:
            queryset = queryset.filter(product_id=product)

        return queryset

    def get(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        return self.get_paginated_response(queryset, self.serializer_class)

    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response({
                "message": "sales order item created successfully.",
                "data": serializer.data
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class SalesOrderItemDetailAPIView(StandardAPIView):
    """APIView for retrieving, updating, and deleting a Sales Order Item record"""
    model = SalesOrderItem
    serializer_class = SalesOrderItemSerializer

    def get_object(self, pk):
        return get_object_or_404(SalesOrderItem, pk=pk)

    def get(self, request, pk, *args, **kwargs):
        item = self.get_object(pk)
        serializer = self.serializer_class(item)
        return Response({
            "message": "Sales Order Item details fetched successfully.",
            "data": serializer.data
        }, status=status.HTTP_200_OK)

    def put(self, request, pk, *args, **kwargs):
        item = self.get_object(pk)
        serializer = self.serializer_class(item, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response({
                "message": "sales order item updated successfully.",
                "data": serializer.data
            }, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def patch(self, request, pk, *args, **kwargs):
        item = self.get_object(pk)
        serializer = self.serializer_class(item, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response({
                "message": "sales order item updated successfully.",
                "data": serializer.data
            }, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk, *args, **kwargs):
        item = self.get_object(pk)
        item_id = item.pk
        item.delete()
        return Response({
            "message": "sales order item deleted successfully.",
            "data": {"id": item_id}
        }, status=status.HTTP_200_OK)
