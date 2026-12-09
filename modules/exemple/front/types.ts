/**
-> Gestionara - types.ts
-> Example module: data types
-> Copyright (c) Voxeling. All rights reserved.
**/

// Same fields as AnnonceSerializer (serializers.py)
export type Annonce = {
    id: number;
    texte: string;
    lien: string;
    fin: string | null;
    active: boolean;
    created_at: string;
}

export type Resume = {
    en_cours: number;
    total: number;
}

// Same fields as clean_annonces in blocks.py
export type AnnoncesBlockData = {
    style: 'info' | 'alerte';
    nombre: number;
}
