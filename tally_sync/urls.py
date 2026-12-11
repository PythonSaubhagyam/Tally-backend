from django.urls import path
from .views import (
    DashboardView,
    DashboardSummaryAPIView,
    CustomerListCreateAPIView,
    CustomerDetailAPIView,
    ProductListCreateAPIView,
    ProductDetailAPIView,
    SalesOrderListCreateAPIView,
    SalesOrderDetailAPIView,
    NextVoucherNumberAPIView,

    SalesOrderItemListCreateAPIView,
    SalesOrderItemDetailAPIView,
    SyncLogListCreateAPIView,
    SyncLogDetailAPIView,
    TriggerSyncAPIView,
    TallyStatusAPIView,
    HistoricalDataReportAPIView,
    AIForecastGenerateAPIView,
    FeatureListCreateAPIView,
    FeatureDetailAPIView,
    register_user,
    login_user,
    logout_user,
    change_password,
    get_user_profile
)
from tally_sync.views.dashboard_view import *

urlpatterns = [
    # UI Dashboard Views
    path('', DashboardView.as_view(), name='dashboard'),
    path('dashboard/', DashboardView.as_view(), name='dashboard-alt'),
    path('dashboard/summary/', DashboardSummaryAPIView.as_view(), name='dashboard-summary'),
    path('dashboard/stats/', DashboardSummaryAPIView.as_view(), name='dashboard-stats'),
    path('api/dashboard/summary/', DashboardSummaryAPIView.as_view()),
    path('api/dashboard/graph/', GraphView.as_view()),
    path('api/dashboard/stats/', DashboardSummaryAPIView.as_view()),
    path('product/', DashboardView.as_view(), name='ui-product'),
    path('product', DashboardView.as_view()),
    path('product/<int:pk>/', DashboardView.as_view(), name='ui-product-detail'),
    path('product/<int:pk>', DashboardView.as_view()),
    path('products-ui/', DashboardView.as_view(), name='ui-products-alt'),
    path('customer/', DashboardView.as_view(), name='ui-customer'),
    path('customer', DashboardView.as_view()),
    path('customer/<int:pk>/', DashboardView.as_view(), name='ui-customer-detail'),
    path('customer/<int:pk>', DashboardView.as_view()),
    path('customers-ui/', DashboardView.as_view(), name='ui-customers-alt'),
    path('order/', DashboardView.as_view(), name='ui-order'),
    path('order', DashboardView.as_view()),
    path('order/<int:pk>/', DashboardView.as_view(), name='ui-order-detail'),
    path('order/<int:pk>', DashboardView.as_view()),
    path('orders-ui/', DashboardView.as_view(), name='ui-orders-alt'),
    path('sync-logs-ui/', DashboardView.as_view(), name='ui-sync-logs-alt'),


    # Customer APIViews
    path('customers/', CustomerListCreateAPIView.as_view(), name='customer-list-create'),
    path('customers/<int:pk>/', CustomerDetailAPIView.as_view(), name='customer-detail'),
    path('api/customers/', CustomerListCreateAPIView.as_view()),
    path('api/customers/<int:pk>/', CustomerDetailAPIView.as_view()),

    # Product APIViews
    path('products/', ProductListCreateAPIView.as_view(), name='product-list-create'),
    path('products/<int:pk>/', ProductDetailAPIView.as_view(), name='product-detail'),
    path('api/products/', ProductListCreateAPIView.as_view()),
    path('api/products/<int:pk>/', ProductDetailAPIView.as_view()),

    # Sales Order APIViews
    path('orders/', SalesOrderListCreateAPIView.as_view(), name='order-list-create'),
    path('orders/next-voucher-number/', NextVoucherNumberAPIView.as_view(), name='next-voucher-number'),
    path('orders/<int:pk>/', SalesOrderDetailAPIView.as_view(), name='order-detail'),
    path('api/orders/', SalesOrderListCreateAPIView.as_view()),
    path('api/orders/next-voucher-number/', NextVoucherNumberAPIView.as_view()),
    path('api/orders/<int:pk>/', SalesOrderDetailAPIView.as_view()),


    # Sales Order Items APIViews
    path('order-items/', SalesOrderItemListCreateAPIView.as_view(), name='order-item-list-create'),
    path('order-items/<int:pk>/', SalesOrderItemDetailAPIView.as_view(), name='order-item-detail'),
    path('api/order-items/', SalesOrderItemListCreateAPIView.as_view()),
    path('api/order-items/<int:pk>/', SalesOrderItemDetailAPIView.as_view()),

    # Sync Logs APIViews
    path('sync-logs/', SyncLogListCreateAPIView.as_view(), name='sync-log-list-create'),
    path('sync-logs/<int:pk>/', SyncLogDetailAPIView.as_view(), name='sync-log-detail'),
    path('api/sync-logs/', SyncLogListCreateAPIView.as_view()),
    path('api/sync-logs/<int:pk>/', SyncLogDetailAPIView.as_view()),

    # Tally Status & Trigger Sync Endpoints
    path('tally-status/', TallyStatusAPIView.as_view(), name='tally-status'),
    path('api/tally-status/', TallyStatusAPIView.as_view()),
    path('sync/', TriggerSyncAPIView.as_view(), name='trigger-sync'),
    path('api/sync/', TriggerSyncAPIView.as_view()),

    # Auth endpoints
    path('profile/', get_user_profile, name='user-profile'),
    path('api/profile/', get_user_profile),
    path('auth/profile/', get_user_profile),
    path('api/auth/profile/', get_user_profile),
    path('auth/register/', register_user, name='auth-register'),
    path('auth/login/', login_user, name='auth-login'),
    path('auth/logout/', logout_user, name='auth-logout'),
    path('auth/change-password/', change_password, name='auth-change-password'),
    path('auth/me/', get_user_profile, name='auth-me'),

    path('api/auth/register/', register_user),
    path('api/auth/login/', login_user),
    path('api/auth/logout/', logout_user),
    path('api/auth/change-password/', change_password),
    path('api/auth/me/', get_user_profile),

    # AI Forecast Historical Data Report
    path('ai-forecast/historical-data-report/', HistoricalDataReportAPIView.as_view(), name='ai-forecast-historical-data-report'),
    path('ai-forecast/historical-data-report', HistoricalDataReportAPIView.as_view()),
    path('api/ai-forecast/historical-data-report/', HistoricalDataReportAPIView.as_view()),
    path('api/ai-forecast/historical-data-report', HistoricalDataReportAPIView.as_view()),

    # AI Forecast Generate Endpoint
    path('ai-forecast/generate/', AIForecastGenerateAPIView.as_view(), name='ai-forecast-generate'),
    path('ai-forecast/generate', AIForecastGenerateAPIView.as_view()),
    path('api/ai-forecast/generate/', AIForecastGenerateAPIView.as_view()),
    path('api/ai-forecast/generate', AIForecastGenerateAPIView.as_view()),

    # Feature Modules APIViews
    path('features/', FeatureListCreateAPIView.as_view(), name='feature-list-create'),
    path('features/<int:pk>/', FeatureDetailAPIView.as_view(), name='feature-detail'),
    path('api/features/', FeatureListCreateAPIView.as_view()),
    path('api/features/<int:pk>/', FeatureDetailAPIView.as_view()),
]
