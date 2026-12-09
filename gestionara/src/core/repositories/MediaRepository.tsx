/**
-> Gestionara - MediaRepository.tsx
-> Media library API
-> Copyright (c) Voxeling. All rights reserved.
**/

import { apiFetch } from '../api';

export type MediaItem = {
    id: number;
    url: string;
    alt: string;
    original_name: string;
    width: number | null;
    height: number | null;
    size: number;
    created_at: string;
}

export default class MediaRepository
{
    public async getMedia(): Promise<MediaItem[]> {
        return apiFetch('/api/gestionara/media/');
    }

    public async uploadMedia(file: File, alt: string): Promise<MediaItem> {
        const formData = new FormData();
        formData.append('file', file);
        formData.append('alt', alt);

        return apiFetch('/api/gestionara/media/', {
            method: 'POST',
            body: formData,
        });
    }

    public async updateMedia(id: number, alt: string): Promise<MediaItem> {
        return apiFetch(`/api/gestionara/media/${id}/`, {
            method: 'PATCH',
            body: JSON.stringify({ alt }),
        });
    }

    public async deleteMedia(id: number): Promise<void> {
        return apiFetch(`/api/gestionara/media/${id}/`, { method: 'DELETE' });
    }
}
