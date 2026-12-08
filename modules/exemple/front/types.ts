// Mêmes champs que AnnonceSerializer (serializers.py)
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

// Données du bloc "exemple.annonces" (mêmes champs que clean_annonces dans blocks.py)
export type AnnoncesBlockData = {
    style: 'info' | 'alerte';
    nombre: number;
}
