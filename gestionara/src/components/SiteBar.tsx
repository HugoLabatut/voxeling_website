/**
-> Gestionara - SiteBar.tsx
-> Site header and footer in the page editor: live preview and shared settings
-> Copyright (c) Voxeling. All rights reserved.
**/

import { Save } from 'lucide-react';
import { useState, type CSSProperties, type KeyboardEvent } from 'react';
import { Link } from 'react-router-dom';
import SiteRepository, { type BarShape, type MenuItem, type MenuLocation, type SiteStyle, type SiteStyleUpdate } from '../core/repositories/SiteRepository';
import type { PageSummary } from '../core/repositories/PageRepository';
import { readableTextOn } from '../core/colors';
import { MenuItemsEditor } from './MenusEditor';

const BAR_SHAPES: Record<BarShape, string> = {
    rounded: 'Arrondie',
    straight: 'Droite',
};

const SOCIAL_LINKS: { field: 'facebook_url' | 'instagram_url' | 'linkedin_url'; label: string }[] = [
    { field: 'facebook_url', label: 'Facebook' },
    { field: 'instagram_url', label: 'Instagram' },
    { field: 'linkedin_url', label: 'LinkedIn' },
];

// Links the footer template always shows (templates/footer.html)
const FOOTER_FIXED_LINKS = ['Mentions légales', 'Politique de confidentialité', 'Plan de site'];

type BarFields = Partial<Pick<SiteStyleUpdate,
    'header_color' | 'header_shape' | 'header_sticky' | 'footer_color' | 'footer_shape' | 'footer_text' | 'facebook_url' | 'instagram_url' | 'linkedin_url'
>>;

type SiteBarProps = {
    location: MenuLocation;
    siteStyle: SiteStyle;
    language: string;
    menuItems: MenuItem[];
    pages: PageSummary[];
    canEdit: boolean;
    selected: boolean;
    onSelect: () => void;
    onStyleSaved: (style: SiteStyle) => void;
    onMenuItemsChange: (update: (items: MenuItem[]) => MenuItem[]) => void;
}

