/**
-> Gestionara - invoicing.ts
-> Invoicing labels, totals and documents
-> Copyright (c) Voxeling. All rights reserved.
**/

import type { InvoiceLine, InvoiceStatus, InvoiceUnit, VatRate } from './repositories/InvoicingRepository';

export const INVOICE_STATUS_LABELS: Record<InvoiceStatus, string> = {
    draft: 'Brouillon',
    issued: 'Émise',
    paid: 'Payée',
    canceled: 'Annulée',
};

export const VAT_RATES: VatRate[] = ['20', '10', '5.5', '2.1', '0'];

export const UNITS: { value: InvoiceUnit; label: string }[] = [
    { value: '', label: '—' },
    { value: 'unité', label: 'unité' },
    { value: 'heure', label: 'heure' },
    { value: 'jour', label: 'jour' },
    { value: 'nuit', label: 'nuit' },
    { value: 'forfait', label: 'forfait' },
];

export function emptyLine(vatRate: VatRate = '20'): InvoiceLine {
    return { title: '', description: '', quantity: '1', unit: '', unit_price: '0', vat_rate: vatRate };
}

export function formatMoney(value: string | number | null, locale: string): string {
    const amount = typeof value === 'string' ? Number(value) : value ?? 0;
    return amount.toLocaleString(locale, { style: 'currency', currency: 'EUR' });
}

export function formatDate(value: string | null, locale: string): string {
    return value ? new Date(value).toLocaleDateString(locale) : '—';
}

// Totals computed like the server: rounded to the cent per line
function cents(value: number): number {
    return Math.round(value * 100) / 100;
}

export function lineTotals(lines: InvoiceLine[]): { total_ht: number; total_vat: number; total_ttc: number } {
    let totalHt = 0;
    let totalVat = 0;
    for (const line of lines) {
        const ht = cents((Number(line.quantity) || 0) * (Number(line.unit_price) || 0));
        totalHt += ht;
        totalVat += cents(ht * Number(line.vat_rate) / 100);
    }
    return { total_ht: cents(totalHt), total_vat: cents(totalVat), total_ttc: cents(totalHt + totalVat) };
}

// The tab opens right away so the browser doesn't block it
export async function openDocument(load: () => Promise<{ url: string }>): Promise<void> {
    const tab = window.open('', '_blank');
    try {
        const { url } = await load();
        if (tab) {
            tab.opener = null;
            tab.location.href = url;
        } else {
            window.location.href = url;
        }
    } catch (error) {
        tab?.close();
        throw error;
    }
}
