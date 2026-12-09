/**
-> Gestionara - SiteRepository.tsx
-> Site settings, style, identity and menus API
-> Copyright (c) Voxeling. All rights reserved.
**/

import { apiFetch } from '../api';

export type MenuLocation = 'header' | 'footer';

export type MenuItem = {
    id: number;
    location: MenuLocation;
    language: string;
    label: string;
    page: number | null;
    page_title: string | null;
    url: string;
    order: number;
}

export type MenuItemData = Omit<MenuItem, 'id' | 'page_title'>

export type LanguageOption = {
    code: string;
    name: string;
}

export type SiteSettings = {
    validation_enabled: boolean;
    languages: string[];
    available_languages: LanguageOption[];
    default_language: string;
}

export type SiteSettingsUpdate = Partial<Pick<SiteSettings, 'validation_enabled' | 'languages'>>

export type Corners = 'square' | 'soft' | 'round';

export type BarShape = 'rounded' | 'straight';

export type SiteStyle = {
    site_name: string;
    logo: number | null;
    logo_url: string | null;
    favicon: number | null;
    favicon_url: string | null;
    primary_color: string;
    background_color: string;
    text_color: string;
    body_font: string;
    heading_font: string;
    corners: Corners;
    header_color: string;
    header_shape: BarShape;
    header_sticky: boolean;
    footer_color: string;
    footer_shape: BarShape;
    footer_text: string;
    facebook_url: string;
    instagram_url: string;
    linkedin_url: string;
    font_url: string;
    variables: Record<string, string>;
    fonts: { key: string; label: string }[];
}

export type SiteStyleUpdate = Omit<SiteStyle, 'logo_url' | 'favicon_url' | 'font_url' | 'variables' | 'fonts'>

export type SiteIdentity = {
    company_name: string;
    legal_form: string;
    address: string;
    email: string;
    phone: string;
    siren: string;
    registration: string;
    naf_code: string;
    vat_number: string;
    vat_exempt: boolean;
    publisher: string;
    host_name: string;
    host_address: string;
    host_phone: string;
    host_url: string;
    description: string;
    home_page: number | null;
    home_page_title: string | null;
    // Mandatory legal fields still empty
    missing_legal_fields: string[];
}

export type SiteIdentityUpdate = Partial<Omit<SiteIdentity, 'home_page_title' | 'missing_legal_fields'>>

export default class SiteRepository
{
    public async getIdentity(): Promise<SiteIdentity> {
        return apiFetch('/api/gestionara/identity/');
    }

    public async updateIdentity(data: SiteIdentityUpdate): Promise<SiteIdentity> {
        return apiFetch('/api/gestionara/identity/', {
            method: 'PATCH',
            body: JSON.stringify(data),
        });
    }

    public async getStyle(): Promise<SiteStyle> {
        return apiFetch('/api/gestionara/style/');
    }

    public async updateStyle(data: Partial<SiteStyleUpdate>): Promise<SiteStyle> {
        return apiFetch('/api/gestionara/style/', {
            method: 'PATCH',
            body: JSON.stringify(data),
        });
    }

    public async getSettings(): Promise<SiteSettings> {
        return apiFetch('/api/gestionara/settings/');
    }

    public async updateSettings(data: SiteSettingsUpdate): Promise<SiteSettings> {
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
