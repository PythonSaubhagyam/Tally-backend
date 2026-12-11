from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, filters
from tally_sync.pagination import ListPagination


class StandardAPIView(APIView):
    """
    Base APIView providing standard response structure, pagination,
    and search & filtering helpers across all endpoints.
    """
    pagination_class = ListPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = []
    ordering_fields = []
    ordering = []
    model = None
    queryset = None

    def get_queryset(self):
        if self.queryset is not None:
            return self.queryset.all()
        if self.model is not None:
            return self.model.objects.all()
        raise NotImplementedError("APIView must define 'queryset' or 'model' or override 'get_queryset()'")

    def filter_queryset(self, queryset):
        for backend in list(self.filter_backends):
            queryset = backend().filter_queryset(self.request, queryset, self)
        return queryset

    def get_paginated_response(self, queryset, serializer_class):
        filtered_qs = self.filter_queryset(queryset)
        paginator = self.pagination_class()
        page = paginator.paginate_queryset(filtered_qs, self.request, view=self)
        if page is not None:
            serializer = serializer_class(page, many=True)
            return paginator.get_paginated_response(serializer.data)
        serializer = serializer_class(filtered_qs, many=True)
        model_name = self.model._meta.verbose_name.title() if self.model else 'Record'
        return Response({
            "message": f"{model_name} list fetched successfully.",
            "data": serializer.data
        }, status=status.HTTP_200_OK)
