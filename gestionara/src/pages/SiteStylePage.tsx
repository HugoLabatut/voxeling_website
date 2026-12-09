/**
-> Gestionara - SiteStylePage.tsx
-> Site style: colors, fonts, header and footer, with a preview
-> Copyright (c) Voxeling. All rights reserved.
**/

import './SiteStylePage.css';
import { ImagePlus, Save, Trash } from 'lucide-react';
import { useEffect, useState, type CSSProperties, type SubmitEvent } from 'react';
import SiteRepository, { type BarShape, type Corners, type SiteStyle, type SiteStyleUpdate } from '../core/repositories/SiteRepository';
import MediaPickerWdw from '../components/MediaPickerWdw';
import { contrastRatio, readableTextOn } from '../core/colors';

const CORNERS: Record<Corners, { label: string; radius: number }> = {
    square: { label: 'Carrés', radius: 0 },
    soft: { label: 'Légèrement arrondis', radius: 10 },
    round: { label: 'Arrondis', radius: 25 },
};

const COLORS: { field: 'primary_color' | 'background_color' | 'text_color'; label: string; help: string }[] = [
    { field: 'primary_color', label: 'Couleur principale', help: 'Barre de navigation, boutons, liens mis en avant' },
    { field: 'background_color', label: 'Fond des pages', help: 'Couleur de fond de tout le site' },
    { field: 'text_color', label: 'Texte', help: 'Titres et paragraphes' },
];

const BAR_SHAPES: Record<BarShape, string> = {
    rounded: 'Arrondie',
    straight: 'Droite',
};

const SOCIAL_LINKS: { field: 'facebook_url' | 'instagram_url' | 'linkedin_url'; label: string }[] = [
    { field: 'facebook_url', label: 'Facebook' },
    { field: 'instagram_url', label: 'Instagram' },
    { field: 'linkedin_url', label: 'LinkedIn' },
];

// Server-computed fields are not sent back on save
const READ_ONLY_FIELDS = ['logo_url', 'favicon_url', 'font_url', 'variables', 'fonts'];

function toUpdate(style: SiteStyle): SiteStyleUpdate {
    return Object.fromEntries(Object.entries(style).filter(([field]) => !READ_ONLY_FIELDS.includes(field))) as SiteStyleUpdate;
}

