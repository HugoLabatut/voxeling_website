import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react';
import ModuleRepository, { type InstalledModuleInfo } from '../core/repositories/ModuleRepository';
import { activeModules } from '../core/modules';
import { ModulesContext } from '../core/modulesContext';

// Charge l'état des modules une fois pour tout Gestionara (menu, pages, éditeur, accueil)
export default function ModulesProvider({ children }: { children: ReactNode }) {
    const [installed, setInstalled] = useState<InstalledModuleInfo[]>([]);

    const reload = useCallback(() => {
        new ModuleRepository().getModules().then(setInstalled).catch(() => setInstalled([]));
    }, []);

    useEffect(reload, [reload]);

    const state = useMemo(() => ({ installed, active: activeModules(installed), reload }), [installed, reload]);

    return <ModulesContext.Provider value={state}>{children}</ModulesContext.Provider>;
}
