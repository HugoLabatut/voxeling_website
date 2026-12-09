/**
-> Gestionara - BlockView.tsx
-> In-place editable rendering of each block type
-> Copyright (c) Voxeling. All rights reserved.
**/

import { ArrowDown, ArrowLeft, ArrowRight, ArrowUp, ChevronLeft, ChevronRight, FileText, ImagePlus, PlayCircle, Puzzle, Trash } from 'lucide-react';
import { useRef, useState, type CSSProperties, type PointerEvent, type ReactNode } from 'react';
import type { Block, BlockType, ModuleBlock } from '../core/repositories/PageRepository';
import type { MediaItem } from '../core/repositories/MediaRepository';
import { CAROUSEL_DEFAULT_INTERVAL, COLUMN_BLOCK_TYPES, IMAGE_MAX_WIDTH, IMAGE_MIN_WIDTH, SECTION_BLOCK_TYPES, blockLabel, formatFileSize, newBlock, plainTextToHtml, readableTextOn, videoProvider } from '../core/blocks';
import { useEditor } from '../core/editorContext';
import { moduleBlock } from '../core/modules';
import { useModules } from '../core/modulesContext';
import BlockOptions from './BlockOptions';
import RichTextEditor from './RichTextEditor';

type BlockViewProps = {
    block: Block;
    onChange: (block: Block) => void;
}

type ColumnsViewProps = {
    block: Extract<Block, { type: 'columns' }>;
    onChange: (block: Block) => void;
}

type ResizableImageProps = {
    item: MediaItem;
    width: number | undefined;
    onResize: (width: number) => void;
}

// Resizable image: the bottom-right handle sets its width in 5% steps
function ResizableImage({ item, width, onResize }: ResizableImageProps) {
    const figureRef = useRef<HTMLDivElement>(null);
    const [resizing, setResizing] = useState(false);
    const start = useRef({ x: 0, width: 0, available: 1 });

    function handlePointerDown(event: PointerEvent<HTMLSpanElement>) {
        const frame = figureRef.current;
        // The width % is relative to the parent block's content box
        const container = frame?.parentElement?.parentElement;
        if (!frame || !container) {
            return;
        }
        const padding = getComputedStyle(container);
        const available = container.clientWidth - parseFloat(padding.paddingLeft) - parseFloat(padding.paddingRight);
        if (available <= 0) {
            return;
        }
        event.preventDefault();
        event.stopPropagation();
        event.currentTarget.setPointerCapture(event.pointerId);
        start.current = { x: event.clientX, width: frame.getBoundingClientRect().width, available };
        setResizing(true);
    }

    function handlePointerMove(event: PointerEvent<HTMLSpanElement>) {
        if (!resizing) {
            return;
        }
        const pixels = start.current.width + event.clientX - start.current.x;
        const percent = Math.round(pixels / start.current.available * 100 / 5) * 5;
        onResize(Math.min(IMAGE_MAX_WIDTH, Math.max(IMAGE_MIN_WIDTH, percent)));
    }

    return(
        <div ref={figureRef} className={`site-image-frame${resizing ? ' resizing' : ''}`}>
            <img src={item.url} alt={item.alt} />
            <span
                className="site-image-handle"
                title="Glisser pour agrandir ou réduire l'image"
                aria-hidden="true"
                onPointerDown={handlePointerDown}
                onPointerMove={handlePointerMove}
                onPointerUp={() => setResizing(false)}
                onPointerCancel={() => setResizing(false)}
            />
            {resizing && <span className="site-image-size">{width ?? IMAGE_MAX_WIDTH} %</span>}
        </div>
    );
}

type CarouselViewProps = {
    block: Extract<Block, { type: 'gallery' }>;
    images: MediaItem[];
    onChange: (block: Block) => void;
}

