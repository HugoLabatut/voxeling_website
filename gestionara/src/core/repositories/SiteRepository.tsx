import { apiFetch } from '../api';

export type MenuLocation = 'header' | 'footer';

export type MenuItem = {
    id: number;
    location: MenuLocation;
    label: string;
    page: number | null;
    page_title: string | null;
    url: string;
    order: number;
}

export type MenuItemData = Omit<MenuItem, 'id' | 'page_title'>

export type SiteSettings = {
    validation_enabled: boolean;
}

export default class SiteRepository
{
    public async getSettings(): Promise<SiteSettings> {
        return apiFetch('/api/gestionara/settings/');
    }

    public async updateSettings(data: SiteSettings): Promise<SiteSettings> {
        return apiFetch('/api/gestionara/settings/', {
            method: 'PATCH',
            body: JSON.stringify(data),
        });
    }

    public async getMenuItems(): Promise<MenuItem[]> {
        return apiFetch('/api/gestionara/menus/');
    }

    public async createMenuItem(data: MenuItemData): Promise<MenuItem> {
        return apiFetch('/api/gestionara/menus/', {
            method: 'POST',
            body: JSON.stringify(data),
        });
    }

    public async updateMenuItem(id: number, data: Partial<MenuItemData>): Promise<MenuItem> {
        return apiFetch(`/api/gestionara/menus/${id}/`, {
            method: 'PATCH',
            body: JSON.stringify(data),
        });
    }

    public async deleteMenuItem(id: number): Promise<void> {
        return apiFetch(`/api/gestionara/menus/${id}/`, { method: 'DELETE' });
    }
}
