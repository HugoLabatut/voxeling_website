/**
-> Gestionara - BlockOptions.tsx
-> Toolbar settings of the selected block
-> Copyright (c) Voxeling. All rights reserved.
**/

import { AlignCenter, AlignLeft, AlignRight, FileText, ImageMinus, ImagePlus, X } from 'lucide-react';
import type { Block, SectionPadding, SectionWidth } from '../core/repositories/PageRepository';
import { useEditor } from '../core/editorContext';
import { CAROUSEL_DEFAULT_INTERVAL, CAROUSEL_MAX_INTERVAL, CAROUSEL_MIN_INTERVAL, IMAGE_MAX_WIDTH, IMAGE_MIN_WIDTH, SECTION_MAX_OVERLAY, isModuleBlock, type ImageAlign } from '../core/blocks';
import { moduleBlock } from '../core/modules';
import { RichTextToolbar } from './RichTextEditor';

const CAROUSEL_INTERVALS = Array.from({ length: CAROUSEL_MAX_INTERVAL - CAROUSEL_MIN_INTERVAL + 1 }, (_, offset) => CAROUSEL_MIN_INTERVAL + offset);

const IMAGE_ALIGNS: { align: ImageAlign; label: string; icon: typeof AlignLeft }[] = [
    { align: 'left', label: 'Ancrer à gauche', icon: AlignLeft },
    { align: 'center', label: 'Centrer', icon: AlignCenter },
    { align: 'right', label: 'Ancrer à droite', icon: AlignRight },
];

type BlockOptionsProps = {
    block: Block;
    onChange: (block: Block) => void;
}

