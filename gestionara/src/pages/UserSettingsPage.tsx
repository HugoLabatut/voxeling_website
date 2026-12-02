import UserRepository from '../core/repositories/UserRepository';
import { useEffect, useState } from 'react';

export default function UserSettingsPage() {
    const [username, setUsername] = useState('');
    const [error, setError] = useState('');

    useEffect(() => {
        new UserRepository()
        .getCurrentUser()
        .then((user) => setUsername(user.name))
        .catch(() => setError("Impossible de charger le nom d'utilisateur"))
    }, []);

    return(
        <div className="page">
            {error ? <p>{error}</p> : <h2>Paramètres de <i>{username || '...'}</i></h2>}
        </div>
    );
}