/**
-> Gestionara - DocumentPickerWdw.tsx
-> Dialog to pick a PDF document
-> Copyright (c) Voxeling. All rights reserved.
**/

import { CircleX, FileText } from "lucide-react";
import { useEffect, useState } from 'react';
import DocumentRepository, { type DocumentItem } from "../core/repositories/DocumentRepository";
import { formatFileSize } from "../core/blocks";

type DocumentPickerWdwProps = {
    onClose: () => void;
    onPicked: (documentId: number) => void;
}

export default function DocumentPickerWdw({
    onClose,
    onPicked,
}: DocumentPickerWdwProps) {
    const [documents, setDocuments] = useState<DocumentItem[]>([]);
    const [error, setError] = useState('');

    useEffect(() => {
        new DocumentRepository()
        .getDocuments()
        .then(setDocuments)
        .catch(() => setError('Impossible de charger les documents.'))
    }, []);

    return(
        <div className="basic-window-backdrop">
            <div className="basic-window basic-window-large" role="dialog" aria-modal="true">
                <div className="basic-window-titlebar">
                    <p className="basic-window-title">Choisir un document PDF</p>
                    <button className="btn-dan" type="button" aria-label="Fermer" onClick={onClose}><CircleX size={18} aria-hidden="true"/></button>
                </div>
                <div className="basic-window-content">
                    {error && <p role="alert">{error}</p>}
                    {!error && documents.length === 0 && <p>Aucun document : ajoutez d'abord un PDF dans « Médiathèque ».</p>}
                    <ul className="document-list">
                        {documents.map((item) => (
                            <li key={item.id}>
                                <button type="button" className="document-pick" onClick={() => { onPicked(item.id); onClose(); }}>
                                    <FileText size={20} aria-hidden="true" />
                                    <span>{item.title}</span>
                                    <small>{formatFileSize(item.size)}</small>
                                </button>
                            </li>
                        ))}
                    </ul>
                </div>
            </div>
        </div>
    );
}
