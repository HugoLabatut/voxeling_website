/**
-> Gestionara - TauxPage.tsx
-> TaskActive module: contribution rates and thresholds, read by the app (rates.json)
-> Copyright (c) Voxeling. All rights reserved.
**/

import { PlusCircle, Trash } from 'lucide-react';
import { useEffect, useState, type SubmitEvent } from 'react';
import { moduleApi, useTranslation } from '@gestionara/sdk';
import { eurosToCents, formatDate, formatEuros, formatPercent, percentToBasisPoints } from './format';
import { ACTIVITIES, ACTIVITY_LABELS, type RatePeriod, type ThresholdPeriod } from './types';

const api = moduleApi('taskactive');

// Field, label: the form shows percents, the server stores basis points
const RATE_INPUTS: [keyof RatePeriod, string][] = [
    ['contribution_rate', 'Cotisations (%)'],
    ['cfp_artisan', 'CFP artisan (%)'],
    ['cfp_commercant', 'CFP commerçant (%)'],
    ['cfp_liberal', 'CFP libéral (%)'],
    ['versement_liberatoire_rate', 'Versement libératoire (%)'],
    ['acre_exemption', 'Exonération ACRE (%)'],
];

// The form shows euros, the server stores cents
const THRESHOLD_INPUTS: [keyof ThresholdPeriod, string][] = [
    ['services_micro_ceiling', 'Services : plafond micro (€)'],
    ['services_vat_base', 'Services : seuil de TVA (€)'],
    ['services_vat_majore', 'Services : seuil de TVA majoré (€)'],
    ['vente_micro_ceiling', 'Vente : plafond micro (€)'],
    ['vente_vat_base', 'Vente : seuil de TVA (€)'],
    ['vente_vat_majore', 'Vente : seuil de TVA majoré (€)'],
];

function readForm(form: HTMLFormElement, inputs: [string, string][], convert: (text: string) => number | null) {
    const formData = new FormData(form);
    const values: Record<string, number> = {};
    for (const [field, label] of inputs) {
        const value = convert(String(formData.get(field) ?? ''));
        if (value === null) {
            throw new Error(`« ${label} » doit être un nombre.`);
        }
        values[field] = value;
    }
    return {
        ...values,
        start_date: String(formData.get('start_date') ?? ''),
        source: String(formData.get('source') ?? ''),
    };
}

function errorMessage(err: unknown, fallback: string) {
    return err instanceof Error ? err.message : fallback;
}

