/**
-> Gestionara - PageEditorPage.tsx
-> Page editing: content, status and page settings
-> Copyright (c) Voxeling. All rights reserved.
**/

import { ArrowLeft, Eye, Save } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import PageRepository, { PAGE_STATUS_LABELS, type PageDetail, type PageStatus, type PageUpdate } from '../core/repositories/PageRepository';
import MediaRepository, { type MediaItem } from '../core/repositories/MediaRepository';
import UserRepository, { type UserResponse } from '../core/repositories/UserRepository';
import BlockEditor from '../components/BlockEditor';
import { pagePath, useSiteLanguages } from '../core/siteLanguages';

type StatusAction = {
    status: PageStatus;
    label: string;
}

function availableActions(page: PageDetail, user: UserResponse): StatusAction[] {
    const actions: StatusAction[] = [];

    if (page.status === 'draft' && user.validation_enabled) {
        actions.push({ status: 'review', label: 'Envoyer en relecture' });
    }
    if (user.can_publish && page.status !== 'published') {
        actions.push({ status: 'published', label: 'Publier maintenant' });
    }
    if (page.status === 'review' && user.can_review) {
        actions.push({ status: 'draft', label: 'Renvoyer en brouillon' });
    }
    if (['published', 'scheduled', 'archived'].includes(page.status) && user.can_publish) {
        actions.push({ status: 'draft', label: 'Repasser en brouillon' });
    }
    if (['published', 'scheduled'].includes(page.status) && user.can_publish) {
        actions.push({ status: 'archived', label: 'Archiver' });
    }
    return actions;
}

function toDraft(page: PageDetail): Required<PageUpdate> {
    return {
        title: page.title,
        slug: page.slug,
        content: page.content,
        seo_title: page.seo_title,
        seo_description: page.seo_description,
        noindex: page.noindex,
        custom_css: page.custom_css,
        custom_js: page.custom_js,
    };
}

