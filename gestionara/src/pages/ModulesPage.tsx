/**
-> Gestionara - ModulesPage.tsx
-> Installed modules: activation and permissions (admins)
-> Copyright (c) Voxeling. All rights reserved.
**/

import { Puzzle } from 'lucide-react';
import { useState } from 'react';
import ModuleRepository, { type InstalledModuleInfo, type ModuleRole } from '../core/repositories/ModuleRepository';
import { useModules } from '../core/modulesContext';
import { MODULE_FRONTS } from '../core/modules';
import { useTranslation } from '../core/i18n';

const ROLES: { role: ModuleRole; label: string }[] = [
    { role: 'Employee', label: 'Employés' },
    { role: 'Reviewer', label: 'Relecteurs' },
    { role: 'Publisher', label: 'Publieurs' },
];

export default function ModulesPage() {
    const { t } = useTranslation();
    const { installed, reload } = useModules();
    const [error, setError] = useState('');
    const [message, setMessage] = useState('');

    async function update(module: InstalledModuleInfo, data: Parameters<ModuleRepository['updateModule']>[1], done: string) {
        setError('');
        setMessage('');
        try {
            await new ModuleRepository().updateModule(module.name, data);
            reload();
            setMessage(done);
        } catch (err) {
            setError(err instanceof Error ? err.message : t('La modification a échoué.'));
        }
    }

    function toggleRole(module: InstalledModuleInfo, codename: string, role: ModuleRole, granted: boolean) {
        const permission = module.permissions?.find((item) => item.codename === codename);
        if (!permission) {
            return;
        }
        const groups = granted ? [...permission.groups, role] : permission.groups.filter((group) => group !== role);
        update(module, { permissions: { [codename]: groups } }, t('Permissions enregistrées.'));
    }

    return (
        <div className="page">
            <h2>{t('Modules')}</h2>
            <p>{t("Les modules ajoutent des fonctions au site et à Gestionara. Un module installé reste invisible tant qu'il n'est pas activé.")}</p>
            {error && <p role="alert" className="page-error">{error}</p>}
            {message && <p role="status">{message}</p>}

            {installed.length === 0 && <p>{t('Aucun module installé sur ce site.')}</p>}

            {installed.map((module) => (
                <section key={module.name} className="module-card" aria-labelledby={`module-${module.name}`}>
                    <div className="module-card-header">
                        <Puzzle size={22} aria-hidden="true" />
                        <h3 id={`module-${module.name}`}>{module.label}</h3>
                        <small>{t('version {version} · {author}', { version: module.version, author: module.author })}</small>
                        <label className="module-toggle">
                            <input
                                type="checkbox"
                                checked={module.enabled}
                                onChange={(event) => update(module, { enabled: event.target.checked }, event.target.checked ? t('{label} est activé.', { label: module.label }) : t('{label} est désactivé.', { label: module.label }))}
                            />
                            {t('Activé')}
                        </label>
                    </div>
                    <p>{module.description}</p>
                    {module.dependencies.length > 0 && <p><small>{t('A besoin de : {modules}', { modules: module.dependencies.join(', ') })}</small></p>}
                    {module.enabled && module.front && !MODULE_FRONTS[module.name] && <p className="page-error">{t("L'écran de ce module n'a pas pu être chargé. Rechargez la page ; si cela continue, contactez votre prestataire.")}</p>}
                    {!module.front && !MODULE_FRONTS[module.name] && <p><small>{t("Ce module n'a pas d'écran dans Gestionara.")}</small></p>}

                    {module.permissions && module.permissions.length > 0 && (
                        <table className="module-permissions">
                            <caption>{t('Qui peut faire quoi (les administrateurs peuvent tout faire)')}</caption>
                            <thead>
                                <tr>
                                    <th scope="col">{t('Permission')}</th>
                                    {ROLES.map(({ role, label }) => <th key={role} scope="col">{t(label)}</th>)}
                                </tr>
                            </thead>
                            <tbody>
                                {module.permissions.map((permission) => (
                                    <tr key={permission.codename}>
                                        <th scope="row">{t(permission.label)}</th>
                                        {ROLES.map(({ role, label }) => (
                                            <td key={role}>
                                                <input
                                                    type="checkbox"
                                                    aria-label={`${t(permission.label)} : ${t(label)}`}
                                                    checked={permission.groups.includes(role)}
                                                    onChange={(event) => toggleRole(module, permission.codename, role, event.target.checked)}
                                                />
                                            </td>
                                        ))}
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    )}
                </section>
            ))}
        </div>
    );
}
