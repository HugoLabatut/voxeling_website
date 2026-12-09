/**
-> Gestionara - SiteSettingsPage.tsx
-> Global settings: validation workflow, languages and menus
-> Copyright (c) Voxeling. All rights reserved.
**/

import { useEffect, useState } from 'react';
import SiteRepository, { type LanguageOption } from '../core/repositories/SiteRepository';
import { forgetSiteSettings } from '../core/siteLanguages';
import MenusEditor from '../components/MenusEditor';

export default function SiteSettingsPage() {
    const [validationEnabled, setValidationEnabled] = useState(false);
    const [languages, setLanguages] = useState<string[]>([]);
    const [availableLanguages, setAvailableLanguages] = useState<LanguageOption[]>([]);
    const [defaultLanguage, setDefaultLanguage] = useState('fr');
    const [error, setError] = useState('');
    const [message, setMessage] = useState('');

    useEffect(() => {
        new SiteRepository()
        .getSettings()
        .then((settings) => {
            setValidationEnabled(settings.validation_enabled);
            setLanguages(settings.languages);
            setAvailableLanguages(settings.available_languages);
            setDefaultLanguage(settings.default_language);
        })
        .catch(() => setError('Impossible de charger les paramètres.'))
    }, []);

    async function toggleValidation(enabled: boolean) {
        setError('');
        setMessage('');

        try {
            const settings = await new SiteRepository().updateSettings({ validation_enabled: enabled });
            setValidationEnabled(settings.validation_enabled);
            setMessage(settings.validation_enabled ? 'Circuit de validation activé.' : 'Circuit de validation désactivé.');
        } catch (err) {
            setError(err instanceof Error ? err.message : 'La modification a échoué.');
        }
    }

    async function toggleLanguage(code: string, enabled: boolean) {
        setError('');
        setMessage('');

        try {
            const settings = await new SiteRepository().updateSettings({
                languages: enabled ? [...languages, code] : languages.filter((language) => language !== code),
            });
            setLanguages(settings.languages);
            forgetSiteSettings();
            const name = availableLanguages.find((option) => option.code === code)?.name ?? code;
            setMessage(enabled ? `${name} : langue ouverte aux visiteurs.` : `${name} : langue fermée aux visiteurs.`);
        } catch (err) {
            setError(err instanceof Error ? err.message : 'La modification a échoué.');
        }
    }

    return(
        <div className="page">
            <h2>Paramètres du site</h2>

            <h3>Circuit de validation</h3>
            <div className="gestionara-form">
                <div className="gestionara-form-row">
                    <label className="gestionara-form-label" htmlFor="validation_enabled">Relecture obligatoire avant publication : </label>
                    <input className="gestionara-form-checkbox" type="checkbox" id="validation_enabled" checked={validationEnabled} onChange={(event) => toggleValidation(event.target.checked)} />
                </div>
                <p>
                    Activé, seuls les administrateurs et les membres du groupe <b>Publisher</b> publient les pages.
                    Les membres du groupe <b>Reviewer</b> peuvent renvoyer une page en brouillon.
                </p>
            </div>
            {error && <p role="alert" className="page-error">{error}</p>}
            {message && <p role="status">{message}</p>}

            <h3>Langues du site</h3>
            <div className="gestionara-form">
                {availableLanguages.map((option) => (
                    <div key={option.code} className="gestionara-form-row">
                        <label className="gestionara-form-label" htmlFor={`language-${option.code}`}>
                            {option.name}{option.code === defaultLanguage ? ' (langue par défaut)' : ` (adresses en /${option.code}/)`} :
                        </label>
                        <input
                            className="gestionara-form-checkbox"
                            type="checkbox"
                            id={`language-${option.code}`}
                            disabled={option.code === defaultLanguage}
                            checked={option.code === defaultLanguage || languages.includes(option.code)}
                            onChange={(event) => toggleLanguage(option.code, event.target.checked)}
                        />
                    </div>
                ))}
                <p>
                    Une langue ouverte apparaît dans le choix de langue du site. Traduisez les pages depuis « Contenus »
                    et créez les menus de chaque langue ci-dessous.
                </p>
            </div>

            <h3>Menus du site</h3>
            <MenusEditor />
        </div>
    );
}
