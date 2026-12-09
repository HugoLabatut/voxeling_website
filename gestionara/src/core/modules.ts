/**
-> Gestionara - modules.ts
-> Front ends of installed modules
-> Copyright (c) Voxeling. All rights reserved.
**/

import type { GestionaraModule, ModuleBlockDefinition } from '../sdk';
import type { InstalledModuleInfo } from './repositories/ModuleRepository';
import type { ModulesState } from './modulesContext';
import { registerTranslations } from './i18n';

// modules/<name>/front/index.tsx, compiled with Gestionara and shown only if the server reports the module enabled
const loaded = import.meta.glob<{ default: GestionaraModule }>('../../../modules/*/front/index.tsx', { eager: true });

export const MODULE_FRONTS: Record<string, GestionaraModule> = Object.fromEntries(
    Object.values(loaded).map((file) => [file.default.name, file.default])
);

for (const module of Object.values(MODULE_FRONTS)) {
    if (module.translations?.en) {
        registerTranslations('en', module.translations.en);
    }
}

export function moduleBlock(type: string): { module: string; block: ModuleBlockDefinition } | null {
    const [module, name] = type.split('.', 2);
    const block = MODULE_FRONTS[module]?.blocks?.find((candidate) => candidate.name === name);
    return block ? { module, block } : null;
}

export function activeModules(installed: InstalledModuleInfo[]): ModulesState['active'] {
    return installed
        .filter((info) => info.enabled && MODULE_FRONTS[info.name])
        .map((info) => ({ info, front: MODULE_FRONTS[info.name] }));
}

export function isAllowed(info: InstalledModuleInfo, permission?: string): boolean {
    return !permission || info.granted.includes(permission);
}
