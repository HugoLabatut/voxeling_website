/**
-> Gestionara - editorContext.ts
-> Context shared by every block of the page editor
-> Copyright (c) Voxeling. All rights reserved.
**/

import { createContext, useContext } from 'react';
import type { Block } from './repositories/PageRepository';
import type { MediaItem } from './repositories/MediaRepository';
import type { DocumentItem } from './repositories/DocumentRepository';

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
