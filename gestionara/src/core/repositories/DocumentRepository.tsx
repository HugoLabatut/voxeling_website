/**
-> Gestionara - DocumentRepository.tsx
-> PDF documents API
-> Copyright (c) Voxeling. All rights reserved.
**/

import { apiFetch } from '../api';

export type DocumentItem = {
    id: number;
    url: string;
    title: string;
    original_name: string;
    size: number;
    created_at: string;
}

export default class DocumentRepository
{
    public async getDocuments(): Promise<DocumentItem[]> {
        return apiFetch('/api/gestionara/documents/');
    }

    public async uploadDocument(file: File, title: string): Promise<DocumentItem> {
        const formData = new FormData();
        formData.append('file', file);
        formData.append('title', title);
        return apiFetch('/api/gestionara/documents/', {
            method: 'POST',
            body: formData,
        });
    }

    public async updateDocument(id: number, title: string): Promise<DocumentItem> {
        return apiFetch(`/api/gestionara/documents/${id}/`, {
            method: 'PATCH',
            body: JSON.stringify({ title }),
        });
    }

    public async deleteDocument(id: number): Promise<void> {
        await apiFetch(`/api/gestionara/documents/${id}/`, { method: 'DELETE' });
    }
}
