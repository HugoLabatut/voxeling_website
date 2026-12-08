import { Columns2, FileText, Heading, Image, LayoutGrid, Mail, MousePointerClick, Pilcrow, Puzzle, Video, type LucideIcon } from 'lucide-react';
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
    contact_form: Mail,
};

export const BLOCK_TYPES = Object.keys(BLOCK_LABELS) as CoreBlockType[];

// Ce qu'une colonne peut contenir (mêmes règles que le serveur, voxeling_main/blocks.py)
export const COLUMN_BLOCK_TYPES: CoreBlockType[] = ['heading', 'paragraph', 'image', 'gallery', 'button', 'video', 'file'];

// Les blocs des modules ont un type "<module>.<bloc>"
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

// Largeur d'une image, en pourcentage de la place disponible (mêmes bornes que le serveur)
export const IMAGE_MIN_WIDTH = 10;
export const IMAGE_MAX_WIDTH = 100;

export type ImageAlign = 'left' | 'center' | 'right';

// Carrousel : durée d'affichage d'une image, en secondes (mêmes bornes que le serveur)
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
        case 'contact_form':
            return { id, type };
    }
}

// Remplace un bloc par son identifiant, même s'il est rangé dans une colonne
export function replaceBlock(blocks: Block[], updated: Block): Block[] {
    return blocks.map((block) => {
        if (block.id === updated.id) {
            return updated;
        }
        if (block.type === 'columns') {
            return { ...block, columns: block.columns.map((column) => replaceBlock(column, updated)) };
        }
        return block;
    });
}

// Plateforme d'une vidéo, pour l'aperçu dans l'éditeur (le serveur vérifie le lien)
export function videoProvider(url: string): 'YouTube' | 'Vimeo' | null {
    if (/^https?:\/\/(www\.|m\.)?(youtube\.com|youtube-nocookie\.com|youtu\.be)\//.test(url)) {
        return 'YouTube';
    }
    if (/^https?:\/\/(www\.|player\.)?vimeo\.com\//.test(url)) {
        return 'Vimeo';
    }
    return null;
}

// Texte brut d'avant la v0.9 → HTML : paragraphes séparés par une ligne vide, retours à la ligne gardés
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

// Liens acceptés par le serveur (voxeling_main/blocks.py, is_safe_url)
export function isSafeLink(url: string): boolean {
    return (url.startsWith('/') && !url.startsWith('//')) || /^(https?:|mailto:|tel:)/i.test(url);
}

export function formatFileSize(size: number): string {
    return size > 1024 * 1024
        ? `${(size / 1024 / 1024).toFixed(1).replace('.', ',')} Mo`
        : `${Math.max(1, Math.round(size / 1024))} Ko`;
}
