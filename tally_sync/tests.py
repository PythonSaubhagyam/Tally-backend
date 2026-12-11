from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status
from tally_sync.models import Customer, Product, SalesOrder, SyncLog


class SearchAndFilterTests(TestCase):
    def setUp(self):
        self.client = APIClient()

        # Create sample Customers
        self.cust1 = Customer.objects.create(name="Acme Corp", parent_group="Sundry Debtors")
        self.cust2 = Customer.objects.create(name="Global Supplies", parent_group="Sundry Creditors")

        # Create sample Products
        self.prod1 = Product.objects.create(name="Widget A", base_unit="Nos")
        self.prod2 = Product.objects.create(name="Gadget B", base_unit="Kgs")

        # Create sample Sales Orders
        self.order1 = SalesOrder.objects.create(
            voucher_number="SO-001",
            voucher_type="Sales Order",
            customer=self.cust1,
            customer_name_raw="Acme Corp",
            total_amount=500.00
        )
        self.order2 = SalesOrder.objects.create(
            voucher_number="INV-001",
            voucher_type="Sales Invoice",
            customer=self.cust2,
            customer_name_raw="Global Supplies",
            total_amount=1200.00
        )

        # Create sample Sync Logs
        self.log1 = SyncLog.objects.create(sync_type="FULL", status="SUCCESS")
        self.log2 = SyncLog.objects.create(sync_type="DELTA", status="FAILED")

    def test_customer_search_and_type_filter(self):
        # Test general search
        res = self.client.get('/api/customers/?search=Acme')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['count'], 1)
        self.assertEqual(res.data['data'][0]['name'], 'Acme Corp')

        # Test type filter
        res = self.client.get('/api/customers/?type=Sundry Debtors')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['count'], 1)
        self.assertEqual(res.data['data'][0]['parent_group'], 'Sundry Debtors')

    def test_product_search_and_unit_filter(self):
        # Test search
        res = self.client.get('/api/products/?search=Gadget')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['count'], 1)
        self.assertEqual(res.data['data'][0]['name'], 'Gadget B')

        # Test type/unit filter
        res = self.client.get('/api/products/?type=Nos')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['count'], 1)
        self.assertEqual(res.data['data'][0]['base_unit'], 'Nos')

    def test_sales_order_voucher_type_filter(self):
        # Test search
        res = self.client.get('/api/orders/?search=INV-001')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['count'], 1)

        # Test voucher type filter
        res = self.client.get('/api/orders/?type=Sales Order')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['count'], 1)
        self.assertEqual(res.data['data'][0]['voucher_number'], 'SO-001')

    def test_synclog_type_and_status_filter(self):
        # Test type filter
        res = self.client.get('/api/sync-logs/?type=DELTA')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['count'], 1)
        self.assertEqual(res.data['data'][0]['sync_type'], 'DELTA')

        # Test status filter
        res = self.client.get('/api/sync-logs/?status=SUCCESS')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['count'], 1)
        self.assertEqual(res.data['data'][0]['status'], 'SUCCESS')

