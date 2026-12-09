/**
-> Gestionara - InvoicingTabs.tsx
-> Navigation between invoicing screens
-> Copyright (c) Voxeling. All rights reserved.
**/

import { NavLink } from 'react-router-dom';
import { useTranslation } from '../core/i18n';

const TABS = [
    { to: '/invoicing', label: 'Factures', end: true },
    { to: '/invoicing/customers', label: 'Clients', end: false },
    { to: '/invoicing/received', label: 'Factures reçues', end: false },
    { to: '/invoicing/settings', label: 'Paramètres', end: false },
];

export default function InvoicingTabs() {
    const { t } = useTranslation();
    return (
        <nav className="invoicing-tabs" aria-label={t('Facturation')}>
            {TABS.map((tab) => (
                <NavLink key={tab.to} to={tab.to} end={tab.end} className={({ isActive }) => isActive ? 'active' : ''}>
                    {t(tab.label)}
                </NavLink>
            ))}
        </nav>
    );
}
