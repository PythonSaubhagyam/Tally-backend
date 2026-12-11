from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response


class PaginationWithPageCount(PageNumberPagination):
    page_size = 50
    page_query_param = 'page'

    def get_page_size(self, request):
        page_size = self.page_size
        if 'row_per_page' in request.query_params:
            try:
                page_size = int(request.query_params['row_per_page'])
            except ValueError:
                pass
        elif 'rows_per_page' in request.query_params:
            try:
                page_size = int(request.query_params['rows_per_page'])
            except ValueError:
                pass
        elif 'page_size' in request.query_params:
            try:
                page_size = int(request.query_params['page_size'])
            except ValueError:
                pass
        return page_size

    def get_paginated_response(self, data):
        rows_per_page = self.get_page_size(self.request)
        view = self.request.parser_context.get('view') if self.request and hasattr(self.request, 'parser_context') else None
        if view and hasattr(view, 'queryset') and view.queryset is not None:
            model_name = view.queryset.model._meta.verbose_name.title()
        else:
            model_name = 'Record'

        return Response({
            'message': f'{model_name} list fetched successfully.',
            'count': self.page.paginator.count,
            'rows_per_page': rows_per_page,
            'total_pages': self.page.paginator.num_pages,
            'current_page': self.page.number,
            'next': self.get_next_link(),
            'previous': self.get_previous_link(),
            'status': True,
            'data': data,
        })


class ListPagination(PaginationWithPageCount):
    page_size = 50
    page_query_param = 'page'

    def get_page_size(self, request):
        page_size = super().get_page_size(request)
        if 'row_per_page' in request.query_params:
            try:
                page_size = int(request.query_params['row_per_page'])
            except ValueError:
                pass
        if 'rows_per_page' in request.query_params:
            try:
                page_size = int(request.query_params['rows_per_page'])
            except ValueError:
                pass
        if 'page_size' in request.query_params:
            try:
                page_size = int(request.query_params['page_size'])
            except ValueError:
                pass
        return page_size


class PostListPagination(PaginationWithPageCount):
    page_size = 50
    page_query_param = 'page'

    def get_page_size(self, request):
        page_size = super().get_page_size(request)
        if 'row_per_page' in request.data:
            try:
                page_size = int(request.data['row_per_page'])
            except (ValueError, TypeError):
                pass
        elif 'rows_per_page' in request.data:
            try:
                page_size = int(request.data['rows_per_page'])
            except (ValueError, TypeError):
                pass
        return page_size

    def paginate_queryset(self, queryset, request, view=None):
        if self.page_query_param in request.data and self.page_query_param not in request.query_params:
            mutable_get = request._request.GET.copy()
            mutable_get[self.page_query_param] = str(request.data[self.page_query_param])
            request._request.GET = mutable_get
        return super().paginate_queryset(queryset, request, view)


class ReportsListPagination(PaginationWithPageCount):
    page_size = 50
    page_query_param = 'page'

    def get_page_size(self, request):
        page_size = super().get_page_size(request)
        if 'row_per_page' in request.query_params:
            try:
                page_size = int(request.query_params['row_per_page'])
            except ValueError:
                pass
        if 'rows_per_page' in request.query_params:
            try:
                page_size = int(request.query_params['rows_per_page'])
            except ValueError:
                pass
        if 'page_size' in request.query_params:
            try:
                page_size = int(request.query_params['page_size'])
            except ValueError:
                pass
        return page_size

# Alias for settings.py DEFAULT_PAGINATION_CLASS
CustomPageNumberPagination = ListPagination
