/**
-> Gestionara - AddPageWdw.tsx
-> Dialog to create a page
-> Copyright (c) Voxeling. All rights reserved.
**/

import PageRepository, { type PageDetail } from "../core/repositories/PageRepository";
import { CircleX } from "lucide-react";
import { useState, type SubmitEvent } from 'react';
import { slugify } from '../core/slugify';
import { useSiteLanguages } from '../core/siteLanguages';

type AddPageWdwProps = {
    onClose: () => void;
    onCreated: (page: PageDetail) => void;
}

export default function AddPageWdw({
    onClose,
    onCreated,
}: AddPageWdwProps) {
    const [title, setTitle] = useState('');
    const [slug, setSlug] = useState('');
    const [slugEdited, setSlugEdited] = useState(false);
    const [language, setLanguage] = useState('');
    const siteLanguages = useSiteLanguages();
    const [error, setError] = useState('');

    async function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
        event.preventDefault();

        try {
            const page = await new PageRepository().createPage(title, slug, language || siteLanguages?.default_language || 'fr');
            onCreated(page);
        } catch (err) {
            setError(err instanceof Error ? err.message : 'La création de la page a échoué.');
        }
    }

    return(
        <div className="basic-window-backdrop">
            <div className="basic-window" role="dialog" aria-modal="true">
                <div className="basic-window-titlebar">
                    <p className="basic-window-title">Ajouter une page</p>
                    <button className="btn-dan" type="button" aria-label="Fermer" onClick={onClose}><CircleX size={18} aria-hidden="true"/></button>
                </div>
                <div className="basic-window-content">
                    {error && <p role="alert">{error}</p>}
                    <form onSubmit={handleSubmit} className="gestionara-form">
                        <div className="gestionara-form-row">
                            <label htmlFor="page-title" className="gestionara-form-label">Titre : </label>
                            <input
                                type="text"
                                id="page-title"
                                className="gestionara-form-textinput"
                                required
                                value={title}
                                onChange={(event) => {
                                    setTitle(event.target.value);
                                    if (!slugEdited) {
                                        setSlug(slugify(event.target.value));
                                    }
                                }}
                            />
                        </div>
                        <div className="gestionara-form-row">
                            <label htmlFor="page-slug" className="gestionara-form-label">Adresse : </label>
                            <input
                                type="text"
                                id="page-slug"
                                className="gestionara-form-textinput"
                                required
                                pattern="[a-z0-9\-]+"
                                value={slug}
                                onChange={(event) => {
                                    setSlug(event.target.value);
                                    setSlugEdited(true);
                                }}
                            />
                        </div>
                        {siteLanguages && siteLanguages.available_languages.length > 1 && (
                            <div className="gestionara-form-row">
                                <label htmlFor="page-language" className="gestionara-form-label">Langue : </label>
                                <select id="page-language" value={language || siteLanguages.default_language} onChange={(event) => setLanguage(event.target.value)}>
                                    {siteLanguages.available_languages.map((option) => (
                                        <option key={option.code} value={option.code}>{option.name}</option>
                                    ))}
                                </select>
                            </div>
                        )}
                        <hr />
                        <div className="gestionara-form-row">
                            <button className="btn-prim" type="submit">Créer la page</button>
                        </div>
                    </form>
                </div>
            </div>
        </div>
    );
}
