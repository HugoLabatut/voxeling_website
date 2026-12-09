/**
-> Gestionara - siteLanguages.ts
-> Site languages and public page paths
-> Copyright (c) Voxeling. All rights reserved.
**/

import { useEffect, useState } from 'react';
import SiteRepository, { type SiteSettings } from './repositories/SiteRepository';

// Site languages rarely change: loaded once, reloaded after a save
let request: Promise<SiteSettings> | null = null;

export function loadSiteSettings(): Promise<SiteSettings> {
    request ??= new SiteRepository().getSettings();
    return request;
}

export function forgetSiteSettings() {
    request = null;
}

// No prefix in the default language, /en/... otherwise
export function pagePath(slug: string, language: string, defaultLanguage: string): string {
    return language === defaultLanguage ? `/${slug}/` : `/${language}/${slug}/`;
}

export function useSiteLanguages(): SiteSettings | null {
    const [settings, setSettings] = useState<SiteSettings | null>(null);

    useEffect(() => {
        loadSiteSettings()
        .then(setSettings)
        .catch(() => forgetSiteSettings())
    }, []);

    return settings;
}
