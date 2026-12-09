/**
-> Gestionara - ContentPage.tsx
-> Pages list with their translations
-> Copyright (c) Voxeling. All rights reserved.
**/

import { Edit, Eye, Languages, PlusCircle, Trash } from 'lucide-react';
import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import PageRepository, { PAGE_STATUS_LABELS, type PageSummary } from '../core/repositories/PageRepository';
import AddPageWdw from '../components/AddPageWdw';
import DeletePageWdw from '../components/DeletePageWdw';
import TranslatePageWdw from '../components/TranslatePageWdw';
import { pagePath, useSiteLanguages } from '../core/siteLanguages';

export default function ContentPage() {
    const [pages, setPages] = useState<PageSummary[]>([]);
    const [error, setError] = useState('');
    const [loading, setLoading] = useState(true);
    const [addPage, setAddPage] = useState(false);
    const [deletePage, setDeletePage] = useState<PageSummary | null>(null);
    const [translatePage, setTranslatePage] = useState<PageSummary | null>(null);
    const navigate = useNavigate();
    const siteLanguages = useSiteLanguages();
    const defaultLanguage = siteLanguages?.default_language ?? 'fr';

    function languageName(code: string): string {
        return siteLanguages?.available_languages.find((option) => option.code === code)?.name ?? code;
    }

    // A page and its translations form a group: the original first
    function groupOf(page: PageSummary): number {
        return page.translation_of ?? page.id;
    }

    function missingLanguages(page: PageSummary) {
        const translated = pages.filter((other) => groupOf(other) === groupOf(page)).map((other) => other.language);
        return (siteLanguages?.available_languages ?? []).filter((option) => !translated.includes(option.code));
    }

    const sortedPages = [...pages].sort((first, second) => {
        const firstRoot = pages.find((page) => page.id === groupOf(first)) ?? first;
        const secondRoot = pages.find((page) => page.id === groupOf(second)) ?? second;
        return firstRoot.title.localeCompare(secondRoot.title) || groupOf(first) - groupOf(second) || Number(first.translation_of !== null) - Number(second.translation_of !== null);
    });

    useEffect(() => {
        new PageRepository()
        .getPages()
        .then(setPages)
        .catch(() => setError('Impossible de charger les pages.'))
        .finally(() => setLoading(false))
    }, []);

    return(
        <div className="page">
            <h2>Contenus du site</h2>
            <p>Vous pouvez créer, éditer ou supprimer des pages de votre site.</p>
            {error && <p role="alert">{error}</p>}
            {loading && <p>Chargement...</p>}
            {!loading && !error && (
                <table>
                    <thead>
                        <tr>
                            <th>Titre</th>
                            <th>Langue</th>
                            <th>Adresse</th>
                            <th>Statut</th>
                            <th>Auteur</th>
                            <th>Dernière modification</th>
                            <th>Actions</th>
                        </tr>
                    </thead>
                    <tbody>
                        {pages.length === 0 && (
                            <tr>
                                <td colSpan={7}>Aucune page pour le moment.</td>
                            </tr>
                        )}
                        {sortedPages.map((page) => (
                            <tr key={page.id} className={page.translation_of ? 'page-translation-row' : undefined}>
                                <td>{page.translation_of ? <span className="page-translation-mark" aria-hidden="true">↳ </span> : null}{page.title}</td>
                                <td lang={page.language}>{languageName(page.language)}</td>
                                <td>{pagePath(page.slug, page.language, defaultLanguage)}</td>
                                <td>{PAGE_STATUS_LABELS[page.status]}{page.is_live ? ' (en ligne)' : ''}</td>
                                <td>{page.author ?? 'Inconnu'}</td>
                                <td>{new Date(page.updated_at).toLocaleString('fr-FR')}</td>
                                <td>
                                    <button type="button" className="btn-prim" aria-label={`Modifier ${page.title}`} onClick={() => navigate(`/content/${page.id}`)}><Edit size={18} aria-hidden="true" /></button>
                                    <a className="btn-prim" aria-label={`Prévisualiser ${page.title}`} href={`/gestionara/preview/${page.id}/`} target="_blank" rel="noreferrer"><Eye size={18} aria-hidden="true" /></a>
                                    {missingLanguages(page).length > 0 && (
                                        <button type="button" className="btn-prim" aria-label={`Traduire ${page.title}`} title="Traduire" onClick={() => setTranslatePage(page)}><Languages size={18} aria-hidden="true" /></button>
                                    )}
                                    <button type="button" className="btn-dan" aria-label={`Supprimer ${page.title}`} onClick={() => setDeletePage(page)}><Trash size={18} aria-hidden="true" /></button>
                                </td>
                            </tr>
                        ))}
                        <tr id="table-actions">
                            <td colSpan={6}>Nombre de pages : {pages.length}</td>
                            <td><button type="button" className="btn-prim" aria-label="Ajouter une page" onClick={() => setAddPage(true)}><PlusCircle size={18} aria-hidden="true" /></button></td>
                        </tr>
                    </tbody>
                </table>
            )}
            {addPage && (
                <AddPageWdw
                    onClose={() => setAddPage(false)}
                    onCreated={(page) => navigate(`/content/${page.id}`)}
                />
            )}
            {translatePage && siteLanguages && (
                <TranslatePageWdw
                    page={translatePage}
                    languages={missingLanguages(translatePage)}
                    enabledLanguages={siteLanguages.languages}
                    onClose={() => setTranslatePage(null)}
                    onTranslated={(page) => navigate(`/content/${page.id}`)}
                />
            )}
            {deletePage && (
                <DeletePageWdw
                    id={deletePage.id}
                    title={deletePage.title}
                    onClose={() => setDeletePage(null)}
                    onDeleted={(deletedId) => {
                        setPages((currentPages) =>
                            currentPages.filter((page) => page.id !== deletedId)
                        )
                    }}
                />
            )}
        </div>
    );
}
