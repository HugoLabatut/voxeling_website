import './Menu.css'
import {NavLink} from 'react-router-dom';
import {House, Users, LogOut, Settings, UserCog, TextInitial, Images} from 'lucide-react'
import {useState, useEffect} from 'react';
import UserRepository from '../core/repositories/UserRepository';
import packageInfo from '../../package.json'

export default function Menu() {
    const [isStaff, setIsStaff] = useState(false);
    const [error, setError] = useState('');
    
        useEffect(() => {
            new UserRepository()
            .getCurrentUser()
            .then((user) => setIsStaff(user.is_staff))
            .catch(() => setError("Impossible de charger le nom d'utilisateur"))
        }, []);
    
    const csrfToken =
        document.cookie
            .split('; ')
            .find((cookie) => cookie.startsWith('csrftoken='))
            ?.split('=')[1] ?? ''

    return(
        <>
            <section id="menu-body">
                <h1>Gestionara</h1>
                {error && <p role="alert">{error}</p>}
                <nav id="menu-nav">
                    <ul id="menu-nav-list">
                        <li>
                            <NavLink to="/" end className={({ isActive }) => `menu-nav-link${isActive ? ' active' : ''}`}>
                                <House size={18} aria-hidden="true" />
                                <span>Accueil</span>
                            </NavLink>
                            <NavLink to="/content" className={({ isActive }) => `menu-nav-link${isActive ? ' active' : ''}`}>
                                <TextInitial size={18} aria-hidden="true" />
                                <span>Contenus</span>
                            </NavLink>
                            <NavLink to="/media" className={({ isActive }) => `menu-nav-link${isActive ? ' active' : ''}`}>
                                <Images size={18} aria-hidden="true" />
                                <span>Médiathèque</span>
                            </NavLink>
                            {isStaff && (
                            <NavLink to="/users" className={({ isActive }) => `menu-nav-link${isActive ? ' active' : ''}`}>
                                <Users size={18} aria-hidden="true" />
                                <span>Utilisateurs</span>
                            </NavLink>
                            )}

                            <hr />

                            <NavLink to="/user-settings" className={({ isActive }) => `menu-nav-link${isActive ? ' active' : ''}`}>
                                <UserCog size={18} aria-hidden="true" />
                                <span>Paramètres de l'utilisateur</span>
                            </NavLink>
                            {isStaff && (
                                <NavLink to="/site-settings" className={({ isActive }) => `menu-nav-link${isActive ? ' active' : ''}`}>
                                    <Settings size={18} aria-hidden="true" />
                                    <span>Paramètres globaux</span>
                                </NavLink>
                            )}
                        </li>
                    </ul>
                </nav>
                
                <div className='menu-logout-form'>
                    <small id='gestionara-copyright'>Gestionara ver. {packageInfo.version} - © 2026 Voxeling</small>
                    <form method="post" action="/gestionara/logout/">
                        <input type="hidden" name="csrfmiddlewaretoken" value={csrfToken} />
                        <button className="menu-logout-button" type="submit">
                            <LogOut size={18} aria-hidden="true" />
                            <span>Se déconnecter</span>
                        </button>
                    </form>
                </div>
            </section>
        </>
    );
}