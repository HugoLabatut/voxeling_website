/**
-> Gestionara - InvoicingCustomersPage.tsx
-> Invoiced customers
-> Copyright (c) Voxeling. All rights reserved.
**/

import './Invoicing.css';
import { Pencil, Save, Trash, UserPlus, X } from 'lucide-react';
import { useEffect, useState, type SubmitEvent } from 'react';
import InvoicingRepository, { type Customer, type CustomerData } from '../core/repositories/InvoicingRepository';
import InvoicingTabs from '../components/InvoicingTabs';
import { useTranslation } from '../core/i18n';

const EMPTY: CustomerData = {
    kind: 'company',
    name: '',
    first_name: '',
    last_name: '',
    email: '',
    siren: '',
    vat_number: '',
    street_address: '',
    zip_code: '',
    city: '',
    country_code: 'FR',
};

function toData(customer: Customer): CustomerData {
    // Only editable fields are sent back
    return Object.fromEntries(Object.keys(EMPTY).map((field) => [field, customer[field as keyof CustomerData]])) as CustomerData;
}

export default function InvoicingCustomersPage() {
    const { t } = useTranslation();
    const [customers, setCustomers] = useState<Customer[]>([]);
    const [search, setSearch] = useState('');
    const [editing, setEditing] = useState<{ id: number | null; data: CustomerData } | null>(null);
    const [error, setError] = useState('');
    const [message, setMessage] = useState('');

    useEffect(() => {
        new InvoicingRepository()
        .getCustomers(search)
        .then(setCustomers)
        .catch(() => setError('Impossible de charger les clients.'))
    }, [search]);

    function edit(changes: Partial<CustomerData>) {
        setEditing((current) => current ? { ...current, data: { ...current.data, ...changes } } : current);
    }

    async function handleSave(event: SubmitEvent<HTMLFormElement>) {
        event.preventDefault();
        if (!editing) {
            return;
        }
        setError('');
        try {
            const repository = new InvoicingRepository();
            const saved = editing.id === null
                ? await repository.createCustomer(editing.data)
                : await repository.updateCustomer(editing.id, editing.data);
            setCustomers((current) => editing.id === null ? [...current, saved] : current.map((customer) => customer.id === saved.id ? saved : customer));
            setEditing(null);
            setMessage(t('Client enregistré.'));
        } catch (err) {
            setError(err instanceof Error ? err.message : t("L'enregistrement a échoué."));
        }
    }

    async function handleDelete(customer: Customer) {
        if (!window.confirm(t('Supprimer le client {name} ?', { name: customer.display_name }))) {
            return;
        }
        setError('');
        try {
            await new InvoicingRepository().deleteCustomer(customer.id);
            setCustomers((current) => current.filter((item) => item.id !== customer.id));
        } catch (err) {
            setError(err instanceof Error ? err.message : t('La suppression a échoué.'));
        }
    }

    const data = editing?.data;

    return (
        <div className="page">
            <h2>{t('Facturation')}</h2>
            <InvoicingTabs />

            <div className="invoicing-toolbar">
                <input className="gestionara-form-textinput invoicing-search" type="search" aria-label={t('Rechercher un client')} placeholder={t('Rechercher un client')} value={search} onChange={(event) => setSearch(event.target.value)} />
                <button type="button" className="btn-prim" onClick={() => { setEditing({ id: null, data: EMPTY }); setMessage(''); }}>
                    <UserPlus size={16} aria-hidden="true" /> {t('Nouveau client')}
                </button>
            </div>
            {error && <p role="alert" className="page-error">{t(error)}</p>}
            {message && <p role="status">{message}</p>}

            {editing && data && (
                <form className="gestionara-form customer-form" onSubmit={handleSave}>
                    <h3>{editing.id === null ? t('Nouveau client') : t('Modifier le client')}</h3>
                    <fieldset className="style-corners">
                        <legend>{t('Type de client')}</legend>
                        <label><input type="radio" name="kind" checked={data.kind === 'company'} onChange={() => edit({ kind: 'company' })} /> {t('Entreprise')}</label>
                        <label><input type="radio" name="kind" checked={data.kind === 'individual'} onChange={() => edit({ kind: 'individual' })} /> {t('Particulier')}</label>
                    </fieldset>
                    {data.kind === 'company' ? (
                        <>
                            <label htmlFor="customer-name">{t("Raison sociale")}</label>
                            <input className="gestionara-form-textinput" id="customer-name" type="text" maxLength={250} required value={data.name} onChange={(event) => edit({ name: event.target.value })} />
                            <label htmlFor="customer-siren">{t('SIREN ou SIRET')}</label>
                            <input className="gestionara-form-textinput" id="customer-siren" type="text" inputMode="numeric" maxLength={17} value={data.siren} onChange={(event) => edit({ siren: event.target.value })} />
                            <label htmlFor="customer-vat">{t('Numéro de TVA intracommunautaire')}</label>
                            <input className="gestionara-form-textinput" id="customer-vat" type="text" maxLength={20} placeholder="FR12345678901" value={data.vat_number} onChange={(event) => edit({ vat_number: event.target.value })} />
                        </>
                    ) : (
                        <>
                            <label htmlFor="customer-first-name">{t('Prénom')}</label>
                            <input className="gestionara-form-textinput" id="customer-first-name" type="text" maxLength={60} value={data.first_name} onChange={(event) => edit({ first_name: event.target.value })} />
                            <label htmlFor="customer-last-name">{t('Nom')}</label>
                            <input className="gestionara-form-textinput" id="customer-last-name" type="text" maxLength={60} required value={data.last_name} onChange={(event) => edit({ last_name: event.target.value })} />
                        </>
                    )}
                    <label htmlFor="customer-email">{t('E-mail')}</label>
                    <input className="gestionara-form-textinput" id="customer-email" type="email" value={data.email} onChange={(event) => edit({ email: event.target.value })} />
                    <label htmlFor="customer-street">{t('Adresse')}</label>
                    <input className="gestionara-form-textinput" id="customer-street" type="text" maxLength={250} required value={data.street_address} onChange={(event) => edit({ street_address: event.target.value })} />
                    <label htmlFor="customer-zip">{t('Code postal')}</label>
                    <input className="gestionara-form-textinput" id="customer-zip" type="text" maxLength={20} required value={data.zip_code} onChange={(event) => edit({ zip_code: event.target.value })} />
                    <label htmlFor="customer-city">{t('Ville')}</label>
                    <input className="gestionara-form-textinput" id="customer-city" type="text" maxLength={50} required value={data.city} onChange={(event) => edit({ city: event.target.value })} />
                    <label htmlFor="customer-country">{t('Pays (code à deux lettres)')}</label>
                    <input className="gestionara-form-textinput" id="customer-country" type="text" maxLength={2} required value={data.country_code} onChange={(event) => edit({ country_code: event.target.value.toUpperCase() })} />
                    <div className="invoice-actions">
                        <button type="submit" className="btn-prim"><Save size={16} aria-hidden="true" /> {t('Enregistrer')}</button>
                        <button type="button" className="btn-dan" onClick={() => setEditing(null)}><X size={16} aria-hidden="true" /> {t('Annuler')}</button>
                    </div>
                </form>
            )}

            {customers.length === 0 ? <p>{t("Aucun client pour l'instant.")}</p> : (
                <table className="invoicing-table">
                    <thead>
                        <tr>
                            <th scope="col">{t('Client')}</th>
                            <th scope="col">{t('SIREN')}</th>
                            <th scope="col">{t('Ville')}</th>
                            <th scope="col">{t('Factures')}</th>
                            <th scope="col"><span className="visually-hidden">{t('Actions')}</span></th>
                        </tr>
                    </thead>
                    <tbody>
                        {customers.map((customer) => (
                            <tr key={customer.id}>
                                <td>{customer.display_name}{customer.kind === 'individual' && <small className="invoicing-muted"> · {t('Particulier')}</small>}</td>
                                <td>{customer.siren || '—'}</td>
                                <td>{customer.city}</td>
                                <td>{customer.invoice_count}</td>
                                <td className="invoicing-row-actions">
                                    <button type="button" className="btn-prim" aria-label={t('Modifier {name}', { name: customer.display_name })} onClick={() => { setEditing({ id: customer.id, data: toData(customer) }); setMessage(''); }}>
                                        <Pencil size={16} aria-hidden="true" />
                                    </button>
                                    {customer.invoice_count === 0 && (
                                        <button type="button" className="btn-dan" aria-label={t('Supprimer {name}', { name: customer.display_name })} onClick={() => handleDelete(customer)}>
                                            <Trash size={16} aria-hidden="true" />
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
