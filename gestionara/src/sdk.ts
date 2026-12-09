/**
-> Gestionara - sdk.ts
-> Public API of Gestionara for module front ends (@gestionara/sdk)
-> Copyright (c) Voxeling. All rights reserved.
**/

// import { ... } from '@gestionara/sdk' (see docs/modules.md).
// Anything else in Gestionara may change without notice.

import type { LucideIcon } from 'lucide-react';
import type { ComponentType, ReactNode } from 'react';
import { apiFetch } from './core/api';
import { useModules } from './core/modulesContext';

export { apiFetch } from './core/api';
export { useTranslation, type InterfaceLanguage } from './core/i18n';

export type ModuleBlockData = Record<string, unknown>;

// Props of a block's preview and settings
export type ModuleBlockProps<Data extends ModuleBlockData = ModuleBlockData> = {
    data: Data;
    onChange: (data: Data) => void;
}

export type ModuleBlockDefinition<Data extends ModuleBlockData = ModuleBlockData> = {
    // Block name in the module: its full type is "<module>.<name>"
    name: string;
    label: string;
    icon: LucideIcon;
    // Can the block go in a column? (same value as in_columns on the server)
    inColumns?: boolean;
    // Data of a newly added block
    create: () => Data;
    // Editor preview, in the site style
    View: ComponentType<ModuleBlockProps<Data>>;
    // Settings in the selected block's toolbar
    Options?: ComponentType<ModuleBlockProps<Data>>;
}

export type ModuleMenuItem = {
    // Relative to /gestionara/modules/<module>/: '' for the module's first page
    path: string;
    label: string;
    icon: LucideIcon;
    permission?: string;
}

export type ModulePage = {
    // React Router route, relative to /gestionara/modules/<module>/: '', 'annonces/:id'...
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
    // The manifest.json "name"
    name: string;
    menu?: ModuleMenuItem[];
    pages?: ModulePage[];
    blocks?: ModuleBlockDefinition[];
    dashboardCards?: ModuleDashboardCard[];
    // The key is the French text
    translations?: { en?: Record<string, string> };
}

export function defineModule(module: GestionaraModule): GestionaraModule {
    return module;
}

export function defineBlock<Data extends ModuleBlockData>(block: ModuleBlockDefinition<Data>): ModuleBlockDefinition {
    return block as unknown as ModuleBlockDefinition;
}

// moduleApi('exemple').get('annonces/') -> /api/gestionara/modules/exemple/annonces/
export function moduleApi(module: string) {
    const base = `/api/gestionara/modules/${module}/`;
    return {
        get: <T>(path: string) => apiFetch<T>(base + path),
        post: <T>(path: string, body: unknown) => apiFetch<T>(base + path, { method: 'POST', body: JSON.stringify(body) }),
        patch: <T>(path: string, body: unknown) => apiFetch<T>(base + path, { method: 'PATCH', body: JSON.stringify(body) }),
        delete: (path: string) => apiFetch<void>(base + path, { method: 'DELETE' }),
    };
}

// Admins have every module permission
export function useModulePermission(module: string, codename: string): boolean {
    const { installed } = useModules();
    return installed.find((info) => info.name === module)?.granted.includes(codename) ?? false;
}
