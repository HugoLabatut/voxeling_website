/**
-> Gestionara - HomePage.tsx
-> Dashboard: site statistics and shortcuts
-> Copyright (c) Voxeling. All rights reserved.
**/

import './HomePage.css';
import { ArrowDownRight, ArrowUpRight, Edit, Minus } from 'lucide-react';
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import StatsRepository, { type SiteStats, type StatsPeriod } from '../core/repositories/StatsRepository';
import PageRepository, { PAGE_STATUS_LABELS, type PageSummary } from '../core/repositories/PageRepository';
import UserRepository from '../core/repositories/UserRepository';
import { evolution } from '../core/formatStats';
import VisitsChart from '../components/VisitsChart';
import BarList from '../components/BarList';
import InvoicingCard from '../components/InvoicingCard';
import { useTranslation } from '../core/i18n';
import { useModules } from '../core/modulesContext';
import { isAllowed } from '../core/modules';

const PERIODS: StatsPeriod[] = [7, 30, 90];

type StatTileProps = {
    label: string;
    value: number;
    previous: number;
    days: StatsPeriod;
}

function StatTile({ label, value, previous, days }: StatTileProps) {
    const { t, locale } = useTranslation();
    const change = evolution(value, previous);
    const Icon = change === null || change === 0 ? Minus : change > 0 ? ArrowUpRight : ArrowDownRight;

    return(
        <div className="stat-tile">
            <span className="stat-tile-label">{label}</span>
            <strong className="stat-tile-value">{value.toLocaleString(locale)}</strong>
            <span className="stat-tile-change">
                <Icon size={16} aria-hidden="true" />
                {change === null
                    ? t('Rien à comparer aux {days} jours précédents', { days })
                    : t('{change} % par rapport aux {days} jours précédents', { change: `${change > 0 ? '+' : ''}${change}`, days })}
            </span>
        </div>
    );
}

export default function HomePage() {
    const { t } = useTranslation();
    const { active } = useModules();
    const moduleCards = active.flatMap(({ info, front }) =>
        (front.dashboardCards ?? []).filter((card) => isAllowed(info, card.permission)).map((card) => ({ ...card, key: `${info.name}-${card.id}` }))
    );
    const [days, setDays] = useState<StatsPeriod>(30);
    const [stats, setStats] = useState<SiteStats | null>(null);
    const [pages, setPages] = useState<PageSummary[]>([]);
    const [name, setName] = useState('');
    const [canInvoice, setCanInvoice] = useState(false);
    const [error, setError] = useState('');

    useEffect(() => {
        new StatsRepository()
        .getStats(days)
        .then(setStats)
        .catch(() => setError('Impossible de charger les statistiques.'))
    }, [days]);

    useEffect(() => {
        new PageRepository().getPages().then(setPages).catch(() => setPages([]));
        new UserRepository().getCurrentUser().then((user) => { setName(user.name); setCanInvoice(user.can_invoice); }).catch(() => setName(''));
    }, []);

    const recentPages = [...pages]
        .sort((first, second) => second.updated_at.localeCompare(first.updated_at))
        .slice(0, 5);
    const waitingPages = pages.filter((page) => page.status === 'draft' || page.status === 'review');

    return(
        <div className="page dashboard">
            <div className="dashboard-header">
                <h2>{name ? t('Bonjour {name} !', { name }) : t('Bienvenue sur Gestionara !')}</h2>
                <div className="period-filter" role="group" aria-label={t('Période')}>
                    {PERIODS.map((period) => (
                        <button
                            key={period}
                            type="button"
                            aria-pressed={days === period}
                            className={days === period ? 'active' : ''}
                            onClick={() => setDays(period)}
                        >
                            {t('{days} jours', { days: period })}
                        </button>
                    ))}
                </div>
            </div>

            {error && <p role="alert" className="page-error">{t(error)}</p>}

            {stats && (
                <>
                    <div className="stat-tiles">
                        <StatTile label={t('Visites')} value={stats.totals.visits} previous={stats.previous.visits} days={days} />
                        <StatTile label={t('Pages vues')} value={stats.totals.views} previous={stats.previous.views} days={days} />
                        <StatTile label={t('Messages reçus')} value={stats.totals.contacts} previous={stats.previous.contacts} days={days} />
                    </div>

                    <section className="dashboard-card">
                        <h3>{t('Fréquentation')}</h3>
                        {stats.totals.views === 0 ? (
                            <p className="dashboard-empty">
                                {t("Aucune visite enregistrée sur cette période. Les visites de l'équipe connectée et des robots ne sont pas comptées.")}
                            </p>
                        ) : (
                            <VisitsChart series={stats.series} />
                        )}
                    </section>

                    <div className="dashboard-grid">
                        <section className="dashboard-card">
                            <h3>{t('Pages les plus vues')}</h3>
                            {stats.top_pages.length === 0 ? <p className="dashboard-empty">{t('Aucune page vue.')}</p> : (
                                <BarList
                                    unit={t('pages vues')}
                                    rows={stats.top_pages.map((page) => ({ key: page.path, label: t(page.title), value: page.views }))}
                                />
                            )}
                        </section>

                        <section className="dashboard-card">
                            <h3>{t('Sources de trafic')}</h3>
                            <BarList unit={t('visites')} rows={stats.sources.map((source) => ({ key: source.key, label: t(source.label), value: source.visits }))} />
                            {stats.referrers.length > 0 && (
                                <>
                                    <h4>{t('Sites qui vous envoient des visiteurs')}</h4>
                                    <BarList unit={t('visites')} rows={stats.referrers.map((referrer) => ({ key: referrer.host, label: referrer.host, value: referrer.visits }))} />
                                </>
                            )}
                        </section>

                        <section className="dashboard-card">
                            <h3>{t('Appareils')}</h3>
                            <BarList unit={t('visites')} rows={stats.devices.map((device) => ({ key: device.key, label: t(device.label), value: device.visits }))} />
                        </section>

                        <section className="dashboard-card">
                            <h3>{t('Raccourcis')}</h3>
                            <h4>{t('Dernières pages modifiées')}</h4>
                            {recentPages.length === 0 ? <p className="dashboard-empty">{t("Aucune page pour l'instant.")}</p> : (
                                <ul className="shortcut-list">
                                    {recentPages.map((page) => (
                                        <li key={page.id}>
                                            <Link to={`/content/${page.id}`}><Edit size={14} aria-hidden="true" /> {page.title}</Link>
                                            <small>{t(PAGE_STATUS_LABELS[page.status])}</small>
                                        </li>
                                    ))}
                                </ul>
                            )}
                            <h4>{t('En attente')}</h4>
                            <p>
                                {t('{drafts} brouillon(s), {reviews} page(s) en relecture.', {
                                    drafts: waitingPages.filter((page) => page.status === 'draft').length,
                                    reviews: waitingPages.filter((page) => page.status === 'review').length,
                                })}{' '}
                                <Link to="/content">{t('Voir les contenus')}</Link>
                            </p>
                        </section>

                        {canInvoice && (
                            <section className="dashboard-card">
                                <h3>{t('Facturation')}</h3>
                                <InvoicingCard />
                            </section>
                        )}

                        {moduleCards.map(({ key, title, Card }) => (
                            <section key={key} className="dashboard-card">
                                <h3>{t(title)}</h3>
                                <Card />
                            </section>
                        ))}
                    </div>
                </>
            )}
        </div>
    );
}
