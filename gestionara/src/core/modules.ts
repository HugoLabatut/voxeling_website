import type { GestionaraModule, ModuleBlockDefinition } from '../sdk';
import type { InstalledModuleInfo } from './repositories/ModuleRepository';
import type { ModulesState } from './modulesContext';
import { registerTranslations } from './i18n';

// Partie front des modules : modules/<nom>/front/index.tsx, compilée avec Gestionara.
// Elle ne s'affiche que si le serveur dit le module installé et activé.
const loaded = import.meta.glob<{ default: GestionaraModule }>('../../../modules/*/front/index.tsx', { eager: true });

export const MODULE_FRONTS: Record<string, GestionaraModule> = Object.fromEntries(
    Object.values(loaded).map((file) => [file.default.name, file.default])
);

for (const module of Object.values(MODULE_FRONTS)) {
    if (module.translations?.en) {
        registerTranslations('en', module.translations.en);
    }
}

// Bloc d'un module à partir de son type complet "<module>.<bloc>"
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