// Carousel preview: one image at a time; autoplay only happens on the site
function CarouselView({ block, images, onChange }: CarouselViewProps) {
    const [index, setIndex] = useState(0);
    const current = Math.min(index, images.length - 1);
    const item = images[current];

    function go(offset: number) {
        setIndex((current + offset + images.length) % images.length);
    }

    return (
        <div className="site-carousel" role="group" aria-roledescription="carrousel" aria-label="Aperçu du carrousel">
            <div className="site-carousel-frame">
                <img src={item.url} alt={item.alt} />
                {images.length > 1 && (
                    <>
                        <button type="button" className="site-carousel-control previous" aria-label="Image précédente" onClick={() => go(-1)}><ChevronLeft size={28} aria-hidden="true" /></button>
                        <button type="button" className="site-carousel-control next" aria-label="Image suivante" onClick={() => go(1)}><ChevronRight size={28} aria-hidden="true" /></button>
                        <div className="site-carousel-dots">
                            {images.map((image, dot) => (
                                <button
                                    key={image.id}
                                    type="button"
                                    className={dot === current ? 'active' : ''}
                                    aria-label={`Image ${dot + 1} sur ${images.length}`}
                                    aria-current={dot === current}
                                    onClick={() => setIndex(dot)}
                                />
                            ))}
                        </div>
                    </>
                )}
            </div>
            <input
                type="text"
                className="site-editable"
                aria-label={`Description de l'image ${current + 1}`}
                placeholder={`Description de l'image ${current + 1} (facultative)`}
                maxLength={255}
                value={block.captions?.[item.id] ?? ''}
                onChange={(event) => onChange({ ...block, captions: { ...block.captions, [item.id]: event.target.value } })}
            />
            {block.autoplay && <small className="site-carousel-hint">Sur le site, les images défilent toutes les {block.interval ?? CAROUSEL_DEFAULT_INTERVAL} s.</small>}
        </div>
    );
}

type ModuleBlockViewProps = {
    block: ModuleBlock;
    onChange: (block: Block) => void;
}

function ModuleBlockView({ block, onChange }: ModuleBlockViewProps) {
    const { active } = useModules();
    const found = moduleBlock(block.type);
    const enabled = found !== null && active.some(({ info }) => info.name === found.module);

    if (!found || !enabled) {
        return (
            <div className="site-module-missing">
                <Puzzle size={20} aria-hidden="true" />
                <span>{blockLabel(block.type)} : le module est désactivé ou retiré. Ce bloc reste dans la page sans s'afficher sur le site.</span>
            </div>
        );
    }

    const { View } = found.block;
    return <View data={block.data} onChange={(data) => onChange({ ...block, data })} />;
}

type ChildListProps = {
    blocks: Block[];
    types: BlockType[];
    addLabel: string;
    parentId: string;
    onChange: (blocks: Block[]) => void;
    // Container-specific buttons (columns: move to the next column)
    extraActions?: (child: Block, index: number) => ReactNode;
}

function ChildList({ blocks, types, addLabel, parentId, onChange, extraActions }: ChildListProps) {
    const { selectedId, select } = useEditor();

    function update(updated: Block) {
        onChange(blocks.map((child) => child.id === updated.id ? updated : child));
    }

    function add(type: BlockType) {
        const child = newBlock(type);
        onChange([...blocks, child]);
        select(child.id);
    }

    function remove(childId: string) {
        onChange(blocks.filter((child) => child.id !== childId));
        select(parentId);
    }

    function move(index: number, offset: number) {
        const moved = [...blocks];
        const [child] = moved.splice(index, 1);
        moved.splice(index + offset, 0, child);
        onChange(moved);
    }

    return (
        <>
            {blocks.map((child, index) => (
                <div
                    key={child.id}
                    className={`column-child${selectedId === child.id ? ' selected' : ''}`}
                    // The innermost block keeps the selection (columns inside a section)
                    onFocus={(event) => { event.stopPropagation(); select(child.id); }}
                    onClick={(event) => { event.stopPropagation(); select(child.id); }}
                >
                    <BlockView block={child} onChange={update} />
                    {selectedId === child.id && (
                        <div className="canvas-block-toolbar">
                            <span className="canvas-block-type">{blockLabel(child.type)}</span>
                            <BlockOptions block={child} onChange={update} />
                            <span className="toolbar-spacer" />
                            <button type="button" className="btn-prim" aria-label="Monter le bloc" disabled={index === 0} onClick={() => move(index, -1)}><ArrowUp size={16} aria-hidden="true" /></button>
                            <button type="button" className="btn-prim" aria-label="Descendre le bloc" disabled={index === blocks.length - 1} onClick={() => move(index, 1)}><ArrowDown size={16} aria-hidden="true" /></button>
                            {extraActions?.(child, index)}
                            <button type="button" className="btn-dan" aria-label="Supprimer le bloc" onClick={() => remove(child.id)}><Trash size={16} aria-hidden="true" /></button>
                        </div>
                    )}
                </div>
            ))}
            <select className="column-add" aria-label={addLabel} value="" onChange={(event) => add(event.target.value as BlockType)}>
                <option value="">+ Ajouter un bloc</option>
                {types.map((type) => <option key={type} value={type}>{blockLabel(type)}</option>)}
            </select>
        </>
    );
}

// Enabled module blocks; in a column, only those allowed there
function useModuleBlockTypes(inColumns: boolean): BlockType[] {
    const { active } = useModules();
    return active.flatMap(({ front }) =>
        (front.blocks ?? [])
            .filter((definition) => !inColumns || definition.inColumns)
            .map((definition) => `${front.name}.${definition.name}` as BlockType)
    );
}

