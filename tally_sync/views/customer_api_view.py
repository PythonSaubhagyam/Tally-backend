from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404
from tally_sync.models import Customer
from tally_sync.serializers import CustomerSerializer
from .base_api_view import StandardAPIView


class CustomerListCreateAPIView(StandardAPIView):
    """APIView for listing and creating Customer records"""
    model = Customer
    serializer_class = CustomerSerializer
    search_fields = ['name', 'tally_guid', 'parent_group']
    ordering_fields = ['name', 'created_at', 'updated_at', 'opening_balance', 'alter_id']
    ordering = ['-created_at']

    def get_queryset(self):
        queryset = Customer.objects.all().order_by(*self.ordering)
        group_type = (
            self.request.query_params.get('type') or
            self.request.query_params.get('parent_group') or
            self.request.query_params.get('group')
        )
        if group_type:
            queryset = queryset.filter(parent_group__icontains=group_type)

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
                "message": "customer created successfully.",
                "data": serializer.data
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class CustomerDetailAPIView(StandardAPIView):
    """APIView for retrieving, updating, and deleting a Customer record"""
    model = Customer
    serializer_class = CustomerSerializer

    def get_object(self, pk):
        return get_object_or_404(Customer, pk=pk)

    def get(self, request, pk, *args, **kwargs):
        customer = self.get_object(pk)
        serializer = self.serializer_class(customer)
        return Response({
            "message": "Customer details fetched successfully.",
            "data": serializer.data
        }, status=status.HTTP_200_OK)

    def put(self, request, pk, *args, **kwargs):
        customer = self.get_object(pk)
        customer._old_name = customer.name
        serializer = self.serializer_class(customer, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response({
                "message": "customer updated successfully.",
                "data": serializer.data
            }, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def patch(self, request, pk, *args, **kwargs):
        customer = self.get_object(pk)
        customer._old_name = customer.name
        serializer = self.serializer_class(customer, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response({
                "message": "customer updated successfully.",
                "data": serializer.data
            }, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


    def delete(self, request, pk, *args, **kwargs):
        customer = self.get_object(pk)
        customer_id = customer.pk
        customer.delete()
        return Response({
            "message": "customer deleted successfully.",
            "data": {"id": customer_id}
        }, status=status.HTTP_200_OK)
