import { Megaphone } from 'lucide-react';
import { defineBlock } from '@gestionara/sdk';
import { AnnoncesBlockOptions, AnnoncesBlockView } from './AnnoncesBlockView';
import type { AnnoncesBlockData } from './types';

// Bloc "exemple.annonces" de l'éditeur de pages (le serveur le vérifie dans blocks.py)
export const annoncesBlock = defineBlock<AnnoncesBlockData>({
    name: 'annonces',
    label: 'Annonces en cours',
    icon: Megaphone,
    inColumns: true,
    create: () => ({ style: 'info', nombre: 3 }),
    View: AnnoncesBlockView,
    Options: AnnoncesBlockOptions,
});
