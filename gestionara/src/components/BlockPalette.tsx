/**
-> Gestionara - BlockPalette.tsx
-> Palette of blocks to add to a page
-> Copyright (c) Voxeling. All rights reserved.
**/

import { useDraggable } from '@dnd-kit/core';
import type { BlockType } from '../core/repositories/PageRepository';
import { BLOCK_TYPES, blockLabel } from '../core/blocks';
import BlockTypeIcon from './BlockTypeIcon';
import { useModules } from '../core/modulesContext';

type PaletteItemProps = {
    type: BlockType;
    onAdd: (type: BlockType) => void;
}

function PaletteItem({ type, onAdd }: PaletteItemProps) {
    const { listeners, setNodeRef, isDragging } = useDraggable({
        id: `palette-${type}`,
        data: { type },
    });

    return(
        <button
            type="button"
            ref={setNodeRef}
            className={`palette-item${isDragging ? ' dragging' : ''}`}
            // Mouse and touch only; with the keyboard, Enter appends the block
            onPointerDown={(event) => listeners?.onPointerDown?.(event)}
            aria-label={`Ajouter un bloc ${blockLabel(type)}`}
            onClick={() => onAdd(type)}
        >
            <BlockTypeIcon type={type} />
            {blockLabel(type)}
        </button>
    );
}

type BlockPaletteProps = {
    onAdd: (type: BlockType) => void;
}

export default function BlockPalette({ onAdd }: BlockPaletteProps) {
    const { active } = useModules();
    const moduleTypes = active.flatMap(({ front }) => (front.blocks ?? []).map((block) => `${front.name}.${block.name}` as BlockType));

    return(
        <div className="editor-sidebar-section">
            <h3>Blocs</h3>
            <div className="palette-list">
                {[...BLOCK_TYPES, ...moduleTypes].map((type) => <PaletteItem key={type} type={type} onAdd={onAdd} />)}
            </div>
            <p className="palette-hint">Glissez un bloc dans la page, ou cliquez pour l'ajouter à la fin.</p>
        </div>
    );
}
