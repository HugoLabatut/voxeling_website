/**
-> Gestionara - StatsRepository.tsx
-> Dashboard statistics API
-> Copyright (c) Voxeling. All rights reserved.
**/

import { apiFetch } from '../api';

export type StatsPeriod = 7 | 30 | 90;

export type StatsTotals = {
    views: number;
    visits: number;
    contacts: number;
}

export type StatsDay = StatsTotals & {
    day: string;
}

export type StatsShare = {
    key: string;
    label: string;
    visits: number;
}

export type SiteStats = {
    days: StatsPeriod;
    start: string;
    end: string;
    series: StatsDay[];
    totals: StatsTotals;
    previous: StatsTotals;
    top_pages: { path: string; title: string; views: number }[];
    sources: StatsShare[];
    devices: StatsShare[];
    referrers: { host: string; visits: number }[];
}

export default class StatsRepository
{
    public async getStats(days: StatsPeriod): Promise<SiteStats> {
        return apiFetch(`/api/gestionara/stats/?days=${days}`);
    }
}
