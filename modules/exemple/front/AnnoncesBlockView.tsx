/**
-> Gestionara - AnnoncesBlockView.tsx
-> Example module: announcements block preview and settings
-> Copyright (c) Voxeling. All rights reserved.
**/

import type { ModuleBlockProps } from '@gestionara/sdk';
import type { AnnoncesBlockData } from './types';

// The real announcements show on the site, up to date on every visit
export function AnnoncesBlockView({ data }: ModuleBlockProps<AnnoncesBlockData>) {
    return (
        <ul className={`exemple-annonces exemple-annonces-${data.style}`}>
            {Array.from({ length: Math.min(data.nombre, 3) }, (_, index) => (
                <li key={index}>Annonce en cours n° {index + 1}</li>
            ))}
        </ul>
    );
}

export function AnnoncesBlockOptions({ data, onChange }: ModuleBlockProps<AnnoncesBlockData>) {
    return (
        <>
            <select aria-label="Style des annonces" value={data.style} onChange={(event) => onChange({ ...data, style: event.target.value === 'alerte' ? 'alerte' : 'info' })}>
                <option value="info">Information</option>
                <option value="alerte">Alerte</option>
            </select>
            <input type="number" aria-label="Nombre d'annonces" min={1} max={10} value={data.nombre} onChange={(event) => onChange({ ...data, nombre: Number(event.target.value) })} />
        </>
    );
}
