/**
-> Gestionara - InvoicesPage.tsx
-> Invoices and credit notes list
-> Copyright (c) Voxeling. All rights reserved.
**/

import './Invoicing.css';
import { AlertTriangle, FilePlus, Send } from 'lucide-react';
import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import InvoicingRepository, { type InvoiceStatus, type InvoiceSummary } from '../core/repositories/InvoicingRepository';
import { INVOICE_STATUS_LABELS, formatDate, formatMoney } from '../core/invoicing';
import InvoicingTabs from '../components/InvoicingTabs';
import { useTranslation } from '../core/i18n';

const FILTERS: (InvoiceStatus | '')[] = ['', 'draft', 'issued', 'paid', 'canceled'];

export default function InvoicesPage() {
    const { t, locale } = useTranslation();
    const navigate = useNavigate();
    const [filter, setFilter] = useState<InvoiceStatus | ''>('');
    const [invoices, setInvoices] = useState<InvoiceSummary[] | null>(null);
    const [error, setError] = useState('');

    useEffect(() => {
        new InvoicingRepository()
        .getInvoices(filter)
        .then(setInvoices)
        .catch(() => setError('Impossible de charger les factures.'))
    }, [filter]);

    return (
        <div className="page">
            <h2>{t('Facturation')}</h2>
            <InvoicingTabs />

            <div className="invoicing-toolbar">
                <div className="period-filter" role="group" aria-label={t('Statut')}>
                    {FILTERS.map((status) => (
                        <button key={status || 'all'} type="button" className={status === filter ? 'active' : ''} aria-pressed={status === filter} onClick={() => setFilter(status)}>
                            {status ? t(INVOICE_STATUS_LABELS[status]) : t('Toutes')}
                        </button>
                    ))}
                </div>
                <button type="button" className="btn-prim" onClick={() => navigate('/invoicing/new')}>
                    <FilePlus size={16} aria-hidden="true" /> {t('Nouvelle facture')}
                </button>
            </div>

            {error && <p role="alert" className="page-error">{t(error)}</p>}
            {invoices && invoices.length === 0 && <p>{t("Aucune facture pour l'instant.")}</p>}
            {invoices && invoices.length > 0 && (
                <table className="invoicing-table">
                    <thead>
                        <tr>
                            <th scope="col">{t('Numéro')}</th>
                            <th scope="col">{t('Client')}</th>
                            <th scope="col">{t('Date')}</th>
                            <th scope="col">{t('Échéance')}</th>
                            <th scope="col" className="amount">{t('Total TTC')}</th>
                            <th scope="col">{t('Statut')}</th>
                            <th scope="col">{t('Plateforme')}</th>
                        </tr>
                    </thead>
                    <tbody>
                        {invoices.map((invoice) => (
                            <tr key={invoice.id}>
                                <td>
                                    <Link to={`/invoicing/${invoice.id}`}>
                                        {invoice.kind === 'credit_note' ? t('Avoir') + ' ' : ''}
                                        {invoice.number || t('Brouillon n° {id}', { id: invoice.id })}
                                    </Link>
                                    {invoice.source_module && <small className="invoicing-muted"> · {invoice.source_module}</small>}
                                </td>
                                <td>{invoice.customer_name}</td>
                                <td>{formatDate(invoice.issue_date, locale)}</td>
                                <td>{formatDate(invoice.due_date, locale)}</td>
                                <td className="amount">{formatMoney(invoice.totals.total_ttc, locale)}</td>
                                <td><span className={`invoice-status ${invoice.status}`}>{t(INVOICE_STATUS_LABELS[invoice.status])}</span></td>
                                <td>
                                    {invoice.sync_error && <span className="invoicing-problem" title={invoice.sync_error}><AlertTriangle size={14} aria-hidden="true" /> {t('Erreur')}</span>}
                                    {!invoice.sync_error && invoice.last_event && (
                                        <span className={invoice.last_event.problem ? 'invoicing-problem' : ''}>{t(invoice.last_event.label)}</span>
                                    )}
                                    {!invoice.sync_error && !invoice.last_event && invoice.einvoice_sent && <span><Send size={14} aria-hidden="true" /> {t('Transmise')}</span>}
                                </td>
                            </tr>
                        ))}
                    </tbody>
                </table>
            )}
        </div>
    );
}
