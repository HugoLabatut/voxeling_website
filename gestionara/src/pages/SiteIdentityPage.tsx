/**
-> Gestionara - SiteIdentityPage.tsx
-> Site identity: legal notice, privacy, description and home page (admins)
-> Copyright (c) Voxeling. All rights reserved.
**/

import './SiteIdentityPage.css';
import { ExternalLink, Save } from 'lucide-react';
import { useEffect, useState, type SubmitEvent } from 'react';
import SiteRepository, { type SiteIdentity, type SiteIdentityUpdate } from '../core/repositories/SiteRepository';
import PageRepository, { type PageSummary } from '../core/repositories/PageRepository';
import UserRepository from '../core/repositories/UserRepository';
import { useTranslation } from '../core/i18n';

type TextField = Exclude<keyof SiteIdentityUpdate, 'vat_exempt' | 'home_page'>;

const COMPANY_FIELDS: { field: TextField; label: string; maxLength: number; type?: string; placeholder?: string }[] = [
    { field: 'company_name', label: 'Nom ou raison sociale', maxLength: 200, placeholder: 'Gîte des Pins SARL' },
    { field: 'legal_form', label: 'Forme juridique', maxLength: 60, placeholder: 'SARL au capital de 5 000 €, EI, association...' },
    { field: 'address', label: 'Adresse', maxLength: 300 },
    { field: 'email', label: 'E-mail de contact', maxLength: 254, type: 'email' },
    { field: 'phone', label: 'Téléphone', maxLength: 30, type: 'tel' },
    { field: 'siren', label: 'SIREN', maxLength: 17, placeholder: '123 456 789' },
    { field: 'registration', label: 'Immatriculation (RCS, RM)', maxLength: 200, placeholder: 'RCS Périgueux 123 456 789' },
    { field: 'naf_code', label: 'Code NAF', maxLength: 10, placeholder: '55.20Z' },
    { field: 'vat_number', label: 'N° de TVA intracommunautaire', maxLength: 20, placeholder: 'FR12345678901' },
    { field: 'publisher', label: 'Directeur de la publication', maxLength: 120 },
];

const HOST_FIELDS: { field: TextField; label: string; maxLength: number; type?: string; placeholder?: string }[] = [
    { field: 'host_name', label: 'Hébergeur', maxLength: 120, placeholder: 'OVH SAS' },
    { field: 'host_address', label: "Adresse de l'hébergeur", maxLength: 300 },
    { field: 'host_phone', label: "Téléphone de l'hébergeur", maxLength: 120 },
    { field: 'host_url', label: "Site de l'hébergeur", maxLength: 200, type: 'url', placeholder: 'https://...' },
];

// Server-computed fields are not sent back on save
const READ_ONLY_FIELDS = ['home_page_title', 'missing_legal_fields'];

function toUpdate(identity: SiteIdentity): SiteIdentityUpdate {
    return Object.fromEntries(Object.entries(identity).filter(([field]) => !READ_ONLY_FIELDS.includes(field))) as SiteIdentityUpdate;
}

