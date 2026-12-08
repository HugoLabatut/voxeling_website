import { ArrowDown, ArrowLeft, ArrowRight, ArrowUp, ChevronLeft, ChevronRight, FileText, ImagePlus, PlayCircle, Puzzle, Trash } from 'lucide-react';
import { useRef, useState, type CSSProperties, type PointerEvent } from 'react';
import type { Block, BlockType, ModuleBlock } from '../core/repositories/PageRepository';
import type { MediaItem } from '../core/repositories/MediaRepository';
import { COLUMN_BLOCK_TYPES, IMAGE_MAX_WIDTH, IMAGE_MIN_WIDTH, blockLabel, formatFileSize, newBlock, plainTextToHtml, videoProvider } from '../core/blocks';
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

// Image redimensionnable : la poignée en bas à droite règle sa largeur, par pas de 5 %
function ResizableImage({ item, width, onResize }: ResizableImageProps) {
    const figureRef = useRef<HTMLDivElement>(null);
    const [resizing, setResizing] = useState(false);
    const start = useRef({ x: 0, width: 0, available: 1 });

    function handlePointerDown(event: PointerEvent<HTMLSpanElement>) {
        const frame = figureRef.current;
        // La largeur en % se rapporte au contenu du bloc qui contient l'image, sans ses marges intérieures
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

// Galerie en carrousel : une image à la fois, avec sa description ; le défilement automatique n'a lieu que sur le site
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
            {block.autoplay && <small className="site-carousel-hint">Sur le site, les images défilent toutes les {block.interval} s.</small>}
        </div>
    );
}

type ModuleBlockViewProps = {
    block: ModuleBlock;
    onChange: (block: Block) => void;
}

// Bloc d'un module : son aperçu vient du module, s'il est activé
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

// Colonnes : chaque colonne a ses blocs, qu'on ajoute, déplace et supprime sur place
function ColumnsView({ block, onChange }: ColumnsViewProps) {
    const { selectedId, select } = useEditor();
    const { active } = useModules();
    // Blocs des modules activés autorisés dans une colonne
    const moduleTypes = active.flatMap(({ front }) =>
        (front.blocks ?? []).filter((definition) => definition.inColumns).map((definition) => `${front.name}.${definition.name}` as BlockType)
    );

    function setColumns(columns: Block[][]) {
        onChange({ ...block, columns });
    }

    function updateChild(columnIndex: number, updated: Block) {
        setColumns(block.columns.map((column, index) =>
            index === columnIndex ? column.map((child) => child.id === updated.id ? updated : child) : column
        ));
    }

    function addChild(columnIndex: number, type: BlockType) {
        const child = newBlock(type);
        setColumns(block.columns.map((column, index) => index === columnIndex ? [...column, child] : column));
        select(child.id);
    }

    function removeChild(columnIndex: number, childId: string) {
        setColumns(block.columns.map((column, index) =>
            index === columnIndex ? column.filter((child) => child.id !== childId) : column
        ));
        select(block.id);
    }

    function moveChild(columnIndex: number, childIndex: number, offset: number) {
        const columns = block.columns.map((column) => [...column]);
        const [child] = columns[columnIndex].splice(childIndex, 1);
        columns[columnIndex].splice(childIndex + offset, 0, child);
        setColumns(columns);
    }

    // Passe un bloc dans la colonne voisine, à la fin
    function moveToColumn(columnIndex: number, childIndex: number, offset: number) {
        const columns = block.columns.map((column) => [...column]);
        const [child] = columns[columnIndex].splice(childIndex, 1);
        columns[columnIndex + offset].push(child);
        setColumns(columns);
        select(child.id);
    }

    return(
        <div className="site-columns" style={{ '--site-columns': block.columns.length } as CSSProperties}>
            {block.columns.map((column, columnIndex) => (
                <div key={columnIndex} className="site-column" aria-label={`Colonne ${columnIndex + 1}`} role="group">
                    {column.map((child, childIndex) => (
                        <div
                            key={child.id}
                            className={`column-child${selectedId === child.id ? ' selected' : ''}`}
                            onFocus={() => select(child.id)}
                            onClick={(event) => { event.stopPropagation(); select(child.id); }}
                        >
                            <BlockView block={child} onChange={(updated) => updateChild(columnIndex, updated)} />
                            {selectedId === child.id && (
                                <div className="canvas-block-toolbar">
                                    <span className="canvas-block-type">{blockLabel(child.type)}</span>
                                    <BlockOptions block={child} onChange={(updated) => updateChild(columnIndex, updated)} />
                                    <span className="toolbar-spacer" />
                                    <button type="button" className="btn-prim" aria-label="Monter le bloc" disabled={childIndex === 0} onClick={() => moveChild(columnIndex, childIndex, -1)}><ArrowUp size={16} aria-hidden="true" /></button>
                                    <button type="button" className="btn-prim" aria-label="Descendre le bloc" disabled={childIndex === column.length - 1} onClick={() => moveChild(columnIndex, childIndex, 1)}><ArrowDown size={16} aria-hidden="true" /></button>
                                    <button type="button" className="btn-prim" aria-label="Passer dans la colonne de gauche" disabled={columnIndex === 0} onClick={() => moveToColumn(columnIndex, childIndex, -1)}><ArrowLeft size={16} aria-hidden="true" /></button>
                                    <button type="button" className="btn-prim" aria-label="Passer dans la colonne de droite" disabled={columnIndex === block.columns.length - 1} onClick={() => moveToColumn(columnIndex, childIndex, 1)}><ArrowRight size={16} aria-hidden="true" /></button>
                                    <button type="button" className="btn-dan" aria-label="Supprimer le bloc" onClick={() => removeChild(columnIndex, child.id)}><Trash size={16} aria-hidden="true" /></button>
                                </div>
                            )}
                        </div>
                    ))}
                    <select
                        className="column-add"
                        aria-label={`Ajouter un bloc dans la colonne ${columnIndex + 1}`}
                        value=""
                        onChange={(event) => addChild(columnIndex, event.target.value as BlockType)}
                    >
                        <option value="">+ Ajouter un bloc</option>
                        {[...COLUMN_BLOCK_TYPES, ...moduleTypes].map((type) => <option key={type} value={type}>{blockLabel(type)}</option>)}
                    </select>
                </div>
            ))}
        </div>
    );
}

// Un bloc tel qu'il apparaît sur le site, mais modifiable sur place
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
            // Un texte brut d'avant la v0.9 passe en HTML à sa première modification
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
