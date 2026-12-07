import { ImagePlus } from 'lucide-react';
import type { Block } from '../core/repositories/PageRepository';
import type { MediaItem } from '../core/repositories/MediaRepository';

type BlockViewProps = {
    block: Block;
    media: MediaItem[];
    onChange: (block: Block) => void;
    onPickMedia: (block: Block) => void;
}

// Un bloc tel qu'il apparaît sur le site, mais modifiable sur place
export default function BlockView({
    block,
    media,
    onChange,
    onPickMedia,
}: BlockViewProps) {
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
            return (
                <textarea
                    className="site-editable site-paragraph"
                    aria-label="Texte"
                    placeholder="Écrivez votre texte..."
                    value={block.text}
                    onChange={(event) => onChange({ ...block, text: event.target.value })}
                />
            );

        case 'image': {
            const item = block.media !== null ? findMedia(block.media) : undefined;
            return (
                <figure className="site-figure">
                    {item ? (
                        <img src={item.url} alt={item.alt} />
                    ) : (
                        <button type="button" className="site-placeholder" onClick={() => onPickMedia(block)}>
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
                <button type="button" className="site-placeholder" onClick={() => onPickMedia(block)}>
                    <ImagePlus size={32} aria-hidden="true" />
                    Choisir les images de la galerie
                </button>
            ) : (
                <div className="site-gallery">
                    {images.map((item) => <img key={item.id} src={item.url} alt={item.alt} />)}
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
    }
}