export default function BlockOptions({ block, onChange }: BlockOptionsProps) {
    const { pickMedia, pickDocument } = useEditor();

    function setColumnCount(count: number) {
        if (block.type !== 'columns') {
            return;
        }
        const columns = block.columns.map((column) => [...column]);
        while (columns.length < count) {
            columns.push([]);
        }
        // A removed column keeps its blocks: they move to the previous column
        while (columns.length > count) {
            const removed = columns.pop() ?? [];
            columns[columns.length - 1].push(...removed);
        }
        onChange({ ...block, columns });
    }

    // A full-width image has no room to shift: anchoring halves it
    function anchorImage(align: ImageAlign) {
        if (block.type !== 'image') {
            return;
        }
        const fullWidth = (block.width ?? IMAGE_MAX_WIDTH) === IMAGE_MAX_WIDTH;
        onChange({
            ...block,
            align: align === 'left' ? undefined : align,
            width: align !== 'left' && fullWidth ? 50 : block.width,
        });
    }

    switch (block.type) {
        case 'paragraph':
            return <RichTextToolbar />;

        case 'heading':
            return (
                <select aria-label="Niveau du titre" value={block.level} onChange={(event) => onChange({ ...block, level: Number(event.target.value) === 3 ? 3 : 2 })}>
                    <option value={2}>Titre de section</option>
                    <option value={3}>Sous-titre</option>
                </select>
            );

        case 'button':
            return (
                <input type="text" aria-label="Lien du bouton" placeholder="/contact/ ou https://..." value={block.url} onChange={(event) => onChange({ ...block, url: event.target.value })} />
            );

        case 'image':
            return (
                <>
                    <button type="button" className="btn-prim" onClick={() => pickMedia(block)}>
                        <ImagePlus size={16} aria-hidden="true" /> Changer l'image
                    </button>
                    <label className="toolbar-range">
                        Largeur
                        <input
                            type="range"
                            min={IMAGE_MIN_WIDTH}
                            max={IMAGE_MAX_WIDTH}
                            step={5}
                            value={block.width ?? IMAGE_MAX_WIDTH}
                            aria-valuetext={`${block.width ?? IMAGE_MAX_WIDTH} %`}
                            onChange={(event) => onChange({ ...block, width: Number(event.target.value) })}
                        />
                        <output>{block.width ?? IMAGE_MAX_WIDTH} %</output>
                    </label>
                    <span className="rich-text-toolbar" role="group" aria-label="Ancrage de l'image">
                        {IMAGE_ALIGNS.map(({ align, label, icon: Icon }) => {
                            const active = (block.align ?? 'left') === align;
                            return (
                                <button
                                    key={align}
                                    type="button"
                                    className={`rich-text-button${active ? ' active' : ''}`}
                                    aria-label={label}
                                    aria-pressed={active}
                                    title={label}
                                    onClick={() => anchorImage(align)}
                                >
                                    <Icon size={16} aria-hidden="true" />
                                </button>
                            );
                        })}
                    </span>
                </>
            );

        case 'gallery': {
            const carousel = block.layout === 'carousel';
            return (
                <>
                    <button type="button" className="btn-prim" onClick={() => pickMedia(block)}>
                        <ImagePlus size={16} aria-hidden="true" /> Choisir les images
                    </button>
                    <select
                        aria-label="Affichage de la galerie"
                        value={carousel ? 'carousel' : 'grid'}
                        onChange={(event) => onChange(event.target.value === 'carousel'
                            ? { ...block, layout: 'carousel', autoplay: block.autoplay ?? false, interval: block.interval ?? CAROUSEL_DEFAULT_INTERVAL }
                            : { ...block, layout: undefined, autoplay: undefined, interval: undefined })}
                    >
                        <option value="grid">Grille</option>
                        <option value="carousel">Carrousel</option>
                    </select>
                    {carousel && (
                        <>
                            <label className="toolbar-check">
                                <input type="checkbox" checked={block.autoplay ?? false} onChange={(event) => onChange({ ...block, autoplay: event.target.checked })} />
                                Défilement automatique
                            </label>
                            <select
                                aria-label="Durée d'affichage de chaque image"
                                disabled={!block.autoplay}
                                value={block.interval ?? CAROUSEL_DEFAULT_INTERVAL}
                                onChange={(event) => onChange({ ...block, interval: Number(event.target.value) })}
                            >
                                {CAROUSEL_INTERVALS.map((seconds) => <option key={seconds} value={seconds}>Toutes les {seconds} s</option>)}
                            </select>
                        </>
                    )}
                </>
            );
        }

        case 'file':
            return (
                <button type="button" className="btn-prim" onClick={() => pickDocument(block)}>
                    <FileText size={16} aria-hidden="true" /> Changer le document
                </button>
            );

        case 'section': {
            const hasImage = block.background_media !== undefined;
            return (
                <>
                    <select aria-label="Largeur de la section" value={block.width ?? 'boxed'} onChange={(event) => onChange({ ...block, width: event.target.value === 'boxed' ? undefined : event.target.value as SectionWidth })}>
                        <option value="boxed">Largeur de la page</option>
                        <option value="full">Fond pleine largeur, contenu centré</option>
                        <option value="bleed">Pleine largeur, bord à bord</option>
                    </select>
                    <select aria-label="Espacement de la section" value={block.padding ?? 'medium'} onChange={(event) => onChange({ ...block, padding: event.target.value === 'medium' ? undefined : event.target.value as SectionPadding })}>
                        <option value="none">Sans espacement</option>
                        <option value="small">Espacement réduit</option>
                        <option value="medium">Espacement moyen</option>
                        <option value="large">Grand espacement</option>
                    </select>
                    <span className="toolbar-color">
                        <label className="toolbar-check">
                            Fond
                            <input type="color" aria-label="Couleur de fond" value={block.background ?? '#1371ff'} onChange={(event) => onChange({ ...block, background: event.target.value })} />
                        </label>
                        {block.background && (
                            <button type="button" className="rich-text-button" aria-label="Retirer la couleur de fond" title="Retirer la couleur de fond" onClick={() => onChange({ ...block, background: undefined })}>
                                <X size={16} aria-hidden="true" />
                            </button>
                        )}
                    </span>
                    <button type="button" className="btn-prim" onClick={() => pickMedia(block)}>
                        <ImagePlus size={16} aria-hidden="true" /> {hasImage ? "Changer l'image de fond" : 'Image de fond'}
                    </button>
                    {hasImage && (
                        <>
                            <button type="button" className="rich-text-button" aria-label="Retirer l'image de fond" title="Retirer l'image de fond" onClick={() => onChange({ ...block, background_media: undefined, overlay: undefined })}>
                                <ImageMinus size={16} aria-hidden="true" />
                            </button>
                            <label className="toolbar-range">
                                Voile
                                <input
                                    type="range"
                                    min={0}
                                    max={SECTION_MAX_OVERLAY}
                                    step={10}
                                    value={block.overlay ?? 0}
                                    aria-valuetext={`${block.overlay ?? 0} %`}
                                    onChange={(event) => onChange({ ...block, overlay: Number(event.target.value) || undefined })}
                                />
                                <output>{block.overlay ?? 0} %</output>
                            </label>
                        </>
                    )}
                    <select aria-label="Couleur du texte de la section" value={block.text ?? 'auto'} onChange={(event) => onChange({ ...block, text: event.target.value === 'auto' ? undefined : event.target.value as 'light' | 'dark' })}>
                        <option value="auto">Texte automatique</option>
                        <option value="light">Texte clair</option>
                        <option value="dark">Texte foncé</option>
                    </select>
                </>
            );
        }

        case 'columns':
            return (
                <select aria-label="Nombre de colonnes" value={block.columns.length} onChange={(event) => setColumnCount(Number(event.target.value))}>
                    <option value={2}>2 colonnes</option>
                    <option value={3}>3 colonnes</option>
                </select>
            );

        default: {
            if (!isModuleBlock(block)) {
                return null;
            }
            const Options = moduleBlock(block.type)?.block.Options;
            return Options ? <Options data={block.data} onChange={(data) => onChange({ ...block, data })} /> : null;
        }
    }
}
