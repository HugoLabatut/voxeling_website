/**
-> Gestionara - modules.ts
-> Front ends of installed modules
-> Copyright (c) Voxeling. All rights reserved.
**/

import type { GestionaraModule, ModuleBlockDefinition } from '../sdk';
import type { InstalledModuleInfo } from './repositories/ModuleRepository';
import type { ModulesState } from './modulesContext';
import { registerTranslations } from './i18n';
import { loadModuleFront } from './moduleRuntime';

// Modules shipped with their sources (modules/<name>/front/index.tsx) are compiled with Gestionara.
// The others are prebuilt and loaded by loadModuleFronts. Both show only if the server reports the module enabled.
const loaded = import.meta.glob<{ default: GestionaraModule }>('../../../modules/*/front/index.tsx', { eager: true });

export const MODULE_FRONTS: Record<string, GestionaraModule> = {};

function registerFront(front: GestionaraModule) {
    MODULE_FRONTS[front.name] = front;
    if (front.translations?.en) {
        registerTranslations('en', front.translations.en);
    }
}

for (const file of Object.values(loaded)) {
    registerFront(file.default);
}

const pending: Record<string, Promise<void>> = {};

// A module that fails to load never blocks Gestionara or the other modules
export async function loadModuleFronts(installed: InstalledModuleInfo[]): Promise<void> {
    await Promise.all(installed.map((info) => {
        if (!info.enabled || !info.front || MODULE_FRONTS[info.name]) {
            return undefined;
        }
        pending[info.name] ??= loadModuleFront(info.name, info.front)
            .then(registerFront)
            .catch((error) => console.error(error))
            .finally(() => { delete pending[info.name]; });
        return pending[info.name];
    }));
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
