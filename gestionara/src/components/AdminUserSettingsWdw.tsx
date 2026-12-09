/**
-> Gestionara - AdminUserSettingsWdw.tsx
-> Dialog to edit a user (admins)
-> Copyright (c) Voxeling. All rights reserved.
**/

import { CircleX } from "lucide-react";
import UserRepository, { type ManagedUser } from "../core/repositories/UserRepository";
import { useState, type SubmitEvent } from 'react';

type AdminUserSettingsWdwProps = {
    userId: number;
    username: string;
    firstName: string;
    lastName: string;
    email: string;
    isStaff: boolean;
    isActive: boolean;
    createdAt: string;
    onClose: () => void;
    onSaved: (user: ManagedUser) => void;
}

export default function AdminUserSettingsWdw({
    userId,
    username,
    firstName,
    lastName,
    email,
    isStaff,
    isActive,
    onClose,
    onSaved,
}: AdminUserSettingsWdwProps) {
    const [success, setSuccess] = useState(false);
    const [error, setError] = useState('');


    async function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
        event.preventDefault();

        const formData = new FormData(event.currentTarget);

        try {
            const updatedUser = await new UserRepository().updateUser(userId, {
                username: String(formData.get('username') ?? ''),
                first_name: String(formData.get('first_name') ?? ''),
                last_name: String(formData.get('last_name') ?? ''),
                email: String(formData.get('email') ?? ''),
                is_staff: formData.has('is_staff'),
                is_active: formData.has('is_active')
            });
            onSaved(updatedUser);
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
                        <p role="status">Utilisateur modifié avec succès.</p>
                        <button className="btn-dan" type="button" onClick={onClose}>Fermer</button>
                    </div>
                </div>
            </div>
        );
    }

    return(
        <div className="basic-window-backdrop">
            <div className="basic-window" role="dialog" aria-modal="true" data-user-id={userId}>
                <div className="basic-window-titlebar">
                    <p className="basic-window-title">Edition de <i>{username}</i></p>
                    <button className="btn-dan" type="button" onClick={onClose}><CircleX size={18} aria-hidden="true"/></button>
                </div>
                <div className="basic-window-content">
                    {error && <p role="alert">{error}</p>}
                    <form className="gestionara-form" onSubmit={handleSubmit}>
                        <div className="gestionara-form-row">
                            <label className="gestionara-form-label" htmlFor={`username-${userId}`}>Nom d’utilisateur :</label>
                            <input className="gestionara-form-textinput" type="text" name="username" id={`username-${userId}`} defaultValue={username} />
                        </div>
                        <div className="gestionara-form-row">
                            <label className="gestionara-form-label" htmlFor={`first-name-${userId}`}>Prénom : </label>
                            <input className="gestionara-form-textinput" type="text" name="first_name" id={`first-name-${userId}`} defaultValue={firstName} />
                        </div>
                        <div className="gestionara-form-row">
                            <label className="gestionara-form-label" htmlFor={`last-name-${userId}`}>Nom : </label>
                            <input className="gestionara-form-textinput" type="text" name="last_name" id={`last-name-${userId}`} defaultValue={lastName} />
                        </div>
                        <div className="gestionara-form-row">
                            <label className="gestionara-form-label" htmlFor={`email-${userId}`}>E-Mail : </label>
                            <input className="gestionara-form-textinput" type="text" name="email" id={`email-${userId}`} defaultValue={email} />
                        </div>
                        <div className="gestionara-form-row">
                            <label className="gestionara-form-label" htmlFor={`is_staff-${userId}`}>Statut "STAFF" : </label>
                            <input className="gestionara-form-checkbox" type="checkbox" name="is_staff" id={`is_staff-${userId}`} defaultChecked={isStaff} />

                            <label className="gestionara-form-label" htmlFor={`isActive-${userId}`}>Actif : </label>
                            <input className="gestionara-form-checkbox" type="checkbox" name="is_active" id={`is_active-${userId}`} defaultChecked={isActive} />
                        </div>
                        <hr />
                        <div className="gestionara-form-row">
                            <button className="btn-prim" type="submit">Modifier l'utilisateur</button>
                        </div>
                    </form>
                </div>
            </div>
        </div>
    );
}