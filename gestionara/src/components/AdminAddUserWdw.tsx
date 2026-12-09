/**
-> Gestionara - AdminAddUserWdw.tsx
-> Dialog to create a user (admins)
-> Copyright (c) Voxeling. All rights reserved.
**/

import UserRepository, { type ManagedUser } from "../core/repositories/UserRepository";
import { CircleX } from "lucide-react";
import { useState, type SubmitEvent } from 'react';

type AdminAddUserWdwProps = {
    onClose: () => void;
    onSaved: (user: ManagedUser) => void;
}


export default function AdminAddUserWdw({
    onClose,
    onSaved,
}: AdminAddUserWdwProps) {
    const [success, setSuccess] = useState(false);
    const [error, setError] = useState('');


    async function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
        event.preventDefault();
    
        const formData = new FormData(event.currentTarget);
    
        try {
            const addedUser = await new UserRepository().setUser(
                String(formData.get('username') ?? ''),
                String(formData.get('first_name') ?? ''),
                String(formData.get('last_name') ?? ''),
                String(formData.get('email') ?? '')
            );
            onSaved(addedUser);
            setSuccess(true);
        } catch (err) {
            setError(err instanceof Error ? err.message : 'La modification a échoué.');
        }
    }

    if (success) {
        return(
            <div className="basic-window-backdrop">
                <div className="basic-window" role="dialog" aria-modal="true">
                    <div className="basic-window-content">
                        <p role="status">Utilisateur ajouté avec succès. Un e-mail pour réinitialiser son mot de passe va lui être envoyé.</p>
                        <button className="btn-dan" type="button" onClick={onClose}>Fermer</button>
                    </div>
                </div>
            </div>
        );
    }

    return(
        <>
            <div className="basic-window-backdrop">
                <div className="basic-window" role="dialog" aria-modal="true">
                    <div className="basic-window-titlebar">
                        <p className="basic-window-title">Ajouter un utilisateur</p>
                        <button className="btn-dan" type="button" onClick={onClose}><CircleX size={18} aria-hidden="true"/></button>
                    </div>
                    <div className="basic-window-content">
                        {error && <p role="alert">{error}</p>}
                        <form onSubmit={handleSubmit} className="gestionara-form">
                            <div className="gestionara-form-row">
                                <label htmlFor="username" className="gestionara-form-label">Nom d'utilisateur : </label>
                                <input type="text" name="username" id="username" className="gestionara-form-textinput" />
                            </div>
                            <div className="gestionara-form-row">
                                <label htmlFor="first_name" className="gestionara-form-label">Prénom : </label>
                                <input type="text" name="first_name" id="first_name" className="gestionara-form-textinput" />
                            </div>
                            <div className="gestionara-form-row">
                                <label htmlFor="last_name" className="gestionara-form-label">Nom : </label>
                                <input type="text" name="last_name" id="last_name" className="gestionara-form-textinput" />
                            </div>
                            <div className="gestionara-form-row">
                                <label htmlFor="email" className="gestionara-form-label">Adresse E-Mail : </label>
                                <input type="text" name="email" id="email" className="gestionara-form-textinput" />
                            </div>
                            <hr />
                            <div className="gestionara-form-row">
                                <button className="btn-prim" type="submit">Ajouter l'utilisateur</button>
                                <button className="btn-dan" type="reset">Effacer les champs</button>
                            </div>
                        </form>
                    </div>
                </div>
            </div>
        </>
    );
}