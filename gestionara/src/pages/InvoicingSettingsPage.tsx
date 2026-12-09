/**
-> Gestionara - InvoicingSettingsPage.tsx
-> Invoicing settings and platform connection (admins)
-> Copyright (c) Voxeling. All rights reserved.
**/

import './Invoicing.css';
import { Link2, Save, Unlink } from 'lucide-react';
import { useEffect, useState, type SubmitEvent } from 'react';
import { useSearchParams } from 'react-router-dom';
import InvoicingRepository, { type ConnectorInfo, type InvoicingSettings, type InvoicingSettingsUpdate } from '../core/repositories/InvoicingRepository';
import UserRepository from '../core/repositories/UserRepository';
import InvoicingTabs from '../components/InvoicingTabs';
import { useTranslation } from '../core/i18n';

export default function InvoicingSettingsPage() {
    const { t, locale } = useTranslation();
    const [searchParams, setSearchParams] = useSearchParams();
    const [settings, setSettings] = useState<InvoicingSettings | null>(null);
    const [draft, setDraft] = useState<InvoicingSettingsUpdate>({});
    const [isStaff, setIsStaff] = useState(false);
    const [error, setError] = useState(searchParams.get('error') ?? '');
    const [message, setMessage] = useState(searchParams.get('connected') ? t("Plateforme connectée : indiquez l'IBAN qui reçoit les paiements.") : '');

    useEffect(() => {
        new UserRepository().getCurrentUser().then((user) => setIsStaff(user.is_staff)).catch(() => setIsStaff(false));
        new InvoicingRepository()
        .getSettings()
        .then((loaded) => {
            setSettings(loaded);
            setDraft({ iban: loaded.iban, vat_exempt: loaded.vat_exempt, default_due_days: loaded.default_due_days, terms: loaded.terms });
        })
        .catch(() => setError('Impossible de charger les paramètres de facturation.'))
    }, []);

    // Back from the platform: show the message, then clean the URL
    useEffect(() => {
        if (searchParams.has('connected') || searchParams.has('error')) {
            setSearchParams({}, { replace: true });
        }
    }, [searchParams, setSearchParams]);

    if (!settings) {
        return (
            <div className="page">
                <h2>{t('Facturation')}</h2>
                <InvoicingTabs />
                {error ? <p role="alert" className="page-error">{t(error)}</p> : <p>{t('Chargement...')}</p>}
            </div>
        );
    }

    const active = settings.connectors.find((connector) => connector.name === settings.connector);

    function apply(saved: InvoicingSettings) {
        setSettings(saved);
        setDraft({ iban: saved.iban, vat_exempt: saved.vat_exempt, default_due_days: saved.default_due_days, terms: saved.terms });
    }

    async function save(data: InvoicingSettingsUpdate, done: string) {
        setError('');
        setMessage('');
        try {
            apply(await new InvoicingRepository().updateSettings(data));
            setMessage(done);
        } catch (err) {
            setError(err instanceof Error ? err.message : t("L'enregistrement a échoué."));
        }
    }

    async function connect(connector: ConnectorInfo) {
        setError('');
        try {
            const { url } = await new InvoicingRepository().startConnection(connector.name);
            // The admin authorizes Gestionara on the platform's site, then comes back here
            window.location.href = url;
        } catch (err) {
            setError(err instanceof Error ? err.message : t('La connexion a échoué.'));
        }
    }

    async function disconnect(connector: ConnectorInfo) {
        if (!window.confirm(t('Déconnecter {label} ? Les factures déjà émises restent dans Gestionara.', { label: connector.label }))) {
            return;
        }
        setError('');
        try {
            await new InvoicingRepository().disconnect(connector.name);
            apply(await new InvoicingRepository().getSettings());
            setMessage(t('{label} est déconnecté.', { label: connector.label }));
        } catch (err) {
            setError(err instanceof Error ? err.message : t('La déconnexion a échoué.'));
        }
    }

    function handleSave(event: SubmitEvent<HTMLFormElement>) {
        event.preventDefault();
        save(draft, t('Paramètres de facturation enregistrés.'));
    }

    return (
        <div className="page">
            <h2>{t('Facturation')}</h2>
            <InvoicingTabs />
            <p>{t("Gestionara prépare vos factures ; une plateforme agréée par l'État les numérote, les transmet à vos clients et vous renvoie leur suivi.")}</p>
            {error && <p role="alert" className="page-error">{t(error)}</p>}
            {message && <p role="status">{message}</p>}
            {!settings.encryption_ready && (
                <p role="alert" className="page-error">{t('La clé de chiffrement du serveur (GESTIONARA_ENCRYPTION_KEY) manque : aucune plateforme ne peut être connectée.')}</p>
            )}

            <h3>{t('Plateforme agréée')}</h3>
            {settings.connectors.map((connector) => (
                <section key={connector.name} className="module-card" aria-labelledby={`connector-${connector.name}`}>
                    <div className="module-card-header">
                        <h4 id={`connector-${connector.name}`}>{connector.label}</h4>
                        {connector.connected && <small>{t('Connecté à {account} le {date}', { account: connector.account_name || connector.label, date: connector.connected_at ? new Date(connector.connected_at).toLocaleDateString(locale) : '' })}</small>}
                        {isStaff && settings.connectors.length > 1 && connector.connected && (
                            <label className="module-toggle">
                                <input type="radio" name="connector" checked={settings.connector === connector.name} onChange={() => save({ connector: connector.name }, t('{label} émet désormais les factures.', { label: connector.label }))} />
                                {t('Utilisée pour les factures')}
                            </label>
                        )}
                    </div>
                    {connector.last_error && <p role="alert" className="page-error">{connector.last_error}</p>}
                    {!connector.configured && <p><small>{t("L'application Voxeling n'est pas encore configurée sur ce serveur pour cette plateforme.")}</small></p>}
                    {isStaff && (
                        <div className="invoice-actions">
                            {connector.connected ? (
                                <>
                                    <button type="button" className="btn-prim" disabled={!connector.configured || !settings.encryption_ready} onClick={() => connect(connector)}><Link2 size={16} aria-hidden="true" /> {t('Reconnecter')}</button>
                                    <button type="button" className="btn-dan" onClick={() => disconnect(connector)}><Unlink size={16} aria-hidden="true" /> {t('Déconnecter')}</button>
                                </>
                            ) : (
                                <button type="button" className="btn-prim" disabled={!connector.configured || !settings.encryption_ready} onClick={() => connect(connector)}><Link2 size={16} aria-hidden="true" /> {t('Connecter {label}', { label: connector.label })}</button>
                            )}
                        </div>
                    )}
                </section>
            ))}

            <form className="gestionara-form invoicing-settings-form" onSubmit={handleSave}>
                <h3>{t('Factures')}</h3>
                <label htmlFor="invoicing-iban">{t('IBAN qui reçoit les paiements')}</label>
                <input className="gestionara-form-textinput" id="invoicing-iban" type="text" autoComplete="off" spellCheck={false} maxLength={42} placeholder="FR76 3000 6000 0112 3456 7890 189" aria-describedby="invoicing-iban-help" disabled={!isStaff} value={draft.iban ?? ''} onChange={(event) => setDraft({ ...draft, iban: event.target.value })} />
                <small id="invoicing-iban-help">{t('Imprimé sur les factures pour le virement : celui du compte {label} de préférence.', { label: active?.label ?? 'Qonto' })}</small>

                <label className="style-checkbox">
                    <input type="checkbox" disabled={!isStaff} checked={draft.vat_exempt ?? false} onChange={(event) => setDraft({ ...draft, vat_exempt: event.target.checked })} />
                    {t('Franchise en base de TVA (TVA non applicable, art. 293 B du CGI)')}
                </label>

                <label htmlFor="invoicing-due-days">{t("Échéance par défaut (jours après l'émission)")}</label>
                <input className="gestionara-form-textinput" id="invoicing-due-days" type="number" min={0} max={60} disabled={!isStaff} value={draft.default_due_days ?? 30} onChange={(event) => setDraft({ ...draft, default_due_days: Number(event.target.value) })} />

                <label htmlFor="invoicing-terms">{t('Conditions de paiement (pénalités de retard, escompte)')}</label>
                <textarea className="gestionara-form-textarea" id="invoicing-terms" rows={4} maxLength={525} disabled={!isStaff} value={draft.terms ?? ''} onChange={(event) => setDraft({ ...draft, terms: event.target.value })} />

                {isStaff && <button type="submit" className="btn-prim"><Save size={16} aria-hidden="true" /> {t('Enregistrer')}</button>}
            </form>
        </div>
    );
}