export default function PageEditorPage() {
    const { pageId } = useParams();
    const id = Number(pageId);

    const [page, setPage] = useState<PageDetail | null>(null);
    const [user, setUser] = useState<UserResponse | null>(null);
    const [media, setMedia] = useState<MediaItem[]>([]);
    const [draft, setDraft] = useState<Required<PageUpdate> | null>(null);
    const [dirty, setDirty] = useState(false);
    const [scheduledAt, setScheduledAt] = useState('');
    const [error, setError] = useState('');
    const [message, setMessage] = useState('');
    const siteLanguages = useSiteLanguages();

    function languageName(code: string): string {
        return siteLanguages?.available_languages.find((option) => option.code === code)?.name ?? code;
    }

    const loadMedia = useCallback(() => {
        new MediaRepository()
        .getMedia()
        .then(setMedia)
        .catch(() => setError('Impossible de charger la médiathèque.'))
    }, []);

    useEffect(() => {
        Promise.all([
            new PageRepository().getPage(id),
            new UserRepository().getCurrentUser(),
        ])
        .then(([loadedPage, currentUser]) => {
            setPage(loadedPage);
            setDraft(toDraft(loadedPage));
            setUser(currentUser);
        })
        .catch(() => setError('Impossible de charger cette page.'))
        loadMedia();
    }, [id, loadMedia]);

    if (!page || !user || !draft) {
        return(
            <div className="page">
                {error ? <p role="alert">{error}</p> : <p>Chargement...</p>}
            </div>
        );
    }

    const locked = ['published', 'scheduled'].includes(page.status) && !user.can_publish;

    function edit(changes: PageUpdate) {
        setDraft((current) => current && { ...current, ...changes });
        setDirty(true);
    }

    async function handleSave() {
        if (!draft) {
            return;
        }
        setError('');
        setMessage('');

        try {
            const savedPage = await new PageRepository().updatePage(id, draft);
            setPage(savedPage);
            setDraft(toDraft(savedPage));
            setDirty(false);
            setMessage('Page enregistrée.');
        } catch (err) {
            setError(err instanceof Error ? err.message : "L'enregistrement a échoué.");
        }
    }

    async function changeStatus(status: PageStatus, publishedAt: string | null = null) {
        setError('');
        setMessage('');

        try {
            const updatedPage = await new PageRepository().setStatus(id, status, publishedAt);
            setPage(updatedPage);
            setMessage(`Statut : ${PAGE_STATUS_LABELS[updatedPage.status]}.`);
        } catch (err) {
            setError(err instanceof Error ? err.message : 'Le changement de statut a échoué.');
        }
    }

    return(
        <div className="page">
            <Link to="/content" className="page-back-link"><ArrowLeft size={18} aria-hidden="true" /> Retour aux contenus</Link>

            <div className="page-status-bar">
                <span>
                    Statut : <b>{PAGE_STATUS_LABELS[page.status]}</b>
                    {page.is_live ? ' (en ligne)' : ''}
                    {page.status === 'scheduled' && page.published_at && ` le ${new Date(page.published_at).toLocaleString('fr-FR')}`}
                </span>
                <button type="button" className="btn-prim" disabled={locked || !dirty} onClick={handleSave}><Save size={18} aria-hidden="true" /> {dirty ? 'Enregistrer' : 'Enregistré'}</button>
                <a className="btn-prim" href={`/gestionara/preview/${page.id}/`} target="_blank" rel="noreferrer"><Eye size={18} aria-hidden="true" /> Prévisualiser</a>
                {availableActions(page, user).map((action) => (
                    <button key={action.label} type="button" className="btn-prim" disabled={dirty} onClick={() => changeStatus(action.status)}>{action.label}</button>
                ))}
                {user.can_publish && page.status !== 'published' && (
                    <span className="page-schedule">
                        <input type="datetime-local" aria-label="Date de publication programmée" value={scheduledAt} onChange={(event) => setScheduledAt(event.target.value)} />
                        <button type="button" className="btn-prim" disabled={dirty || !scheduledAt} onClick={() => changeStatus('scheduled', new Date(scheduledAt).toISOString())}>Programmer</button>
                    </span>
                )}
            </div>
            {dirty && <p>Enregistrez vos modifications avant de changer le statut.</p>}
            {locked && <p role="status">Cette page est en ligne : seul un publieur peut la modifier.</p>}
            {error && <p role="alert" className="page-error">{error}</p>}
            {message && <p role="status">{message}</p>}

            <fieldset disabled={locked} className="page-editor-fieldset">
                <BlockEditor
                    title={draft.title}
                    blocks={draft.content}
                    media={media}
                    language={page.language}
                    canEditSite={user.is_staff}
                    onTitleChange={(title) => edit({ title })}
                    onChange={(content) => edit({ content })}
                    onMediaChanged={loadMedia}
                    sidebar={
                        <>
                        <div className="editor-sidebar-section">
                            <h3>Paramètres de la page</h3>
                            <label htmlFor="slug">Adresse</label>
                            <input className="gestionara-form-textinput" type="text" id="slug" required pattern="[a-z0-9\-]+" aria-describedby="page-path" value={draft.slug} onChange={(event) => edit({ slug: event.target.value })} />
                            <small id="page-path">
                                {languageName(page.language)} · {pagePath(draft.slug, page.language, siteLanguages?.default_language ?? 'fr')}
                            </small>
                            <label htmlFor="seo_title">Titre pour les moteurs de recherche</label>
                            <input className="gestionara-form-textinput" type="text" id="seo_title" maxLength={255} placeholder={draft.title} value={draft.seo_title} onChange={(event) => edit({ seo_title: event.target.value })} />
                            <label htmlFor="seo_description">Description</label>
                            <textarea className="gestionara-form-textarea" id="seo_description" maxLength={300} rows={4} value={draft.seo_description} onChange={(event) => edit({ seo_description: event.target.value })} />
                            <label>
                                <input className="gestionara-form-checkbox" type="checkbox" checked={draft.noindex} onChange={(event) => edit({ noindex: event.target.checked })} /> Masquer aux moteurs de recherche
                            </label>
                        </div>
                        {user.is_staff && (
                            <section className="editor-sidebar-section editor-custom-code" aria-labelledby="custom-code-title">
                                <h3 id="custom-code-title">Code personnalisé (CSS et JS)</h3>
                                <label htmlFor="custom_css">CSS</label>
                                <textarea className="gestionara-form-textarea editor-code" id="custom_css" rows={4} spellCheck={false} placeholder="main h1 { color: #c0392b; }" value={draft.custom_css} onChange={(event) => edit({ custom_css: event.target.value })} />
                                <label htmlFor="custom_js">JavaScript</label>
                                <textarea className="gestionara-form-textarea editor-code" id="custom_js" rows={4} spellCheck={false} aria-describedby="custom-code-help" value={draft.custom_js} onChange={(event) => edit({ custom_js: event.target.value })} />
                                <small id="custom-code-help">
                                    Ajouté à cette page sur le site et dans la prévisualisation, pas dans l'éditeur. Pour passer devant le style du site, préfixez vos règles par main. Le JavaScript s'exécute chez chaque visiteur : n'y collez que du code dont vous connaissez l'origine.
                                </small>
                            </section>
                        )}
                        </>
                    }
                />
            </fieldset>
        </div>
    );
}
