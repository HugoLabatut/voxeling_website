import { Edit, Eye, PlusCircle, Trash } from 'lucide-react';
import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import PageRepository, { PAGE_STATUS_LABELS, type PageSummary } from '../core/repositories/PageRepository';
import AddPageWdw from '../components/AddPageWdw';
import DeletePageWdw from '../components/DeletePageWdw';

export default function ContentPage() {
    const [pages, setPages] = useState<PageSummary[]>([]);
    const [error, setError] = useState('');
    const [loading, setLoading] = useState(true);
    const [addPage, setAddPage] = useState(false);
    const [deletePage, setDeletePage] = useState<PageSummary | null>(null);
    const navigate = useNavigate();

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
                                <td colSpan={6}>Aucune page pour le moment.</td>
                            </tr>
                        )}
                        {pages.map((page) => (
                            <tr key={page.id}>
                                <td>{page.title}</td>
                                <td>/{page.slug}/</td>
                                <td>{PAGE_STATUS_LABELS[page.status]}{page.is_live ? ' (en ligne)' : ''}</td>
                                <td>{page.author ?? 'Inconnu'}</td>
                                <td>{new Date(page.updated_at).toLocaleString('fr-FR')}</td>
                                <td>
                                    <button type="button" className="btn-prim" aria-label={`Modifier ${page.title}`} onClick={() => navigate(`/content/${page.id}`)}><Edit size={18} aria-hidden="true" /></button>
                                    <a className="btn-prim" aria-label={`Prévisualiser ${page.title}`} href={`/gestionara/preview/${page.id}/`} target="_blank" rel="noreferrer"><Eye size={18} aria-hidden="true" /></a>
                                    <button type="button" className="btn-dan" aria-label={`Supprimer ${page.title}`} onClick={() => setDeletePage(page)}><Trash size={18} aria-hidden="true" /></button>
                                </td>
                            </tr>
                        ))}
                        <tr id="table-actions">
                            <td colSpan={5}>Nombre de pages : {pages.length}</td>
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
