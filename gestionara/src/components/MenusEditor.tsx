import { PlusCircle, Save, Trash } from 'lucide-react';
import { useEffect, useState, type SubmitEvent } from 'react';
import SiteRepository, { type MenuItem, type MenuItemData, type MenuLocation } from '../core/repositories/SiteRepository';
import PageRepository, { type PageSummary } from '../core/repositories/PageRepository';
import { useSiteLanguages } from '../core/siteLanguages';

const LOCATIONS: Record<MenuLocation, string> = {
    header: 'En-tête',
    footer: 'Pied de page',
};

// Lit une ligne du formulaire : une page du site OU un lien libre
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

export default function MenusEditor() {
    const [items, setItems] = useState<MenuItem[]>([]);
    const [pages, setPages] = useState<PageSummary[]>([]);
    const [error, setError] = useState('');
    const [chosenLanguage, setChosenLanguage] = useState('');
    const siteLanguages = useSiteLanguages();
    // Chaque langue a ses propres menus
    const language = chosenLanguage || siteLanguages?.default_language || 'fr';
    const languagePages = pages.filter((page) => page.language === language);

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

    async function handleSave(event: SubmitEvent<HTMLFormElement>, item: MenuItem) {
        event.preventDefault();
        setError('');

        try {
            const updated = await new SiteRepository().updateMenuItem(item.id, readMenuForm(event.currentTarget, item.location, item.language));
            setItems((current) => current.map((menuItem) => menuItem.id === updated.id ? updated : menuItem));
        } catch (err) {
            setError(err instanceof Error ? err.message : 'La modification a échoué.');
        }
    }

    async function handleAdd(event: SubmitEvent<HTMLFormElement>, location: MenuLocation) {
        event.preventDefault();
        setError('');

        const form = event.currentTarget;

        try {
            const created = await new SiteRepository().createMenuItem(readMenuForm(form, location, language));
            setItems((current) => [...current, created]);
            form.reset();
        } catch (err) {
            setError(err instanceof Error ? err.message : "L'ajout a échoué.");
        }
    }

    async function handleDelete(item: MenuItem) {
        setError('');

        try {
            await new SiteRepository().deleteMenuItem(item.id);
            setItems((current) => current.filter((menuItem) => menuItem.id !== item.id));
        } catch (err) {
            setError(err instanceof Error ? err.message : 'La suppression a échoué.');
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
            {(Object.keys(LOCATIONS) as MenuLocation[]).map((location) => (
                <div key={`${location}-${language}`} className="gestionara-form menu-editor">
                    <h4>{LOCATIONS[location]}</h4>
                    {items.filter((item) => item.location === location && item.language === language).map((item) => (
                        <form key={item.id} className="menu-editor-row" onSubmit={(event) => handleSave(event, item)}>
                            {renderFields(item)}
                            <button className="btn-prim" type="submit" aria-label={`Enregistrer ${item.label}`}><Save size={16} aria-hidden="true" /></button>
                            <button className="btn-dan" type="button" aria-label={`Supprimer ${item.label}`} onClick={() => handleDelete(item)}><Trash size={16} aria-hidden="true" /></button>
                        </form>
                    ))}
                    <form className="menu-editor-row" onSubmit={(event) => handleAdd(event, location)}>
                        {renderFields(null)}
                        <button className="btn-prim" type="submit" aria-label={`Ajouter un lien dans le menu ${LOCATIONS[location]}`}><PlusCircle size={16} aria-hidden="true" /></button>
                    </form>
                </div>
            ))}
            <p>Un lien vers une page non publiée n'apparaît pas sur le site.</p>
        </div>
    );
}
