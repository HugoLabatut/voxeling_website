/**
-> Gestionara - InvoicingCard.tsx
-> Dashboard card: invoices to follow up
-> Copyright (c) Voxeling. All rights reserved.
**/

import '../pages/Invoicing.css';
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import InvoicingRepository, { type InvoicingDashboard } from '../core/repositories/InvoicingRepository';
import { formatMoney } from '../core/invoicing';
import { useTranslation } from '../core/i18n';

export default function InvoicingCard() {
    const { t, locale } = useTranslation();
    const [summary, setSummary] = useState<InvoicingDashboard | null>(null);

    useEffect(() => {
        new InvoicingRepository().getDashboard().then(setSummary).catch(() => setSummary(null));
    }, []);

    if (!summary) {
        return <p className="dashboard-empty">{t('Chargement...')}</p>;
    }

    return (
        <ul className="shortcut-list invoicing-card">
            <li>{t('{count} facture(s) à encaisser, {total}', { count: summary.unpaid, total: formatMoney(summary.unpaid_total, locale) })}</li>
            {summary.overdue > 0 && <li className="invoicing-problem">{t('{count} facture(s) en retard de paiement', { count: summary.overdue })}</li>}
            {summary.problems > 0 && <li className="invoicing-problem">{t('{count} facture(s) refusée(s) ou en litige', { count: summary.problems })}</li>}
            {summary.errors > 0 && <li className="invoicing-problem">{t('{count} facture(s) en erreur de transmission', { count: summary.errors })}</li>}
            {summary.drafts > 0 && <li>{t('{count} brouillon(s) à émettre', { count: summary.drafts })}</li>}
            {summary.received_to_pay > 0 && <li>{t('{count} facture(s) fournisseur à traiter', { count: summary.received_to_pay })}</li>}
            <li><Link to="/invoicing">{t('Voir les factures')}</Link></li>
        </ul>
    );
}
