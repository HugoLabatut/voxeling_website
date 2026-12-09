/**
-> Gestionara - SortableBlock.tsx
-> Draggable block wrapper of the page editor
-> Copyright (c) Voxeling. All rights reserved.
**/

import { useSortable } from '@dnd-kit/sortable';
import { CSS } from '@dnd-kit/utilities';
import { ArrowDown, ArrowUp, GripVertical, Trash } from 'lucide-react';
import type { Block } from '../core/repositories/PageRepository';
import { blockLabel } from '../core/blocks';
import BlockView from './BlockView';
import BlockOptions from './BlockOptions';

type SortableBlockProps = {
    block: Block;
    index: number;
    count: number;
    selected: boolean;
    showInsertMarker: boolean;
    onSelect: () => void;
    onChange: (block: Block) => void;
    onMove: (offset: number) => void;
    onRemove: () => void;
}

export default function SortableBlock({
    block,
    index,
    count,
    selected,
    showInsertMarker,
    onSelect,
    onChange,
    onMove,
    onRemove,
}: SortableBlockProps) {
    const { attributes, listeners, setNodeRef, setActivatorNodeRef, transform, transition, isDragging } = useSortable({ id: block.id });

    const style = {
        transform: CSS.Translate.toString(transform),
        transition,
    };

    return(
        <>
            {showInsertMarker && <div className="canvas-insert-marker" aria-hidden="true" />}
            <section
                ref={setNodeRef}
                style={style}
                className={`canvas-block${selected ? ' selected' : ''}${isDragging ? ' dragging' : ''}`}
                aria-label={`Bloc ${index + 1} sur ${count} : ${blockLabel(block.type)}`}
                // Focus or click inside a column child selects that child, not the Columns block
                onFocusCapture={(event) => { if (!(event.target as HTMLElement).closest('.column-child')) onSelect(); }}
                onClick={(event) => { if (!(event.target as HTMLElement).closest('.column-child')) onSelect(); }}
            >
                <button
                    type="button"
                    ref={setActivatorNodeRef}
                    className="canvas-block-handle"
                    aria-label={`Déplacer le bloc ${blockLabel(block.type)}`}
                    {...attributes}
                    {...listeners}
                >
                    <GripVertical size={18} aria-hidden="true" />
                </button>

                <BlockView block={block} onChange={onChange} />

                {selected && (
                    <div className="canvas-block-toolbar">
                        <span className="canvas-block-type">{blockLabel(block.type)}</span>

                        <BlockOptions block={block} onChange={onChange} />

                        <span className="toolbar-spacer" />
                        <button type="button" className="btn-prim" aria-label="Monter le bloc" disabled={index === 0} onClick={() => onMove(-1)}><ArrowUp size={16} aria-hidden="true" /></button>
                        <button type="button" className="btn-prim" aria-label="Descendre le bloc" disabled={index === count - 1} onClick={() => onMove(1)}><ArrowDown size={16} aria-hidden="true" /></button>
                        <button type="button" className="btn-dan" aria-label="Supprimer le bloc" onClick={onRemove}><Trash size={16} aria-hidden="true" /></button>
                    </div>
                )}
            </section>
        </>
    );
}
