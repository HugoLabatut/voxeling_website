import './BlockEditor.css';
import {
    closestCenter,
    DndContext,
    DragOverlay,
    KeyboardSensor,
    PointerSensor,
    useDroppable,
    useSensor,
    useSensors,
    type Announcements,
    type DragEndEvent,
    type DragOverEvent,
    type DragStartEvent,
} from '@dnd-kit/core';
import { arrayMove, SortableContext, sortableKeyboardCoordinates, verticalListSortingStrategy } from '@dnd-kit/sortable';
import { Monitor, Smartphone, Tablet, type LucideIcon } from 'lucide-react';
import { useCallback, useEffect, useState, type CSSProperties, type ReactNode } from 'react';
import type { Block, BlockType } from '../core/repositories/PageRepository';
import type { MediaItem } from '../core/repositories/MediaRepository';
import DocumentRepository, { type DocumentItem } from '../core/repositories/DocumentRepository';
import SiteRepository, { type SiteStyle } from '../core/repositories/SiteRepository';
import { blockLabel, newBlock, replaceBlock } from '../core/blocks';
import BlockTypeIcon from './BlockTypeIcon';
import { EditorContext } from '../core/editorContext';
import BlockPalette from './BlockPalette';
import SortableBlock from './SortableBlock';
import MediaPickerWdw from './MediaPickerWdw';
import DocumentPickerWdw from './DocumentPickerWdw';

type BlockEditorProps = {
    title: string;
    blocks: Block[];
    media: MediaItem[];
    sidebar: ReactNode;
    onTitleChange: (title: string) => void;
    onChange: (blocks: Block[]) => void;
    onMediaChanged: () => void;
}

const END_ZONE = 'canvas-end';

type Device = 'desktop' | 'tablet' | 'mobile';

// Largeurs d'écran simulées : le canevas se rétrécit, ses règles @container suivent
const DEVICES: { device: Device; label: string; icon: LucideIcon; width: number | null }[] = [
    { device: 'desktop', label: 'Ordinateur', icon: Monitor, width: null },
    { device: 'tablet', label: 'Tablette', icon: Tablet, width: 768 },
    { device: 'mobile', label: 'Mobile', icon: Smartphone, width: 375 },
];

function paletteType(id: string | number): BlockType | null {
    const value = String(id);
    return value.startsWith('palette-') ? value.slice('palette-'.length) as BlockType : null;
}

// Variables du site public (style.css) → variables du canevas (BlockEditor.css)
const CANVAS_VARIABLES: Record<string, string> = {
    '--voxeling-ink': '--site-ink',
    '--voxeling-on-ink': '--site-on-ink',
    '--voxeling-accent': '--site-text',
    '--voxeling-background': '--site-background',
    '--site-font': '--site-font',
    '--site-heading-font': '--site-heading-font',
    '--site-radius': '--site-radius',
};

function canvasStyle(siteStyle: SiteStyle | null): CSSProperties {
    if (!siteStyle) {
        return {};
    }
    // Les noms du site restent aussi définis : les styles des modules (site.css) s'en servent
    return Object.fromEntries(
        Object.entries(siteStyle.variables)
            .filter(([name]) => name in CANVAS_VARIABLES)
            .flatMap(([name, value]) => [[name, value], [CANVAS_VARIABLES[name], value]])
    ) as CSSProperties;
}

function CanvasEndZone({ empty }: { empty: boolean }) {
    const { setNodeRef, isOver } = useDroppable({ id: END_ZONE });

    return(
        <div ref={setNodeRef} className={`canvas-dropzone${isOver ? ' over' : ''}`}>
            {empty ? 'Glissez un premier bloc ici' : 'Déposez un bloc ici pour l\'ajouter à la fin'}
        </div>
    );
}

