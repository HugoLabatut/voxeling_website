/**
-> Gestionara - AnnoncesPage.tsx
-> Example module: announcements management page
-> Copyright (c) Voxeling. All rights reserved.
**/

import { PlusCircle, Trash } from 'lucide-react';
import { useEffect, useState, type SubmitEvent } from 'react';
import { moduleApi, useTranslation } from '@gestionara/sdk';
import type { Annonce } from './types';

const api = moduleApi('exemple');

export default function AnnoncesPage() {
    const { t, locale } = useTranslation();
    const [annonces, setAnnonces] = useState<Annonce[]>([]);
    const [error, setError] = useState('');

    useEffect(() => {
        api.get<Annonce[]>('annonces/')
        .then(setAnnonces)
        .catch(() => setError('Impossible de charger les annonces.'))
    }, []);

    async function handleAdd(event: SubmitEvent<HTMLFormElement>) {
        event.preventDefault();
        setError('');
        const form = event.currentTarget;
        const formData = new FormData(form);

        try {
            const created = await api.post<Annonce>('annonces/', {
                texte: String(formData.get('texte') ?? ''),
                lien: String(formData.get('lien') ?? ''),
                fin: String(formData.get('fin') ?? '') || null,
            });
            setAnnonces((current) => [created, ...current]);
            form.reset();
        } catch (err) {
            setError(err instanceof Error ? err.message : "L'ajout a échoué.");
        }
    }

    async function toggle(annonce: Annonce) {
        try {
            const updated = await api.patch<Annonce>(`annonces/${annonce.id}/`, { active: !annonce.active });
            setAnnonces((current) => current.map((item) => item.id === updated.id ? updated : item));
        } catch (err) {
            setError(err instanceof Error ? err.message : 'La modification a échoué.');
        }
    }

    async function remove(annonce: Annonce) {
        try {
            await api.delete(`annonces/${annonce.id}/`);
            setAnnonces((current) => current.filter((item) => item.id !== annonce.id));
        } catch (err) {
            setError(err instanceof Error ? err.message : 'La suppression a échoué.');
        }
    }

    return (
        <div className="page">
            <h2>{t('Annonces')}</h2>

            <h3>{t('Nouvelle annonce')}</h3>
            <form className="gestionara-form" onSubmit={handleAdd}>
                <div className="gestionara-form-row">
                    <label className="gestionara-form-label" htmlFor="annonce-texte">{t('Texte : ')}</label>
                    <input className="gestionara-form-textinput" type="text" id="annonce-texte" name="texte" maxLength={200} required />
                </div>
                <div className="gestionara-form-row">
                    <label className="gestionara-form-label" htmlFor="annonce-lien">{t('Lien (facultatif) : ')}</label>
                    <input className="gestionara-form-textinput" type="text" id="annonce-lien" name="lien" placeholder="/contact/ ou https://..." />
                </div>
                <div className="gestionara-form-row">
                    <label className="gestionara-form-label" htmlFor="annonce-fin">{t('Fin (facultatif) : ')}</label>
                    <input type="date" id="annonce-fin" name="fin" />
                </div>
                <div className="gestionara-form-row">
                    <button className="btn-prim" type="submit"><PlusCircle size={16} aria-hidden="true" /> {t('Ajouter')}</button>
                </div>
            </form>

            {error && <p role="alert" className="page-error">{t(error)}</p>}

            {annonces.length === 0 ? <p>{t('Aucune annonce pour le moment.')}</p> : (
                <ul className="exemple-liste">
                    {annonces.map((annonce) => (
                        <li key={annonce.id}>
                            <label>
                                <input type="checkbox" checked={annonce.active} onChange={() => toggle(annonce)} />
                                {annonce.texte}
                            </label>
                            <small>
                                {annonce.active ? t('en ligne') : t('retirée')}
                                {annonce.fin && ` · ${t("jusqu'au {date}", { date: new Date(annonce.fin).toLocaleDateString(locale) })}`}
                            </small>
                            <button type="button" className="btn-dan" aria-label={`${t('Supprimer')} ${annonce.texte}`} onClick={() => remove(annonce)}><Trash size={16} aria-hidden="true" /></button>
                        </li>
                    ))}
                </ul>
            )}
        </div>
    );
}