function ColumnsView({ block, onChange }: ColumnsViewProps) {
    const { select } = useEditor();
    const moduleTypes = useModuleBlockTypes(true);

    function setColumn(columnIndex: number, blocks: Block[]) {
        onChange({ ...block, columns: block.columns.map((column, index) => index === columnIndex ? blocks : column) });
    }

    function moveToColumn(columnIndex: number, childIndex: number, offset: number) {
        const columns = block.columns.map((column) => [...column]);
        const [child] = columns[columnIndex].splice(childIndex, 1);
        columns[columnIndex + offset].push(child);
        onChange({ ...block, columns });
        select(child.id);
    }

    return(
        <div className="site-columns" style={{ '--site-columns': block.columns.length } as CSSProperties}>
            {block.columns.map((column, columnIndex) => (
                <div key={columnIndex} className="site-column" aria-label={`Colonne ${columnIndex + 1}`} role="group">
                    <ChildList
                        blocks={column}
                        types={[...COLUMN_BLOCK_TYPES, ...moduleTypes]}
                        addLabel={`Ajouter un bloc dans la colonne ${columnIndex + 1}`}
                        parentId={block.id}
                        onChange={(blocks) => setColumn(columnIndex, blocks)}
                        extraActions={(_, childIndex) => (
                            <>
                                <button type="button" className="btn-prim" aria-label="Passer dans la colonne de gauche" disabled={columnIndex === 0} onClick={() => moveToColumn(columnIndex, childIndex, -1)}><ArrowLeft size={16} aria-hidden="true" /></button>
                                <button type="button" className="btn-prim" aria-label="Passer dans la colonne de droite" disabled={columnIndex === block.columns.length - 1} onClick={() => moveToColumn(columnIndex, childIndex, 1)}><ArrowRight size={16} aria-hidden="true" /></button>
                            </>
                        )}
                    />
                </div>
            ))}
        </div>
    );
}

type SectionViewProps = {
    block: Extract<Block, { type: 'section' }>;
    onChange: (block: Block) => void;
}

function SectionView({ block, onChange }: SectionViewProps) {
    const { media } = useEditor();
    const moduleTypes = useModuleBlockTypes(false);
    const image = block.background_media !== undefined ? media.find((item) => item.id === block.background_media) : undefined;
    const overlay = block.overlay ?? 0;
    // Same rule as section_text_color on the server
    const textColor = block.text === 'light' ? '#ffffff'
        : block.text === 'dark' ? '#000000'
        : block.background ? readableTextOn(block.background)
        : image && overlay >= 30 ? '#ffffff'
        : undefined;
    const filled = Boolean(block.background || image);

    const style = {
        ...(block.background ? { '--site-section-background': block.background } : {}),
        ...(textColor ? { '--site-text': textColor } : {}),
        ...(image ? { '--site-section-image': `url("${image.url}")`, '--site-section-overlay': overlay / 100 } : {}),
    } as CSSProperties;

    return (
        <div
            className={`site-section site-section-${block.width ?? 'boxed'} site-section-padding-${block.padding ?? 'medium'}${filled ? ' site-section-filled' : ''}${image ? ' site-section-image' : ''}`}
            style={style}
            role="group"
            aria-label="Contenu de la section"
        >
            {block.width && <span className="site-section-badge">{block.width === 'bleed' ? 'Bord à bord' : 'Pleine largeur'}</span>}
            <div className="site-section-inner">
                <ChildList
                    blocks={block.blocks}
                    types={[...SECTION_BLOCK_TYPES, ...moduleTypes]}
                    addLabel="Ajouter un bloc dans la section"
                    parentId={block.id}
                    onChange={(blocks) => onChange({ ...block, blocks })}
                />
            </div>
        </div>
    );
}

