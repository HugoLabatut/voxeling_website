import { PlusCircle, Save, Trash } from 'lucide-react';
import { useEffect, useState, type SubmitEvent } from 'react';
import SiteRepository, { type MenuItem, type MenuItemData, type MenuLocation } from '../core/repositories/SiteRepository';
import PageRepository, { type PageSummary } from '../core/repositories/PageRepository';

const LOCATIONS: Record<MenuLocation, string> = {
    header: 'En-tête',
    footer: 'Pied de page',
};

// Lit une ligne du formulaire : une page du site OU un lien libre
function readMenuForm(form: HTMLFormElement, location: MenuLocation): MenuItemData {
    const formData = new FormData(form);
    const page = String(formData.get('page') ?? '');

    return {
        location,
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
            const updated = await new SiteRepository().updateMenuItem(item.id, readMenuForm(event.currentTarget, item.location));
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
            const created = await new SiteRepository().createMenuItem(readMenuForm(form, location));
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
                    {pages.map((page) => (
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
            {(Object.keys(LOCATIONS) as MenuLocation[]).map((location) => (
                <div key={location} className="gestionara-form menu-editor">
                    <h4>{LOCATIONS[location]}</h4>
                    {items.filter((item) => item.location === location).map((item) => (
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
