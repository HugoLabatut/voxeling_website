/**
-> Gestionara - UsersList.tsx
-> Users table
-> Copyright (c) Voxeling. All rights reserved.
**/

import { Edit, PlusCircle, Trash } from 'lucide-react';
import UserRepository, { type ManagedUser } from '../core/repositories/UserRepository';
import { useEffect, useState } from 'react';
import AdminUserSettingsWdw from './AdminUserSettingsWdw';
import AdminAddUserWdw from './AdminAddUserWdw';
import AdminDeleteUserWdw from './AdminDeleteUserWdw';


export default function UsersList() {
    const [users, setUsers] = useState<ManagedUser[]>([]);
    const [error, setError] = useState('');
    const [loading, setLoading] = useState(true);
    const [editingUser, setEditingUser] = useState<ManagedUser | null>(null);
    const [addUser, setAddUser] = useState(false);
    const [deleteUser, setDeleteUser] = useState<ManagedUser | null>(null);;

    useEffect(() => {
        new UserRepository()
        .getUsers()
        .then(setUsers)
        .catch(() => setError('Impossible de charger les utilisateurs.'))
        .finally(() => setLoading(false))
    }, []);

    if(error) return <p>{error}</p>;
    if(loading) return <p>Chargement...</p>;
    if (users.length === 0) 
        return (
        <p>Aucun utilisateur à charger.</p>
    );

    return (
        <>
            <table>
                <tr>
                    <th>ID</th>
                    <th>Nom d'utilisateur</th>
                    <th>Prénom et nom</th>
                    <th>E-Mail</th>
                    <th>Statut "STAFF"</th>
                    <th>Compte actif</th>
                    <th>Groupe</th>
                    <th>Date de création</th>
                    <th>Actions</th>
                </tr>
                {users.map((user) => (
                    <tr key={user.id}>
                        <th>{user.id}</th>
                        <td>{user.username}</td>
                        <td>{[user.first_name, user.last_name].filter(Boolean).join(' ') || 'Non indiqué.'}</td>
                        <td>{user.email}</td>
                        <td>{user.is_staff ? 'Oui' : 'Non'}</td>
                        <td>{user.is_active ? 'Oui' : 'Non'}</td>
                        <td>{user.groups.length ? user.groups.join(', ') : 'Aucun groupe'}</td>
                        <td>
                        {new Date(user.date_joined).toLocaleDateString('fr-FR', {
                            day: '2-digit',
                            month: '2-digit',
                            year: 'numeric',
                        })}
                        </td>
                        <td><button type="button" className="btn-prim" aria-label={`Modifier ${user.username}`} onClick={() => setEditingUser(user)}><Edit size={18} aria-hidden="true" /></button><button className="btn-dan"><Trash size={18} aria-hidden="true" onClick={() => setDeleteUser(user)}/></button></td>
                    </tr>
                ))}
                <tr id="table-actions">
                    <td colSpan={8}>Nombre d’utilisateurs : {users.length}</td>
                    <td colSpan={1}><button type="button" className="btn-prim"><PlusCircle size={18} aria-hidden="true" onClick={() => setAddUser(true)} /></button></td>
                </tr>
            </table>
            {editingUser && (
                <AdminUserSettingsWdw 
                    userId={editingUser.id}
                    username={editingUser.username}
                    firstName={editingUser.first_name}
                    lastName={editingUser.last_name}
                    email={editingUser.email}
                    isStaff={editingUser.is_staff}
                    isActive={editingUser.is_active}
                    createdAt={editingUser.date_joined}
                    onClose={() => setEditingUser(null)}
                    onSaved={(updatedUser) => {
                        setUsers((currentUsers) => 
                            currentUsers.map((user) =>
                                user.id === updatedUser.id ? updatedUser : user
                            )
                        )
                    }}
                />
            )}
            {addUser && (
                <AdminAddUserWdw
                    onClose={() => setAddUser(false)}
                    onSaved={(addedUser) => {
                        setUsers((currentUsers) =>
                            [...currentUsers, addedUser].sort((a, b) => 
                                a.username.localeCompare(b.username)
                            )
                        )
                    }}
                />
            )}
            {deleteUser && (
                <AdminDeleteUserWdw
                    id={deleteUser.id}
                    username={deleteUser.username}
                    onClose={() => setDeleteUser(null)}
                    onDeleted={(deletedId) => {
                        setUsers((currentUsers) =>
                            currentUsers.filter((user) => user.id !== deletedId)
                        )
                    }}
                />
            )}
        </>
    );
}