/**
-> Gestionara - UserSettingsPage.tsx
-> Current user's details, language and password
-> Copyright (c) Voxeling. All rights reserved.
**/

import UserRepository, { type Profile } from '../core/repositories/UserRepository';
import { useEffect, useState, type SubmitEvent } from 'react';
import { INTERFACE_LANGUAGES, isInterfaceLanguage, useTranslation, type InterfaceLanguage } from '../core/i18n';

export default function UserSettingsPage() {
    const { t, language, setLanguage } = useTranslation();
    const [profile, setProfile] = useState<Profile | null>(null);
    const [error, setError] = useState('');
    const [message, setMessage] = useState('');
    const [passwordError, setPasswordError] = useState('');
    const [passwordMessage, setPasswordMessage] = useState('');
    const [languageError, setLanguageError] = useState('');
    const [languageMessage, setLanguageMessage] = useState('');

    useEffect(() => {
        new UserRepository()
        .getCurrentUser()
        .then(setProfile)
        .catch(() => setError("Impossible de charger vos informations."))
    }, []);

    async function handleProfile(event: SubmitEvent<HTMLFormElement>) {
        event.preventDefault();
        setError('');
        setMessage('');

        const formData = new FormData(event.currentTarget);

        try {
            const updated = await new UserRepository().updateProfile({
                first_name: String(formData.get('first_name') ?? ''),
                last_name: String(formData.get('last_name') ?? ''),
                email: String(formData.get('email') ?? ''),
            });
            setProfile(updated);
            setMessage(t('Vos informations sont enregistrées.'));
        } catch (err) {
            setError(err instanceof Error ? err.message : t('La modification a échoué.'));
        }
    }

    async function handlePassword(event: SubmitEvent<HTMLFormElement>) {
        event.preventDefault();
        setPasswordError('');
        setPasswordMessage('');

        const form = event.currentTarget;
        const formData = new FormData(form);
        const newPassword = String(formData.get('new_password') ?? '');

        if (newPassword !== String(formData.get('confirm_password') ?? '')) {
            setPasswordError(t('Les deux nouveaux mots de passe ne sont pas identiques.'));
            return;
        }

        try {
            await new UserRepository().changePassword(String(formData.get('old_password') ?? ''), newPassword);
            form.reset();
            setPasswordMessage(t('Mot de passe modifié. Vos autres sessions ouvertes sont déconnectées.'));
        } catch (err) {
            setPasswordError(err instanceof Error ? err.message : t('Le changement de mot de passe a échoué.'));
        }
    }

    async function handleLanguage(chosen: InterfaceLanguage) {
        setLanguageError('');
        setLanguageMessage('');

        try {
            const updated = await new UserRepository().updateProfile({ language: chosen });
            if (isInterfaceLanguage(updated.language)) {
                setLanguage(updated.language);
            }
            // In the new language: the UI just switched
            setLanguageMessage(chosen === 'fr' ? "Langue de l'interface enregistrée." : 'Interface language saved.');
        } catch (err) {
            setLanguageError(err instanceof Error ? err.message : t('La modification a échoué.'));
        }
    }

    if (!profile) {
        return(
            <div className="page">
                <h2>{t("Paramètres de l'utilisateur")}</h2>
                {error ? <p role="alert" className="page-error">{t(error)}</p> : <p>{t('Chargement...')}</p>}
            </div>
        );
    }

    return(
        <div className="page settings-page">
            <h2>{t('Paramètres de {username}', { username: profile.username })}</h2>

            <h3>{t('Mes informations')}</h3>
            <form className="gestionara-form" onSubmit={handleProfile}>
                <div className="gestionara-form-row">
                    <label htmlFor="first_name" className="gestionara-form-label">{t('Prénom : ')}</label>
                    <input type="text" name="first_name" id="first_name" className="gestionara-form-textinput" autoComplete="given-name" defaultValue={profile.first_name} />
                </div>
                <div className="gestionara-form-row">
                    <label htmlFor="last_name" className="gestionara-form-label">{t('Nom : ')}</label>
                    <input type="text" name="last_name" id="last_name" className="gestionara-form-textinput" autoComplete="family-name" defaultValue={profile.last_name} />
                </div>
                <div className="gestionara-form-row">
                    <label htmlFor="email" className="gestionara-form-label">{t('Adresse E-Mail : ')}</label>
                    <input type="email" name="email" id="email" className="gestionara-form-textinput" autoComplete="email" required defaultValue={profile.email} />
                </div>
                {error && <p role="alert" className="page-error">{error}</p>}
                {message && <p role="status">{message}</p>}
                <div className="gestionara-form-row">
                    <button className="btn-prim" type="submit">{t('Enregistrer')}</button>
                </div>
            </form>

            <h3>{t('Langue de Gestionara')}</h3>
            <div className="gestionara-form">
                <div className="gestionara-form-row">
                    <label htmlFor="interface_language" className="gestionara-form-label">{t('Langue : ')}</label>
                    <select id="interface_language" value={language} onChange={(event) => handleLanguage(event.target.value as InterfaceLanguage)}>
                        {(Object.keys(INTERFACE_LANGUAGES) as InterfaceLanguage[]).map((code) => (
                            <option key={code} value={code} lang={code}>{INTERFACE_LANGUAGES[code]}</option>
                        ))}
                    </select>
                </div>
                <p>{t('Les écrans sont traduits petit à petit : ceux qui ne le sont pas encore restent en français.')}</p>
                {languageError && <p role="alert" className="page-error">{languageError}</p>}
                {languageMessage && <p role="status">{languageMessage}</p>}
            </div>

            <h3>{t('Mot de passe')}</h3>
            <form className="gestionara-form" onSubmit={handlePassword}>
                {/* Helps password managers recognize the account */}
                <input type="hidden" name="username" autoComplete="username" value={profile.username} />
                <div className="gestionara-form-row">
                    <label htmlFor="old_password" className="gestionara-form-label">{t('Mot de passe actuel : ')}</label>
                    <input type="password" name="old_password" id="old_password" className="gestionara-form-textinput" autoComplete="current-password" required />
                </div>
                <div className="gestionara-form-row">
                    <label htmlFor="new_password" className="gestionara-form-label">{t('Nouveau mot de passe : ')}</label>
                    <input type="password" name="new_password" id="new_password" className="gestionara-form-textinput" autoComplete="new-password" aria-describedby="password-rules" required />
                </div>
                <div className="gestionara-form-row">
                    <label htmlFor="confirm_password" className="gestionara-form-label">{t('Confirmation : ')}</label>
                    <input type="password" name="confirm_password" id="confirm_password" className="gestionara-form-textinput" autoComplete="new-password" required />
                </div>
                <p id="password-rules">{t('Au moins 8 caractères, pas uniquement des chiffres, ni trop proche de vos informations.')}</p>
                {passwordError && <p role="alert" className="page-error">{passwordError}</p>}
                {passwordMessage && <p role="status">{passwordMessage}</p>}
                <div className="gestionara-form-row">
                    <button className="btn-prim" type="submit">{t('Changer le mot de passe')}</button>
                </div>
            </form>
        </div>
    );
}
