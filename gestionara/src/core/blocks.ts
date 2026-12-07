import { Heading, Image, LayoutGrid, Mail, MousePointerClick, Pilcrow, type LucideIcon } from 'lucide-react';
import type { Block, BlockType } from './repositories/PageRepository';

export const BLOCK_LABELS: Record<BlockType, string> = {
    heading: 'Titre',
    paragraph: 'Texte',
    image: 'Image',
    gallery: 'Galerie',
    button: 'Bouton',
    contact_form: 'Formulaire de contact',
};

export const BLOCK_ICONS: Record<BlockType, LucideIcon> = {
    heading: Heading,
    paragraph: Pilcrow,
    image: Image,
    gallery: LayoutGrid,
    button: MousePointerClick,
    contact_form: Mail,
};

export const BLOCK_TYPES = Object.keys(BLOCK_LABELS) as BlockType[];

export function newBlock(type: BlockType): Block {
    const id = crypto.randomUUID();
    switch (type) {
        case 'heading':
            return { id, type, level: 2, text: '' };
        case 'paragraph':
            return { id, type, text: '' };
        case 'image':
            return { id, type, media: null, caption: '' };
        case 'gallery':
            return { id, type, media: [] };
        case 'button':
            return { id, type, label: '', url: '' };
        case 'contact_form':
            return { id, type };
    }
}
