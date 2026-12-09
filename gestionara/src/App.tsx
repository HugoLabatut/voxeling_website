/**
-> Gestionara - App.tsx
-> Back office routes and layout
-> Copyright (c) Voxeling. All rights reserved.
**/

import './App.css';
import Menu from './components/Menu';
import HomePage from './pages/HomePage';
import UsersPage from './pages/UsersPage';
import UserSettingsPage from './pages/UserSettingsPage';
import NotFoundPage from './pages/404';
import { BrowserRouter, Route, Routes } from 'react-router-dom';
import SiteSettingsPage from './pages/SiteSettingsPage';
import ContentPage from './pages/ContentPage';
import PageEditorPage from './pages/PageEditorPage';
import MediaPage from './pages/MediaPage';
import SiteStylePage from './pages/SiteStylePage';
import SiteIdentityPage from './pages/SiteIdentityPage';
import I18nProvider from './components/I18nProvider';
import ModulesProvider from './components/ModulesProvider';
import ModuleRoutes from './components/ModuleRoutes';
import ModulesPage from './pages/ModulesPage';
import InvoicesPage from './pages/InvoicesPage';
import InvoiceEditorPage from './pages/InvoiceEditorPage';
import InvoicingCustomersPage from './pages/InvoicingCustomersPage';
import ReceivedInvoicesPage from './pages/ReceivedInvoicesPage';
import InvoicingSettingsPage from './pages/InvoicingSettingsPage';

function App() {
  return (
    <I18nProvider>
    <ModulesProvider>
    <BrowserRouter basename="gestionara">
        <div className="app-layout">
          <Menu />
          <main>
            <Routes>
              <Route path="/" element={<HomePage />} />
              <Route path="/content" element={<ContentPage />} />
              <Route path="/content/:pageId" element={<PageEditorPage />} />
              <Route path="/media" element={<MediaPage />} />
              <Route path="/users" element={<UsersPage />} />
              <Route path="/user-settings" element={<UserSettingsPage />} />
              <Route path="/site-settings" element={<SiteSettingsPage />} />
              <Route path="/site-style" element={<SiteStylePage />} />
              <Route path="/site-identity" element={<SiteIdentityPage />} />
              <Route path="/modules" element={<ModulesPage />} />
              <Route path="/modules/:moduleName/*" element={<ModuleRoutes />} />
              <Route path="/invoicing" element={<InvoicesPage />} />
              <Route path="/invoicing/customers" element={<InvoicingCustomersPage />} />
              <Route path="/invoicing/received" element={<ReceivedInvoicesPage />} />
              <Route path="/invoicing/settings" element={<InvoicingSettingsPage />} />
              <Route path="/invoicing/:invoiceId" element={<InvoiceEditorPage />} />
              <Route path="*" element={<NotFoundPage />} />
            </Routes>
          </main>
        </div>
    </BrowserRouter>
    </ModulesProvider>
    </I18nProvider>
  )
}

export default App
