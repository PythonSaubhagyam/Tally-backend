/**
 * Tally Sync Hub - Interactive Dashboard & Full CRUD JavaScript Logic
 */

document.addEventListener('DOMContentLoaded', () => {
    // Current pagination & cache state per tab
    const state = {
        customers: { page: 1, search: '', totalPages: 1 },
        products: { page: 1, search: '', totalPages: 1 },
        orders: { page: 1, search: '', totalPages: 1 },
        logs: { page: 1, search: '', totalPages: 1 },
        productListCache: [],
        customerListCache: [],
        deleteTarget: null
    };

    // CSRF Helper
    function getCsrfToken() {
        const csrfInput = document.querySelector('input[name="csrfmiddlewaretoken"]');
        if (csrfInput) return csrfInput.value;
        const cookie = document.cookie.split('; ').find(row => row.startsWith('csrftoken='));
        return cookie ? cookie.split('=')[1] : '';
    }

    // Helper for API Headers
    function getFetchHeaders() {
        return {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCsrfToken()
        };
    }

    // Initialize UI
    initNavigation();
    initSyncTrigger();
    loadDashboardSummary();
    loadCustomers(1);
    loadProducts(1);
    loadOrders(1);
    loadSyncLogs(1);

    // Tab Navigation & URL Routing
    function initNavigation() {
        const navItems = document.querySelectorAll('.nav-item');
        const tabPanes = document.querySelectorAll('.tab-pane');
        const pageTitle = document.getElementById('pageTitleText');

        function activateTab(targetTab, pushUrl = true) {
            navItems.forEach(nav => nav.classList.remove('active'));
            tabPanes.forEach(pane => pane.classList.remove('active'));

            const targetNav = document.querySelector(`.nav-item[data-tab="${targetTab}"]`);
            const activePane = document.getElementById(`tab-${targetTab}`);

            if (targetNav) targetNav.classList.add('active');
            if (activePane) activePane.classList.add('active');

            if (pageTitle && targetNav) {
                pageTitle.innerText = targetNav.innerText.trim();
            }

            if (pushUrl) {
                let routeUrl = '/';
                if (targetTab === 'products') routeUrl = '/product';
                if (targetTab === 'customers') routeUrl = '/customer';
                if (targetTab === 'orders') routeUrl = '/order';
                if (targetTab === 'sync-logs') routeUrl = '/sync-logs-ui';

                if (window.location.pathname !== routeUrl) {
                    history.pushState({ tab: targetTab }, '', routeUrl);
                }
            }
        }

        navItems.forEach(item => {
            item.addEventListener('click', () => {
                const targetTab = item.getAttribute('data-tab');
                if (targetTab) activateTab(targetTab, true);
            });
        });

        // Determine initial active tab & deep-linked entity ID from URL path
        const path = window.location.pathname.toLowerCase();
        let initialTab = 'overview';
        const match = path.match(/^\/(product|customer|order)\/(\d+)\/?$/);

        if (match) {
            const entityType = match[1];
            const entityId = match[2];
            if (entityType === 'product') {
                initialTab = 'products';
                setTimeout(() => window.openProductDetailModal(entityId, false), 300);
            } else if (entityType === 'customer') {
                initialTab = 'customers';
                setTimeout(() => window.openCustomerDetailModal(entityId, false), 300);
            } else if (entityType === 'order') {
                initialTab = 'orders';
                setTimeout(() => window.viewOrderDetails(entityId, false), 300);
            }
        } else if (path.includes('product')) {
            initialTab = 'products';
        } else if (path.includes('customer')) {
            initialTab = 'customers';
        } else if (path.includes('order')) {
            initialTab = 'orders';
        } else if (path.includes('sync-log') || path.includes('log')) {
            initialTab = 'sync-logs';
        }

        activateTab(initialTab, false);

        // Handle Browser Back/Forward buttons
        window.addEventListener('popstate', (e) => {
            const currentPath = window.location.pathname.toLowerCase();
            let popTab = 'overview';
            const popMatch = currentPath.match(/^\/(product|customer|order)\/(\d+)\/?$/);

            if (popMatch) {
                const entityType = popMatch[1];
                const entityId = popMatch[2];
                if (entityType === 'product') {
                    popTab = 'products';
                    window.openProductDetailModal(entityId, false);
                } else if (entityType === 'customer') {
                    popTab = 'customers';
                    window.openCustomerDetailModal(entityId, false);
                } else if (entityType === 'order') {
                    popTab = 'orders';
                    window.viewOrderDetails(entityId, false);
                }
            } else {
                if (currentPath.includes('product')) popTab = 'products';
                else if (currentPath.includes('customer')) popTab = 'customers';
                else if (currentPath.includes('order')) popTab = 'orders';
                else if (currentPath.includes('sync-log') || currentPath.includes('log')) popTab = 'sync-logs';
            }
            activateTab(popTab, false);
        });
    }



    // Load Summary KPI counts
    async function loadDashboardSummary() {
        try {
            const [custRes, prodRes, orderRes, logRes] = await Promise.all([
                fetch('/customers/'),
                fetch('/products/'),
                fetch('/orders/'),
                fetch('/sync-logs/')
            ]);

            if (custRes.ok) {
                const data = await custRes.json();
                document.getElementById('kpiCustomerCount').innerText = data.count || 0;
            }
            if (prodRes.ok) {
                const data = await prodRes.json();
                document.getElementById('kpiProductCount').innerText = data.count || 0;
                if (data.data) state.productListCache = data.data;
            }
            if (orderRes.ok) {
                const data = await orderRes.json();
                document.getElementById('kpiOrderCount').innerText = data.count || 0;

                // Aggregate revenue sum
                let totalRev = 0;
                if (data.data && Array.isArray(data.data)) {
                    totalRev = data.data.reduce((sum, item) => sum + parseFloat(item.total_amount || 0), 0);
                }
                document.getElementById('kpiOrderRevenue').innerText = `₹${totalRev.toLocaleString('en-IN', { minimumFractionDigits: 2 })}`;
            }
            if (logRes.ok) {
                const data = await logRes.json();
                if (data.data && data.data.length > 0) {
                    const last = data.data[0];
                    const badge = document.getElementById('kpiSyncStatusBadge');
                    badge.innerText = last.status;
                    badge.className = `badge badge-${last.status.toLowerCase()}`;

                    const dt = new Date(last.created_at).toLocaleString();
                    document.getElementById('kpiLastSyncTime').innerText = `Last: ${dt}`;

                    renderRecentLogs(data.data.slice(0, 5));
                }
            }
        } catch (err) {
            console.error('Failed to load summary KPI data', err);
        }
    }

    // -------------------------------------------------------------
    // CUSTOMERS CRUD
    // -------------------------------------------------------------
    async function loadCustomers(page = 1) {
        state.customers.page = page;
        const query = state.customers.search;
        const tbody = document.getElementById('customersTableBody');
        tbody.innerHTML = `<tr><td colspan="6" class="empty-state"><div class="spinner"></div> Loading customers...</td></tr>`;

        try {
            const url = `/customers/?page=${page}${query ? '&name=' + encodeURIComponent(query) : ''}`;
            const res = await fetch(url);
            const resData = await res.json();

            if (!resData.data || resData.data.length === 0) {
                tbody.innerHTML = `<tr><td colspan="6" class="empty-state"><i class="fa-solid fa-folder-open"></i><br>No customer records found</td></tr>`;
                updatePaginationControls('cust', 0, 1, 1);
                return;
            }

            state.customerListCache = resData.data;

            tbody.innerHTML = resData.data.map(c => `
                <tr>
                    <td><strong>#${c.id}</strong></td>
                    <td><div style="font-weight: 600;">${escapeHtml(c.name)}</div></td>
                    <td><span class="badge" style="background: rgba(99,102,241,0.1); color: var(--primary);">${escapeHtml(c.parent_group || 'Sundry Debtors')}</span></td>
                    <td style="font-family: monospace; font-weight: 600; color: var(--accent-emerald);">₹${parseFloat(c.opening_balance || 0).toFixed(2)}</td>
                    <td><span class="guid-code" onclick="copyToClipboard('${c.tally_guid}')" title="Click to copy GUID"><i class="fa-regular fa-copy"></i> ${c.tally_guid.substring(0, 18)}...</span></td>
                    <td>
                        <div class="action-btns">
                            <button class="btn-secondary" style="padding: 4px 8px;" onclick="openCustomerDetailModal('${c.id}')" title="View Details"><i class="fa-solid fa-eye"></i></button>
                            <button class="btn-secondary" style="padding: 4px 8px; color: var(--accent-cyan);" onclick="openEditCustomerModal('${c.id}')" title="Edit Customer"><i class="fa-solid fa-pen-to-square"></i></button>
                            <button class="btn-danger" style="padding: 4px 8px;" onclick="confirmDeleteCustomer('${c.id}', '${escapeHtml(c.name)}')" title="Delete Customer"><i class="fa-solid fa-trash"></i></button>
                        </div>
                    </td>
                </tr>
            `).join('');

            state.customers.totalPages = resData.total_pages || 1;
            updatePaginationControls('cust', resData.count, resData.current_page, resData.total_pages);
        } catch (err) {
            tbody.innerHTML = `<tr><td colspan="6" class="empty-state" style="color: var(--accent-rose);">Failed to load customers</td></tr>`;
        }
    }

    window.openCreateCustomerModal = function () {
        document.getElementById('customerFormId').value = '';
        document.getElementById('customerFormName').value = '';
        document.getElementById('customerFormGroup').value = 'Sundry Debtors';
        document.getElementById('customerFormBalance').value = '0.00';
        document.getElementById('customerModalTitle').innerText = 'Add New Customer';
        const submitBtn = document.querySelector('#customerForm button[type="submit"]');
        if (submitBtn) submitBtn.innerHTML = `<i class="fa-solid fa-floppy-disk"></i> Save Customer`;
        openModal('customerModal');
    };

    window.openEditCustomerModal = async function (id) {
        try {
            const res = await fetch(`/customers/${id}/`);
            const resData = await res.json();
            const c = resData.data;
            if (!c) return;

            document.getElementById('customerFormId').value = c.id;
            document.getElementById('customerFormName').value = c.name;
            document.getElementById('customerFormGroup').value = c.parent_group || 'Sundry Debtors';
            document.getElementById('customerFormBalance').value = c.opening_balance || 0;
            document.getElementById('customerModalTitle').innerText = `Edit Customer (#${c.id})`;
            const submitBtn = document.querySelector('#customerForm button[type="submit"]');
            if (submitBtn) submitBtn.innerHTML = `<i class="fa-solid fa-pen-to-square"></i> Update Customer`;
            openModal('customerModal');
        } catch (err) {
            showToast('Failed to fetch customer details for editing', 'error');
        }
    };


    window.handleSaveCustomer = async function (e) {
        e.preventDefault();
        const id = document.getElementById('customerFormId').value;
        const name = document.getElementById('customerFormName').value;
        const parent_group = document.getElementById('customerFormGroup').value;
        const opening_balance = parseFloat(document.getElementById('customerFormBalance').value || 0);

        const payload = { name, parent_group, opening_balance };
        const isEdit = Boolean(id);
        const url = isEdit ? `/customers/${id}/` : '/customers/';
        const method = isEdit ? 'PUT' : 'POST';

        try {
            const res = await fetch(url, {
                method,
                headers: getFetchHeaders(),
                body: JSON.stringify(payload)
            });
            const data = await res.json();
            if (res.ok) {
                showToast(isEdit ? 'Customer updated successfully!' : 'Customer created successfully!', 'success');
                closeModal('customerModal');
                state.customerListCache = [];
                loadCustomers(state.customers.page);
                loadOrders(state.orders.page);
                loadDashboardSummary();
            } else {
                const errDetail = data.message || (typeof data === 'object' ? JSON.stringify(data) : 'Error saving customer');
                showToast(errDetail, 'error');
            }

        } catch (err) {
            showToast('Network error saving customer', 'error');
        }
    };

    window.openCustomerDetailModal = async function (id, pushUrl = true) {
        if (pushUrl && window.location.pathname !== `/customer/${id}/`) {
            history.pushState({ type: 'customer', id }, '', `/customer/${id}/`);
        }
        openModal('customerDetailModal');

        const container = document.getElementById('customerDetailBody');
        container.innerHTML = `<div class="empty-state"><div class="spinner"></div> Loading customer info...</div>`;

        try {
            const res = await fetch(`/customers/${id}/`);
            const resData = await res.json();
            const c = resData.data;

            container.innerHTML = `
                <div style="display: flex; flex-direction: column; gap: 14px;">
                    <div style="font-size: 20px; font-weight: 700; color: #ffffff;">${escapeHtml(c.name)}</div>
                    <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 12px; font-size: 14px;">
                        <div><span style="color: var(--text-muted);">Parent Group:</span> <strong>${escapeHtml(c.parent_group || 'Sundry Debtors')}</strong></div>
                        <div><span style="color: var(--text-muted);">Opening Balance:</span> <strong style="color: var(--accent-emerald);">₹${parseFloat(c.opening_balance || 0).toFixed(2)}</strong></div>
                    </div>
                    <div style="font-size: 13px;">
                        <span style="color: var(--text-muted);">Tally GUID:</span><br>
                        <span class="guid-code" onclick="copyToClipboard('${c.tally_guid}')" style="margin-top: 4px;"><i class="fa-regular fa-copy"></i> ${c.tally_guid}</span>
                    </div>
                    <div style="font-size: 12px; color: var(--text-dim); border-top: 1px solid var(--border-color); padding-top: 10px; margin-top: 8px;">
                        Created: ${new Date(c.created_at).toLocaleString()} | Updated: ${new Date(c.updated_at).toLocaleString()}
                    </div>
                </div>
            `;
        } catch (err) {
            container.innerHTML = `<div class="empty-state" style="color: var(--accent-rose);">Failed to load customer detail</div>`;
        }
    };

    window.confirmDeleteCustomer = function (id, name) {
        state.deleteTarget = { type: 'customer', id, name };
        document.getElementById('deleteConfirmText').innerText = `Are you sure you want to delete customer "${name}" (#${id})?`;
        openModal('deleteConfirmModal');
    };

    // -------------------------------------------------------------
    // PRODUCTS CRUD
    // -------------------------------------------------------------
    async function loadProducts(page = 1) {
        state.products.page = page;
        const query = state.products.search;
        const tbody = document.getElementById('productsTableBody');
        tbody.innerHTML = `<tr><td colspan="7" class="empty-state"><div class="spinner"></div> Loading products...</td></tr>`;

        try {
            const url = `/products/?page=${page}${query ? '&name=' + encodeURIComponent(query) : ''}`;
            const res = await fetch(url);
            const resData = await res.json();

            if (!resData.data || resData.data.length === 0) {
                tbody.innerHTML = `<tr><td colspan="7" class="empty-state"><i class="fa-solid fa-box-open"></i><br>No product records found</td></tr>`;
                updatePaginationControls('prod', 0, 1, 1);
                return;
            }

            state.productListCache = resData.data;

            tbody.innerHTML = resData.data.map(p => `
                <tr>
                    <td><strong>#${p.id}</strong></td>
                    <td><div style="font-weight: 600;">${escapeHtml(p.name)}</div></td>
                    <td><span class="badge" style="background: rgba(6,182,212,0.1); color: var(--accent-cyan);">${escapeHtml(p.base_unit || 'Nos')}</span></td>
                    <td style="font-family: monospace; font-weight: 600;">₹${parseFloat(p.standard_rate || 0).toFixed(2)}</td>
                    <td style="font-family: monospace;">${parseFloat(p.opening_balance || 0).toFixed(3)} ${p.base_unit || ''}</td>
                    <td><span class="guid-code" onclick="copyToClipboard('${p.tally_guid}')" title="Click to copy GUID"><i class="fa-regular fa-copy"></i> ${p.tally_guid.substring(0, 18)}...</span></td>
                    <td>
                        <div class="action-btns">
                            <button class="btn-secondary" style="padding: 4px 8px;" onclick="openProductDetailModal('${p.id}')" title="View Details"><i class="fa-solid fa-eye"></i></button>
                            <button class="btn-secondary" style="padding: 4px 8px; color: var(--accent-cyan);" onclick="openEditProductModal('${p.id}')" title="Edit Product"><i class="fa-solid fa-pen-to-square"></i></button>
                            <button class="btn-danger" style="padding: 4px 8px;" onclick="confirmDeleteProduct('${p.id}', '${escapeHtml(p.name)}')" title="Delete Product"><i class="fa-solid fa-trash"></i></button>
                        </div>
                    </td>
                </tr>
            `).join('');

            state.products.totalPages = resData.total_pages || 1;
            updatePaginationControls('prod', resData.count, resData.current_page, resData.total_pages);
        } catch (err) {
            tbody.innerHTML = `<tr><td colspan="7" class="empty-state" style="color: var(--accent-rose);">Failed to load products</td></tr>`;
        }
    }

    window.openCreateProductModal = function () {
        document.getElementById('productFormId').value = '';
        document.getElementById('productFormName').value = '';
        document.getElementById('productFormUnit').value = 'Nos';
        document.getElementById('productFormRate').value = '0.00';
        document.getElementById('productFormBalance').value = '0.000';
        document.getElementById('productModalTitle').innerText = 'Add New Product';
        const submitBtn = document.querySelector('#productForm button[type="submit"]');
        if (submitBtn) submitBtn.innerHTML = `<i class="fa-solid fa-floppy-disk"></i> Save Product`;
        openModal('productModal');
    };

    window.openEditProductModal = async function (id) {
        try {
            const res = await fetch(`/products/${id}/`);
            const resData = await res.json();
            const p = resData.data;
            if (!p) return;

            document.getElementById('productFormId').value = p.id;
            document.getElementById('productFormName').value = p.name;
            document.getElementById('productFormUnit').value = p.base_unit || 'Nos';
            document.getElementById('productFormRate').value = p.standard_rate || 0;
            document.getElementById('productFormBalance').value = p.opening_balance || 0;
            document.getElementById('productModalTitle').innerText = `Edit Product (#${p.id})`;
            const submitBtn = document.querySelector('#productForm button[type="submit"]');
            if (submitBtn) submitBtn.innerHTML = `<i class="fa-solid fa-pen-to-square"></i> Update Product`;
            openModal('productModal');
        } catch (err) {
            showToast('Failed to fetch product details for editing', 'error');
        }
    };


    window.handleSaveProduct = async function (e) {
        e.preventDefault();
        const id = document.getElementById('productFormId').value;
        const name = document.getElementById('productFormName').value;
        const base_unit = document.getElementById('productFormUnit').value;
        const standard_rate = parseFloat(document.getElementById('productFormRate').value || 0);
        const opening_balance = parseFloat(document.getElementById('productFormBalance').value || 0);

        const payload = { name, base_unit, standard_rate, opening_balance };
        const isEdit = Boolean(id);
        const url = isEdit ? `/products/${id}/` : '/products/';
        const method = isEdit ? 'PUT' : 'POST';

        try {
            const res = await fetch(url, {
                method,
                headers: getFetchHeaders(),
                body: JSON.stringify(payload)
            });
            const data = await res.json();
            if (res.ok) {
                showToast(isEdit ? 'Product updated successfully!' : 'Product created successfully!', 'success');
                closeModal('productModal');
                state.productListCache = [];
                loadProducts(state.products.page);
                loadOrders(state.orders.page);
                loadDashboardSummary();
            } else {
                const errDetail = data.message || (typeof data === 'object' ? JSON.stringify(data) : 'Error saving product');
                showToast(errDetail, 'error');
            }

        } catch (err) {
            showToast('Network error saving product', 'error');
        }
    };

    window.openProductDetailModal = async function (id, pushUrl = true) {
        if (pushUrl && window.location.pathname !== `/product/${id}/`) {
            history.pushState({ type: 'product', id }, '', `/product/${id}/`);
        }
        openModal('productDetailModal');

        const container = document.getElementById('productDetailBody');
        container.innerHTML = `<div class="empty-state"><div class="spinner"></div> Loading product info...</div>`;

        try {
            const res = await fetch(`/products/${id}/`);
            const resData = await res.json();
            const p = resData.data;

            container.innerHTML = `
                <div style="display: flex; flex-direction: column; gap: 14px;">
                    <div style="font-size: 20px; font-weight: 700; color: #ffffff;">${escapeHtml(p.name)}</div>
                    <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 12px; font-size: 14px;">
                        <div><span style="color: var(--text-muted);">Base Unit:</span> <strong>${escapeHtml(p.base_unit || 'Nos')}</strong></div>
                        <div><span style="color: var(--text-muted);">Standard Rate:</span> <strong style="color: var(--accent-emerald);">₹${parseFloat(p.standard_rate || 0).toFixed(2)}</strong></div>
                    </div>
                    <div><span style="color: var(--text-muted);">Opening Stock:</span> <strong>${parseFloat(p.opening_balance || 0).toFixed(3)} ${p.base_unit || ''}</strong></div>
                    <div style="font-size: 13px;">
                        <span style="color: var(--text-muted);">Tally GUID:</span><br>
                        <span class="guid-code" onclick="copyToClipboard('${p.tally_guid}')" style="margin-top: 4px;"><i class="fa-regular fa-copy"></i> ${p.tally_guid}</span>
                    </div>
                    <div style="font-size: 12px; color: var(--text-dim); border-top: 1px solid var(--border-color); padding-top: 10px; margin-top: 8px;">
                        Created: ${new Date(p.created_at).toLocaleString()} | Updated: ${new Date(p.updated_at).toLocaleString()}
                    </div>
                </div>
            `;
        } catch (err) {
            container.innerHTML = `<div class="empty-state" style="color: var(--accent-rose);">Failed to load product detail</div>`;
        }
    };

    window.confirmDeleteProduct = function (id, name) {
        state.deleteTarget = { type: 'product', id, name };
        document.getElementById('deleteConfirmText').innerText = `Are you sure you want to delete product "${name}" (#${id})?`;
        openModal('deleteConfirmModal');
    };

    // -------------------------------------------------------------
    // SALES ORDERS CRUD
    // -------------------------------------------------------------
    async function loadOrders(page = 1) {
        state.orders.page = page;
        const query = state.orders.search;
        const tbody = document.getElementById('ordersTableBody');
        tbody.innerHTML = `<tr><td colspan="7" class="empty-state"><div class="spinner"></div> Loading sales orders...</td></tr>`;

        try {
            const url = `/orders/?page=${page}${query ? '&search=' + encodeURIComponent(query) : ''}`;
            const res = await fetch(url);
            const resData = await res.json();

            if (!resData.data || resData.data.length === 0) {
                tbody.innerHTML = `<tr><td colspan="7" class="empty-state"><i class="fa-solid fa-file-invoice"></i><br>No sales order records found</td></tr>`;
                updatePaginationControls('order', 0, 1, 1);
                return;
            }

            tbody.innerHTML = resData.data.map(o => `
                <tr>
                    <td><strong style="color: var(--accent-cyan);">${escapeHtml(o.voucher_number)}</strong></td>
                    <td>${o.voucher_date || 'N/A'}</td>
                    <td><div style="font-weight: 600;">${escapeHtml(o.customer_name_raw || (o.customer ? o.customer.name : 'Unknown'))}</div></td>
                    <td style="font-family: monospace; font-weight: 700; color: var(--accent-emerald);">₹${parseFloat(o.total_amount || 0).toLocaleString('en-IN', { minimumFractionDigits: 2 })}</td>
                    <td style="font-size: 13px; color: var(--text-muted); max-width: 180px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">${escapeHtml(o.narration || '-')}</td>
                    <td><span class="badge" style="background: rgba(255,255,255,0.06);">${(o.items || []).length} items</span></td>
                    <td>
                        <div class="action-btns">
                            <button class="btn-secondary" style="padding: 4px 8px;" onclick="viewOrderDetails('${o.id}')" title="View Items"><i class="fa-solid fa-eye"></i></button>
                            <button class="btn-secondary" style="padding: 4px 8px; color: var(--accent-cyan);" onclick="openEditSalesOrderModal('${o.id}')" title="Edit Order"><i class="fa-solid fa-pen-to-square"></i></button>
                            <button class="btn-danger" style="padding: 4px 8px;" onclick="confirmDeleteSalesOrder('${o.id}', '${escapeHtml(o.voucher_number)}')" title="Delete Order"><i class="fa-solid fa-trash"></i></button>
                        </div>
                    </td>
                </tr>
            `).join('');

            state.orders.totalPages = resData.total_pages || 1;
            updatePaginationControls('order', resData.count, resData.current_page, resData.total_pages);
        } catch (err) {
            tbody.innerHTML = `<tr><td colspan="7" class="empty-state" style="color: var(--accent-rose);">Failed to load sales orders</td></tr>`;
        }
    }

    async function populateCustomerSelect(selectEl, selectedId = null) {
        selectEl.innerHTML = `<option value="">Select Customer...</option>`;
        try {
            let customers = state.customerListCache;
            if (!customers || customers.length === 0) {
                const res = await fetch('/customers/?rows_per_page=200');
                const data = await res.json();
                customers = data.data || [];
            }
            customers.forEach(c => {
                const opt = document.createElement('option');
                opt.value = c.id;
                opt.text = c.name;
                opt.setAttribute('data-name', c.name);
                if (selectedId && String(selectedId) === String(c.id)) {
                    opt.selected = true;
                }
                selectEl.appendChild(opt);
            });
        } catch (err) {
            console.error('Failed populating customers', err);
        }
    }

    window.openCreateSalesOrderModal = async function () {
        document.getElementById('orderFormId').value = '';

        let nextVoucher = '1';
        try {
            const res = await fetch('/orders/next-voucher-number/');
            if (res.ok) {
                const resData = await res.json();
                nextVoucher = resData.next_voucher_number || '1';
            }
        } catch (e) {
            console.error('Error fetching next voucher number', e);
        }
        document.getElementById('orderFormVoucherNum').value = nextVoucher;
        document.getElementById('orderFormDate').value = new Date().toISOString().split('T')[0];
        document.getElementById('orderFormNarration').value = '';
        document.getElementById('orderModalTitle').innerText = 'Create Sales Order';
        const submitBtn = document.querySelector('#salesOrderForm button[type="submit"]');
        if (submitBtn) submitBtn.innerHTML = `<i class="fa-solid fa-floppy-disk"></i> Save Sales Order`;


        const customerSelect = document.getElementById('orderFormCustomerSelect');
        await populateCustomerSelect(customerSelect);

        const itemsBody = document.getElementById('orderFormItemsTableBody');
        itemsBody.innerHTML = '';
        addOrderFormLineItem();

        openModal('salesOrderModal');
    };

    window.openEditSalesOrderModal = async function (id) {
        try {
            const res = await fetch(`/orders/${id}/`);
            const resData = await res.json();
            const order = resData.data;
            if (!order) return;

            document.getElementById('orderFormId').value = order.id;
            document.getElementById('orderFormVoucherNum').value = order.voucher_number;
            document.getElementById('orderFormDate').value = order.voucher_date || '';
            document.getElementById('orderFormNarration').value = order.narration || '';
            document.getElementById('orderModalTitle').innerText = `Edit Sales Order (${order.voucher_number})`;
            const submitBtn = document.querySelector('#salesOrderForm button[type="submit"]');
            if (submitBtn) submitBtn.innerHTML = `<i class="fa-solid fa-pen-to-square"></i> Update Sales Order`;

            const customerSelect = document.getElementById('orderFormCustomerSelect');
            await populateCustomerSelect(customerSelect, order.customer ? order.customer.id : null);

            const itemsBody = document.getElementById('orderFormItemsTableBody');
            itemsBody.innerHTML = '';

            const items = order.items || [];
            if (items.length > 0) {
                items.forEach(item => addOrderFormLineItem(item));
            } else {
                addOrderFormLineItem();
            }

            openModal('salesOrderModal');
        } catch (err) {
            showToast('Failed to fetch sales order details for editing', 'error');
        }
    };


    window.addOrderFormLineItem = async function (itemData = null) {
        const tbody = document.getElementById('orderFormItemsTableBody');
        const rowId = `itemRow_${Date.now()}_${Math.random().toString(36).substr(2, 4)}`;

        const tr = document.createElement('tr');
        tr.id = rowId;
        tr.className = 'order-line-row';

        tr.innerHTML = `
            <td>
                <select class="form-control prod-select" onchange="handleLineItemProductChange(this)" required>
                    <option value="">Select Product...</option>
                </select>
            </td>
            <td><input type="number" step="0.001" class="form-control qty-input" value="${itemData ? itemData.quantity : 1}" oninput="recalculateLineItemRow(this)" required></td>
            <td><input type="number" step="0.01" class="form-control rate-input" value="${itemData ? itemData.rate : 0}" oninput="recalculateLineItemRow(this)" required></td>
            <td><strong class="line-amount" style="color: var(--accent-emerald);">₹0.00</strong></td>
            <td><button type="button" class="btn-danger" style="padding: 4px 8px;" onclick="this.closest('tr').remove(); recalculateOrderTotal();"><i class="fa-solid fa-xmark"></i></button></td>
        `;

        tbody.appendChild(tr);

        // Populate Products Select
        const prodSelect = tr.querySelector('.prod-select');
        let products = state.productListCache;
        if (!products || products.length === 0) {
            const res = await fetch('/products/?rows_per_page=200');
            const data = await res.json();
            products = data.data || [];
        }

        products.forEach(p => {
            const opt = document.createElement('option');
            opt.value = p.id;
            opt.text = `${p.name} (Rate: ₹${p.standard_rate})`;
            opt.setAttribute('data-name', p.name);
            opt.setAttribute('data-rate', p.standard_rate || 0);
            if (itemData && itemData.product && String(itemData.product.id || itemData.product) === String(p.id)) {
                opt.selected = true;
            }
            prodSelect.appendChild(opt);
        });

        recalculateLineItemRow(tr.querySelector('.qty-input'));
    };

    window.handleLineItemProductChange = function (selectEl) {
        const row = selectEl.closest('tr');
        const selectedOpt = selectEl.options[selectEl.selectedIndex];
        if (selectedOpt && selectedOpt.value) {
            const defaultRate = parseFloat(selectedOpt.getAttribute('data-rate') || 0);
            row.querySelector('.rate-input').value = defaultRate;
        }
        recalculateLineItemRow(selectEl);
    };

    window.recalculateLineItemRow = function (el) {
        const row = el.closest('tr');
        const qty = parseFloat(row.querySelector('.qty-input').value || 0);
        const rate = parseFloat(row.querySelector('.rate-input').value || 0);
        const amount = qty * rate;
        row.querySelector('.line-amount').innerText = `₹${amount.toFixed(2)}`;
        recalculateOrderTotal();
    };

    window.recalculateOrderTotal = function () {
        const rows = document.querySelectorAll('.order-line-row');
        let total = 0;
        rows.forEach(r => {
            const qty = parseFloat(r.querySelector('.qty-input').value || 0);
            const rate = parseFloat(r.querySelector('.rate-input').value || 0);
            total += (qty * rate);
        });
        document.getElementById('orderFormTotalDisplay').innerText = `₹${total.toLocaleString('en-IN', { minimumFractionDigits: 2 })}`;
    };

    window.handleSaveSalesOrder = async function (e) {
        e.preventDefault();
        const id = document.getElementById('orderFormId').value;
        const voucher_number = document.getElementById('orderFormVoucherNum').value;
        const voucher_date = document.getElementById('orderFormDate').value;
        const customerSelect = document.getElementById('orderFormCustomerSelect');
        const customerId = customerSelect.value;
        const customerNameRaw = customerSelect.options[customerSelect.selectedIndex]?.getAttribute('data-name') || '';
        const narration = document.getElementById('orderFormNarration').value;

        // Build Line Items
        const rows = document.querySelectorAll('.order-line-row');
        const items = [];
        let grandTotal = 0;

        rows.forEach(r => {
            const pSelect = r.querySelector('.prod-select');
            const productId = pSelect.value;
            const productNameRaw = pSelect.options[pSelect.selectedIndex]?.getAttribute('data-name') || '';
            const quantity = parseFloat(r.querySelector('.qty-input').value || 0);
            const rate = parseFloat(r.querySelector('.rate-input').value || 0);
            const amount = quantity * rate;
            grandTotal += amount;

            if (productId) {
                items.push({
                    product: parseInt(productId),
                    product_name_raw: productNameRaw,
                    quantity,
                    rate,
                    amount
                });
            }
        });

        const payload = {
            voucher_number,
            voucher_type: 'Sales Order',
            voucher_date: voucher_date || null,
            customer: customerId ? parseInt(customerId) : null,
            customer_name_raw: customerNameRaw,
            total_amount: grandTotal,
            narration,
            items
        };

        const isEdit = Boolean(id);
        const url = isEdit ? `/orders/${id}/` : '/orders/';
        const method = isEdit ? 'PUT' : 'POST';

        try {
            const res = await fetch(url, {
                method,
                headers: getFetchHeaders(),
                body: JSON.stringify(payload)
            });
            const data = await res.json();
            if (res.ok) {
                showToast(isEdit ? 'Sales Order updated successfully!' : 'Sales Order created successfully!', 'success');
                closeModal('salesOrderModal');
                loadOrders(state.orders.page);
                loadProducts(state.products.page);
                loadCustomers(state.customers.page);
                loadDashboardSummary();
            } else {
                const errDetail = data.message || (typeof data === 'object' ? JSON.stringify(data) : 'Error saving sales order');
                showToast(errDetail, 'error');
            }

        } catch (err) {
            showToast('Network error saving sales order', 'error');
        }
    };

    window.confirmDeleteSalesOrder = function (id, voucherNum) {
        state.deleteTarget = { type: 'order', id, name: voucherNum };
        document.getElementById('deleteConfirmText').innerText = `Are you sure you want to delete Sales Order "${voucherNum}" (#${id})?`;
        openModal('deleteConfirmModal');
    };

    // -------------------------------------------------------------
    // SYNC LOGS & DELETE CONFIRMATION
    // -------------------------------------------------------------
    async function loadSyncLogs(page = 1) {
        state.logs.page = page;
        const tbody = document.getElementById('syncLogsTableBody');
        tbody.innerHTML = `<tr><td colspan="8" class="empty-state"><div class="spinner"></div> Loading sync logs...</td></tr>`;

        try {
            const url = `/sync-logs/?page=${page}`;
            const res = await fetch(url);
            const resData = await res.json();

            if (!resData.data || resData.data.length === 0) {
                tbody.innerHTML = `<tr><td colspan="8" class="empty-state"><i class="fa-solid fa-clock-rotate-left"></i><br>No sync logs recorded yet</td></tr>`;
                updatePaginationControls('log', 0, 1, 1);
                return;
            }

            tbody.innerHTML = resData.data.map(l => `
                <tr>
                    <td><strong>#${l.id}</strong></td>
                    <td><span class="badge" style="background: rgba(99,102,241,0.15); color: var(--primary);">${escapeHtml(l.sync_type)}</span></td>
                    <td><span class="badge badge-${(l.status || '').toLowerCase()}">${escapeHtml(l.status)}</span></td>
                    <td>${l.customers_synced || 0}</td>
                    <td>${l.products_synced || 0}</td>
                    <td>${l.orders_synced || 0}</td>
                    <td style="font-size: 12px; color: var(--text-muted);">${new Date(l.created_at).toLocaleString()}</td>
                    <td>
                        <button class="btn-danger" style="padding: 4px 8px;" onclick="confirmDeleteLog('${l.id}')" title="Delete Log"><i class="fa-solid fa-trash"></i></button>
                    </td>
                </tr>
            `).join('');

            state.logs.totalPages = resData.total_pages || 1;
            updatePaginationControls('log', resData.count, resData.current_page, resData.total_pages);
        } catch (err) {
            tbody.innerHTML = `<tr><td colspan="8" class="empty-state" style="color: var(--accent-rose);">Failed to load sync logs</td></tr>`;
        }
    }

    window.confirmDeleteLog = function (id) {
        state.deleteTarget = { type: 'log', id, name: `#${id}` };
        document.getElementById('deleteConfirmText').innerText = `Are you sure you want to delete Sync Log entry #${id}?`;
        openModal('deleteConfirmModal');
    };

    // Generic Confirm Delete Action Handler
    const confirmDeleteBtn = document.getElementById('confirmDeleteBtn');
    if (confirmDeleteBtn) {
        confirmDeleteBtn.addEventListener('click', async () => {
            if (!state.deleteTarget) return;
            const { type, id } = state.deleteTarget;
            let url = '';
            if (type === 'customer') url = `/customers/${id}/`;
            if (type === 'product') url = `/products/${id}/`;
            if (type === 'order') url = `/orders/${id}/`;
            if (type === 'log') url = `/sync-logs/${id}/`;

            try {
                const res = await fetch(url, {
                    method: 'DELETE',
                    headers: getFetchHeaders()
                });
                if (res.ok) {
                    showToast(`Record #${id} deleted successfully.`, 'success');
                    closeModal('deleteConfirmModal');
                    state.deleteTarget = null;

                    if (type === 'customer') loadCustomers(state.customers.page);
                    if (type === 'product') loadProducts(state.products.page);
                    if (type === 'order') loadOrders(state.orders.page);
                    if (type === 'log') loadSyncLogs(state.logs.page);
                    loadDashboardSummary();
                } else {
                    showToast(`Failed to delete record #${id}`, 'error');
                }
            } catch (err) {
                showToast(`Network error deleting record #${id}`, 'error');
            }
        });
    }

    // Modal Helpers
    window.openModal = function (id) {
        const el = document.getElementById(id);
        if (el) el.classList.add('active');
    };

    window.closeModal = function (id) {
        const el = document.getElementById(id);
        if (el) el.classList.remove('active');

        const currentPath = window.location.pathname.toLowerCase();
        if (currentPath.match(/^\/(product|customer|order)\/\d+\/?$/)) {
            if (currentPath.includes('product')) history.pushState({}, '', '/product');
            if (currentPath.includes('customer')) history.pushState({}, '', '/customer');
            if (currentPath.includes('order')) history.pushState({}, '', '/order');
        }
    };


    // Render Overview Recent Logs Feed
    function renderRecentLogs(logs) {
        const container = document.getElementById('recentActivityFeed');
        if (!container) return;

        if (!logs || logs.length === 0) {
            container.innerHTML = `<div class="empty-state">No recent sync operations</div>`;
            return;
        }

        container.innerHTML = logs.map(log => `
            <div style="display: flex; align-items: center; justify-content: space-between; padding: 12px 0; border-bottom: 1px solid var(--border-color);">
                <div style="display: flex; align-items: center; gap: 12px;">
                    <div style="width: 36px; height: 36px; border-radius: 8px; background: rgba(255,255,255,0.05); display: flex; align-items: center; justify-content: center; font-size: 16px; color: ${log.status === 'SUCCESS' ? 'var(--accent-emerald)' : 'var(--accent-rose)'}">
                        <i class="${log.status === 'SUCCESS' ? 'fa-solid fa-check-circle' : 'fa-solid fa-triangle-exclamation'}"></i>
                    </div>
                    <div>
                        <div style="font-size: 14px; font-weight: 600;">Sync (${escapeHtml(log.sync_type)})</div>
                        <div style="font-size: 12px; color: var(--text-dim);">${new Date(log.created_at).toLocaleString()}</div>
                    </div>
                </div>
                <div style="text-align: right;">
                    <span class="badge badge-${log.status.toLowerCase()}">${log.status}</span>
                    <div style="font-size: 11px; color: var(--text-muted); margin-top: 4px;">Cust: ${log.customers_synced} | Prod: ${log.products_synced} | SO: ${log.orders_synced}</div>
                </div>
            </div>
        `).join('');
    }

    // Manual Sync Trigger Button logic
    function initSyncTrigger() {
        const syncBtn = document.getElementById('triggerSyncBtn');
        if (!syncBtn) return;

        syncBtn.addEventListener('click', async () => {
            const btnText = syncBtn.querySelector('.btn-text');
            const icon = syncBtn.querySelector('i');

            syncBtn.disabled = true;
            if (btnText) btnText.innerText = 'Syncing Tally...';
            if (icon) icon.className = 'spinner';

            showToast('Initiating Tally to PostgreSQL Data Sync...', 'info');

            try {
                const res = await fetch('/sync/', {
                    method: 'POST',
                    headers: getFetchHeaders(),
                    body: JSON.stringify({ full_sync: true, async: false })
                });

                const data = await res.json();

                if (res.ok) {
                    showToast(data.message || 'Tally Sync Completed Successfully!', 'success');
                    loadDashboardSummary();
                    loadCustomers(1);
                    loadProducts(1);
                    loadOrders(1);
                    loadSyncLogs(1);
                } else {
                    showToast(data.error || data.message || 'Sync failed. Please verify Tally server connection.', 'error');
                }
            } catch (err) {
                showToast('Error connecting to Tally server. Ensure Tally ERP/Prime is running with ODBC enabled.', 'error');
            } finally {
                syncBtn.disabled = false;
                if (btnText) btnText.innerText = 'Trigger Tally Sync';
                if (icon) icon.className = 'fa-solid fa-rotate';
            }
        });
    }

    // Search Box Listener Utilities
    const setupSearch = (inputId, callback, typeKey) => {
        const el = document.getElementById(inputId);
        if (!el) return;
        let timeout = null;
        el.addEventListener('input', (e) => {
            clearTimeout(timeout);
            timeout = setTimeout(() => {
                state[typeKey].search = e.target.value;
                callback(1);
            }, 300);
        });
    };

    setupSearch('custSearchInput', loadCustomers, 'customers');
    setupSearch('prodSearchInput', loadProducts, 'products');
    setupSearch('orderSearchInput', loadOrders, 'orders');

    // Pagination Controls Helper
    function updatePaginationControls(prefix, totalCount, currentPage, totalPages) {
        const infoEl = document.getElementById(`${prefix}PageInfo`);
        const prevBtn = document.getElementById(`${prefix}PrevBtn`);
        const nextBtn = document.getElementById(`${prefix}NextBtn`);

        if (infoEl) {
            infoEl.innerText = `Page ${currentPage} of ${totalPages || 1} (${totalCount || 0} total records)`;
        }

        if (prevBtn) {
            prevBtn.disabled = currentPage <= 1;
            prevBtn.onclick = () => {
                if (prefix === 'cust') loadCustomers(currentPage - 1);
                if (prefix === 'prod') loadProducts(currentPage - 1);
                if (prefix === 'order') loadOrders(currentPage - 1);
                if (prefix === 'log') loadSyncLogs(currentPage - 1);
            };
        }

        if (nextBtn) {
            nextBtn.disabled = currentPage >= totalPages;
            nextBtn.onclick = () => {
                if (prefix === 'cust') loadCustomers(currentPage + 1);
                if (prefix === 'prod') loadProducts(currentPage + 1);
                if (prefix === 'order') loadOrders(currentPage + 1);
                if (prefix === 'log') loadSyncLogs(currentPage + 1);
            };
        }
    }

    // View Order Details Modal
    window.viewOrderDetails = async function (orderId, pushUrl = true) {
        if (pushUrl && window.location.pathname !== `/order/${orderId}/`) {
            history.pushState({ type: 'order', id: orderId }, '', `/order/${orderId}/`);
        }
        openModal('orderDetailsModal');

        const modalContent = document.getElementById('modalOrderItemsBody');
        modalContent.innerHTML = `<div class="empty-state"><div class="spinner"></div> Fetching order details...</div>`;

        try {
            const res = await fetch(`/orders/${orderId}/`);
            const resData = await res.json();
            const order = resData.data;

            if (!order) {
                modalContent.innerHTML = `<div class="empty-state" style="color: var(--accent-rose);">Order details not found</div>`;
                return;
            }

            document.getElementById('modalOrderVoucher').innerText = order.voucher_number;
            document.getElementById('modalOrderCustomer').innerText = order.customer_name_raw || (order.customer ? order.customer.name : 'Unknown Customer');
            document.getElementById('modalOrderTotal').innerText = `₹${parseFloat(order.total_amount || 0).toLocaleString('en-IN', { minimumFractionDigits: 2 })}`;

            const items = order.items || [];
            if (items.length === 0) {
                modalContent.innerHTML = `<div class="empty-state">No line items in this sales order</div>`;
                return;
            }

            modalContent.innerHTML = `
                <table class="custom-table">
                    <thead>
                        <tr>
                            <th>Item Name</th>
                            <th>Qty</th>
                            <th>Rate (₹)</th>
                            <th>Amount (₹)</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${items.map(item => `
                            <tr>
                                <td><strong>${escapeHtml(item.product_name_raw || (item.product ? item.product.name : 'Item'))}</strong></td>
                                <td>${parseFloat(item.quantity || 0).toFixed(2)}</td>
                                <td>₹${parseFloat(item.rate || 0).toFixed(2)}</td>
                                <td><strong style="color: var(--accent-emerald);">₹${parseFloat(item.amount || 0).toFixed(2)}</strong></td>
                            </tr>
                        `).join('')}
                    </tbody>
                </table>
            `;
        } catch (err) {
            modalContent.innerHTML = `<div class="empty-state" style="color: var(--accent-rose);">Failed to load order details</div>`;
        }
    };

    // Copy to Clipboard Utility
    window.copyToClipboard = function (text) {
        navigator.clipboard.writeText(text);
        showToast('Tally GUID copied to clipboard!', 'info');
    };

    // Toast Notification System
    window.showToast = function (msg, type = 'info') {
        const container = document.getElementById('toastContainer');
        if (!container) return;

        const toast = document.createElement('div');
        toast.className = `toast ${type}`;

        let iconClass = 'fa-solid fa-circle-info';
        if (type === 'success') iconClass = 'fa-solid fa-circle-check';
        if (type === 'error') iconClass = 'fa-solid fa-circle-xmark';

        toast.innerHTML = `<i class="${iconClass}"></i> <span>${escapeHtml(msg)}</span>`;
        container.appendChild(toast);

        setTimeout(() => {
            toast.style.opacity = '0';
            toast.style.transform = 'translateX(100%)';
            setTimeout(() => toast.remove(), 300);
        }, 4000);
    };

    // Escape HTML Helper
    function escapeHtml(str) {
        if (!str) return '';
        return String(str)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#039;');
    }
});
