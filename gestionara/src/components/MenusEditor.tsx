/**
-> Gestionara - MenusEditor.tsx
-> Header and footer menu links, per language
-> Copyright (c) Voxeling. All rights reserved.
**/

import { PlusCircle, Save, Trash } from 'lucide-react';
import { useEffect, useState, type SubmitEvent } from 'react';
import SiteRepository, { type MenuItem, type MenuItemData, type MenuLocation } from '../core/repositories/SiteRepository';
import PageRepository, { type PageSummary } from '../core/repositories/PageRepository';
import { useSiteLanguages } from '../core/siteLanguages';

const MENU_LOCATIONS: Record<MenuLocation, string> = {
    header: 'En-tête',
    footer: 'Pied de page',
};

// A row links either to a page of the site or to a free URL
function readMenuForm(form: HTMLFormElement, location: MenuLocation, language: string): MenuItemData {
    const formData = new FormData(form);
    const page = String(formData.get('page') ?? '');

    return {
        location,
        language,
        label: String(formData.get('label') ?? ''),
        page: page ? Number(page) : null,
        url: page ? '' : String(formData.get('url') ?? ''),
        order: Number(formData.get('order') ?? 0),
    };
}

type MenuItemsEditorProps = {
    location: MenuLocation;
    language: string;
    items: MenuItem[];
    pages: PageSummary[];
    onItemsChange: (update: (items: MenuItem[]) => MenuItem[]) => void;
    onError: (message: string) => void;
}

export function MenuItemsEditor({ location, language, items, pages, onItemsChange, onError }: MenuItemsEditorProps) {
    const languagePages = pages.filter((page) => page.language === language);

    async function handleSave(event: SubmitEvent<HTMLFormElement>, item: MenuItem) {
        event.preventDefault();
        onError('');

        try {
            const updated = await new SiteRepository().updateMenuItem(item.id, readMenuForm(event.currentTarget, item.location, item.language));
            onItemsChange((current) => current.map((menuItem) => menuItem.id === updated.id ? updated : menuItem));
        } catch (err) {
            onError(err instanceof Error ? err.message : 'La modification a échoué.');
        }
    }

    async function handleAdd(event: SubmitEvent<HTMLFormElement>) {
        event.preventDefault();
        onError('');
        const form = event.currentTarget;

        try {
            const created = await new SiteRepository().createMenuItem(readMenuForm(form, location, language));
            onItemsChange((current) => [...current, created]);
            form.reset();
        } catch (err) {
            onError(err instanceof Error ? err.message : "L'ajout a échoué.");
        }
    }

    async function handleDelete(item: MenuItem) {
        onError('');

        try {
            await new SiteRepository().deleteMenuItem(item.id);
            onItemsChange((current) => current.filter((menuItem) => menuItem.id !== item.id));
        } catch (err) {
            onError(err instanceof Error ? err.message : 'La suppression a échoué.');
        }
    }

    function renderFields(item: MenuItem | null) {
        return (
            <>
                <input className="gestionara-form-textinput menu-label-input" type="text" name="label" aria-label="Libellé" placeholder="Libellé" required defaultValue={item?.label ?? ''} />
                <select name="page" aria-label="Page du site" defaultValue={item?.page ?? ''}>
                    <option value="">Lien libre</option>
                    {languagePages.map((page) => (
                        <option key={page.id} value={page.id}>{page.title}</option>
                    ))}
                </select>
                <input className="gestionara-form-textinput menu-url-input" type="text" name="url" aria-label="Lien libre" placeholder="/contact/ ou https://..." defaultValue={item?.url ?? ''} />
                <input className="menu-order-input" type="number" name="order" aria-label="Ordre" min={0} defaultValue={item?.order ?? 0} />
            </>
        );
    }

    return(
        <>
            {items.filter((item) => item.location === location && item.language === language).map((item) => (
                <form key={item.id} className="menu-editor-row" onSubmit={(event) => handleSave(event, item)}>
                    {renderFields(item)}
                    <button className="btn-prim" type="submit" aria-label={`Enregistrer ${item.label}`}><Save size={16} aria-hidden="true" /></button>
                    <button className="btn-dan" type="button" aria-label={`Supprimer ${item.label}`} onClick={() => handleDelete(item)}><Trash size={16} aria-hidden="true" /></button>
                </form>
            ))}
            <form className="menu-editor-row" onSubmit={handleAdd}>
                {renderFields(null)}
                <button className="btn-prim" type="submit" aria-label={`Ajouter un lien dans le menu ${MENU_LOCATIONS[location]}`}><PlusCircle size={16} aria-hidden="true" /></button>
            </form>
        </>
    );
}

export default function MenusEditor() {
    const [items, setItems] = useState<MenuItem[]>([]);
    const [pages, setPages] = useState<PageSummary[]>([]);
    const [error, setError] = useState('');
    const [chosenLanguage, setChosenLanguage] = useState('');
    const siteLanguages = useSiteLanguages();
    const language = chosenLanguage || siteLanguages?.default_language || 'fr';

    useEffect(() => {
        Promise.all([
            new SiteRepository().getMenuItems(),
            new PageRepository().getPages(),
        ])
        .then(([menuItems, sitePages]) => {
            setItems(menuItems);
            setPages(sitePages);
        })
        .catch(() => setError('Impossible de charger les menus.'))
    }, []);

    return(
        <div>
            {error && <p role="alert" className="page-error">{error}</p>}
            {siteLanguages && siteLanguages.available_languages.length > 1 && (
                <div className="gestionara-form-row">
                    <label className="gestionara-form-label" htmlFor="menus-language">Menus en : </label>
                    <select id="menus-language" value={language} onChange={(event) => setChosenLanguage(event.target.value)}>
                        {siteLanguages.available_languages.map((option) => (
                            <option key={option.code} value={option.code}>{option.name}</option>
                        ))}
                    </select>
                </div>
            )}
            {(Object.keys(MENU_LOCATIONS) as MenuLocation[]).map((location) => (
                <div key={`${location}-${language}`} className="gestionara-form menu-editor">
                    <h4>{MENU_LOCATIONS[location]}</h4>
                    <MenuItemsEditor location={location} language={language} items={items} pages={pages} onItemsChange={setItems} onError={setError} />
                </div>
            ))}
            <p>Un lien vers une page non publiée n'apparaît pas sur le site.</p>
        </div>
    );
}
