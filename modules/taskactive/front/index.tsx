/**
-> Gestionara - index.tsx
-> TaskActive module: front end entry point
-> Copyright (c) Voxeling. All rights reserved.
**/

import '../static/taskactive/site.css';
import './gestionara.css';
import { Percent, Users } from 'lucide-react';
import { defineModule } from '@gestionara/sdk';
import { listeAttenteBlock, simulateurBlock } from './blocks';
import InscritsCard from './InscritsCard';
import ListeAttentePage from './ListeAttentePage';
import TauxPage from './TauxPage';

export default defineModule({
    name: 'taskactive',
    menu: [
        { path: '', label: 'Taux et seuils', icon: Percent, permission: 'gerer_taux' },
        { path: 'liste-attente', label: "Liste d'attente", icon: Users, permission: 'consulter_liste_attente' },
    ],
    pages: [
        { path: '', element: <TauxPage />, permission: 'gerer_taux' },
        { path: 'liste-attente', element: <ListeAttentePage />, permission: 'consulter_liste_attente' },
    ],
    blocks: [listeAttenteBlock, simulateurBlock],
    dashboardCards: [
        { id: 'inscrits', title: "TaskActive : liste d'attente", Card: InscritsCard, permission: 'consulter_liste_attente' },
    ],
});
