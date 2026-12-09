/**
-> Gestionara - AdminDeleteUserWdw.tsx
-> Dialog to delete a user (admins)
-> Copyright (c) Voxeling. All rights reserved.
**/

import UserRepository from "../core/repositories/UserRepository";
import { useState } from 'react';

type AdminDeleteUserWdwProps = {
    id: number,
    username: string,
    onClose: () => void;
    onDeleted: (id: number) => void;
}


export default function AdminDeleteUserWdw({
    id,
    username,
    onClose,
    onDeleted,
}: AdminDeleteUserWdwProps) {
    const [success, setSuccess] = useState(false);
    const [error, setError] = useState('');

    async function handleDelete() {
        try {
            await new UserRepository().deleteUser(id);
            onDeleted(id);
            setSuccess(true);
        } catch (err) {
            setError(err instanceof Error ? err.message : 'La suppression de cet utilisateur n\'a pas marché.');
        }
    }

    if (success) {
        return(
            <div className="basic-window-backdrop">
                <div className="basic-window" role="dialog" aria-modal="true">
                    <div className="basic-window-content">
                        <p role="status">Utilisateur supprimé avec succès.</p>
                        <button className="btn-dan" type="button" onClick={onClose}>Fermer</button>
                    </div>
                </div>
            </div>
        );
    }

    return(
        <>
            <div className="basic-window-backdrop">
                <div className="basic-window" role="dialog" aria-modal="true" data-user-id={id}>
                    <div className="basic-window-titlebar">
                        <p className="basic-window-title">Supprimer <i>{username}</i></p>
                    </div>
                    <div className="basic-window-content">
                        {error && <p role="alert">{error}</p>}
                        <p>Voulez-vous supprimer l'utilisateur <b>{username}</b> ?</p>
                        <p><b>ATTENTION ! </b>Cette action est irréversible.</p>
                        <button type="button" onClick={handleDelete} className="btn-prim">Oui</button>
                        <button type="button" onClick={onClose} className="btn-dan">Non</button>
                    </div>
                </div>
            </div>
        </>
    )
}