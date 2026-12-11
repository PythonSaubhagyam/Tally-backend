from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404
from tally_sync.models import SyncLog
from tally_sync.serializers import SyncLogSerializer
from .base_api_view import StandardAPIView


class SyncLogListCreateAPIView(StandardAPIView):
    """APIView for listing and creating Sync Log records"""
    model = SyncLog
    serializer_class = SyncLogSerializer
    search_fields = ['sync_type', 'status', 'details']
    ordering_fields = ['created_at', 'sync_type', 'status']
    ordering = ['-created_at']

    def get_queryset(self):
        queryset = SyncLog.objects.all().order_by(*self.ordering)
        s_type = (
            self.request.query_params.get('type') or
            self.request.query_params.get('sync_type')
        )
        if s_type:
            queryset = queryset.filter(sync_type__icontains=s_type)

        sync_status = self.request.query_params.get('status')
        if sync_status:
            queryset = queryset.filter(status__iexact=sync_status)

        return queryset

    def get(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        return self.get_paginated_response(queryset, self.serializer_class)

    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response({
                "message": "sync log created successfully.",
                "data": serializer.data
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class SyncLogDetailAPIView(StandardAPIView):
    """APIView for retrieving, updating, and deleting a Sync Log record"""
    model = SyncLog
    serializer_class = SyncLogSerializer

    def get_object(self, pk):
        return get_object_or_404(SyncLog, pk=pk)

    def get(self, request, pk, *args, **kwargs):
        log = self.get_object(pk)
        serializer = self.serializer_class(log)
        return Response({
            "message": "Sync Log details fetched successfully.",
            "data": serializer.data
        }, status=status.HTTP_200_OK)

    def put(self, request, pk, *args, **kwargs):
        log = self.get_object(pk)
        serializer = self.serializer_class(log, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response({
                "message": "sync log updated successfully.",
                "data": serializer.data
            }, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def patch(self, request, pk, *args, **kwargs):
        log = self.get_object(pk)
        serializer = self.serializer_class(log, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response({
                "message": "sync log updated successfully.",
                "data": serializer.data
            }, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk, *args, **kwargs):
        log = self.get_object(pk)
        log_id = log.pk
        log.delete()
        return Response({
            "message": "sync log deleted successfully.",
            "data": {"id": log_id}
        }, status=status.HTTP_200_OK)
