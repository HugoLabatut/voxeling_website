/**
-> Gestionara - TranslatePageWdw.tsx
-> Dialog to translate a page into another language
-> Copyright (c) Voxeling. All rights reserved.
**/

import PageRepository, { type PageDetail, type PageSummary } from "../core/repositories/PageRepository";
import type { LanguageOption } from "../core/repositories/SiteRepository";
import { CircleX, Languages } from "lucide-react";
import { useState, type SubmitEvent } from 'react';

type TranslatePageWdwProps = {
    page: PageSummary;
    languages: LanguageOption[];
    enabledLanguages: string[];
    onClose: () => void;
    onTranslated: (page: PageDetail) => void;
}

export default function TranslatePageWdw({
    page,
    languages,
    enabledLanguages,
    onClose,
    onTranslated,
}: TranslatePageWdwProps) {
    const [language, setLanguage] = useState(languages[0]?.code ?? '');
    const [error, setError] = useState('');

    async function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
        event.preventDefault();

        try {
            const translated = await new PageRepository().translatePage(page.id, language);
            onTranslated(translated);
        } catch (err) {
            setError(err instanceof Error ? err.message : 'La traduction de la page a échoué.');
        }
    }

    return(
        <div className="basic-window-backdrop">
            <div className="basic-window" role="dialog" aria-modal="true" aria-labelledby="translate-page-title">
                <div className="basic-window-titlebar">
                    <p className="basic-window-title" id="translate-page-title">Traduire « {page.title} »</p>
                    <button className="btn-dan" type="button" aria-label="Fermer" onClick={onClose}><CircleX size={18} aria-hidden="true"/></button>
                </div>
                <div className="basic-window-content">
                    {error && <p role="alert">{error}</p>}
                    <form onSubmit={handleSubmit} className="gestionara-form">
                        <div className="gestionara-form-row">
                            <label htmlFor="translate-language" className="gestionara-form-label">Langue : </label>
                            <select id="translate-language" value={language} onChange={(event) => setLanguage(event.target.value)}>
                                {languages.map((option) => (
                                    <option key={option.code} value={option.code}>
                                        {option.name}{enabledLanguages.includes(option.code) ? '' : ' (pas encore ouverte aux visiteurs)'}
                                    </option>
                                ))}
                            </select>
                        </div>
                        <p>La page est copiée en brouillon dans cette langue : traduisez ses textes dans l'éditeur, puis publiez-la.</p>
                        <hr />
                        <div className="gestionara-form-row">
                            <button className="btn-prim" type="submit"><Languages size={18} aria-hidden="true" /> Créer la traduction</button>
                        </div>
                    </form>
                </div>
            </div>
        </div>
    );
}
