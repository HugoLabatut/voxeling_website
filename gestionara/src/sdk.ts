// Ce qu'un module importe depuis Gestionara : import { ... } from '@gestionara/sdk'
// (voir docs/modules.md). Tout le reste de Gestionara peut changer sans prévenir.

import type { LucideIcon } from 'lucide-react';
import type { ComponentType, ReactNode } from 'react';
import { apiFetch } from './core/api';
import { useModules } from './core/modulesContext';

export { apiFetch } from './core/api';
export { useTranslation, type InterfaceLanguage } from './core/i18n';

export type ModuleBlockData = Record<string, unknown>;

// Props reçues par l'aperçu d'un bloc et par ses réglages
export type ModuleBlockProps<Data extends ModuleBlockData = ModuleBlockData> = {
    data: Data;
    onChange: (data: Data) => void;
}

export type ModuleBlockDefinition<Data extends ModuleBlockData = ModuleBlockData> = {
    // Nom du bloc dans le module : son type complet est "<module>.<name>"
    name: string;
    label: string;
    icon: LucideIcon;
    // Le bloc peut-il être rangé dans une colonne ? (même valeur que in_columns côté serveur)
    inColumns?: boolean;
    // Données d'un bloc tout juste ajouté
    create: () => Data;
    // Aperçu dans l'éditeur, dans le style du site
    View: ComponentType<ModuleBlockProps<Data>>;
    // Réglages affichés dans la barre d'outils du bloc sélectionné
    Options?: ComponentType<ModuleBlockProps<Data>>;
}

export type ModuleMenuItem = {
    // Relatif à /gestionara/modules/<module>/ : '' pour la première page du module
    path: string;
    label: string;
    icon: LucideIcon;
    permission?: string;
}

export type ModulePage = {
    // Route React Router, relative à /gestionara/modules/<module>/ : '', 'annonces/:id'...
    path: string;
    element: ReactNode;
    permission?: string;
}

export type ModuleDashboardCard = {
    id: string;
    title: string;
    Card: ComponentType;
    permission?: string;
}

export type GestionaraModule = {
    // Le "name" du manifest.json
    name: string;
    menu?: ModuleMenuItem[];
    pages?: ModulePage[];
    blocks?: ModuleBlockDefinition[];
    dashboardCards?: ModuleDashboardCard[];
    // Traductions des textes du module : la clé est le texte français
    translations?: { en?: Record<string, string> };
}

export function defineModule(module: GestionaraModule): GestionaraModule {
    return module;
}

// Un bloc typé avec ses propres données, rangé dans la liste des blocs du module
export function defineBlock<Data extends ModuleBlockData>(block: ModuleBlockDefinition<Data>): ModuleBlockDefinition {
    return block as unknown as ModuleBlockDefinition;
}

// Appels à l'API du module : moduleApi('exemple').get('annonces/') -> /api/gestionara/modules/exemple/annonces/
export function moduleApi(module: string) {
    const base = `/api/gestionara/modules/${module}/`;
    return {
        get: <T>(path: string) => apiFetch<T>(base + path),
        post: <T>(path: string, body: unknown) => apiFetch<T>(base + path, { method: 'POST', body: JSON.stringify(body) }),
        patch: <T>(path: string, body: unknown) => apiFetch<T>(base + path, { method: 'PATCH', body: JSON.stringify(body) }),
        delete: (path: string) => apiFetch<void>(base + path, { method: 'DELETE' }),
    };
}

// L'utilisateur connecté a-t-il cette permission du module ? (les administrateurs les ont toutes)
export function useModulePermission(module: string, codename: string): boolean {
    const { installed } = useModules();
    return installed.find((info) => info.name === module)?.granted.includes(codename) ?? false;
}