export default function SiteStylePage() {
    const [style, setStyle] = useState<SiteStyle | null>(null);
    const [draft, setDraft] = useState<SiteStyleUpdate | null>(null);
    const [logoUrl, setLogoUrl] = useState<string | null>(null);
    const [faviconUrl, setFaviconUrl] = useState<string | null>(null);
    const [picking, setPicking] = useState<'logo' | 'favicon' | null>(null);
    const [error, setError] = useState('');
    const [message, setMessage] = useState('');

    useEffect(() => {
        new SiteRepository()
        .getStyle()
        .then((loaded) => {
            setStyle(loaded);
            setDraft(toUpdate(loaded));
            setLogoUrl(loaded.logo_url);
            setFaviconUrl(loaded.favicon_url);
        })
        .catch(() => setError('Impossible de charger le style du site.'))
    }, []);

    // Load every offered font so they can be previewed
    useEffect(() => {
        if (!style) {
            return;
        }
        const link = document.createElement('link');
        link.rel = 'stylesheet';
        link.href = 'https://fonts.googleapis.com/css2?'
            + style.fonts.map((font) => `family=${font.label.replace(/ /g, '+')}:wght@400;700`).join('&')
            + '&display=swap';
        document.head.appendChild(link);
        return () => link.remove();
    }, [style]);

    if (!style || !draft) {
        return(
            <div className="page">
                <h2>Style du site</h2>
                {error ? <p role="alert" className="page-error">{error}</p> : <p>Chargement...</p>}
            </div>
        );
    }

    function edit(changes: Partial<SiteStyleUpdate>) {
        setDraft((current) => current ? { ...current, ...changes } : current);
        setMessage('');
    }

    function fontFamily(key: string): string {
        const label = style?.fonts.find((font) => font.key === key)?.label ?? 'Source Sans 3';
        return `'${label}', system-ui, sans-serif`;
    }

    async function handleSave(event: SubmitEvent<HTMLFormElement>) {
        event.preventDefault();
        if (!draft) {
            return;
        }
        setError('');
        setMessage('');

        try {
            const saved = await new SiteRepository().updateStyle(draft);
            setStyle(saved);
            setDraft(toUpdate(saved));
            setLogoUrl(saved.logo_url);
            setFaviconUrl(saved.favicon_url);
            setMessage('Style enregistré : il est déjà en ligne sur le site.');
        } catch (err) {
            setError(err instanceof Error ? err.message : "L'enregistrement a échoué.");
        }
    }

    const textContrast = contrastRatio(draft.text_color, draft.background_color);
    const preview = {
        '--preview-ink': draft.primary_color,
        '--preview-on-ink': readableTextOn(draft.primary_color),
        '--preview-text': draft.text_color,
        '--preview-background': draft.background_color,
        '--preview-font': fontFamily(draft.body_font),
        '--preview-heading-font': fontFamily(draft.heading_font),
        '--preview-radius': `${CORNERS[draft.corners].radius}px`,
        '--preview-header': draft.header_color || draft.primary_color,
        '--preview-on-header': readableTextOn(draft.header_color || draft.primary_color),
        '--preview-footer': draft.footer_color,
        '--preview-on-footer': readableTextOn(draft.footer_color),
    } as CSSProperties;

    return(
        <div className="page">
            <h2>Style du site</h2>
            <p>Ces réglages s'appliquent à tout le site public et à l'éditeur de pages.</p>

            <div className="style-layout">
                <form className="gestionara-form style-form" onSubmit={handleSave}>
                    <h3>Identité</h3>
                    <label htmlFor="site_name">Nom du site</label>
                    <input className="gestionara-form-textinput" type="text" id="site_name" maxLength={60} required value={draft.site_name} onChange={(event) => edit({ site_name: event.target.value })} />

                    <span className="style-field-label">Logo</span>
                    <div className="style-logo">
                        {logoUrl ? <img src={logoUrl} alt="Logo actuel" /> : <span>Aucun logo : le nom du site seul</span>}
                        <button className="btn-prim" type="button" onClick={() => setPicking('logo')}><ImagePlus size={16} aria-hidden="true" /> Choisir</button>
                        {draft.logo !== null && (
                            <button className="btn-dan" type="button" onClick={() => { edit({ logo: null }); setLogoUrl(null); }}><Trash size={16} aria-hidden="true" /> Retirer</button>
                        )}
                    </div>

                    <span className="style-field-label">Icône de l'onglet (favicon)</span>
                    <div className="style-logo">
                        {faviconUrl ? <img src={faviconUrl} alt="Icône actuelle" /> : <span>{logoUrl ? 'Le logo' : 'Aucune icône'}</span>}
                        <button className="btn-prim" type="button" onClick={() => setPicking('favicon')}><ImagePlus size={16} aria-hidden="true" /> Choisir</button>
                        {draft.favicon !== null && (
                            <button className="btn-dan" type="button" onClick={() => { edit({ favicon: null }); setFaviconUrl(null); }}><Trash size={16} aria-hidden="true" /> Retirer</button>
                        )}
                    </div>
                    <small>Image carrée, 512 × 512 pixels de préférence.</small>

                    <h3>Couleurs</h3>
                    {COLORS.map((color) => (
                        <div key={color.field} className="style-color">
                            <input type="color" id={color.field} value={draft[color.field]} onChange={(event) => edit({ [color.field]: event.target.value })} />
                            <label htmlFor={color.field}>
                                {color.label}
                                <small>{color.help} · {draft[color.field].toUpperCase()}</small>
                            </label>
                        </div>
                    ))}
                    {textContrast < 4.5 && (
                        <p role="alert" className="page-error">
                            Le texte se lit mal sur ce fond (contraste {textContrast.toFixed(1).replace('.', ',')}:1, il faut au moins 4,5:1).
                        </p>
                    )}

                    <h3>Polices</h3>
                    <label htmlFor="heading_font">Titres</label>
                    <select id="heading_font" value={draft.heading_font} onChange={(event) => edit({ heading_font: event.target.value })}>
                        {style.fonts.map((font) => <option key={font.key} value={font.key} style={{ fontFamily: fontFamily(font.key) }}>{font.label}</option>)}
                    </select>
                    <label htmlFor="body_font">Texte</label>
                    <select id="body_font" value={draft.body_font} onChange={(event) => edit({ body_font: event.target.value })}>
                        {style.fonts.map((font) => <option key={font.key} value={font.key} style={{ fontFamily: fontFamily(font.key) }}>{font.label}</option>)}
                    </select>

                    <fieldset className="style-corners">
                        <legend>Coins des boutons et des images</legend>
                        {(Object.keys(CORNERS) as Corners[]).map((corners) => (
                            <label key={corners}>
                                <input type="radio" name="corners" value={corners} checked={draft.corners === corners} onChange={() => edit({ corners })} />
                                <span className="style-corner-sample" style={{ borderRadius: CORNERS[corners].radius / 2 }} aria-hidden="true" />
                                {CORNERS[corners].label}
                            </label>
                        ))}
                    </fieldset>

                    <h3>En-tête</h3>
                    <div className="style-color">
                        <input type="color" id="header_color" value={draft.header_color || draft.primary_color} onChange={(event) => edit({ header_color: event.target.value })} />
                        <label htmlFor="header_color">
                            Couleur de l'en-tête
                            <small>{draft.header_color ? draft.header_color.toUpperCase() : 'Couleur principale'}</small>
                        </label>
                        {draft.header_color && (
                            <button className="btn-prim" type="button" onClick={() => edit({ header_color: '' })}>Couleur principale</button>
                        )}
                    </div>
                    <label htmlFor="header_shape">Forme</label>
                    <select id="header_shape" value={draft.header_shape} onChange={(event) => edit({ header_shape: event.target.value as BarShape })}>
                        {(Object.keys(BAR_SHAPES) as BarShape[]).map((shape) => <option key={shape} value={shape}>{BAR_SHAPES[shape]}</option>)}
                    </select>
                    <label className="style-checkbox">
                        <input type="checkbox" checked={draft.header_sticky} onChange={(event) => edit({ header_sticky: event.target.checked })} />
                        Toujours visible en haut de l'écran
                    </label>

                    <h3>Pied de page</h3>
                    <div className="style-color">
                        <input type="color" id="footer_color" value={draft.footer_color} onChange={(event) => edit({ footer_color: event.target.value })} />
                        <label htmlFor="footer_color">
                            Couleur du pied de page
                            <small>{draft.footer_color.toUpperCase()}</small>
                        </label>
                    </div>
                    <label htmlFor="footer_shape">Forme</label>
                    <select id="footer_shape" value={draft.footer_shape} onChange={(event) => edit({ footer_shape: event.target.value as BarShape })}>
                        {(Object.keys(BAR_SHAPES) as BarShape[]).map((shape) => <option key={shape} value={shape}>{BAR_SHAPES[shape]}</option>)}
                    </select>
                    <label htmlFor="footer_text">Texte (mentions, copyright)</label>
                    <input className="gestionara-form-textinput" type="text" id="footer_text" maxLength={200} value={draft.footer_text} onChange={(event) => edit({ footer_text: event.target.value })} />
                    {SOCIAL_LINKS.map((link) => (
                        <div key={link.field}>
                            <label htmlFor={link.field}>{link.label}</label>
                            <input className="gestionara-form-textinput" type="url" id={link.field} placeholder="https://..." value={draft[link.field]} onChange={(event) => edit({ [link.field]: event.target.value.trim() })} />
                        </div>
                    ))}

                    {error && <p role="alert" className="page-error">{error}</p>}
                    {message && <p role="status">{message}</p>}
                    <button className="btn-prim" type="submit"><Save size={16} aria-hidden="true" /> Enregistrer</button>
                </form>

                <section className="style-preview" style={preview} aria-label="Aperçu du site">
                    <div className={`style-preview-nav ${draft.header_shape}`}>
                        {logoUrl && <img src={logoUrl} alt="" />}
                        <b>{draft.site_name || 'Nom du site'}</b>
                        <span>Accueil</span>
                        <span>Nos chambres</span>
                    </div>
                    <div className="style-preview-body">
                        <h1>Bienvenue au gîte</h1>
                        <h2>Une maison au calme</h2>
                        <p>Trois chambres, une piscine et un grand jardin, à dix minutes de la mer. Réservez directement auprès de nous.</p>
                        <span className="style-preview-button">Réserver</span>
                        <div className="style-preview-image" aria-hidden="true" />
                    </div>
                    <div className={`style-preview-footer ${draft.footer_shape}`}>
                        <small>{draft.footer_text}</small>
                        <span>Mentions légales</span>
                        {SOCIAL_LINKS.filter((link) => draft[link.field]).map((link) => <span key={link.field}>{link.label}</span>)}
                    </div>
                </section>
            </div>

            {picking && (
                <MediaPickerWdw
                    multiple={false}
                    selected={draft[picking] !== null ? [draft[picking]] : []}
                    onClose={() => setPicking(null)}
                    onPicked={([mediaId], items) => {
                        const url = items.find((item) => item.id === mediaId)?.url ?? null;
                        edit({ [picking]: mediaId ?? null });
                        if (picking === 'logo') {
                            setLogoUrl(url);
                        } else {
                            setFaviconUrl(url);
                        }
                    }}
                />
            )}
        </div>
    );
}