export default function SiteIdentityPage() {
    const { t } = useTranslation();
    const [identity, setIdentity] = useState<SiteIdentity | null>(null);
    const [draft, setDraft] = useState<SiteIdentityUpdate>({});
    const [pages, setPages] = useState<PageSummary[]>([]);
    const [isStaff, setIsStaff] = useState(false);
    const [error, setError] = useState('');
    const [message, setMessage] = useState('');

    useEffect(() => {
        new UserRepository().getCurrentUser().then((user) => setIsStaff(user.is_staff)).catch(() => setIsStaff(false));
        new PageRepository().getPages().then(setPages).catch(() => setPages([]));
        new SiteRepository()
        .getIdentity()
        .then((loaded) => {
            setIdentity(loaded);
            setDraft(toUpdate(loaded));
        })
        .catch(() => setError("Impossible de charger l'identité du site."))
    }, []);

    if (!identity) {
        return (
            <div className="page">
                <h2>{t('Identité du site')}</h2>
                {error ? <p role="alert" className="page-error">{t(error)}</p> : <p>{t('Chargement...')}</p>}
            </div>
        );
    }

    function edit(changes: SiteIdentityUpdate) {
        setDraft((current) => ({ ...current, ...changes }));
        setMessage('');
    }

    async function handleSave(event: SubmitEvent<HTMLFormElement>) {
        event.preventDefault();
        setError('');
        setMessage('');
        try {
            const saved = await new SiteRepository().updateIdentity(draft);
            setIdentity(saved);
            setDraft(toUpdate(saved));
            setMessage(t('Identité enregistrée : les mentions légales du site sont à jour.'));
        } catch (err) {
            setError(err instanceof Error ? err.message : t("L'enregistrement a échoué."));
        }
    }

    // The home page is picked among original pages: translations follow
    const homeChoices = pages.filter((page) => page.translation_of === null);

    function textInput(field: TextField, label: string, maxLength: number, type = 'text', placeholder = '') {
        return (
            <div key={field}>
                <label htmlFor={`identity-${field}`}>{t(label)}</label>
                <input
                    className="gestionara-form-textinput"
                    id={`identity-${field}`}
                    type={type}
                    maxLength={maxLength}
                    placeholder={placeholder}
                    disabled={!isStaff}
                    value={draft[field] ?? ''}
                    onChange={(event) => edit({ [field]: event.target.value })}
                />
            </div>
        );
    }

    return (
        <div className="page">
            <h2>{t('Identité du site')}</h2>
            <p>{t("Ces informations remplissent les mentions légales et la politique de confidentialité du site, et la description lue par les moteurs de recherche.")}</p>
            <p>
                <a className="classic-link" href="/legal/" target="_blank" rel="noopener">{t('Voir les mentions légales')} <ExternalLink size={14} aria-hidden="true" /></a>
                {' · '}
                <a className="classic-link" href="/privacy/" target="_blank" rel="noopener">{t('Voir la politique de confidentialité')} <ExternalLink size={14} aria-hidden="true" /></a>
            </p>
            {identity.missing_legal_fields.length > 0 && (
                <p role="alert" className="page-error">
                    {t('Mentions obligatoires manquantes : {fields}.', { fields: identity.missing_legal_fields.map((field) => t(field)).join(', ') })}
                </p>
            )}

            <form className="gestionara-form site-identity-form" onSubmit={handleSave}>
                <h3>{t('Site')}</h3>
                <label htmlFor="identity-description">{t('Description du site')}</label>
                <textarea
                    className="gestionara-form-textarea"
                    id="identity-description"
                    rows={2}
                    maxLength={300}
                    disabled={!isStaff}
                    value={draft.description ?? ''}
                    onChange={(event) => edit({ description: event.target.value })}
                />
                <small>{t("Une ou deux phrases, affichées par Google sous le nom du site et lors des partages.")}</small>

                <label htmlFor="identity-home-page">{t("Page d'accueil")}</label>
                <select
                    id="identity-home-page"
                    disabled={!isStaff}
                    value={draft.home_page ?? ''}
                    onChange={(event) => edit({ home_page: event.target.value ? Number(event.target.value) : null })}
                >
                    <option value="">{t('Accueil simple : nom, description et bouton de contact')}</option>
                    {homeChoices.map((page) => (
                        <option key={page.id} value={page.id}>{page.title}{page.is_live ? '' : ` (${t('non publiée')})`}</option>
                    ))}
                </select>
                <small>{t("Une page non publiée n'est pas montrée : l'accueil simple la remplace. Ses traductions servent d'accueil dans les autres langues.")}</small>

                <h3>{t('Éditeur du site')}</h3>
                {COMPANY_FIELDS.map(({ field, label, maxLength, type, placeholder }) => textInput(field, label, maxLength, type, placeholder))}
                <label className="style-checkbox">
                    <input type="checkbox" disabled={!isStaff} checked={draft.vat_exempt ?? false} onChange={(event) => edit({ vat_exempt: event.target.checked })} />
                    {t('Franchise en base de TVA (TVA non applicable, art. 293 B du CGI)')}
                </label>

                <h3>{t('Hébergement')}</h3>
                {HOST_FIELDS.map(({ field, label, maxLength, type, placeholder }) => textInput(field, label, maxLength, type, placeholder))}

                {error && <p role="alert" className="page-error">{t(error)}</p>}
                {message && <p role="status">{message}</p>}
                {isStaff && <button type="submit" className="btn-prim"><Save size={16} aria-hidden="true" /> {t('Enregistrer')}</button>}
            </form>
        </div>
    );
}
