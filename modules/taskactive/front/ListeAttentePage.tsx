/**
-> Gestionara - ListeAttentePage.tsx
-> TaskActive module: waitlist signups
-> Copyright (c) Voxeling. All rights reserved.
**/

import { Download, Trash } from 'lucide-react';
import { useEffect, useState } from 'react';
import { moduleApi, useTranslation } from '@gestionara/sdk';
import type { WaitlistEntry } from './types';

const api = moduleApi('taskactive');

export default function ListeAttentePage() {
    const { t, locale } = useTranslation();
    const [entries, setEntries] = useState<WaitlistEntry[]>([]);
    const [error, setError] = useState('');

    useEffect(() => {
        api.get<WaitlistEntry[]>('liste-attente/')
            .then(setEntries)
            .catch(() => setError("Impossible de charger la liste d'attente."));
    }, []);

    async function remove(entry: WaitlistEntry) {
        if (!window.confirm(`Supprimer définitivement ${entry.email} de la liste d'attente ?`)) {
            return;
        }
        try {
            await api.delete(`liste-attente/${entry.id}/`);
            setEntries((current) => current.filter((item) => item.id !== entry.id));
        } catch (err) {
            setError(err instanceof Error ? err.message : 'La suppression a échoué.');
        }
    }

    const confirmed = entries.filter((entry) => entry.confirmed_at !== null).length;
    const date = (value: string) => new Date(value).toLocaleDateString(locale);

    return (
        <div className="page">
            <h2>{t("Liste d'attente")}</h2>
            <p>
                {t('{confirmed} inscription(s) confirmée(s), {pending} en attente de confirmation.', { confirmed, pending: entries.length - confirmed })}
                {' '}{t('Une inscription non confirmée est supprimée au bout de 7 jours, une inscription confirmée au bout de 6 mois.')}
            </p>
            <p>
                {/* A plain link: the browser downloads the file with the Gestionara session */}
                <a className="btn-prim" href="/api/gestionara/modules/taskactive/liste-attente/export/">
                    <Download size={16} aria-hidden="true" /> {t('Exporter les inscriptions confirmées (CSV)')}
                </a>
            </p>

            {error && <p role="alert" className="page-error">{t(error)}</p>}

            {entries.length === 0 ? <p>{t('Aucune inscription pour le moment.')}</p> : (
                <div className="taskactive-tableau">
                    <table>
                        <thead>
                            <tr>
                                <th>{t('E-mail')}</th>
                                <th>{t('Inscrit le')}</th>
                                <th>{t('Confirmé le')}</th>
                                <th aria-label={t('Actions')} />
                            </tr>
                        </thead>
                        <tbody>
                            {entries.map((entry) => (
                                <tr key={entry.id}>
                                    <td>{entry.email}</td>
                                    <td>{date(entry.created_at)}</td>
                                    <td>{entry.confirmed_at ? date(entry.confirmed_at) : t('en attente')}</td>
                                    <td><button type="button" className="btn-dan" aria-label={`${t('Supprimer')} ${entry.email}`} onClick={() => remove(entry)}><Trash size={16} aria-hidden="true" /></button></td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            )}
        </div>
    );
}