export default function BlockEditor({
    title,
    blocks,
    media,
    sidebar,
    onTitleChange,
    onChange,
    onMediaChanged,
}: BlockEditorProps) {
    const [selectedId, setSelectedId] = useState<string | null>(null);
    const [draggedType, setDraggedType] = useState<BlockType | null>(null);
    const [insertBefore, setInsertBefore] = useState<string | null>(null);
    const [pickingFor, setPickingFor] = useState<Block | null>(null);
    const [pickingDocumentFor, setPickingDocumentFor] = useState<Block | null>(null);
    const [documents, setDocuments] = useState<DocumentItem[]>([]);
    const [siteStyle, setSiteStyle] = useState<SiteStyle | null>(null);
    const [device, setDevice] = useState<Device>('desktop');
    const deviceWidth = DEVICES.find((option) => option.device === device)?.width ?? null;

    const loadDocuments = useCallback(() => {
        new DocumentRepository().getDocuments().then(setDocuments).catch(() => setDocuments([]));
    }, []);

    useEffect(() => {
        loadDocuments();
        new SiteRepository().getStyle().then(setSiteStyle).catch(() => setSiteStyle(null));
    }, [loadDocuments]);

    // Polices du site, pour que le canevas les affiche comme le site
    useEffect(() => {
        if (!siteStyle) {
            return;
        }
        const link = document.createElement('link');
        link.rel = 'stylesheet';
        link.href = siteStyle.font_url;
        document.head.appendChild(link);
        return () => link.remove();
    }, [siteStyle]);

    const sensors = useSensors(
        // 6 px avant de démarrer : un simple clic dans un champ reste un clic
        useSensor(PointerSensor, { activationConstraint: { distance: 6 } }),
        useSensor(KeyboardSensor, { coordinateGetter: sortableKeyboardCoordinates })
    );

    function dragLabel(id: string | number) {
        const type = paletteType(id);
        if (type) {
            return `nouveau bloc ${blockLabel(type)}`;
        }
        const index = blocks.findIndex((block) => block.id === id);
        return index === -1 ? 'bloc' : `bloc ${index + 1} (${blockLabel(blocks[index].type)})`;
    }

    const announcements: Announcements = {
        onDragStart: ({ active }) => `Déplacement du ${dragLabel(active.id)}.`,
        onDragOver: ({ active, over }) => over ? `Le ${dragLabel(active.id)} survole le ${dragLabel(over.id)}.` : `Le ${dragLabel(active.id)} est hors de la page.`,
        onDragEnd: ({ active, over }) => over ? `Le ${dragLabel(active.id)} est déposé.` : `Le ${dragLabel(active.id)} est relâché hors de la page.`,
        onDragCancel: ({ active }) => `Déplacement du ${dragLabel(active.id)} annulé.`,
    };

    function update(updated: Block) {
        onChange(replaceBlock(blocks, updated));
    }

    function insert(type: BlockType, index: number) {
        const block = newBlock(type);
        const updated = [...blocks];
        updated.splice(index, 0, block);
        onChange(updated);
        setSelectedId(block.id);
    }

    function move(index: number, offset: number) {
        const target = index + offset;
        if (target >= 0 && target < blocks.length) {
            onChange(arrayMove(blocks, index, target));
        }
    }

    function remove(id: string) {
        onChange(blocks.filter((block) => block.id !== id));
        setSelectedId(null);
    }

    // Position d'insertion d'un bloc venu de la palette : avant ou après le bloc survolé
    function dropIndex(event: DragOverEvent | DragEndEvent): number | null {
        const { active, over } = event;
        if (!over) {
            return null;
        }
        if (over.id === END_ZONE) {
            return blocks.length;
        }
        const index = blocks.findIndex((block) => block.id === over.id);
        if (index === -1) {
            return null;
        }
        const dragged = active.rect.current.translated;
        const below = dragged !== null && dragged.top + dragged.height / 2 > over.rect.top + over.rect.height / 2;
        return below ? index + 1 : index;
    }

    function handleDragStart(event: DragStartEvent) {
        setDraggedType(paletteType(event.active.id));
    }

    function handleDragOver(event: DragOverEvent) {
        if (!paletteType(event.active.id)) {
            return;
        }
        const index = dropIndex(event);
        setInsertBefore(index !== null && index < blocks.length ? blocks[index].id : null);
    }

    function handleDragEnd(event: DragEndEvent) {
        const type = paletteType(event.active.id);
        setDraggedType(null);
        setInsertBefore(null);

        if (type) {
            const index = dropIndex(event);
            if (index !== null) {
                insert(type, index);
            }
            return;
        }

        const { active, over } = event;
        if (!over || active.id === over.id) {
            return;
        }
        const from = blocks.findIndex((block) => block.id === active.id);
        const to = over.id === END_ZONE ? blocks.length - 1 : blocks.findIndex((block) => block.id === over.id);
        if (from !== -1 && to !== -1) {
            onChange(arrayMove(blocks, from, to));
        }
    }

    return(
        <EditorContext.Provider value={{
            media,
            documents,
            selectedId,
            select: setSelectedId,
            pickMedia: setPickingFor,
            pickDocument: setPickingDocumentFor,
        }}>
        <DndContext
            sensors={sensors}
            collisionDetection={closestCenter}
            accessibility={{
                announcements,
                screenReaderInstructions: {
                    draggable: 'Pour déplacer un bloc, appuyez sur Espace, utilisez les flèches haut et bas, puis Espace pour le déposer ou Échap pour annuler.',
                },
            }}
            onDragStart={handleDragStart}
            onDragOver={handleDragOver}
            onDragEnd={handleDragEnd}
            onDragCancel={() => { setDraggedType(null); setInsertBefore(null); }}
        >
            <div className="editor-layout">
                <div className="canvas-viewport">
                <div className="canvas-devices" role="radiogroup" aria-label="Largeur d'écran de l'aperçu">
                    {DEVICES.map(({ device: option, label, icon: Icon, width }) => (
                        <button
                            key={option}
                            type="button"
                            role="radio"
                            aria-checked={device === option}
                            className={`canvas-device${device === option ? ' active' : ''}`}
                            onClick={() => setDevice(option)}
                        >
                            <Icon size={16} aria-hidden="true" /> {label}{width && <small>{width} px</small>}
                        </button>
                    ))}
                </div>
                <div
                    className={`site-canvas${deviceWidth ? ' site-canvas-device' : ''}`}
                    style={{ ...canvasStyle(siteStyle), ...(deviceWidth ? { maxWidth: `${deviceWidth}px` } : {}) }}
                >
                    <textarea
                        className="site-editable site-title"
                        aria-label="Titre de la page"
                        placeholder="Titre de la page"
                        required
                        rows={1}
                        value={title}
                        // Un titre tient sur une ligne : Entrée ne crée pas de retour à la ligne
                        onChange={(event) => onTitleChange(event.target.value.replace(/\n/g, ' '))}
                    />
                    <SortableContext items={blocks.map((block) => block.id)} strategy={verticalListSortingStrategy}>
                        {blocks.map((block, index) => (
                            <SortableBlock
                                key={block.id}
                                block={block}
                                index={index}
                                count={blocks.length}
                                selected={selectedId === block.id}
                                showInsertMarker={insertBefore === block.id}
                                onSelect={() => setSelectedId(block.id)}
                                onChange={update}
                                onMove={(offset) => move(index, offset)}
                                onRemove={() => remove(block.id)}
                            />
                        ))}
                    </SortableContext>
                    <CanvasEndZone empty={blocks.length === 0} />
                </div>
                </div>

                <aside className="editor-sidebar">
                    <BlockPalette onAdd={(type) => insert(type, blocks.length)} />
                    {sidebar}
                </aside>
            </div>

            <DragOverlay dropAnimation={null}>
                {draggedType && (
                    <div className="palette-item palette-overlay">
                        <BlockTypeIcon type={draggedType} />
                        {blockLabel(draggedType)}
                    </div>
                )}
            </DragOverlay>

            {pickingFor && (
                <MediaPickerWdw
                    multiple={pickingFor.type === 'gallery'}
                    selected={pickingFor.type === 'gallery' ? pickingFor.media : []}
                    onClose={() => { setPickingFor(null); onMediaChanged(); }}
                    onPicked={(mediaIds) => {
                        if (pickingFor.type === 'gallery') {
                            update({ ...pickingFor, media: mediaIds });
                        } else if (pickingFor.type === 'image') {
                            update({ ...pickingFor, media: mediaIds[0] ?? null });
                        }
                    }}
                />
            )}

            {pickingDocumentFor && (
                <DocumentPickerWdw
                    onClose={() => { setPickingDocumentFor(null); loadDocuments(); }}
                    onPicked={(documentId) => {
                        if (pickingDocumentFor.type === 'file') {
                            update({ ...pickingDocumentFor, document: documentId });
                        }
                    }}
                />
            )}
        </DndContext>
        </EditorContext.Provider>
    );
}
