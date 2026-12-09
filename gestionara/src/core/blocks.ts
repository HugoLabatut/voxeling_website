/**
-> Gestionara - blocks.ts
-> Block types, limits and helpers shared by the editor
-> Copyright (c) Voxeling. All rights reserved.
**/

import { Columns2, FileText, Frame, Heading, Image, LayoutGrid, Mail, MousePointerClick, Pilcrow, Puzzle, Video, type LucideIcon } from 'lucide-react';
import type { Block, BlockType, CoreBlockType, ModuleBlock } from './repositories/PageRepository';
import { moduleBlock } from './modules';

export const BLOCK_LABELS: Record<CoreBlockType, string> = {
    heading: 'Titre',
    paragraph: 'Texte',
    image: 'Image',
    gallery: 'Galerie',
    button: 'Bouton',
    video: 'Vidéo',
    file: 'Fichier PDF',
    columns: 'Colonnes',
    section: 'Section',
    contact_form: 'Formulaire de contact',
};

export const BLOCK_ICONS: Record<CoreBlockType, LucideIcon> = {
    heading: Heading,
    paragraph: Pilcrow,
    image: Image,
    gallery: LayoutGrid,
    button: MousePointerClick,
    video: Video,
    file: FileText,
    columns: Columns2,
    section: Frame,
    contact_form: Mail,
};

export const BLOCK_TYPES = Object.keys(BLOCK_LABELS) as CoreBlockType[];

// What a column may hold (same rules as voxeling_main/blocks.py)
export const COLUMN_BLOCK_TYPES: CoreBlockType[] = ['heading', 'paragraph', 'image', 'gallery', 'button', 'video', 'file'];

export const SECTION_BLOCK_TYPES: CoreBlockType[] = BLOCK_TYPES.filter((type) => type !== 'section');

export const SECTION_MAX_OVERLAY = 80;

// Most readable text color on a #RRGGBB background (same as readable_text_on on the server)
export function readableTextOn(color: string): '#000000' | '#ffffff' {
    const [red, green, blue] = [1, 3, 5].map((index) => {
        const value = parseInt(color.slice(index, index + 2), 16) / 255;
        return value <= 0.03928 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4;
    });
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue > 0.179 ? '#000000' : '#ffffff';
}

// Module blocks have a "<module>.<block>" type
export function isModuleBlockType(type: BlockType): type is ModuleBlock['type'] {
    return type.includes('.');
}

export function isModuleBlock(block: Block): block is ModuleBlock {
    return isModuleBlockType(block.type);
}

export function blockLabel(type: BlockType): string {
    if (isModuleBlockType(type)) {
        return moduleBlock(type)?.block.label ?? `Bloc du module « ${type.split('.')[0]} »`;
    }
    return BLOCK_LABELS[type];
}

export function blockIcon(type: BlockType): LucideIcon {
    if (isModuleBlockType(type)) {
        return moduleBlock(type)?.block.icon ?? Puzzle;
    }
    return BLOCK_ICONS[type];
}

// Image width in % of the available space (same bounds as the server)
export const IMAGE_MIN_WIDTH = 10;
export const IMAGE_MAX_WIDTH = 100;

export type ImageAlign = 'left' | 'center' | 'right';

// Carousel: seconds per image (same bounds as the server)
export const CAROUSEL_MIN_INTERVAL = 2;
export const CAROUSEL_MAX_INTERVAL = 15;
export const CAROUSEL_DEFAULT_INTERVAL = 5;

export function newBlock(type: BlockType): Block {
    const id = crypto.randomUUID();
    if (isModuleBlockType(type)) {
        return { id, type, data: moduleBlock(type)?.block.create() ?? {} };
    }
    switch (type) {
        case 'heading':
            return { id, type, level: 2, text: '' };
        case 'paragraph':
            return { id, type, format: 'html', text: '' };
        case 'image':
            return { id, type, media: null, caption: '', width: 100 };
        case 'gallery':
            return { id, type, media: [] };
        case 'button':
            return { id, type, label: '', url: '' };
        case 'video':
            return { id, type, url: '', caption: '' };
        case 'file':
            return { id, type, document: null, label: '' };
        case 'columns':
            return { id, type, columns: [[], []] };
        case 'section':
            return { id, type, blocks: [] };
        case 'contact_form':
            return { id, type };
    }
}

// Replaces a block by id, even nested in a column or section
export function replaceBlock(blocks: Block[], updated: Block): Block[] {
    return blocks.map((block) => {
        if (block.id === updated.id) {
            return updated;
        }
        if (block.type === 'columns') {
            return { ...block, columns: block.columns.map((column) => replaceBlock(column, updated)) };
        }
        if (block.type === 'section') {
            return { ...block, blocks: replaceBlock(block.blocks, updated) };
        }
        return block;
    });
}

// Video platform, for the editor preview (the server validates the URL)
export function videoProvider(url: string): 'YouTube' | 'Vimeo' | null {
    if (/^https?:\/\/(www\.|m\.)?(youtube\.com|youtube-nocookie\.com|youtu\.be)\//.test(url)) {
        return 'YouTube';
    }
    if (/^https?:\/\/(www\.|player\.)?vimeo\.com\//.test(url)) {
        return 'Vimeo';
    }
    return null;
}

// Pre-0.9 plain text → HTML: blank lines split paragraphs, line breaks are kept
export function plainTextToHtml(text: string): string {
    const escaped = text
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;');
    return escaped
        .split(/\n{2,}/)
        .filter((paragraph) => paragraph.trim() !== '')
        .map((paragraph) => `<p>${paragraph.replace(/\n/g, '<br>')}</p>`)
        .join('');
}

// Links the server accepts (voxeling_main/blocks.py, is_safe_url)
export function isSafeLink(url: string): boolean {
    return (url.startsWith('/') && !url.startsWith('//')) || /^(https?:|mailto:|tel:)/i.test(url);
}

export function formatFileSize(size: number): string {
    return size > 1024 * 1024
        ? `${(size / 1024 / 1024).toFixed(1).replace('.', ',')} Mo`
        : `${Math.max(1, Math.round(size / 1024))} Ko`;
}
