/**
-> Gestionara - blocks.ts
-> Example module: page editor blocks
-> Copyright (c) Voxeling. All rights reserved.
**/

import { Megaphone } from 'lucide-react';
import { defineBlock } from '@gestionara/sdk';
import { AnnoncesBlockOptions, AnnoncesBlockView } from './AnnoncesBlockView';
import type { AnnoncesBlockData } from './types';

// Validated on the server in blocks.py
export const annoncesBlock = defineBlock<AnnoncesBlockData>({
    name: 'annonces',
    label: 'Annonces en cours',
    icon: Megaphone,
    inColumns: true,
    create: () => ({ style: 'info', nombre: 3 }),
    View: AnnoncesBlockView,
    Options: AnnoncesBlockOptions,
});