export default function SiteBar({ location, siteStyle, language, menuItems, pages, canEdit, selected, onSelect, onStyleSaved, onMenuItemsChange }: SiteBarProps) {
    const [draft, setDraft] = useState<BarFields>({});
    const [error, setError] = useState('');
    const [message, setMessage] = useState('');
    const style = { ...siteStyle, ...draft };
    const dirty = Object.keys(draft).length > 0;
    const isHeader = location === 'header';
    const label = isHeader ? 'En-tête du site' : 'Pied de page du site';

    const background = isHeader ? (style.header_color || style.primary_color) : style.footer_color;
    const barStyle = { '--site-bar-background': background, '--site-bar-text': readableTextOn(background) } as CSSProperties;
    const links = menuItems
        .filter((item) => item.location === location && item.language === language)
        .sort((first, second) => first.order - second.order || first.id - second.id)
        .map((item) => item.label);

    function edit(changes: BarFields) {
        setDraft((current) => ({ ...current, ...changes }));
        setMessage('');
    }

    async function handleSave() {
        setError('');
        try {
            const saved = await new SiteRepository().updateStyle(draft);
            onStyleSaved(saved);
            setDraft({});
            setMessage('Enregistré : visible sur toutes les pages du site.');
        } catch (err) {
            setError(err instanceof Error ? err.message : "L'enregistrement a échoué.");
        }
    }

    function handleKeyDown(event: KeyboardEvent<HTMLDivElement>) {
        if (event.target === event.currentTarget && (event.key === 'Enter' || event.key === ' ')) {
            event.preventDefault();
            onSelect();
        }
    }

    const preview = (
        <div
            className={`site-bar site-bar-${location} site-bar-${isHeader ? style.header_shape : style.footer_shape}${selected ? ' selected' : ''}`}
            style={barStyle}
            role="button"
            tabIndex={0}
            aria-label={`${label} : modifier`}
            aria-expanded={selected}
            onClick={onSelect}
            onKeyDown={handleKeyDown}
        >
            <span className="site-bar-badge">{label} · toutes les pages</span>
            {isHeader ? (
                <>
                    <span className="site-bar-brand">
                        {siteStyle.logo_url && <img src={siteStyle.logo_url} alt="" />}
                        <b>{siteStyle.site_name}</b>
                    </span>
                    <span className="site-bar-links">
                        <span>Accueil</span>
                        {links.map((link, index) => <span key={index}>{link}</span>)}
                    </span>
                </>
            ) : (
                <>
                    <small className="site-bar-text">{style.footer_text}</small>
                    <span className="site-bar-links site-bar-links-column">
                        {[...FOOTER_FIXED_LINKS, ...links].map((link, index) => <span key={index}>{link}</span>)}
                    </span>
                    <span className="site-bar-links">
                        {SOCIAL_LINKS.filter((link) => style[link.field]).map((link) => <span key={link.field}>{link.label}</span>)}
                    </span>
                </>
            )}
        </div>
    );

    const panel = selected && (
        <div className="canvas-block-toolbar site-bar-panel" role="group" aria-label={`Réglages : ${label}`}>
            {!canEdit ? (
                <p>L'en-tête et le pied de page sont communs à tout le site : seul un administrateur peut les modifier.</p>
            ) : (
                <>
                    <p className="site-bar-help">
                        Commun à toutes les pages du site.
                        {isHeader && <> Le logo et le nom du site se changent dans <Link to="/site-style">Style du site</Link>.</>}
                    </p>
                    <div className="site-bar-fields">
                        <span className="toolbar-color">
                            <label className="toolbar-check">
                                Couleur
                                <input
                                    type="color"
                                    value={background}
                                    onChange={(event) => edit(isHeader ? { header_color: event.target.value } : { footer_color: event.target.value })}
                                />
                            </label>
                            {isHeader && style.header_color && (
                                <button type="button" className="btn-prim" onClick={() => edit({ header_color: '' })}>Couleur principale</button>
                            )}
                        </span>
                        <label className="toolbar-check">
                            Forme
                            <select
                                value={isHeader ? style.header_shape : style.footer_shape}
                                onChange={(event) => edit(isHeader ? { header_shape: event.target.value as BarShape } : { footer_shape: event.target.value as BarShape })}
                            >
                                {(Object.keys(BAR_SHAPES) as BarShape[]).map((shape) => <option key={shape} value={shape}>{BAR_SHAPES[shape]}</option>)}
                            </select>
                        </label>
                        {isHeader && (
                            <label className="toolbar-check">
                                <input type="checkbox" checked={style.header_sticky} onChange={(event) => edit({ header_sticky: event.target.checked })} />
                                Toujours visible en haut de l'écran
                            </label>
                        )}
                    </div>
                    {!isHeader && (
                        <div className="site-bar-fields">
                            <label className="site-bar-wide">
                                Texte (mentions, copyright)
                                <input type="text" maxLength={200} value={style.footer_text} onChange={(event) => edit({ footer_text: event.target.value })} />
                            </label>
                            {SOCIAL_LINKS.map((link) => (
                                <label key={link.field}>
                                    {link.label}
                                    <input type="url" placeholder="https://..." value={style[link.field]} onChange={(event) => edit({ [link.field]: event.target.value.trim() })} />
                                </label>
                            ))}
                        </div>
                    )}
                    <button type="button" className="btn-prim" disabled={!dirty} onClick={handleSave}>
                        <Save size={16} aria-hidden="true" /> {dirty ? `Enregistrer ${isHeader ? "l'en-tête" : 'le pied de page'}` : 'Enregistré'}
                    </button>

                    <div className="site-bar-menu menu-editor">
                        <h4>Liens du menu</h4>
                        <MenuItemsEditor location={location} language={language} items={menuItems} pages={pages} onItemsChange={onMenuItemsChange} onError={setError} />
                        <small>Chaque lien s'enregistre à part. Un lien vers une page non publiée n'apparaît pas sur le site.</small>
                    </div>
                    {error && <p role="alert" className="page-error">{error}</p>}
                    {message && <p role="status">{message}</p>}
                </>
            )}
        </div>
    );

    return isHeader ? <>{preview}{panel}</> : <>{panel}{preview}</>;
}
