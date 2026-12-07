import { createContext, useContext } from 'react';
import type { Block } from './repositories/PageRepository';
import type { MediaItem } from './repositories/MediaRepository';
import type { DocumentItem } from './repositories/DocumentRepository';

// Ce que tous les blocs du canevas partagent, y compris ceux rangés dans des colonnes
export type EditorContextValue = {
    media: MediaItem[];
    documents: DocumentItem[];
    selectedId: string | null;
    select: (id: string) => void;
    pickMedia: (block: Block) => void;
    pickDocument: (block: Block) => void;
}

export const EditorContext = createContext<EditorContextValue | null>(null);

export function useEditor(): EditorContextValue {
    const editor = useContext(EditorContext);
    if (!editor) {
        throw new Error("useEditor s'utilise dans l'éditeur de page.");
    }
    return editor;
}
