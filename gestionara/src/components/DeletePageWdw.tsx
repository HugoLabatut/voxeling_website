/**
-> Gestionara - DeletePageWdw.tsx
-> Dialog to delete a page
-> Copyright (c) Voxeling. All rights reserved.
**/

import PageRepository from "../core/repositories/PageRepository";
import { useState } from 'react';

type DeletePageWdwProps = {
    id: number,
    title: string,
    onClose: () => void;
    onDeleted: (id: number) => void;
}

export default function DeletePageWdw({
    id,
    title,
    onClose,
    onDeleted,
}: DeletePageWdwProps) {
    const [error, setError] = useState('');

    async function handleDelete() {
        try {
            await new PageRepository().deletePage(id);
            onDeleted(id);
            onClose();
        } catch (err) {
            setError(err instanceof Error ? err.message : 'La suppression de cette page a échoué.');
        }
    }

    return(
        <div className="basic-window-backdrop">
            <div className="basic-window" role="dialog" aria-modal="true" data-page-id={id}>
                <div className="basic-window-titlebar">
                    <p className="basic-window-title">Supprimer <i>{title}</i></p>
                </div>
                <div className="basic-window-content">
                    {error && <p role="alert">{error}</p>}
                    <p>Voulez-vous supprimer la page <b>{title}</b> ?</p>
                    <p><b>ATTENTION ! </b>Cette action est irréversible.</p>
                    <button type="button" onClick={handleDelete} className="btn-prim">Oui</button>
                    <button type="button" onClick={onClose} className="btn-dan">Non</button>
                </div>
            </div>
        </div>
    );
}
