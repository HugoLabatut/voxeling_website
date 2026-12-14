/**
-> Gestionara - ListeAttenteBlock.tsx
-> TaskActive module: waitlist block preview and settings
-> Copyright (c) Voxeling. All rights reserved.
**/

import type { ModuleBlockProps } from '@gestionara/sdk';
import type { ListeAttenteBlockData } from './types';

// Same look as bloc_liste_attente.html; the fields are disabled: nobody signs up from the editor
export function ListeAttenteBlockView({ data }: ModuleBlockProps<ListeAttenteBlockData>) {
    return (
        <div className="taskactive-liste-attente">
            <h2 className="taskactive-titre">{data.titre}</h2>
            <div className="taskactive-champ">
                <label>Adresse e-mail</label>
                <input type="email" disabled />
            </div>
            <div className="taskactive-consentement">
                <input type="checkbox" disabled />
                <label>
                    J'accepte que Voxeling utilise mon adresse e-mail pour me prévenir de la sortie de TaskActive.
                    Je peux me désinscrire à tout moment. Politique de confidentialité
                </label>
            </div>
            <button type="button" className="taskactive-bouton" disabled>{data.bouton}</button>
        </div>
    );
}

export function ListeAttenteBlockOptions({ data, onChange }: ModuleBlockProps<ListeAttenteBlockData>) {
    return (
        <>
            <input type="text" aria-label="Titre" maxLength={120} value={data.titre} onChange={(event) => onChange({ ...data, titre: event.target.value })} />
            <input type="text" aria-label="Texte du bouton" maxLength={40} value={data.bouton} onChange={(event) => onChange({ ...data, bouton: event.target.value })} />
        </>
    );
}
