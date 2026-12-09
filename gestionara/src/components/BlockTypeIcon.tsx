/**
-> Gestionara - BlockTypeIcon.tsx
-> Icon of a block type, built-in or from a module
-> Copyright (c) Voxeling. All rights reserved.
**/

import { createElement } from 'react';
import type { BlockType } from '../core/repositories/PageRepository';
import { blockIcon } from '../core/blocks';

export default function BlockTypeIcon({ type, size = 20 }: { type: BlockType; size?: number }) {
    return createElement(blockIcon(type), { size, 'aria-hidden': true });
}
