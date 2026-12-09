/**
-> Gestionara - Menu.tsx
-> Side menu, with entries from enabled modules
-> Copyright (c) Voxeling. All rights reserved.
**/

import './Menu.css'
import {NavLink} from 'react-router-dom';
import {House, Users, LogOut, Settings, UserCog, TextInitial, Images, Palette, PanelLeftClose, PanelLeftOpen, Puzzle, Receipt, Building2} from 'lucide-react'
import {useState, useEffect} from 'react';
import UserRepository from '../core/repositories/UserRepository';
import packageInfo from '../../package.json'
import { useTranslation } from '../core/i18n';
import { useModules } from '../core/modulesContext';
import { isAllowed } from '../core/modules';

const COLLAPSED_KEY = 'gestionara-menu-collapsed';

export default function Menu() {
    const { t } = useTranslation();
    const { active } = useModules();
    const moduleLinks = active.flatMap(({ info, front }) =>
        (front.menu ?? []).filter((item) => isAllowed(info, item.permission)).map((item) => ({ ...item, to: `/modules/${info.name}${item.path ? `/${item.path}` : ''}` }))
    );
    const [isStaff, setIsStaff] = useState(false);
    const [canInvoice, setCanInvoice] = useState(false);
    const [error, setError] = useState('');
    // The collapsed state is remembered in this browser
    const [collapsed, setCollapsed] = useState(() => localStorage.getItem(COLLAPSED_KEY) === 'true');

    function toggleCollapsed() {
        setCollapsed((current) => {
            localStorage.setItem(COLLAPSED_KEY, String(!current));
            return !current;
        });
    }
    
        useEffect(() => {
            new UserRepository()
            .getCurrentUser()
            .then((user) => { setIsStaff(user.is_staff); setCanInvoice(user.can_invoice); })
            .catch(() => setError("Impossible de charger le nom d'utilisateur"))
        }, []);
    
    const csrfToken =
        document.cookie
            .split('; ')
            .find((cookie) => cookie.startsWith('csrftoken='))
            ?.split('=')[1] ?? ''

    return(
        <>
            <section id="menu-body" className={collapsed ? 'collapsed' : ''}>
                <div className="menu-titlebar">
                    <h1>{collapsed ? 'G' : 'Gestionara'}</h1>
                    <button
                        type="button"
                        className="menu-toggle"
                        aria-label={collapsed ? t('Agrandir le menu') : t('Réduire le menu')}
                        title={collapsed ? t('Agrandir le menu') : t('Réduire le menu')}
                        aria-expanded={!collapsed}
                        aria-controls="menu-nav"
                        onClick={toggleCollapsed}
                    >
                        {collapsed ? <PanelLeftOpen size={18} aria-hidden="true" /> : <PanelLeftClose size={18} aria-hidden="true" />}
                    </button>
                </div>
                {error && <p role="alert">{t(error)}</p>}
                <nav id="menu-nav">
                    <ul id="menu-nav-list">
                        <li>
                            <NavLink to="/" end className={({ isActive }) => `menu-nav-link${isActive ? ' active' : ''}`} title={collapsed ? t("Accueil") : undefined}>
                                <House size={18} aria-hidden="true" />
                                <span className="menu-label">{t("Accueil")}</span>
                            </NavLink>
                            <NavLink to="/content" className={({ isActive }) => `menu-nav-link${isActive ? ' active' : ''}`} title={collapsed ? t("Contenus") : undefined}>
                                <TextInitial size={18} aria-hidden="true" />
                                <span className="menu-label">{t("Contenus")}</span>
                            </NavLink>
                            <NavLink to="/media" className={({ isActive }) => `menu-nav-link${isActive ? ' active' : ''}`} title={collapsed ? t("Médiathèque") : undefined}>
                                <Images size={18} aria-hidden="true" />
                                <span className="menu-label">{t("Médiathèque")}</span>
                            </NavLink>
                            {canInvoice && (
                            <NavLink to="/invoicing" className={({ isActive }) => `menu-nav-link${isActive ? ' active' : ''}`} title={collapsed ? t("Facturation") : undefined}>
                                <Receipt size={18} aria-hidden="true" />
                                <span className="menu-label">{t("Facturation")}</span>
                            </NavLink>
                            )}
                            {isStaff && (
                            <NavLink to="/users" className={({ isActive }) => `menu-nav-link${isActive ? ' active' : ''}`} title={collapsed ? t("Utilisateurs") : undefined}>
                                <Users size={18} aria-hidden="true" />
                                <span className="menu-label">{t("Utilisateurs")}</span>
                            </NavLink>
                            )}
                            {moduleLinks.map((item) => (
                                <NavLink key={item.to + item.label} to={item.to} end={!item.path} className={({ isActive }) => `menu-nav-link${isActive ? ' active' : ''}`} title={collapsed ? t(item.label) : undefined}>
                                    <item.icon size={18} aria-hidden="true" />
                                    <span className="menu-label">{t(item.label)}</span>
                                </NavLink>
                            ))}

                            <hr />

                            <NavLink to="/user-settings" className={({ isActive }) => `menu-nav-link${isActive ? ' active' : ''}`} title={collapsed ? t("Paramètres de l'utilisateur") : undefined}>
                                <UserCog size={18} aria-hidden="true" />
                                <span className="menu-label">{t("Paramètres de l'utilisateur")}</span>
                            </NavLink>
                            {isStaff && (
                                <NavLink to="/site-style" className={({ isActive }) => `menu-nav-link${isActive ? ' active' : ''}`} title={collapsed ? t("Style du site") : undefined}>
                                    <Palette size={18} aria-hidden="true" />
                                    <span className="menu-label">{t("Style du site")}</span>
                                </NavLink>
                            )}
                            {isStaff && (
                                <NavLink to="/site-identity" className={({ isActive }) => `menu-nav-link${isActive ? ' active' : ''}`} title={collapsed ? t("Identité du site") : undefined}>
                                    <Building2 size={18} aria-hidden="true" />
                                    <span className="menu-label">{t("Identité du site")}</span>
                                </NavLink>
                            )}
                            {isStaff && (
                                <NavLink to="/modules" end className={({ isActive }) => `menu-nav-link${isActive ? ' active' : ''}`} title={collapsed ? t("Modules") : undefined}>
                                    <Puzzle size={18} aria-hidden="true" />
                                    <span className="menu-label">{t("Modules")}</span>
                                </NavLink>
                            )}
                            {isStaff && (
                                <NavLink to="/site-settings" className={({ isActive }) => `menu-nav-link${isActive ? ' active' : ''}`} title={collapsed ? t("Paramètres globaux") : undefined}>
                                    <Settings size={18} aria-hidden="true" />
                                    <span className="menu-label">{t("Paramètres globaux")}</span>
                                </NavLink>
                            )}
                        </li>
                    </ul>
                </nav>
                
                <div className='menu-logout-form'>
                    <small id='gestionara-copyright' className="menu-label">Gestionara ver. {packageInfo.version} - © 2026 Voxeling</small>
                    <form method="post" action="/gestionara/logout/">
                        <input type="hidden" name="csrfmiddlewaretoken" value={csrfToken} />
                        <button className="menu-logout-button" type="submit" title={collapsed ? t('Se déconnecter') : undefined}>
                            <LogOut size={18} aria-hidden="true" />
                            <span className="menu-label">{t('Se déconnecter')}</span>
                        </button>
                    </form>
                </div>
            </section>
        </>
    );
}