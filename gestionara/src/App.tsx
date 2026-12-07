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
import I18nProvider from './components/I18nProvider';

function App() {
  return (
    <I18nProvider>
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
              <Route path="*" element={<NotFoundPage />} />
            </Routes>
          </main>
        </div>
    </BrowserRouter>
    </I18nProvider>
  )
}

export default App
