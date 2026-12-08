import { createContext, useContext } from 'react';
import type { GestionaraModule } from '../sdk';
import type { InstalledModuleInfo } from './repositories/ModuleRepository';

// État des modules partagé dans Gestionara (sans importer leur code : pas de dépendance circulaire)

export type ModulesState = {
    // Modules connus du serveur (les désactivés ne sont listés que pour les administrateurs)
    installed: InstalledModuleInfo[];
    // Modules activés qui ont une partie front
    active: { info: InstalledModuleInfo; front: GestionaraModule }[];
    reload: () => void;
}

export const ModulesContext = createContext<ModulesState>({ installed: [], active: [], reload: () => {} });

export function useModules(): ModulesState {
    return useContext(ModulesContext);
}
