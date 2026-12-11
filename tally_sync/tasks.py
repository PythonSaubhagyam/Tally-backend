import logging
from celery import shared_task
from django.db import transaction
from django.db.models import Max
from .models import Customer, Product, SalesOrder, SalesOrderItem, SyncLog
from .tally_client import TallyClient

logger = logging.getLogger(__name__)

@shared_task
def run_tally_sync_task(full_sync=False):
    """Celery background task to sync Tally Prime data to PostgreSQL"""
    return sync_tally_data(full_sync=full_sync)

def sync_tally_data(full_sync=False):
    log = SyncLog.objects.create(
        sync_type='FULL' if full_sync else 'INCREMENTAL',
        status='IN_PROGRESS'
    )
    
    client = TallyClient()
    if not client.is_tally_online():
        log.status = 'FAILED'
        log.details = f"Sync skipped: Tally software is closed or unreachable at {client.server_url}."
        log.save()
        logger.warning("Sync skipped: Tally software is offline.")
        return log.details

    c_synced = 0
    p_synced = 0
    o_synced = 0

    try:
        # Determine minimum alter_id for incremental sync
        if full_sync:
            min_cust_alter = 0
            min_prod_alter = 0
            min_order_alter = 0
        else:
            min_cust_alter = Customer.objects.aggregate(Max('alter_id'))['alter_id__max'] or 0
            min_prod_alter = Product.objects.aggregate(Max('alter_id'))['alter_id__max'] or 0
            min_order_alter = SalesOrder.objects.aggregate(Max('alter_id'))['alter_id__max'] or 0

        # 1. Sync Customers (Ledgers)
        raw_ledgers = client.fetch_ledgers(min_alter_id=min_cust_alter)
        with transaction.atomic():
            for leg in raw_ledgers:
                guid = leg['tally_guid']
                name = leg['name']
                alter_id = leg['alter_id']
                parent = leg['parent_group']
                op_bal = leg['opening_balance']

                if not name:
                    continue

                # Upsert Customer by tally_guid or name
                customer = Customer.objects.filter(tally_guid=guid).first()
                if not customer and name:
                    customer = Customer.objects.filter(name__iexact=name).first()
                if not customer:
                    customer = Customer(tally_guid=guid)
                customer.name = name
                customer.alter_id = alter_id
                customer.parent_group = parent
                customer.opening_balance = op_bal
                customer.tally_guid = guid
                customer._skip_tally_push = True
                customer.save()
                c_synced += 1

        # 2. Sync Products (StockItems)
        raw_items = client.fetch_stock_items(min_alter_id=min_prod_alter)
        with transaction.atomic():
            for item in raw_items:
                guid = item['tally_guid']
                name = item['name']
                alter_id = item['alter_id']
                unit = item['base_unit']
                rate = item['standard_rate']
                op_bal = item['opening_balance']

                if not name:
                    continue

                product = Product.objects.filter(tally_guid=guid).first()
                if not product and name:
                    product = Product.objects.filter(name__iexact=name).first()
                if not product:
                    product = Product(tally_guid=guid)
                product.name = name
                product.alter_id = alter_id
                product.base_unit = unit
                product.standard_rate = rate
                product.opening_balance = op_bal
                product.tally_guid = guid
                product._skip_tally_push = True
                product.save()
                p_synced += 1

        # 3. Sync Sales Orders (Vouchers)
        raw_vouchers = client.fetch_vouchers(min_alter_id=min_order_alter)
        with transaction.atomic():
            for v in raw_vouchers:
                guid = v['tally_guid']
                vnum = v['voucher_number']
                vtype = v['voucher_type']
                vdate = v['voucher_date']
                c_name = v['customer_name']
                tot_amt = v['total_amount']
                narration = v['narration']
                alter_id = v['alter_id']
                items_data = v['items']

                # Match customer record if available
                customer = Customer.objects.filter(name__iexact=c_name).first()

                sales_order = SalesOrder.objects.filter(tally_guid=guid).first()
                if not sales_order and vnum:
                    sales_order = SalesOrder.objects.filter(voucher_number__iexact=vnum).first()
                if not sales_order and c_name and tot_amt:
                    # Match CRM draft order if Tally reassigned voucher number and GUID
                    sales_order = SalesOrder.objects.filter(
                        customer_name_raw__iexact=c_name,
                        total_amount=tot_amt,
                        tally_guid__startswith='CRM-SO-'
                    ).first()
                if not sales_order:
                    sales_order = SalesOrder(tally_guid=guid)
                sales_order.tally_guid = guid

                sales_order.voucher_number = vnum
                sales_order.voucher_type = vtype
                sales_order.voucher_date = vdate
                sales_order.customer = customer
                sales_order.customer_name_raw = c_name
                sales_order.total_amount = tot_amt
                sales_order.narration = narration
                sales_order.alter_id = alter_id
                sales_order._skip_tally_push = True
                sales_order.save()

                # Re-create line items
                sales_order.items.all().delete()
                for item in items_data:
                    prod_name = item['product_name']
                    product = Product.objects.filter(name__iexact=prod_name).first()
                    SalesOrderItem.objects.create(
                        sales_order=sales_order,
                        product=product,
                        product_name_raw=prod_name,
                        quantity=item['quantity'],
                        rate=item['rate'],
                        amount=item['amount']
                    )

                o_synced += 1

        log.status = 'SUCCESS'
        log.customers_synced = c_synced
        log.products_synced = p_synced
        log.orders_synced = o_synced
        log.details = f"Successfully synced {c_synced} customers, {p_synced} products, and {o_synced} orders."
        log.save()
        return log.details

    except Exception as e:
        logger.error(f"Sync failed: {e}")
        log.status = 'FAILED'
        log.details = str(e)
        log.save()
        raise e
