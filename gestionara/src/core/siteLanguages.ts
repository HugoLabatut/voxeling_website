import { useEffect, useState } from 'react';
import SiteRepository, { type SiteSettings } from './repositories/SiteRepository';

// Les langues du site changent rarement : chargées une fois, rechargées après un enregistrement
let request: Promise<SiteSettings> | null = null;

export function loadSiteSettings(): Promise<SiteSettings> {
    request ??= new SiteRepository().getSettings();
    return request;
}

export function forgetSiteSettings() {
    request = null;
}

// Adresse publique d'une page : sans préfixe dans la langue par défaut, /en/... sinon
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
