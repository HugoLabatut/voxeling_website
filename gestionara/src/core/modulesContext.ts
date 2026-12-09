/**
-> Gestionara - modulesContext.ts
-> Module state context
-> Copyright (c) Voxeling. All rights reserved.
**/

import { createContext, useContext } from 'react';
import type { GestionaraModule } from '../sdk';
import type { InstalledModuleInfo } from './repositories/ModuleRepository';

// Doesn't import module code, to avoid a circular dependency

export type ModulesState = {
    // Disabled modules are listed for admins only
    installed: InstalledModuleInfo[];
    active: { info: InstalledModuleInfo; front: GestionaraModule }[];
    reload: () => void;
}

export const ModulesContext = createContext<ModulesState>({ installed: [], active: [], reload: () => {} });

export function useModules(): ModulesState {
    return useContext(ModulesContext);
}
