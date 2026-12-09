/**
-> Gestionara - MediaPage.tsx
-> Media library: images and PDF documents
-> Copyright (c) Voxeling. All rights reserved.
**/

import { Save, Trash, Upload } from 'lucide-react';
import { useEffect, useState, type SubmitEvent } from 'react';
import MediaRepository, { type MediaItem } from '../core/repositories/MediaRepository';
import DocumentsLibrary from '../components/DocumentsLibrary';

function formatSize(size: number): string {
    return size > 1024 * 1024
        ? `${(size / 1024 / 1024).toFixed(1)} Mo`
        : `${Math.round(size / 1024)} Ko`;
}

export default function MediaPage() {
    const [media, setMedia] = useState<MediaItem[]>([]);
    const [error, setError] = useState('');
    const [message, setMessage] = useState('');

    useEffect(() => {
        new MediaRepository()
        .getMedia()
        .then(setMedia)
        .catch(() => setError('Impossible de charger la médiathèque.'))
    }, []);

    async function handleUpload(event: SubmitEvent<HTMLFormElement>) {
        event.preventDefault();
        setError('');
        setMessage('');

        const form = event.currentTarget;
        const formData = new FormData(form);
        const file = formData.get('file');

        if (!(file instanceof File) || file.size === 0) {
            setError('Choisissez une image.');
            return;
        }

        try {
            const uploaded = await new MediaRepository().uploadMedia(file, String(formData.get('alt') ?? ''));
            setMedia((current) => [uploaded, ...current]);
            setMessage('Image ajoutée.');
            form.reset();
        } catch (err) {
            setError(err instanceof Error ? err.message : "L'envoi de l'image a échoué.");
        }
    }

    async function handleAltSave(event: SubmitEvent<HTMLFormElement>, item: MediaItem) {
        event.preventDefault();
        setError('');
        setMessage('');

        const formData = new FormData(event.currentTarget);

        try {
            const updated = await new MediaRepository().updateMedia(item.id, String(formData.get('alt') ?? ''));
            setMedia((current) => current.map((media) => media.id === updated.id ? updated : media));
            setMessage('Texte alternatif enregistré.');
        } catch (err) {
            setError(err instanceof Error ? err.message : 'La modification a échoué.');
        }
    }

    async function handleDelete(item: MediaItem) {
        if (!window.confirm(`Supprimer l'image « ${item.original_name} » ? Elle disparaîtra des pages qui l'utilisent.`)) {
            return;
        }

        try {
            await new MediaRepository().deleteMedia(item.id);
            setMedia((current) => current.filter((media) => media.id !== item.id));
        } catch (err) {
            setError(err instanceof Error ? err.message : 'La suppression a échoué.');
        }
    }

    return(
        <div className="page">
            <h2>Médiathèque</h2>
            <h3>Images</h3>
            <p>Images utilisables dans les pages : JPEG, PNG, WebP ou GIF, 5 Mo maximum.</p>

            <form className="gestionara-form" onSubmit={handleUpload}>
                <div className="gestionara-form-row">
                    <label className="gestionara-form-label" htmlFor="file">Image : </label>
                    <input type="file" name="file" id="file" accept="image/jpeg,image/png,image/webp,image/gif" required />
                </div>
                <div className="gestionara-form-row">
                    <label className="gestionara-form-label" htmlFor="alt">Texte alternatif : </label>
                    <input className="gestionara-form-textinput" type="text" name="alt" id="alt" required placeholder="Décrivez l'image pour les personnes qui ne la voient pas" />
                </div>
                <div className="gestionara-form-row">
                    <button className="btn-prim" type="submit"><Upload size={18} aria-hidden="true" /> Envoyer</button>
                </div>
            </form>

            {error && <p role="alert" className="page-error">{error}</p>}
            {message && <p role="status">{message}</p>}

            <div className="media-library">
                {media.map((item) => (
                    <div key={item.id} className="media-card">
                        <img src={item.url} alt={item.alt} />
                        <small>{item.original_name} · {item.width}×{item.height} · {formatSize(item.size)}</small>
                        <form onSubmit={(event) => handleAltSave(event, item)}>
                            <label className="gestionara-form-label" htmlFor={`alt-${item.id}`}>Texte alternatif :</label>
                            <input className="gestionara-form-textinput" type="text" name="alt" id={`alt-${item.id}`} required defaultValue={item.alt} />
                            <button className="btn-prim" type="submit" aria-label={`Enregistrer le texte alternatif de ${item.original_name}`}><Save size={16} aria-hidden="true" /></button>
                            <button className="btn-dan" type="button" aria-label={`Supprimer ${item.original_name}`} onClick={() => handleDelete(item)}><Trash size={16} aria-hidden="true" /></button>
                        </form>
                    </div>
                ))}
            </div>

            <DocumentsLibrary />
        </div>
    );
}