export default function TauxPage() {
    const { t } = useTranslation();
    const [rates, setRates] = useState<RatePeriod[]>([]);
    const [thresholds, setThresholds] = useState<ThresholdPeriod[]>([]);
    const [error, setError] = useState('');

    useEffect(() => {
        Promise.all([api.get<RatePeriod[]>('taux/'), api.get<ThresholdPeriod[]>('seuils/')])
            .then(([rateList, thresholdList]) => {
                setRates(rateList);
                setThresholds(thresholdList);
            })
            .catch(() => setError('Impossible de charger les taux.'));
    }, []);

    async function addRate(event: SubmitEvent<HTMLFormElement>) {
        event.preventDefault();
        setError('');
        const form = event.currentTarget;
        try {
            const values = readForm(form, RATE_INPUTS, percentToBasisPoints);
            const activity = String(new FormData(form).get('activity') ?? '');
            const created = await api.post<RatePeriod>('taux/', { ...values, activity });
            setRates((current) => [...current, created]);
            form.reset();
        } catch (err) {
            setError(errorMessage(err, "L'ajout a échoué."));
        }
    }

    async function addThreshold(event: SubmitEvent<HTMLFormElement>) {
        event.preventDefault();
        setError('');
        const form = event.currentTarget;
        try {
            const created = await api.post<ThresholdPeriod>('seuils/', readForm(form, THRESHOLD_INPUTS, eurosToCents));
            setThresholds((current) => [created, ...current]);
            form.reset();
        } catch (err) {
            setError(errorMessage(err, "L'ajout a échoué."));
        }
    }

    async function removeRate(period: RatePeriod) {
        if (!window.confirm(`Supprimer les taux « ${ACTIVITY_LABELS[period.activity]} » du ${formatDate(period.start_date)} ? L'app ne les recevra plus.`)) {
            return;
        }
        try {
            await api.delete(`taux/${period.id}/`);
            setRates((current) => current.filter((item) => item.id !== period.id));
        } catch (err) {
            setError(errorMessage(err, 'La suppression a échoué.'));
        }
    }

    async function removeThreshold(period: ThresholdPeriod) {
        if (!window.confirm(`Supprimer les seuils du ${formatDate(period.start_date)} ? L'app ne les recevra plus.`)) {
            return;
        }
        try {
            await api.delete(`seuils/${period.id}/`);
            setThresholds((current) => current.filter((item) => item.id !== period.id));
        } catch (err) {
            setError(errorMessage(err, 'La suppression a échoué.'));
        }
    }

    const sortedRates = [...rates].sort((a, b) => a.activity.localeCompare(b.activity) || b.start_date.localeCompare(a.start_date));

    return (
        <div className="page">
            <h2>{t('Taux et seuils')}</h2>
            <p>{t("L'app TaskActive et le simulateur lisent ces valeurs (adresse publique /taskactive/rates.json). Chaque période s'applique à partir de sa date, jusqu'à la suivante. Vérifiez chaque chiffre sur la source officielle avant de l'enregistrer.")}</p>

            {error && <p role="alert" className="page-error">{t(error)}</p>}

            <h3>{t('Taux de cotisations')}</h3>
            {sortedRates.length === 0 ? <p>{t('Aucune période de taux pour le moment.')}</p> : (
                <div className="taskactive-tableau">
                    <table>
                        <thead>
                            <tr>
                                <th>{t('Activité')}</th>
                                <th>{t('Depuis le')}</th>
                                <th>{t('Cotisations')}</th>
                                <th>{t('CFP (A / C / L)')}</th>
                                <th>{t('Versement libératoire')}</th>
                                <th>{t('ACRE')}</th>
                                <th>{t('Source')}</th>
                                <th aria-label={t('Actions')} />
                            </tr>
                        </thead>
                        <tbody>
                            {sortedRates.map((period) => (
                                <tr key={period.id}>
                                    <td>{ACTIVITY_LABELS[period.activity]}</td>
                                    <td>{formatDate(period.start_date)}</td>
                                    <td>{formatPercent(period.contribution_rate)}</td>
                                    <td>{formatPercent(period.cfp_artisan)} / {formatPercent(period.cfp_commercant)} / {formatPercent(period.cfp_liberal)}</td>
                                    <td>{formatPercent(period.versement_liberatoire_rate)}</td>
                                    <td>−{formatPercent(period.acre_exemption)}</td>
                                    <td>{period.source ? <a href={period.source} target="_blank" rel="noopener noreferrer">{t('voir')}</a> : '—'}</td>
                                    <td><button type="button" className="btn-dan" aria-label={t('Supprimer')} onClick={() => removeRate(period)}><Trash size={16} aria-hidden="true" /></button></td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            )}

            <h4>{t('Nouvelle période de taux')}</h4>
            <form className="gestionara-form" onSubmit={addRate}>
                <div className="gestionara-form-row">
                    <label className="gestionara-form-label" htmlFor="taskactive-activity">{t('Activité : ')}</label>
                    <select id="taskactive-activity" name="activity" required>
                        {ACTIVITIES.map((activity) => <option key={activity} value={activity}>{ACTIVITY_LABELS[activity]}</option>)}
                    </select>
                </div>
                <div className="gestionara-form-row">
                    <label className="gestionara-form-label" htmlFor="taskactive-rate-date">{t('Valable à partir du : ')}</label>
                    <input type="date" id="taskactive-rate-date" name="start_date" required />
                </div>
                {RATE_INPUTS.map(([field, label]) => (
                    <div className="gestionara-form-row" key={field}>
                        <label className="gestionara-form-label" htmlFor={`taskactive-${field}`}>{t(label)}</label>
                        <input className="gestionara-form-textinput" type="text" inputMode="decimal" id={`taskactive-${field}`} name={field} placeholder="25,6" required />
                    </div>
                ))}
                <div className="gestionara-form-row">
                    <label className="gestionara-form-label" htmlFor="taskactive-rate-source">{t('Source officielle : ')}</label>
                    <input className="gestionara-form-textinput" type="url" id="taskactive-rate-source" name="source" placeholder="https://..." />
                </div>
                <div className="gestionara-form-row">
                    <button className="btn-prim" type="submit"><PlusCircle size={16} aria-hidden="true" /> {t('Ajouter')}</button>
                </div>
            </form>

            <h3>{t('Plafonds et seuils de TVA')}</h3>
            {thresholds.length === 0 ? <p>{t('Aucune période de seuils pour le moment.')}</p> : (
                <div className="taskactive-tableau">
                    <table>
                        <thead>
                            <tr>
                                <th>{t('Depuis le')}</th>
                                <th>{t('Services : micro / TVA / majoré')}</th>
                                <th>{t('Vente : micro / TVA / majoré')}</th>
                                <th>{t('Source')}</th>
                                <th aria-label={t('Actions')} />
                            </tr>
                        </thead>
                        <tbody>
                            {thresholds.map((period) => (
                                <tr key={period.id}>
                                    <td>{formatDate(period.start_date)}</td>
                                    <td>{formatEuros(period.services_micro_ceiling)} / {formatEuros(period.services_vat_base)} / {formatEuros(period.services_vat_majore)}</td>
                                    <td>{formatEuros(period.vente_micro_ceiling)} / {formatEuros(period.vente_vat_base)} / {formatEuros(period.vente_vat_majore)}</td>
                                    <td>{period.source ? <a href={period.source} target="_blank" rel="noopener noreferrer">{t('voir')}</a> : '—'}</td>
                                    <td><button type="button" className="btn-dan" aria-label={t('Supprimer')} onClick={() => removeThreshold(period)}><Trash size={16} aria-hidden="true" /></button></td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            )}

            <h4>{t('Nouvelle période de seuils')}</h4>
            <form className="gestionara-form" onSubmit={addThreshold}>
                <div className="gestionara-form-row">
                    <label className="gestionara-form-label" htmlFor="taskactive-threshold-date">{t('Valable à partir du : ')}</label>
                    <input type="date" id="taskactive-threshold-date" name="start_date" required />
                </div>
                {THRESHOLD_INPUTS.map(([field, label]) => (
                    <div className="gestionara-form-row" key={field}>
                        <label className="gestionara-form-label" htmlFor={`taskactive-${field}`}>{t(label)}</label>
                        <input className="gestionara-form-textinput" type="text" inputMode="decimal" id={`taskactive-${field}`} name={field} placeholder="37500" required />
                    </div>
                ))}
                <div className="gestionara-form-row">
                    <label className="gestionara-form-label" htmlFor="taskactive-threshold-source">{t('Source officielle : ')}</label>
                    <input className="gestionara-form-textinput" type="url" id="taskactive-threshold-source" name="source" placeholder="https://..." />
                </div>
                <div className="gestionara-form-row">
                    <button className="btn-prim" type="submit"><PlusCircle size={16} aria-hidden="true" /> {t('Ajouter')}</button>
                </div>
            </form>
        </div>
    );
}
