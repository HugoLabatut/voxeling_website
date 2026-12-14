/**
-> Gestionara - types.ts
-> TaskActive module: data types
-> Copyright (c) Voxeling. All rights reserved.
**/

// Same values as COUNTRIES (models.py) and in the app
export type Country = 'FR';

// Same values as RatePeriod.ACTIVITIES (models.py) and ACTIVITIES in the app
export type Activity = 'BIC_VENTE' | 'BIC_SERVICES' | 'BNC_SSI' | 'BNC_CIPAV';

export const ACTIVITY_LABELS: Record<Activity, string> = {
    BNC_SSI: 'Libéral non réglementé (BNC)',
    BNC_CIPAV: 'Libéral réglementé (CIPAV)',
    BIC_SERVICES: 'Prestations commerciales ou artisanales (BIC)',
    BIC_VENTE: 'Vente de marchandises (BIC)',
};

export const ACTIVITIES = Object.keys(ACTIVITY_LABELS) as Activity[];

// Same fields as RatePeriodSerializer (serializers.py). Rates in basis points: 2560 = 25.6 %
export type RatePeriod = {
    id: number;
    country: Country;
    activity: Activity;
    start_date: string;
    contribution_rate: number;
    cfp_artisan: number;
    cfp_commercant: number;
    cfp_liberal: number;
    versement_liberatoire_rate: number;
    acre_exemption: number;
    source: string;
    updated_at: string;
}

// Same fields as ThresholdPeriodSerializer (serializers.py). Amounts in cents
export type ThresholdPeriod = {
    id: number;
    country: Country;
    start_date: string;
    services_micro_ceiling: number;
    services_vat_base: number;
    services_vat_majore: number;
    vente_micro_ceiling: number;
    vente_vat_base: number;
    vente_vat_majore: number;
    source: string;
    updated_at: string;
}

// Same fields as WaitlistEntrySerializer (serializers.py)
export type WaitlistEntry = {
    id: number;
    email: string;
    consent_at: string;
    confirmed_at: string | null;
    created_at: string;
}

// Same fields as the resume view (views.py)
export type Resume = {
    confirmes: number;
    en_attente: number;
}

// Same fields as clean_liste_attente (blocks.py)
export type ListeAttenteBlockData = {
    titre: string;
    bouton: string;
}

// Same fields as clean_simulateur (blocks.py)
export type SimulateurBlockData = {
    titre: string;
    activite: Activity;
    taux_horaire: number;
}
