/**
-> Gestionara - index.tsx
-> Example module: front end entry point
-> Copyright (c) Voxeling. All rights reserved.
**/

import '../static/exemple/site.css';
import './gestionara.css';
import { Megaphone } from 'lucide-react';
import { defineModule } from '@gestionara/sdk';
import AnnoncesPage from './AnnoncesPage';
import AnnoncesCard from './AnnoncesCard';
import { annoncesBlock } from './blocks';

export default defineModule({
    name: 'exemple',
    menu: [
        { path: '', label: 'Annonces', icon: Megaphone, permission: 'gerer_annonces' },
    ],
    pages: [
        { path: '', element: <AnnoncesPage />, permission: 'gerer_annonces' },
    ],
    blocks: [annoncesBlock],
    dashboardCards: [
        { id: 'annonces', title: 'Annonces', Card: AnnoncesCard },
    ],
    translations: {
        en: {
            'Annonces': 'Announcements',
            'Annonces en cours': 'Current announcements',
            'Nouvelle annonce': 'New announcement',
            'Texte : ': 'Text: ',
            'Lien (facultatif) : ': 'Link (optional): ',
            'Fin (facultatif) : ': 'End (optional): ',
            'Ajouter': 'Add',
            'Supprimer': 'Delete',
            'Aucune annonce pour le moment.': 'No announcements yet.',
            'Impossible de charger les annonces.': 'Unable to load the announcements.',
            '{count} annonce(s) en ligne sur {total}': '{count} announcement(s) online out of {total}',
            "jusqu'au {date}": 'until {date}',
            'en ligne': 'online',
            'retirée': 'removed',
            'Gérer les annonces': 'Manage the announcements',
        },
    },
});
