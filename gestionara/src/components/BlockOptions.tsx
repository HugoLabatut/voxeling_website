import { AlignCenter, AlignLeft, AlignRight, FileText, ImagePlus } from 'lucide-react';
import type { Block } from '../core/repositories/PageRepository';
import { useEditor } from '../core/editorContext';
import { CAROUSEL_DEFAULT_INTERVAL, CAROUSEL_MAX_INTERVAL, CAROUSEL_MIN_INTERVAL, IMAGE_MAX_WIDTH, IMAGE_MIN_WIDTH, isModuleBlock, type ImageAlign } from '../core/blocks';
import { moduleBlock } from '../core/modules';
import { RichTextToolbar } from './RichTextEditor';

// Durées proposées, entre CAROUSEL_MIN_INTERVAL et CAROUSEL_MAX_INTERVAL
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

// Réglages propres à chaque type de bloc, dans la barre d'outils du bloc sélectionné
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
        // Une colonne retirée ne perd rien : ses blocs passent dans la colonne d'avant
        while (columns.length > count) {
            const removed = columns.pop() ?? [];
            columns[columns.length - 1].push(...removed);
        }
        onChange({ ...block, columns });
    }

    // Une image pleine largeur n'a pas de place pour se décaler : l'ancrer la réduit de moitié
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

        case 'columns':
            return (
                <select aria-label="Nombre de colonnes" value={block.columns.length} onChange={(event) => setColumnCount(Number(event.target.value))}>
                    <option value={2}>2 colonnes</option>
                    <option value={3}>3 colonnes</option>
                </select>
            );

        default: {
            // Bloc d'un module : ses réglages viennent du module
            if (!isModuleBlock(block)) {
                return null;
            }
            const Options = moduleBlock(block.type)?.block.Options;
            return Options ? <Options data={block.data} onChange={(data) => onChange({ ...block, data })} /> : null;
        }
    }
}
