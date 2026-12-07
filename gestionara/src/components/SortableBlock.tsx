import { useSortable } from '@dnd-kit/sortable';
import { CSS } from '@dnd-kit/utilities';
import { ArrowDown, ArrowUp, GripVertical, ImagePlus, Trash } from 'lucide-react';
import type { Block } from '../core/repositories/PageRepository';
import type { MediaItem } from '../core/repositories/MediaRepository';
import { BLOCK_LABELS } from '../core/blocks';
import BlockView from './BlockView';

type SortableBlockProps = {
    block: Block;
    index: number;
    count: number;
    media: MediaItem[];
    selected: boolean;
    showInsertMarker: boolean;
    onSelect: () => void;
    onChange: (block: Block) => void;
    onMove: (offset: number) => void;
    onRemove: () => void;
    onPickMedia: (block: Block) => void;
}

export default function SortableBlock({
    block,
    index,
    count,
    media,
    selected,
    showInsertMarker,
    onSelect,
    onChange,
    onMove,
    onRemove,
    onPickMedia,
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
                aria-label={`Bloc ${index + 1} sur ${count} : ${BLOCK_LABELS[block.type]}`}
                onFocusCapture={onSelect}
                onClick={onSelect}
            >
                <button
                    type="button"
                    ref={setActivatorNodeRef}
                    className="canvas-block-handle"
                    aria-label={`Déplacer le bloc ${BLOCK_LABELS[block.type]}`}
                    {...attributes}
                    {...listeners}
                >
                    <GripVertical size={18} aria-hidden="true" />
                </button>

                <BlockView block={block} media={media} onChange={onChange} onPickMedia={onPickMedia} />

                {selected && (
                    <div className="canvas-block-toolbar">
                        <span className="canvas-block-type">{BLOCK_LABELS[block.type]}</span>

                        {block.type === 'heading' && (
                            <select aria-label="Niveau du titre" value={block.level} onChange={(event) => onChange({ ...block, level: Number(event.target.value) === 3 ? 3 : 2 })}>
                                <option value={2}>Titre de section</option>
                                <option value={3}>Sous-titre</option>
                            </select>
                        )}
                        {block.type === 'button' && (
                            <input type="text" aria-label="Lien du bouton" placeholder="/contact/ ou https://..." value={block.url} onChange={(event) => onChange({ ...block, url: event.target.value })} />
                        )}
                        {(block.type === 'image' || block.type === 'gallery') && (
                            <button type="button" className="btn-prim" onClick={() => onPickMedia(block)}>
                                <ImagePlus size={16} aria-hidden="true" /> {block.type === 'image' ? "Changer l'image" : 'Choisir les images'}
                            </button>
                        )}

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
