/**
-> Gestionara - ModulesProvider.tsx
-> Loads the module state for the whole back office
-> Copyright (c) Voxeling. All rights reserved.
**/

import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react';
import ModuleRepository, { type InstalledModuleInfo } from '../core/repositories/ModuleRepository';
import { activeModules, loadModuleFronts } from '../core/modules';
import { ModulesContext } from '../core/modulesContext';

export default function ModulesProvider({ children }: { children: ReactNode }) {
    const [installed, setInstalled] = useState<InstalledModuleInfo[]>([]);

    const reload = useCallback(() => {
        new ModuleRepository().getModules()
            .then(async (modules) => {
                await loadModuleFronts(modules);
                setInstalled(modules);
            })
            .catch(() => setInstalled([]));
    }, []);

    useEffect(reload, [reload]);

    const state = useMemo(() => ({ installed, active: activeModules(installed), reload }), [installed, reload]);

    return <ModulesContext.Provider value={state}>{children}</ModulesContext.Provider>;
}
