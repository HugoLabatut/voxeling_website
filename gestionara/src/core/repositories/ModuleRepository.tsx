/**
-> Gestionara - ModuleRepository.tsx
-> Installed modules API
-> Copyright (c) Voxeling. All rights reserved.
**/

import { apiFetch } from '../api';
import type { ModuleFrontAssets } from '../moduleRuntime';

export type ModuleRole = 'Employee' | 'Reviewer' | 'Publisher';

export type ModulePermissionInfo = {
    codename: string;
    label: string;
    groups: ModuleRole[];
}

export type InstalledModuleInfo = {
    name: string;
    label: string;
    description: string;
    version: string;
    author: string;
    dependencies: string[];
    enabled: boolean;
    granted: string[];
    // Prebuilt screens to load; null if there are none or if they are compiled with Gestionara
    front: ModuleFrontAssets | null;
    // Admins only: roles granted each permission
    permissions?: ModulePermissionInfo[];
}

export default class ModuleRepository
{
    public async getModules(): Promise<InstalledModuleInfo[]> {
        return apiFetch('/api/gestionara/installed-modules/');
    }

    public async updateModule(name: string, data: { enabled?: boolean; permissions?: Record<string, ModuleRole[]> }): Promise<InstalledModuleInfo> {
        return apiFetch(`/api/gestionara/installed-modules/${name}/`, {
            method: 'PATCH',
            body: JSON.stringify(data),
        });
    }
}
