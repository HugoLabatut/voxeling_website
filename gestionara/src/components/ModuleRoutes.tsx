/**
-> Gestionara - ModuleRoutes.tsx
-> Routes of a module's back office pages
-> Copyright (c) Voxeling. All rights reserved.
**/

import { Route, Routes, useParams } from 'react-router-dom';
import { useModules } from '../core/modulesContext';
import { isAllowed } from '../core/modules';
import NotFoundPage from '../pages/404';

export default function ModuleRoutes() {
    const { moduleName } = useParams();
    const { active } = useModules();
    const found = active.find(({ info }) => info.name === moduleName);

    if (!found) {
        return <NotFoundPage />;
    }

    return (
        <Routes>
            {(found.front.pages ?? []).filter((page) => isAllowed(found.info, page.permission)).map((page) => (
                <Route key={page.path || 'index'} path={page.path || undefined} index={!page.path} element={page.element} />
            ))}
            <Route path="*" element={<NotFoundPage />} />
        </Routes>
    );
}
