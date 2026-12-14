/**
-> Gestionara - InscritsCard.tsx
-> TaskActive module: dashboard card
-> Copyright (c) Voxeling. All rights reserved.
**/

import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { moduleApi, useTranslation } from '@gestionara/sdk';
import type { Resume } from './types';

export default function InscritsCard() {
    const { t } = useTranslation();
    const [resume, setResume] = useState<Resume | null>(null);

    useEffect(() => {
        moduleApi('taskactive').get<Resume>('resume/').then(setResume).catch(() => setResume(null));
    }, []);

    if (!resume) {
        return null;
    }

    return (
        <p>
            {t('{count} inscription(s) confirmée(s)', { count: resume.confirmes })}
            {resume.en_attente > 0 && ` · ${t('{count} en attente', { count: resume.en_attente })}`}
            {' · '}<Link to="/modules/taskactive/liste-attente">{t('Voir la liste')}</Link>
        </p>
    );
}
