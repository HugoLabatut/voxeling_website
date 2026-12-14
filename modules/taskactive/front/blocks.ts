/**
-> Gestionara - blocks.ts
-> TaskActive module: page editor blocks
-> Copyright (c) Voxeling. All rights reserved.
**/

import { Calculator, MailPlus } from 'lucide-react';
import { defineBlock } from '@gestionara/sdk';
import { ListeAttenteBlockOptions, ListeAttenteBlockView } from './ListeAttenteBlock';
import { SimulateurBlockOptions, SimulateurBlockView } from './SimulateurBlock';
import type { ListeAttenteBlockData, SimulateurBlockData } from './types';

// Validated on the server in blocks.py: same names, same inColumns, defaults that pass clean
export const listeAttenteBlock = defineBlock<ListeAttenteBlockData>({
    name: 'liste_attente',
    label: "TaskActive : liste d'attente",
    icon: MailPlus,
    inColumns: true,
    create: () => ({ titre: 'Soyez prévenu de la sortie de TaskActive', bouton: "M'inscrire" }),
    View: ListeAttenteBlockView,
    Options: ListeAttenteBlockOptions,
});

export const simulateurBlock = defineBlock<SimulateurBlockData>({
    name: 'simulateur',
    label: 'TaskActive : simulateur de revenu net',
    icon: Calculator,
    inColumns: false,
    create: () => ({ titre: 'Combien gagnez-vous vraiment ?', activite: 'BNC_SSI', taux_horaire: 45 }),
    View: SimulateurBlockView,
    Options: SimulateurBlockOptions,
});
