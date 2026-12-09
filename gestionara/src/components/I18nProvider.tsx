/**
-> Gestionara - I18nProvider.tsx
-> Back office language provider
-> Copyright (c) Voxeling. All rights reserved.
**/

import { useEffect, useMemo, useState, type ReactNode } from 'react';
import UserRepository from '../core/repositories/UserRepository';
import { I18nContext, LANGUAGE_KEY, isInterfaceLanguage, makeI18n, type InterfaceLanguage } from '../core/i18n';

// The user's preferred language, also kept in this browser so it shows right on load
export default function I18nProvider({ children }: { children: ReactNode }) {
    const [language, setLanguageState] = useState<InterfaceLanguage>(() => {
        const saved = localStorage.getItem(LANGUAGE_KEY);
        return isInterfaceLanguage(saved) ? saved : 'fr';
    });

    useEffect(() => {
        new UserRepository()
        .getCurrentUser()
        .then((user) => {
            if (isInterfaceLanguage(user.language)) {
                setLanguageState(user.language);
            }
        })
        .catch(() => {})
    }, []);

    useEffect(() => {
        localStorage.setItem(LANGUAGE_KEY, language);
        document.documentElement.lang = language;
    }, [language]);

    const i18n = useMemo(() => makeI18n(language, setLanguageState), [language]);

    return <I18nContext.Provider value={i18n}>{children}</I18nContext.Provider>;
}
