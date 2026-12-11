from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404
from tally_sync.models import SalesOrder
from tally_sync.serializers import SalesOrderSerializer
from .base_api_view import StandardAPIView


class SalesOrderListCreateAPIView(StandardAPIView):
    """APIView for listing and creating Sales Order records"""
    model = SalesOrder
    serializer_class = SalesOrderSerializer
    search_fields = ['voucher_number', 'voucher_type', 'customer_name_raw', 'tally_guid', 'narration']
    ordering_fields = ['voucher_number', 'voucher_date', 'total_amount', 'created_at', 'updated_at', 'alter_id']
    ordering = ['-created_at']

    def get_queryset(self):
        queryset = SalesOrder.objects.all().order_by(*self.ordering)
        v_type = (
            self.request.query_params.get('type') or
            self.request.query_params.get('voucher_type')
        )
        if v_type:
            queryset = queryset.filter(voucher_type__icontains=v_type)

        customer = self.request.query_params.get('customer')
        if customer:
            if customer.isdigit():
                queryset = queryset.filter(customer_id=customer)
            else:
                queryset = queryset.filter(customer_name_raw__icontains=customer)

        voucher_number = self.request.query_params.get('voucher_number')
        if voucher_number:
            queryset = queryset.filter(voucher_number__icontains=voucher_number)

        date_from = self.request.query_params.get('date_from')
        if date_from:
            queryset = queryset.filter(voucher_date__gte=date_from)

        date_to = self.request.query_params.get('date_to')
        if date_to:
            queryset = queryset.filter(voucher_date__lte=date_to)

        return queryset

    def get(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        return self.get_paginated_response(queryset, self.serializer_class)

    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response({
                "message": "sales order created successfully.",
                "data": serializer.data
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class SalesOrderDetailAPIView(StandardAPIView):
    """APIView for retrieving, updating, and deleting a Sales Order record"""
    model = SalesOrder
    serializer_class = SalesOrderSerializer

    def get_object(self, pk):
        return get_object_or_404(SalesOrder, pk=pk)

    def get(self, request, pk, *args, **kwargs):
        order = self.get_object(pk)
        serializer = self.serializer_class(order)
        return Response({
            "message": "Sales Order details fetched successfully.",
            "data": serializer.data
        }, status=status.HTTP_200_OK)

    def put(self, request, pk, *args, **kwargs):
        order = self.get_object(pk)
        order._old_voucher_number = order.voucher_number
        serializer = self.serializer_class(order, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response({
                "message": "sales order updated successfully.",
                "data": serializer.data
            }, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def patch(self, request, pk, *args, **kwargs):
        order = self.get_object(pk)
        order._old_voucher_number = order.voucher_number
        serializer = self.serializer_class(order, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response({
                "message": "sales order updated successfully.",
                "data": serializer.data
            }, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk, *args, **kwargs):
        order = self.get_object(pk)
        order_id = order.pk
        order.delete()
        return Response({
            "message": "sales order deleted successfully.",
            "data": {"id": order_id}
        }, status=status.HTTP_200_OK)


class NextVoucherNumberAPIView(StandardAPIView):
    """APIView for getting the next sequential numeric voucher number"""
    def get(self, request, *args, **kwargs):
        next_num = SalesOrder.get_next_voucher_number()
        return Response({
            "status": True,
            "next_voucher_number": next_num
        }, status=status.HTTP_200_OK)

