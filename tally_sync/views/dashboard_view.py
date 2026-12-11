from django.views.generic import TemplateView
from django.db.models import Sum
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from tally_sync.models import Customer, Product, SalesOrder, SyncLog
from tally_sync.serializers import SyncLogSerializer
from datetime import timedelta
from django.utils import timezone
from django.db.models import Count
from django.db.models.functions import TruncDay
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

class DashboardView(TemplateView):
    template_name = 'tally_sync/dashboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Summary Statistics
        total_customers = Customer.objects.count()
        total_products = Product.objects.count()
        total_orders = SalesOrder.objects.count()
        revenue_sum = SalesOrder.objects.aggregate(Sum('total_amount'))['total_amount__sum'] or 0.00
        last_sync = SyncLog.objects.order_by('-created_at').first()

        context['total_customers'] = total_customers
        context['total_products'] = total_products
        context['total_orders'] = total_orders
        context['total_revenue'] = revenue_sum
        context['last_sync'] = last_sync
        return context


class DashboardSummaryAPIView(APIView):
    """
    API View to return summary count statistics for Customers, Products, Sales Orders, Revenue, and Sync Logs.
    """

    def get(self, request, *args, **kwargs):
        total_customers = Customer.objects.count()
        total_products = Product.objects.count()
        total_orders = SalesOrder.objects.count()
        revenue_sum = float(SalesOrder.objects.aggregate(Sum('total_amount'))['total_amount__sum'] or 0.00)
        
        last_sync_obj = SyncLog.objects.order_by('-created_at').first()
        last_sync_data = SyncLogSerializer(last_sync_obj).data if last_sync_obj else None

        return Response({
            "status": True,
            "message": "Dashboard summary statistics fetched successfully.",
            "data": {
                "total_customers": total_customers,
                "total_products": total_products,
                "total_orders": total_orders,
                "total_revenue": round(revenue_sum, 2),
                "last_sync": last_sync_data
            }
        }, status=status.HTTP_200_OK)


class GraphView(APIView):

    def get(self, request):
        today = timezone.now().date()
        start_date = today - timedelta(days=6)
        
        # 1. Fetch counts in a single database query grouped by date
        counts_by_day = (
            SalesOrder.objects
            .filter(created_at__date__gte=start_date, created_at__date__lte=today)
            .annotate(day=TruncDay('created_at'))
            .values('day')
            .annotate(count=Count('id'))
        )
        
        # Map DB results to dictionary
        db_data = {
            item['day'].strftime('%d %b %Y'): item['count']
            for item in counts_by_day if item['day']
        }
        
        # 2. Build the final 7-day ordered dictionary (fills missing dates with 0)
        orders = {}
        for i in range(7):
            day = start_date + timedelta(days=i)
            date_str = day.strftime('%d %b %Y')
            orders[date_str] = db_data.get(date_str, 0)

        return Response({
            'status': True,
            'data': orders,
            'message': 'Data retrieved successfully'
        }, status=status.HTTP_200_OK)
