import { FileText, ImagePlus } from 'lucide-react';
import type { Block } from '../core/repositories/PageRepository';
import { useEditor } from '../core/editorContext';
import { IMAGE_MAX_WIDTH, IMAGE_MIN_WIDTH } from '../core/blocks';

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

    switch (block.type) {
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
                </>
            );

        case 'gallery':
            return (
                <button type="button" className="btn-prim" onClick={() => pickMedia(block)}>
                    <ImagePlus size={16} aria-hidden="true" /> Choisir les images
                </button>
            );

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

        default:
            return null;
    }
}
