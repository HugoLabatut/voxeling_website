/**
-> Gestionara - DocumentsLibrary.tsx
-> PDF documents of the media library
-> Copyright (c) Voxeling. All rights reserved.
**/

import { FileText, Save, Trash, Upload } from 'lucide-react';
import { useEffect, useState, type SubmitEvent } from 'react';
import DocumentRepository, { type DocumentItem } from '../core/repositories/DocumentRepository';
import { formatFileSize } from '../core/blocks';

export default function DocumentsLibrary() {
    const [documents, setDocuments] = useState<DocumentItem[]>([]);
    const [error, setError] = useState('');
    const [message, setMessage] = useState('');

    useEffect(() => {
        new DocumentRepository()
        .getDocuments()
        .then(setDocuments)
        .catch(() => setError('Impossible de charger les documents.'))
    }, []);

    async function handleUpload(event: SubmitEvent<HTMLFormElement>) {
        event.preventDefault();
        setError('');
        setMessage('');

        const form = event.currentTarget;
        const formData = new FormData(form);
        const file = formData.get('document_file');

        if (!(file instanceof File) || file.size === 0) {
            setError('Choisissez un fichier PDF.');
            return;
        }

        try {
            const uploaded = await new DocumentRepository().uploadDocument(file, String(formData.get('title') ?? ''));
            setDocuments((current) => [uploaded, ...current]);
            setMessage('Document ajouté.');
            form.reset();
        } catch (err) {
            setError(err instanceof Error ? err.message : "L'envoi du document a échoué.");
        }
    }

    async function handleTitleSave(event: SubmitEvent<HTMLFormElement>, item: DocumentItem) {
        event.preventDefault();
        setError('');
        setMessage('');

        const formData = new FormData(event.currentTarget);

        try {
            const updated = await new DocumentRepository().updateDocument(item.id, String(formData.get('title') ?? ''));
            setDocuments((current) => current.map((documentItem) => documentItem.id === updated.id ? updated : documentItem));
            setMessage('Titre enregistré.');
        } catch (err) {
            setError(err instanceof Error ? err.message : 'La modification a échoué.');
        }
    }

    async function handleDelete(item: DocumentItem) {
        if (!window.confirm(`Supprimer le document « ${item.title} » ? Il disparaîtra des pages qui l'utilisent.`)) {
            return;
        }

        try {
            await new DocumentRepository().deleteDocument(item.id);
            setDocuments((current) => current.filter((documentItem) => documentItem.id !== item.id));
        } catch (err) {
            setError(err instanceof Error ? err.message : 'La suppression a échoué.');
        }
    }

    return(
        <>
            <h3>Documents PDF</h3>
            <p>Documents à télécharger depuis les pages : PDF uniquement, 10 Mo maximum.</p>

            <form className="gestionara-form" onSubmit={handleUpload}>
                <div className="gestionara-form-row">
                    <label className="gestionara-form-label" htmlFor="document_file">Fichier : </label>
                    <input type="file" name="document_file" id="document_file" accept="application/pdf,.pdf" required />
                </div>
                <div className="gestionara-form-row">
                    <label className="gestionara-form-label" htmlFor="document_title">Titre : </label>
                    <input className="gestionara-form-textinput" type="text" name="title" id="document_title" required placeholder="Par exemple : Tarifs 2027" />
                </div>
                <div className="gestionara-form-row">
                    <button className="btn-prim" type="submit"><Upload size={18} aria-hidden="true" /> Envoyer</button>
                </div>
            </form>

            {error && <p role="alert" className="page-error">{error}</p>}
            {message && <p role="status">{message}</p>}

            <ul className="document-list">
                {documents.map((item) => (
                    <li key={item.id} className="document-card">
                        <a href={item.url} target="_blank" rel="noreferrer" aria-label={`Ouvrir ${item.title}`}><FileText size={28} aria-hidden="true" /></a>
                        <form onSubmit={(event) => handleTitleSave(event, item)}>
                            <label className="gestionara-form-label" htmlFor={`title-${item.id}`}>Titre :</label>
                            <input className="gestionara-form-textinput" type="text" name="title" id={`title-${item.id}`} required defaultValue={item.title} />
                            <button className="btn-prim" type="submit" aria-label={`Enregistrer le titre de ${item.title}`}><Save size={16} aria-hidden="true" /></button>
                            <button className="btn-dan" type="button" aria-label={`Supprimer ${item.title}`} onClick={() => handleDelete(item)}><Trash size={16} aria-hidden="true" /></button>
                        </form>
                        <small>{item.original_name} · {formatFileSize(item.size)}</small>
                    </li>
                ))}
            </ul>
        </>
    );
}
