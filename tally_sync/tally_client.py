import logging
import requests
import xml.etree.ElementTree as ET
import re
from django.conf import settings

logger = logging.getLogger(__name__)

class TallyClient:
    def __init__(self, server_url=None):
        self.server_url = server_url or getattr(settings, 'TALLY_SERVER_URL', 'http://localhost:9000')

    def is_tally_online(self, timeout=2):
        """Quick check to verify if Tally software is open and listening on server_url"""
        import socket
        from urllib.parse import urlparse

        try:
            parsed = urlparse(self.server_url)
            host = parsed.hostname or 'localhost'
            port = parsed.port or 9000

            # 1. Quick TCP socket check to ensure Tally HTTP port is active
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                sock.settimeout(timeout)
                if sock.connect_ex((host, port)) != 0:
                    return False

            # 2. Safe Tally XML query to avoid null-pointer crash during startup
            ping_xml = (
                "<ENVELOPE>"
                "<HEADER><TALLYREQUEST>Export Data</TALLYREQUEST></HEADER>"
                "<BODY><EXPORTDATA><REQUESTDESC>"
                "<STATICVARIABLES><SVEXPORTFORMAT>$$SYSID:XML</SVEXPORTFORMAT></STATICVARIABLES>"
                "<REPORTNAME>List of Companies</REPORTNAME>"
                "</REQUESTDESC></EXPORTDATA></BODY>"
                "</ENVELOPE>"
            )
            headers = {'Content-Type': 'text/xml; charset=utf-8'}
            response = requests.post(self.server_url, data=ping_xml.encode('utf-8'), headers=headers, timeout=timeout)
            return response.status_code == 200
        except Exception:
            return False

    def send_xml(self, xml_payload):
        headers = {'Content-Type': 'text/xml; charset=utf-8'}
        try:
            response = requests.post(self.server_url, data=xml_payload.encode('utf-8'), headers=headers, timeout=15)
            response.raise_for_status()
            return response.text
        except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
            logger.warning(f"Tally server is offline or unreachable at {self.server_url}")
            raise RuntimeError(f"Tally software is offline/closed at {self.server_url}")
        except Exception as e:
            logger.error(f"Error communicating with Tally at {self.server_url}: {e}")
            raise RuntimeError(f"Tally server error: {e}")

    def clean_xml(self, raw_xml):
        """Sanitize raw Tally XML responses by stripping invalid control characters and invalid entity references"""
        if not raw_xml:
            return ""  
        
        # 1. Strip invalid numeric character entities &#0; to &#31; except &#9;, &#10;, &#13;
        def replace_entity(match):
            val_str = match.group(1)
            try:
                val = int(val_str[1:], 16) if val_str.startswith('x') else int(val_str)
                if val in (9, 10, 13) or val > 31:
                    return match.group(0)
                return ''
            except ValueError:
                return ''

        cleaned = re.sub(r'&#(x?[0-9a-fA-F]+);?', replace_entity, raw_xml)
        # 2. Strip non-printable ASCII control characters 0-31 except \t (9), \n (10), \r (13)
        cleaned = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F]', '', cleaned)
        return cleaned

    def fetch_ledgers(self, company_name=None, min_alter_id=0):
        """Fetch Ledgers (Customers/Vendors) from TallyPrime"""
        company_tag = f"<SVCURRENTCOMPANY>{company_name}</SVCURRENTCOMPANY>" if company_name else ""
        
        # Primary query: TDL Collection
        xml_req = f"""<ENVELOPE>
<HEADER>
  <VERSION>1</VERSION>
  <TALLYREQUEST>Export</TALLYREQUEST>
  <TYPE>Collection</TYPE>
  <ID>LedgerCollection</ID>
</HEADER>
<BODY>
  <DESC>
    <STATICVARIABLES>
      {company_tag}
      <SVEXPORTFORMAT>$$SYSID:XML</SVEXPORTFORMAT>
    </STATICVARIABLES>
    <TDL>
      <TDLMESSAGE>
        <COLLECTION NAME="LedgerCollection" ISINITIALIZE="Yes">
          <TYPE>Ledger</TYPE>
          <FETCH>GUID, ALTERID, NAME, PARENT, OPENINGBALANCE</FETCH>
          <FILTER>AlterIdFilter</FILTER>
        </COLLECTION>
        <SYSTEM TYPE="Formula" NAME="AlterIdFilter">$$Number:$ALTERID &gt; {min_alter_id}</SYSTEM>
      </TDLMESSAGE>
    </TDL>
  </DESC>
</BODY>
</ENVELOPE>"""
        
        try:
            response_xml = self.clean_xml(self.send_xml(xml_req))
            results = self._parse_ledgers_xml(response_xml)
            if not results:
                # Fallback: List of Accounts export report
                fallback_req = f"""<ENVELOPE>
<HEADER><TALLYREQUEST>Export Data</TALLYREQUEST></HEADER>
<BODY><EXPORTDATA><REQUESTDESC>
<STATICVARIABLES><SVEXPORTFORMAT>$$SYSID:XML</SVEXPORTFORMAT>{company_tag}</STATICVARIABLES>
<REPORTNAME>List of Accounts</REPORTNAME>
</REQUESTDESC></EXPORTDATA></BODY></ENVELOPE>"""
                fb_xml = self.clean_xml(self.send_xml(fallback_req))
                results = self._parse_ledgers_xml(fb_xml)
            return results
        except Exception as e:
            logger.warning(f"Failed to fetch ledgers: {e}")
            return []

    def fetch_stock_items(self, company_name=None, min_alter_id=0):
        """Fetch Stock Items (Products) from TallyPrime"""
        company_tag = f"<SVCURRENTCOMPANY>{company_name}</SVCURRENTCOMPANY>" if company_name else ""
        xml_req = f"""<ENVELOPE>
<HEADER>
  <VERSION>1</VERSION>
  <TALLYREQUEST>Export</TALLYREQUEST>
  <TYPE>Collection</TYPE>
  <ID>StockItemCollection</ID>
</HEADER>
<BODY>
  <DESC>
    <STATICVARIABLES>
      {company_tag}
      <SVEXPORTFORMAT>$$SYSID:XML</SVEXPORTFORMAT>
    </STATICVARIABLES>
    <TDL>
      <TDLMESSAGE>
        <COLLECTION NAME="StockItemCollection" ISINITIALIZE="Yes">
          <TYPE>StockItem</TYPE>
          <FETCH>GUID, ALTERID, NAME, BASEUNITS, OPENINGBALANCE, OPENINGRATE</FETCH>
          <FILTER>AlterIdFilter</FILTER>
        </COLLECTION>
        <SYSTEM TYPE="Formula" NAME="AlterIdFilter">$$Number:$ALTERID &gt; {min_alter_id}</SYSTEM>
      </TDLMESSAGE>
    </TDL>
  </DESC>
</BODY>
</ENVELOPE>"""

        try:
            response_xml = self.clean_xml(self.send_xml(xml_req))
            results = self._parse_stock_items_xml(response_xml)
            if not results:
                # Fallback report query
                fallback_req = f"""<ENVELOPE>
<HEADER><TALLYREQUEST>Export Data</TALLYREQUEST></HEADER>
<BODY><EXPORTDATA><REQUESTDESC>
<STATICVARIABLES><SVEXPORTFORMAT>$$SYSID:XML</SVEXPORTFORMAT>{company_tag}</STATICVARIABLES>
<REPORTNAME>List of Accounts</REPORTNAME>
</REQUESTDESC></EXPORTDATA></BODY></ENVELOPE>"""
                fb_xml = self.clean_xml(self.send_xml(fallback_req))
                results = self._parse_stock_items_xml(fb_xml)
            return results
        except Exception as e:
            logger.warning(f"Failed to fetch stock items: {e}")
            return []

    def fetch_vouchers(self, company_name=None, min_alter_id=0):
        """Fetch Vouchers / Sales Orders from TallyPrime"""
        company_tag = f"<SVCURRENTCOMPANY>{company_name}</SVCURRENTCOMPANY>" if company_name else ""
        xml_req = f"""<ENVELOPE>
<HEADER>
  <VERSION>1</VERSION>
  <TALLYREQUEST>Export</TALLYREQUEST>
  <TYPE>Collection</TYPE>
  <ID>VoucherCollection</ID>
</HEADER>
<BODY>
  <DESC>
    <STATICVARIABLES>
      {company_tag}
      <SVEXPORTFORMAT>$$SYSID:XML</SVEXPORTFORMAT>
    </STATICVARIABLES>
    <TDL>
      <TDLMESSAGE>
        <COLLECTION NAME="VoucherCollection" ISINITIALIZE="Yes">
          <TYPE>Voucher</TYPE>
          <FETCH>GUID, ALTERID, VOUCHERNUMBER, VOUCHERTYPENAME, DATE, PARTYLEDGERNAME, NARRATION, AMOUNT, ALLINVENTORYENTRIES.*</FETCH>
          <FILTER>AlterIdFilter</FILTER>
        </COLLECTION>
        <SYSTEM TYPE="Formula" NAME="AlterIdFilter">$$Number:$ALTERID &gt; {min_alter_id}</SYSTEM>
      </TDLMESSAGE>
    </TDL>
  </DESC>
</BODY>
</ENVELOPE>"""

        try:
            response_xml = self.clean_xml(self.send_xml(xml_req))
            results = self._parse_vouchers_xml(response_xml)
            if not results:
                # Fallback Daybook report query
                fallback_req = f"""<ENVELOPE>
<HEADER><TALLYREQUEST>Export Data</TALLYREQUEST></HEADER>
<BODY><EXPORTDATA><REQUESTDESC>
<STATICVARIABLES><SVEXPORTFORMAT>$$SYSID:XML</SVEXPORTFORMAT>{company_tag}</STATICVARIABLES>
<REPORTNAME>Daybook</REPORTNAME>
</REQUESTDESC></EXPORTDATA></BODY></ENVELOPE>"""
                fb_xml = self.clean_xml(self.send_xml(fallback_req))
                results = self._parse_vouchers_xml(fb_xml)
            return results
        except Exception as e:
            logger.warning(f"Failed to fetch vouchers: {e}")
            return []

    def _parse_ledgers_xml(self, xml_data):
        ledgers = []
        if not xml_data:
            return ledgers
        try:
            root = ET.fromstring(xml_data)
            for ledger_elem in root.findall('.//LEDGER'):
                name = ledger_elem.attrib.get('NAME') or ledger_elem.findtext('NAME') or ledger_elem.attrib.get('RESERVEDNAME', '')
                if not name:
                    name_elem = ledger_elem.find('.//LANGUAGENAME.LIST/NAME.LIST/NAME')
                    if name_elem is not None and name_elem.text:
                        name = name_elem.text

                if not name:
                    continue

                guid = ledger_elem.findtext('GUID') or ledger_elem.attrib.get('GUID', f"LEDGER_{name}")
                alter_id_str = ledger_elem.findtext('ALTERID') or ledger_elem.attrib.get('ALTERID', '0')
                parent = ledger_elem.findtext('PARENT') or 'Sundry Debtors'
                op_bal_str = ledger_elem.findtext('OPENINGBALANCE') or '0'

                ledgers.append({
                    'tally_guid': guid.strip(),
                    'alter_id': int(alter_id_str) if str(alter_id_str).isdigit() else 0,
                    'name': name.strip(),
                    'parent_group': parent.strip(),
                    'opening_balance': self._clean_number(op_bal_str)
                })
        except Exception as e:
            logger.error(f"Error parsing ledgers XML: {e}")
        return ledgers

    def _parse_stock_items_xml(self, xml_data):
        items = []
        if not xml_data:
            return items
        try:
            root = ET.fromstring(xml_data)
            for item_elem in root.findall('.//STOCKITEM'):
                name = item_elem.attrib.get('NAME') or item_elem.findtext('NAME') or ''
                if not name:
                    name_elem = item_elem.find('.//LANGUAGENAME.LIST/NAME.LIST/NAME')
                    if name_elem is not None and name_elem.text:
                        name = name_elem.text

                if not name:
                    continue

                guid = item_elem.findtext('GUID') or item_elem.attrib.get('GUID', f"ITEM_{name}")
                alter_id_str = (item_elem.findtext('ALTERID') or item_elem.attrib.get('ALTERID', '0')).strip()
                base_unit = item_elem.findtext('BASEUNITS') or 'Nos'
                rate_str = item_elem.findtext('OPENINGRATE') or '0'
                op_bal_str = item_elem.findtext('OPENINGBALANCE') or '0'

                items.append({
                    'tally_guid': guid.strip(),
                    'alter_id': int(alter_id_str) if alter_id_str.isdigit() else 0,
                    'name': name.strip(),
                    'base_unit': base_unit.strip(),
                    'standard_rate': self._clean_number(rate_str),
                    'opening_balance': self._clean_number(op_bal_str),
                })
        except Exception as e:
            logger.error(f"Error parsing stock items XML: {e}")
        return items

    def _parse_vouchers_xml(self, xml_data):
        vouchers = []
        if not xml_data:
            return vouchers
        try:
            root = ET.fromstring(xml_data)
            for v_elem in root.findall('.//VOUCHER'):
                guid = v_elem.findtext('GUID') or v_elem.attrib.get('GUID') or v_elem.attrib.get('REMOTEID', '')
                alter_id_str = v_elem.findtext('ALTERID') or v_elem.attrib.get('ALTERID', '0')
                vnum = v_elem.findtext('VOUCHERNUMBER') or v_elem.attrib.get('VOUCHERNUMBER') or ''
                vtype = v_elem.findtext('VOUCHERTYPENAME') or v_elem.attrib.get('VCHTYPE', 'Sales Order')
                vdate_str = v_elem.findtext('DATE') or ''
                party_name = v_elem.findtext('PARTYLEDGERNAME') or ''
                narration = v_elem.findtext('NARRATION') or ''
                total_amt_str = v_elem.findtext('AMOUNT') or '0'

                if not party_name:
                    # Check LEDGERENTRIES.LIST
                    for led_ent in v_elem.findall('.//LEDGERENTRIES.LIST'):
                        l_name = led_ent.findtext('LEDGERNAME') or ''
                        if l_name and l_name not in ('Sales', 'Sale'):
                            party_name = l_name
                            break

                formatted_date = None
                if len(vdate_str) == 8 and vdate_str.isdigit():
                    formatted_date = f"{vdate_str[:4]}-{vdate_str[4:6]}-{vdate_str[6:8]}"

                items = []
                for inv in v_elem.findall('.//ALLINVENTORYENTRIES.LIST'):
                    p_name = inv.findtext('STOCKITEMNAME') or ''
                    qty_str = inv.findtext('ACTUALQTY') or inv.findtext('BILLEDQTY') or '0'
                    rate_str = inv.findtext('RATE') or '0'
                    amt_str = inv.findtext('AMOUNT') or '0'
                    
                    if p_name:
                        items.append({
                            'product_name': p_name.strip(),
                            'quantity': abs(self._clean_number(qty_str)),
                            'rate': abs(self._clean_number(rate_str)),
                            'amount': abs(self._clean_number(amt_str))
                        })

                if guid or vnum:
                    vouchers.append({
                        'tally_guid': guid or f"VOUCHER_{vnum}",
                        'alter_id': int(alter_id_str) if str(alter_id_str).isdigit() else 0,
                        'voucher_number': vnum.strip(),
                        'voucher_type': vtype.strip(),
                        'voucher_date': formatted_date,
                        'customer_name': party_name.strip(),
                        'total_amount': abs(self._clean_number(total_amt_str)),
                        'narration': narration.strip(),
                        'items': items
                    })
        except Exception as e:
            logger.error(f"Error parsing vouchers XML: {e}")
        return vouchers

    def _clean_number(self, val_str):
        if not val_str:
            return 0.0
        cleaned = re.sub(r'[^\d.-]', '', str(val_str))
        try:
            return float(cleaned) if cleaned else 0.0
        except ValueError:
            return 0.0

    def parse_import_response(self, response_xml):
        """Parse Tally XML import response to verify success or extract errors"""
        if not response_xml:
            return {'success': False, 'message': 'Empty response from Tally'}
        try:
            root = ET.fromstring(response_xml)
            created = root.findtext('.//CREATED') or '0'
            altered = root.findtext('.//ALTERED') or '0'
            errors = root.findtext('.//ERRORS') or '0'
            line_error = root.findtext('.//LINEERROR') or ''
            
            created_count = int(created) if created.isdigit() else 0
            altered_count = int(altered) if altered.isdigit() else 0
            error_count = int(errors) if errors.isdigit() else 0

            if line_error:
                return {'success': False, 'message': f"Tally Error: {line_error}"}
            if error_count > 0:
                return {'success': False, 'message': f"Tally reported {error_count} errors during import."}
            if created_count > 0 or altered_count > 0:
                return {
                    'success': True,
                    'created': created_count,
                    'altered': altered_count,
                    'message': f"Successfully updated Tally (Created: {created_count}, Altered: {altered_count})"
                }
            
            return {'success': True, 'message': 'Import request processed by Tally.'}
        except Exception as e:
            return {'success': False, 'message': f"Error parsing Tally import response: {e}"}

    def push_stock_item(self, product, company_name=None):
        """Push a Product from PostgreSQL DB to Tally Prime"""
        company_tag = f"<SVCURRENTCOMPANY>{company_name}</SVCURRENTCOMPANY>" if company_name else ""
        unit = product.base_unit or "Nos"
        old_name = getattr(product, '_old_name', product.name) or product.name
        
        # Calculate opening value (Debit stock balance is negative in Tally XML)
        try:
            val = float(product.opening_balance or 0) * float(product.standard_rate or 0)
        except (ValueError, TypeError):
            val = 0.0
        
        opening_val_tag = f"<OPENINGVALUE>-{val:.2f}</OPENINGVALUE>" if val > 0 else "<OPENINGVALUE>0.00</OPENINGVALUE>"

        xml_req = f"""<ENVELOPE>
<HEADER>
  <TALLYREQUEST>Import Data</TALLYREQUEST>
</HEADER>
<BODY>
  <IMPORTDATA>
    <REQUESTDESC>
      <REPORTNAME>All Masters</REPORTNAME>
      <STATICVARIABLES>
        {company_tag}
      </STATICVARIABLES>
    </REQUESTDESC>
    <REQUESTDATA>
      <TALLYMESSAGE xmlns:UDF="TallyUDF">
        <STOCKITEM Name="{old_name}" Action="Alter">
          <NAME>{product.name}</NAME>
          <BASEUNITS>{unit}</BASEUNITS>
          <OPENINGBALANCE>{product.opening_balance} {unit}</OPENINGBALANCE>
          <OPENINGRATE>{product.standard_rate}/{unit}</OPENINGRATE>
          {opening_val_tag}
        </STOCKITEM>
      </TALLYMESSAGE>
    </REQUESTDATA>
  </IMPORTDATA>
</BODY>
</ENVELOPE>"""

        res_xml = self.send_xml(xml_req)
        return self.parse_import_response(res_xml)

    def push_ledger(self, customer, company_name=None):
        """Push a Customer / Ledger from PostgreSQL DB to Tally Prime"""
        company_tag = f"<SVCURRENTCOMPANY>{company_name}</SVCURRENTCOMPANY>" if company_name else ""
        parent = customer.parent_group or "Sundry Debtors"
        old_name = getattr(customer, '_old_name', customer.name) or customer.name
        xml_req = f"""<ENVELOPE>
<HEADER>
  <TALLYREQUEST>Import Data</TALLYREQUEST>
</HEADER>
<BODY>
  <IMPORTDATA>
    <REQUESTDESC>
      <REPORTNAME>All Masters</REPORTNAME>
      <STATICVARIABLES>
        {company_tag}
      </STATICVARIABLES>
    </REQUESTDESC>
    <REQUESTDATA>
      <TALLYMESSAGE xmlns:UDF="TallyUDF">
        <LEDGER Name="{old_name}" Action="Alter">
          <NAME>{customer.name}</NAME>
          <PARENT>{parent}</PARENT>
          <OPENINGBALANCE>{customer.opening_balance}</OPENINGBALANCE>
        </LEDGER>
      </TALLYMESSAGE>
    </REQUESTDATA>
  </IMPORTDATA>
</BODY>
</ENVELOPE>"""

        res_xml = self.send_xml(xml_req)
        return self.parse_import_response(res_xml)

    def push_sales_order(self, sales_order, company_name=None):
        """Push a Sales Order Voucher from PostgreSQL DB to Tally Prime"""
        company_tag = f"<SVCURRENTCOMPANY>{company_name}</SVCURRENTCOMPANY>" if company_name else ""
        if sales_order.voucher_date:
            d = sales_order.voucher_date
            if d.day not in (1, 2, 31):
                d = d.replace(day=2 if d.day > 1 else 1)
            vdate_str = d.strftime("%Y%m%d")
        else:
            from django.utils import timezone
            now = timezone.now()
            vdate_str = now.replace(day=2 if now.day > 1 else 1).strftime("%Y%m%d")
        vdate_tag = f"<DATE>{vdate_str}</DATE>"
        
        party_name = sales_order.customer_name_raw or (sales_order.customer.name if sales_order.customer else "Cash")
        
        # 1. Auto-ensure Customer Ledger exists in Tally before creating Voucher
        if party_name and party_name != "Cash":
            try:
                from .models import Customer
                cust_obj = sales_order.customer or Customer.objects.filter(name__iexact=party_name).first()
                if not cust_obj:
                    cust_obj = Customer(name=party_name, parent_group='Sundry Debtors')
                self.push_ledger(cust_obj, company_name=company_name)
            except Exception as e:
                logger.warning(f"Auto-pushing customer ledger '{party_name}' before voucher failed: {e}")

        # 2. Auto-ensure Stock Items exist in Tally before creating Voucher
        for item in sales_order.items.all():
            if item.product:
                try:
                    self.push_stock_item(item.product, company_name=company_name)
                except Exception as e:
                    logger.warning(f"Auto-pushing product '{item.product.name}' before voucher failed: {e}")

        inv_entries = ""
        for item in sales_order.items.all():
            prod_name = item.product.name if item.product else item.product_name_raw
            unit = item.product.base_unit if (item.product and item.product.base_unit) else "Nos"
            inv_entries += f"""
        <ALLINVENTORYENTRIES.LIST>
          <STOCKITEMNAME>{prod_name}</STOCKITEMNAME>
          <ISDEEMEDPOSITIVE>No</ISDEEMEDPOSITIVE>
          <RATE>{item.rate}/{unit}</RATE>
          <AMOUNT>-{item.amount}</AMOUNT>
          <ACTUALQTY>{item.quantity} {unit}</ACTUALQTY>
          <BILLEDQTY>{item.quantity} {unit}</BILLEDQTY>
          <BATCHALLOCATIONS.LIST>
            <GODOWNNAME>Main Location</GODOWNNAME>
            <BATCHNAME>Primary Batch</BATCHNAME>
            <ORDERNAME>{sales_order.voucher_number}</ORDERNAME>
            <ACTUALQTY>{item.quantity} {unit}</ACTUALQTY>
            <BILLEDQTY>{item.quantity} {unit}</BILLEDQTY>
            <AMOUNT>-{item.amount}</AMOUNT>
          </BATCHALLOCATIONS.LIST>
        </ALLINVENTORYENTRIES.LIST>"""

        action = "Alter" if hasattr(sales_order, '_old_voucher_number') or (sales_order.tally_guid and not sales_order.tally_guid.startswith('CRM-SO-')) else "Create"

        xml_req = f"""<ENVELOPE>
<HEADER>
  <TALLYREQUEST>Import Data</TALLYREQUEST>
</HEADER>
<BODY>
  <IMPORTDATA>
    <REQUESTDESC>
      <REPORTNAME>Vouchers</REPORTNAME>
      <STATICVARIABLES>
        {company_tag}
      </STATICVARIABLES>
    </REQUESTDESC>
    <REQUESTDATA>
      <TALLYMESSAGE xmlns:UDF="TallyUDF">
        <VOUCHER VCHTYPE="{sales_order.voucher_type}" Action="{action}">
          <GUID>{sales_order.tally_guid}</GUID>
          {vdate_tag}
          <VOUCHERTYPENAME>{sales_order.voucher_type}</VOUCHERTYPENAME>
          <VOUCHERNUMBER>{sales_order.voucher_number}</VOUCHERNUMBER>
          <PARTYLEDGERNAME>{party_name}</PARTYLEDGERNAME>
          <NARRATION>{sales_order.narration}</NARRATION>
          <PERSISTEDVIEW>Accounting Voucher View</PERSISTEDVIEW>
          <ALLLEDGERENTRIES.LIST>
            <LEDGERNAME>{party_name}</LEDGERNAME>
            <ISDEEMEDPOSITIVE>Yes</ISDEEMEDPOSITIVE>
            <ISPARTYLEDGER>Yes</ISPARTYLEDGER>
            <AMOUNT>-{sales_order.total_amount}</AMOUNT>
          </ALLLEDGERENTRIES.LIST>
          {inv_entries}
        </VOUCHER>
      </TALLYMESSAGE>
    </REQUESTDATA>
  </IMPORTDATA>
</BODY>
</ENVELOPE>"""

        res_xml = self.send_xml(xml_req)
        return self.parse_import_response(res_xml)

