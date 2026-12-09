/**
-> Gestionara - slugify.tsx
-> Turns a title into a URL slug
-> Copyright (c) Voxeling. All rights reserved.
**/

// "Nos gîtes & chambres" -> "nos-gites-chambres"
export function slugify(text: string): string {
    return text
        .normalize('NFD')
        .replace(/\p{Diacritic}/gu, '')
        .toLowerCase()
        .replace(/[^a-z0-9]+/g, '-')
        .replace(/^-+|-+$/g, '');
}
