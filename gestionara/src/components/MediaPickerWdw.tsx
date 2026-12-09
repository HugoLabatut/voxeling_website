/**
-> Gestionara - MediaPickerWdw.tsx
-> Dialog to pick images from the media library
-> Copyright (c) Voxeling. All rights reserved.
**/

import { CircleX } from "lucide-react";
import { useEffect, useState } from 'react';
import MediaRepository, { type MediaItem } from "../core/repositories/MediaRepository";

type MediaPickerWdwProps = {
    multiple: boolean;
    selected: number[];
    onClose: () => void;
    onPicked: (mediaIds: number[], items: MediaItem[]) => void;
}

export default function MediaPickerWdw({
    multiple,
    selected,
    onClose,
    onPicked,
}: MediaPickerWdwProps) {
    const [media, setMedia] = useState<MediaItem[]>([]);
    const [picked, setPicked] = useState<number[]>(selected);
    const [error, setError] = useState('');

    useEffect(() => {
        new MediaRepository()
        .getMedia()
        .then(setMedia)
        .catch(() => setError('Impossible de charger la médiathèque.'))
    }, []);

    function toggle(id: number) {
        if (!multiple) {
            onPicked([id], media.filter((item) => item.id === id));
            onClose();
            return;
        }
        setPicked((current) =>
            current.includes(id) ? current.filter((mediaId) => mediaId !== id) : [...current, id]
        );
    }

    return(
        <div className="basic-window-backdrop">
            <div className="basic-window basic-window-large" role="dialog" aria-modal="true">
                <div className="basic-window-titlebar">
                    <p className="basic-window-title">{multiple ? 'Choisir des images' : 'Choisir une image'}</p>
                    <button className="btn-dan" type="button" aria-label="Fermer" onClick={onClose}><CircleX size={18} aria-hidden="true"/></button>
                </div>
                <div className="basic-window-content">
                    {error && <p role="alert">{error}</p>}
                    {!error && media.length === 0 && <p>La médiathèque est vide : ajoutez d'abord des images dans « Médiathèque ».</p>}
                    <div className="media-grid">
                        {media.map((item) => (
                            <button
                                key={item.id}
                                type="button"
                                className={`media-tile${picked.includes(item.id) ? ' selected' : ''}`}
                                aria-pressed={picked.includes(item.id)}
                                onClick={() => toggle(item.id)}
                            >
                                <img src={item.url} alt={item.alt} />
                            </button>
                        ))}
                    </div>
                    {multiple && (
                        <div className="gestionara-form-row">
                            <button className="btn-prim" type="button" onClick={() => { onPicked(picked, media.filter((item) => picked.includes(item.id))); onClose(); }}>
                                Valider ({picked.length} image{picked.length > 1 ? 's' : ''})
                            </button>
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}
