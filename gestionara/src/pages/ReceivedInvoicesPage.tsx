/**
-> Gestionara - ReceivedInvoicesPage.tsx
-> Supplier invoices received by the platform
-> Copyright (c) Voxeling. All rights reserved.
**/

import './Invoicing.css';
import { FileText, RefreshCw } from 'lucide-react';
import { useEffect, useState } from 'react';
import InvoicingRepository, { type ReceivedInvoice } from '../core/repositories/InvoicingRepository';
import { formatDate, formatMoney, openDocument } from '../core/invoicing';
import InvoicingTabs from '../components/InvoicingTabs';
import { useTranslation } from '../core/i18n';

// Statuses as the platform names them
const RECEIVED_STATUS_LABELS: Record<string, string> = {
    to_review: 'À vérifier',
    to_approve: 'À approuver',
    awaiting_payment: 'À payer',
    pending: 'En attente',
    scheduled: 'Paiement programmé',
    paid: 'Payée',
    archived: 'Archivée',
    rejected: 'Refusée',
    discarded: 'Écartée',
};

export default function ReceivedInvoicesPage() {
    const { t, locale } = useTranslation();
    const [received, setReceived] = useState<ReceivedInvoice[] | null>(null);
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState('');

    useEffect(() => {
        new InvoicingRepository()
        .getReceived()
        .then(setReceived)
        .catch(() => setError('Impossible de charger les factures reçues.'))
    }, []);

    async function sync() {
        setBusy(true);
        setError('');
        try {
            setReceived(await new InvoicingRepository().getReceived(true));
        } catch (err) {
            setError(err instanceof Error ? err.message : t('La récupération a échoué.'));
        } finally {
            setBusy(false);
        }
    }

    async function open(item: ReceivedInvoice) {
        setError('');
        try {
            await openDocument(() => new InvoicingRepository().getReceivedDocument(item.id));
        } catch (err) {
            setError(err instanceof Error ? err.message : t("Le document n'a pas pu être ouvert."));
        }
    }

    return (
        <div className="page">
            <h2>{t('Facturation')}</h2>
            <InvoicingTabs />

            <div className="invoicing-toolbar">
                <p>{t("Les factures électroniques de vos fournisseurs arrivent sur votre plateforme : Gestionara les récupère tous les quarts d'heure.")}</p>
                <button type="button" className="btn-prim" disabled={busy} onClick={sync}>
                    <RefreshCw size={16} aria-hidden="true" /> {t('Récupérer maintenant')}
                </button>
            </div>
            {error && <p role="alert" className="page-error">{t(error)}</p>}

            {received && received.length === 0 && <p>{t('Aucune facture reçue.')}</p>}
            {received && received.length > 0 && (
                <table className="invoicing-table">
                    <thead>
                        <tr>
                            <th scope="col">{t('Fournisseur')}</th>
                            <th scope="col">{t('Numéro')}</th>
                            <th scope="col">{t('Date')}</th>
                            <th scope="col">{t('Échéance')}</th>
                            <th scope="col" className="amount">{t('Montant')}</th>
                            <th scope="col">{t('Statut')}</th>
                            <th scope="col"><span className="visually-hidden">{t('Document')}</span></th>
                        </tr>
                    </thead>
                    <tbody>
                        {received.map((item) => (
                            <tr key={item.id}>
                                <td>{item.supplier_name || '—'}</td>
                                <td>{item.number || '—'}</td>
                                <td>{formatDate(item.issue_date, locale)}</td>
                                <td>{formatDate(item.due_date, locale)}</td>
                                <td className="amount">{item.total_amount === null ? '—' : formatMoney(item.total_amount, locale)}</td>
                                <td>{t(RECEIVED_STATUS_LABELS[item.status] ?? item.status)}</td>
                                <td>
                                    {item.attachment_id && (
                                        <button type="button" className="btn-prim" aria-label={t('Voir le PDF de {supplier}', { supplier: item.supplier_name })} onClick={() => open(item)}>
                                            <FileText size={16} aria-hidden="true" />
                                        </button>
                                    )}
                                </td>
                            </tr>
                        ))}
                    </tbody>
                </table>
            )}
        </div>
    );
}
