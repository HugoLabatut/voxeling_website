// "2026-12-07" : date du serveur, sans fuseau, à lire comme une date locale
export function formatDay(day: string, locale: string, long = false): string {
    const [year, month, date] = day.split('-').map(Number);
    const options: Intl.DateTimeFormatOptions = long
        ? { weekday: 'long', day: 'numeric', month: 'long' }
        : { day: 'numeric', month: 'short' };
    return new Intl.DateTimeFormat(locale, options).format(new Date(year, month - 1, date));
}

// Évolution par rapport à la période précédente, ou null si rien à comparer
export function evolution(current: number, previous: number): number | null {
    if (previous === 0) {
        return null;
    }
    return Math.round((current - previous) / previous * 100);
}
