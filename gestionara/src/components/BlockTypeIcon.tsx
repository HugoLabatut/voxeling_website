import { createElement } from 'react';
import type { BlockType } from '../core/repositories/PageRepository';
import { blockIcon } from '../core/blocks';

// Icône d'un type de bloc, de Gestionara ou d'un module
export default function BlockTypeIcon({ type, size = 20 }: { type: BlockType; size?: number }) {
    return createElement(blockIcon(type), { size, 'aria-hidden': true });
}
