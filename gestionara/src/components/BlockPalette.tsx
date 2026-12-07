import { useDraggable } from '@dnd-kit/core';
import type { BlockType } from '../core/repositories/PageRepository';
import { BLOCK_ICONS, BLOCK_LABELS, BLOCK_TYPES } from '../core/blocks';

type PaletteItemProps = {
    type: BlockType;
    onAdd: (type: BlockType) => void;
}

function PaletteItem({ type, onAdd }: PaletteItemProps) {
    const { listeners, setNodeRef, isDragging } = useDraggable({
        id: `palette-${type}`,
        data: { type },
    });
    const Icon = BLOCK_ICONS[type];

    return(
        <button
            type="button"
            ref={setNodeRef}
            className={`palette-item${isDragging ? ' dragging' : ''}`}
            // Souris et tactile uniquement : au clavier, Entrée ajoute le bloc à la fin
            onPointerDown={(event) => listeners?.onPointerDown?.(event)}
            aria-label={`Ajouter un bloc ${BLOCK_LABELS[type]}`}
            onClick={() => onAdd(type)}
        >
            <Icon size={20} aria-hidden="true" />
            {BLOCK_LABELS[type]}
        </button>
    );
}

type BlockPaletteProps = {
    onAdd: (type: BlockType) => void;
}

export default function BlockPalette({ onAdd }: BlockPaletteProps) {
    return(
        <div className="editor-sidebar-section">
            <h3>Blocs</h3>
            <div className="palette-list">
                {BLOCK_TYPES.map((type) => <PaletteItem key={type} type={type} onAdd={onAdd} />)}
            </div>
            <p className="palette-hint">Glissez un bloc dans la page, ou cliquez pour l'ajouter à la fin.</p>
        </div>
    );
}
