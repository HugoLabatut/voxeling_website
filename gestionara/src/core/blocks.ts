import { Columns2, FileText, Heading, Image, LayoutGrid, Mail, MousePointerClick, Pilcrow, Video, type LucideIcon } from 'lucide-react';
import type { Block, BlockType } from './repositories/PageRepository';

export const BLOCK_LABELS: Record<BlockType, string> = {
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

export const BLOCK_ICONS: Record<BlockType, LucideIcon> = {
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

export const BLOCK_TYPES = Object.keys(BLOCK_LABELS) as BlockType[];

// Ce qu'une colonne peut contenir (mêmes règles que le serveur, voxeling_main/blocks.py)
export const COLUMN_BLOCK_TYPES: BlockType[] = ['heading', 'paragraph', 'image', 'gallery', 'button', 'video', 'file'];

// Largeur d'une image, en pourcentage de la place disponible (mêmes bornes que le serveur)
export const IMAGE_MIN_WIDTH = 10;
export const IMAGE_MAX_WIDTH = 100;

export function newBlock(type: BlockType): Block {
    const id = crypto.randomUUID();
    switch (type) {
        case 'heading':
            return { id, type, level: 2, text: '' };
        case 'paragraph':
            return { id, type, text: '' };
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

export function formatFileSize(size: number): string {
    return size > 1024 * 1024
        ? `${(size / 1024 / 1024).toFixed(1).replace('.', ',')} Mo`
        : `${Math.max(1, Math.round(size / 1024))} Ko`;
}