export default function BlockView({ block, onChange }: BlockViewProps) {
    const { media, documents, pickMedia, pickDocument } = useEditor();

    function findMedia(mediaId: number) {
        return media.find((item) => item.id === mediaId);
    }

    switch (block.type) {
        case 'heading':
            return (
                <input
                    type="text"
                    className={`site-editable site-heading-${block.level}`}
                    aria-label="Texte du titre"
                    placeholder="Titre de section"
                    value={block.text}
                    onChange={(event) => onChange({ ...block, text: event.target.value })}
                />
            );

        case 'paragraph':
            // Pre-0.9 plain text turns into HTML on first edit
            return (
                <RichTextEditor
                    html={block.format === 'html' ? block.text : plainTextToHtml(block.text)}
                    onChange={(text) => onChange({ ...block, format: 'html', text })}
                />
            );

        case 'image': {
            const item = block.media !== null ? findMedia(block.media) : undefined;
            return (
                <figure
                    className={`site-figure${block.width ? ' site-figure-sized' : ''}${block.align ? ` site-figure-${block.align}` : ''}`}
                    style={block.width ? { '--site-image-width': `${block.width}%` } as CSSProperties : undefined}
                >
                    {item ? (
                        <ResizableImage item={item} width={block.width} onResize={(width) => onChange({ ...block, width })} />
                    ) : (
                        <button type="button" className="site-placeholder" onClick={() => pickMedia(block)}>
                            <ImagePlus size={32} aria-hidden="true" />
                            {block.media !== null ? 'Image supprimée : choisissez-en une autre' : 'Choisir une image'}
                        </button>
                    )}
                    <input
                        type="text"
                        className="site-editable"
                        aria-label="Légende"
                        placeholder="Légende (facultative)"
                        value={block.caption}
                        onChange={(event) => onChange({ ...block, caption: event.target.value })}
                    />
                </figure>
            );
        }

        case 'gallery': {
            const images = block.media
                .map(findMedia)
                .filter((item): item is MediaItem => item !== undefined);
            return images.length === 0 ? (
                <button type="button" className="site-placeholder" onClick={() => pickMedia(block)}>
                    <ImagePlus size={32} aria-hidden="true" />
                    Choisir les images de la galerie
                </button>
            ) : block.layout === 'carousel' ? (
                <CarouselView block={block} images={images} onChange={onChange} />
            ) : (
                <div className="site-gallery">
                    {images.map((item) => (
                        <figure key={item.id}>
                            <img src={item.url} alt={item.alt} />
                            <input
                                type="text"
                                className="site-editable"
                                aria-label={`Description de l'image ${item.alt || item.id}`}
                                placeholder="Description (facultative)"
                                maxLength={255}
                                value={block.captions?.[item.id] ?? ''}
                                onChange={(event) => onChange({ ...block, captions: { ...block.captions, [item.id]: event.target.value } })}
                            />
                        </figure>
                    ))}
                </div>
            );
        }

        case 'button':
            return (
                <div className="site-button">
                    <input
                        type="text"
                        className="site-editable"
                        aria-label="Texte du bouton"
                        placeholder="Texte du bouton"
                        value={block.label}
                        onChange={(event) => onChange({ ...block, label: event.target.value })}
                    />
                </div>
            );

        case 'video': {
            const provider = videoProvider(block.url);
            return (
                <figure className="site-figure">
                    <div className="site-video">
                        <PlayCircle size={48} aria-hidden="true" />
                        <span>{provider ? `Vidéo ${provider}` : 'Collez le lien d\'une vidéo YouTube ou Vimeo'}</span>
                        <input
                            type="url"
                            className="site-editable site-video-url"
                            aria-label="Lien de la vidéo YouTube ou Vimeo"
                            placeholder="https://www.youtube.com/watch?v=..."
                            value={block.url}
                            onChange={(event) => onChange({ ...block, url: event.target.value.trim() })}
                        />
                    </div>
                    <input
                        type="text"
                        className="site-editable"
                        aria-label="Légende de la vidéo"
                        placeholder="Légende (facultative)"
                        value={block.caption}
                        onChange={(event) => onChange({ ...block, caption: event.target.value })}
                    />
                </figure>
            );
        }

        case 'file': {
            const item = documents.find((documentItem) => documentItem.id === block.document);
            if (!item) {
                return (
                    <button type="button" className="site-placeholder" onClick={() => pickDocument(block)}>
                        <FileText size={32} aria-hidden="true" />
                        {block.document !== null ? 'Document supprimé : choisissez-en un autre' : 'Choisir un document PDF'}
                    </button>
                );
            }
            return (
                <div className="site-file">
                    <FileText size={32} aria-hidden="true" />
                    <span>
                        <input
                            type="text"
                            className="site-editable"
                            aria-label="Texte du lien"
                            placeholder={item.title}
                            value={block.label}
                            onChange={(event) => onChange({ ...block, label: event.target.value })}
                        />
                        <small>PDF · {formatFileSize(item.size)}</small>
                    </span>
                </div>
            );
        }

        case 'columns':
            return <ColumnsView block={block} onChange={onChange} />;

        case 'section':
            return <SectionView block={block} onChange={onChange} />;

        case 'contact_form':
            return (
                <div className="site-contact-form" aria-label="Aperçu du formulaire de contact">
                    <div className="site-fake-row">
                        <div className="site-fake-input" />
                        <div className="site-fake-input" />
                    </div>
                    <div className="site-fake-textarea" />
                    <small>Le formulaire de contact du site s'affichera ici.</small>
                </div>
            );

        default:
            return <ModuleBlockView block={block} onChange={onChange} />;
    }
}
