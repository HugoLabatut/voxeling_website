/**
-> Gestionara - SimulateurBlock.tsx
-> TaskActive module: simulator block preview and settings
-> Copyright (c) Voxeling. All rights reserved.
**/

import type { ModuleBlockProps } from '@gestionara/sdk';
import { ACTIVITIES, ACTIVITY_LABELS, type Activity, type SimulateurBlockData } from './types';

// The calculation runs on the site only (simulateur.js): the editor shows the form
export function SimulateurBlockView({ data }: ModuleBlockProps<SimulateurBlockData>) {
    return (
        <div className="taskactive-simulateur">
            <h2 className="taskactive-titre">{data.titre}</h2>
            <div className="taskactive-simulateur-form">
                <div className="taskactive-champ">
                    <label>Taux horaire facturé (€)</label>
                    <input type="number" value={data.taux_horaire} disabled />
                </div>
                <div className="taskactive-champ">
                    <label>Heures facturées par semaine</label>
                    <input type="number" value={30} disabled />
                </div>
                <div className="taskactive-champ">
                    <label>Semaines travaillées par an</label>
                    <input type="number" value={45} disabled />
                </div>
                <div className="taskactive-champ">
                    <label>Activité</label>
                    <select value={data.activite} disabled>
                        <option value={data.activite}>{ACTIVITY_LABELS[data.activite]}</option>
                    </select>
                </div>
            </div>
            <p className="taskactive-mention">Le résultat s'affiche sur le site, calculé avec les taux de l'écran « Taux et seuils ».</p>
        </div>
    );
}

export function SimulateurBlockOptions({ data, onChange }: ModuleBlockProps<SimulateurBlockData>) {
    return (
        <>
            <input type="text" aria-label="Titre" maxLength={120} value={data.titre} onChange={(event) => onChange({ ...data, titre: event.target.value })} />
            <select aria-label="Activité proposée" value={data.activite} onChange={(event) => onChange({ ...data, activite: event.target.value as Activity })}>
                {ACTIVITIES.map((activity) => <option key={activity} value={activity}>{ACTIVITY_LABELS[activity]}</option>)}
            </select>
            <input type="number" aria-label="Taux horaire proposé (€)" min={1} max={2000} value={data.taux_horaire} onChange={(event) => onChange({ ...data, taux_horaire: Math.round(Number(event.target.value)) })} />
        </>
    );
}
