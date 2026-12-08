import { apiFetch } from '../api';

export type InvoiceStatus = 'draft' | 'issued' | 'paid' | 'canceled';
export type InvoiceKind = 'invoice' | 'credit_note';
export type VatRate = '0' | '2.1' | '5.5' | '10' | '20';
export type InvoiceUnit = '' | 'unité' | 'heure' | 'jour' | 'nuit' | 'forfait';

export type ConnectorInfo = {
    name: string;
    label: string;
    // Identifiants de l'application Voxeling présents sur le serveur
    configured: boolean;
    connected: boolean;
    account_name: string;
    connected_at: string | null;
    last_error: string;
}

export type InvoicingSettings = {
    connector: string;
    iban: string;
    vat_exempt: boolean;
    default_due_days: number;
    terms: string;
    connectors: ConnectorInfo[];
    encryption_ready: boolean;
}

export type InvoicingSettingsUpdate = Partial<Pick<InvoicingSettings, 'connector' | 'iban' | 'vat_exempt' | 'default_due_days' | 'terms'>>

export type CustomerKind = 'company' | 'individual';

export type Customer = {
    id: number;
    kind: CustomerKind;
    display_name: string;
    name: string;
    first_name: string;
    last_name: string;
    email: string;
    siren: string;
    vat_number: string;
    street_address: string;
    zip_code: string;
    city: string;
    country_code: string;
    invoice_count: number;
    created_at: string;
}

export type CustomerData = Omit<Customer, 'id' | 'display_name' | 'invoice_count' | 'created_at'>

export type InvoiceLine = {
    title: string;
    description: string;
    quantity: string;
    unit: InvoiceUnit;
    unit_price: string;
    vat_rate: VatRate;
    total_ht?: string;
}

export type LifecycleEvent = {
    code: number;
    label: string;
    date: string;
    reason: string;
    problem: boolean;
}

export type Totals = {
    total_ht: string;
    total_vat: string;
    total_ttc: string;
}

export type InvoiceSummary = {
    id: number;
    kind: InvoiceKind;
    status: InvoiceStatus;
    customer: number;
    customer_name: string;
    credited_number: string;
    issue_date: string | null;
    due_date: string | null;
    number: string;
    einvoice_sent: boolean;
    last_event: LifecycleEvent | null;
    sync_error: string;
    source_module: string;
    totals: Totals;
    created_at: string;
}

export type Invoice = InvoiceSummary & {
    credited_invoice: number | null;
    reason: string;
    connector: string;
    public_url: string;
    has_document: boolean;
    events: LifecycleEvent[];
    synced_at: string | null;
    source_ref: string;
    lines: InvoiceLine[];
    issued_at: string | null;
    paid_at: string | null;
}

export type InvoiceData = {
    customer: number;
    issue_date: string | null;
    due_date: string | null;
    reason?: string;
    lines: InvoiceLine[];
}

export type InvoiceAction = 'issue' | 'refresh' | 'paid' | 'cancel' | 'credit-note';

export type ReceivedInvoice = {
    id: number;
    supplier_name: string;
    supplier_vat_number: string;
    number: string;
    total_amount: string | null;
    currency: string;
    issue_date: string | null;
    due_date: string | null;
    status: string;
    is_einvoice: boolean;
    attachment_id: string;
    fetched_at: string;
}

export type InvoicingDashboard = {
    drafts: number;
    unpaid: number;
    unpaid_total: string;
    overdue: number;
    problems: number;
    errors: number;
    received_to_pay: number;
}

const BASE = '/api/gestionara/invoicing';

export default class InvoicingRepository
{
    public async getSettings(): Promise<InvoicingSettings> {
        return apiFetch(`${BASE}/settings/`);
    }

    public async updateSettings(data: InvoicingSettingsUpdate): Promise<InvoicingSettings> {
        return apiFetch(`${BASE}/settings/`, { method: 'PATCH', body: JSON.stringify(data) });
    }

    // Adresse de la plateforme où l'administrateur autorise Gestionara
    public async startConnection(connector: string): Promise<{ url: string }> {
        return apiFetch(`${BASE}/connectors/${connector}/`, { method: 'POST' });
    }

    public async disconnect(connector: string): Promise<void> {
        return apiFetch(`${BASE}/connectors/${connector}/`, { method: 'DELETE' });
    }

    public async getCustomers(search = ''): Promise<Customer[]> {
        return apiFetch(`${BASE}/customers/${search ? `?search=${encodeURIComponent(search)}` : ''}`);
    }

    public async createCustomer(data: CustomerData): Promise<Customer> {
        return apiFetch(`${BASE}/customers/`, { method: 'POST', body: JSON.stringify(data) });
    }

    public async updateCustomer(id: number, data: Partial<CustomerData>): Promise<Customer> {
        return apiFetch(`${BASE}/customers/${id}/`, { method: 'PATCH', body: JSON.stringify(data) });
    }

    public async deleteCustomer(id: number): Promise<void> {
        return apiFetch(`${BASE}/customers/${id}/`, { method: 'DELETE' });
    }

    public async getInvoices(status = ''): Promise<InvoiceSummary[]> {
        return apiFetch(`${BASE}/invoices/${status ? `?status=${status}` : ''}`);
    }

    public async getInvoice(id: number): Promise<Invoice> {
        return apiFetch(`${BASE}/invoices/${id}/`);
    }

    public async createInvoice(data: InvoiceData): Promise<Invoice> {
        return apiFetch(`${BASE}/invoices/`, { method: 'POST', body: JSON.stringify(data) });
    }

    public async updateInvoice(id: number, data: Partial<InvoiceData>): Promise<Invoice> {
        return apiFetch(`${BASE}/invoices/${id}/`, { method: 'PATCH', body: JSON.stringify(data) });
    }

    public async deleteInvoice(id: number): Promise<void> {
        return apiFetch(`${BASE}/invoices/${id}/`, { method: 'DELETE' });
    }

    public async invoiceAction(id: number, action: InvoiceAction, data: Record<string, string> = {}): Promise<Invoice> {
        return apiFetch(`${BASE}/invoices/${id}/${action}/`, { method: 'POST', body: JSON.stringify(data) });
    }

    public async getInvoiceDocument(id: number): Promise<{ url: string }> {
        return apiFetch(`${BASE}/invoices/${id}/document/`);
    }

    public async getReceived(sync = false): Promise<ReceivedInvoice[]> {
        return apiFetch(`${BASE}/received/`, sync ? { method: 'POST' } : {});
    }

    public async getReceivedDocument(id: number): Promise<{ url: string }> {
        return apiFetch(`${BASE}/received/${id}/document/`);
    }

    public async getDashboard(): Promise<InvoicingDashboard> {
        return apiFetch(`${BASE}/summary/`);
    }
}
