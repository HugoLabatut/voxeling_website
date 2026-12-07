import { useEffect, useState } from 'react';
import SiteRepository from '../core/repositories/SiteRepository';
import MenusEditor from '../components/MenusEditor';

export default function SiteSettingsPage() {
    const [validationEnabled, setValidationEnabled] = useState(false);
    const [error, setError] = useState('');
    const [message, setMessage] = useState('');

    useEffect(() => {
        new SiteRepository()
        .getSettings()
        .then((settings) => setValidationEnabled(settings.validation_enabled))
        .catch(() => setError('Impossible de charger les paramètres.'))
    }, []);

    async function toggleValidation(enabled: boolean) {
        setError('');
        setMessage('');

        try {
            const settings = await new SiteRepository().updateSettings({ validation_enabled: enabled });
            setValidationEnabled(settings.validation_enabled);
            setMessage(settings.validation_enabled ? 'Circuit de validation activé.' : 'Circuit de validation désactivé.');
        } catch (err) {
            setError(err instanceof Error ? err.message : 'La modification a échoué.');
        }
    }

    return(
        <div className="page">
            <h2>Paramètres du site</h2>

            <h3>Circuit de validation</h3>
            <div className="gestionara-form">
                <div className="gestionara-form-row">
                    <label className="gestionara-form-label" htmlFor="validation_enabled">Relecture obligatoire avant publication : </label>
                    <input className="gestionara-form-checkbox" type="checkbox" id="validation_enabled" checked={validationEnabled} onChange={(event) => toggleValidation(event.target.checked)} />
                </div>
                <p>
                    Activé, seuls les administrateurs et les membres du groupe <b>Publisher</b> publient les pages.
                    Les membres du groupe <b>Reviewer</b> peuvent renvoyer une page en brouillon.
                </p>
            </div>
            {error && <p role="alert" className="page-error">{error}</p>}
            {message && <p role="status">{message}</p>}

            <h3>Menus du site</h3>
            <MenusEditor />
        </div>
    );
}
