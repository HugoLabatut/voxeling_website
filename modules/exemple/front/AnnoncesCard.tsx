/**
-> Gestionara - AnnoncesCard.tsx
-> Example module: dashboard card
-> Copyright (c) Voxeling. All rights reserved.
**/

import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { moduleApi, useModulePermission, useTranslation } from '@gestionara/sdk';
import type { Resume } from './types';

export default function AnnoncesCard() {
    const { t } = useTranslation();
    const [resume, setResume] = useState<Resume | null>(null);
    const canManage = useModulePermission('exemple', 'gerer_annonces');

    useEffect(() => {
        moduleApi('exemple').get<Resume>('resume/').then(setResume).catch(() => setResume(null));
    }, []);

    if (!resume) {
        return null;
    }

    return (
        <p>
            {t('{count} annonce(s) en ligne sur {total}', { count: resume.en_cours, total: resume.total })}
            {canManage && <> · <Link to="/modules/exemple">{t('Gérer les annonces')}</Link></>}
        </p>
    );
}
