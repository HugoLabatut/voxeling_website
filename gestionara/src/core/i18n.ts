import { createContext, useContext } from 'react';

export type InterfaceLanguage = 'fr' | 'en';

export const INTERFACE_LANGUAGES: Record<InterfaceLanguage, string> = {
    fr: 'Français',
    en: 'English',
};

export const LANGUAGE_KEY = 'gestionara-language';

const LOCALES: Record<InterfaceLanguage, string> = {
    fr: 'fr-FR',
    en: 'en-GB',
};

// Textes de l'interface : la clé est le texte français, écrit tel quel dans les composants.
// Un texte sans traduction s'affiche en français.
const MESSAGES: Record<Exclude<InterfaceLanguage, 'fr'>, Record<string, string>> = {
    en: {
        // Menu
        'Accueil': 'Home',
        'Contenus': 'Content',
        'Médiathèque': 'Media library',
        'Utilisateurs': 'Users',
        "Paramètres de l'utilisateur": 'User settings',
        'Style du site': 'Site style',
        'Paramètres globaux': 'Global settings',
        'Se déconnecter': 'Log out',
        'Agrandir le menu': 'Expand the menu',
        'Réduire le menu': 'Collapse the menu',
        "Impossible de charger le nom d'utilisateur": 'Unable to load the user name',

        // Statuts des pages
        'Brouillon': 'Draft',
        'En relecture': 'In review',
        'Programmée': 'Scheduled',
        'Publiée': 'Published',
        'Archivée': 'Archived',

        // Tableau de bord
        'Bonjour {name} !': 'Hello {name}!',
        'Bienvenue sur Gestionara !': 'Welcome to Gestionara!',
        'Période': 'Period',
        '{days} jours': '{days} days',
        'Impossible de charger les statistiques.': 'Unable to load the statistics.',
        'Visites': 'Visits',
        'Pages vues': 'Page views',
        'Messages reçus': 'Messages received',
        'Rien à comparer aux {days} jours précédents': 'Nothing to compare with the previous {days} days',
        '{change} % par rapport aux {days} jours précédents': '{change}% compared with the previous {days} days',
        'Fréquentation': 'Traffic',
        "Aucune visite enregistrée sur cette période. Les visites de l'équipe connectée et des robots ne sont pas comptées.": 'No visits recorded over this period. Visits from the logged-in team and from bots are not counted.',
        'Pages les plus vues': 'Most viewed pages',
        'Aucune page vue.': 'No page viewed.',
        'pages vues': 'page views',
        'visites': 'visits',
        'Sources de trafic': 'Traffic sources',
        'Sites qui vous envoient des visiteurs': 'Websites sending you visitors',
        'Appareils': 'Devices',
        'Raccourcis': 'Shortcuts',
        'Dernières pages modifiées': 'Recently edited pages',
        "Aucune page pour l'instant.": 'No pages yet.',
        'En attente': 'Pending',
        '{drafts} brouillon(s), {reviews} page(s) en relecture.': '{drafts} draft(s), {reviews} page(s) in review.',
        'Voir les contenus': 'See the content',
        'Accès direct': 'Direct access',
        'Moteurs de recherche': 'Search engines',
        'Réseaux sociaux': 'Social networks',
        'Autres sites': 'Other websites',
        'Ordinateur': 'Computer',
        'Mobile': 'Mobile',
        'Tablette': 'Tablet',
        'Message envoyé': 'Message sent',
        'Mentions légales': 'Legal notice',
        'Confidentialité': 'Privacy',
        'Plan du site': 'Sitemap',

        // Graphique
        'Visites et pages vues du {start} au {end}. Flèches gauche et droite pour lire chaque jour.': 'Visits and page views from {start} to {end}. Use the left and right arrows to read each day.',
        '{count} visites': '{count} visits',
        '{count} pages vues': '{count} page views',
        '{count} message(s)': '{count} message(s)',
        'Voir les données': 'See the data',
        'Jour': 'Day',
        'Messages': 'Messages',

        // Paramètres de l'utilisateur
        'Impossible de charger vos informations.': 'Unable to load your details.',
        'Vos informations sont enregistrées.': 'Your details have been saved.',
        'La modification a échoué.': 'The change failed.',
        'Les deux nouveaux mots de passe ne sont pas identiques.': 'The two new passwords do not match.',
        'Mot de passe modifié. Vos autres sessions ouvertes sont déconnectées.': 'Password changed. Your other open sessions have been logged out.',
        'Le changement de mot de passe a échoué.': 'The password change failed.',
        'Chargement...': 'Loading...',
        'Paramètres de {username}': 'Settings of {username}',
        'Mes informations': 'My details',
        'Prénom : ': 'First name: ',
        'Nom : ': 'Last name: ',
        'Adresse E-Mail : ': 'Email address: ',
        'Enregistrer': 'Save',
        'Mot de passe': 'Password',
        'Mot de passe actuel : ': 'Current password: ',
        'Nouveau mot de passe : ': 'New password: ',
        'Confirmation : ': 'Confirmation: ',
        'Au moins 8 caractères, pas uniquement des chiffres, ni trop proche de vos informations.': 'At least 8 characters, not only digits, and not too close to your details.',
        'Changer le mot de passe': 'Change the password',
        'Langue de Gestionara': 'Gestionara language',
        'Langue : ': 'Language: ',
        "Langue de l'interface enregistrée.": 'Interface language saved.',
        'Les écrans sont traduits petit à petit : ceux qui ne le sont pas encore restent en français.': 'Screens are being translated step by step: those not translated yet stay in French.',
    },
};

export function translate(language: InterfaceLanguage, text: string, values: Record<string, string | number> = {}): string {
    const message = language === 'fr' ? text : MESSAGES[language][text] ?? text;
    return message.replace(/\{(\w+)\}/g, (match, name: string) => name in values ? String(values[name]) : match);
}

export function isInterfaceLanguage(value: unknown): value is InterfaceLanguage {
    return typeof value === 'string' && value in INTERFACE_LANGUAGES;
}

export type I18n = {
    language: InterfaceLanguage;
    // Pour les dates et les nombres : fr-FR, en-GB
    locale: string;
    setLanguage: (language: InterfaceLanguage) => void;
    t: (text: string, values?: Record<string, string | number>) => string;
}

export function makeI18n(language: InterfaceLanguage, setLanguage: (language: InterfaceLanguage) => void): I18n {
    return {
        language,
        locale: LOCALES[language],
        setLanguage,
        t: (text, values) => translate(language, text, values),
    };
}

export const I18nContext = createContext<I18n>(makeI18n('fr', () => {}));

export function useTranslation(): I18n {
    return useContext(I18nContext);
}
