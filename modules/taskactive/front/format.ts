/**
-> Gestionara - format.ts
-> TaskActive module: conversions between the screens and the stored units
-> Copyright (c) Voxeling. All rights reserved.
**/

// Screens show percents and euros; the server stores basis points and cents, like the app.

const PERCENT = new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 2 });
const EUROS = new Intl.NumberFormat('fr-FR', { style: 'currency', currency: 'EUR' });

// 2560 -> "25,6 %"
export function formatPercent(basisPoints: number): string {
    return `${PERCENT.format(basisPoints / 100)} %`;
}

// 3750000 -> "37 500,00 €"
export function formatEuros(cents: number): string {
    return EUROS.format(cents / 100);
}

// "25,6" -> 2560 ; null if not a number
export function percentToBasisPoints(text: string): number | null {
    const value = Number(text.trim().replace(',', '.'));
    return text.trim() === '' || !Number.isFinite(value) ? null : Math.round(value * 100);
}

// "37 500" -> 3750000 ; null if not a number
export function eurosToCents(text: string): number | null {
    const value = Number(text.replace(/\s/g, '').replace(',', '.'));
    return text.trim() === '' || !Number.isFinite(value) ? null : Math.round(value * 100);
}

// "2026-07-01" -> "01/07/2026", without going through the time zone
export function formatDate(isoDate: string): string {
    const [year, month, day] = isoDate.slice(0, 10).split('-');
    return `${day}/${month}/${year}`;
}
