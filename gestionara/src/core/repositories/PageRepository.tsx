import { apiFetch } from '../api';

export type PageStatus = 'draft' | 'review' | 'scheduled' | 'published' | 'archived';

export const PAGE_STATUS_LABELS: Record<PageStatus, string> = {
    draft: 'Brouillon',
    review: 'En relecture',
    scheduled: 'Programmée',
    published: 'Publiée',
    archived: 'Archivée',
};

export type Block =
    | { id: string; type: 'heading'; level: 2 | 3; text: string }
    | { id: string; type: 'paragraph'; text: string }
    | { id: string; type: 'image'; media: number | null; caption: string; width?: number }
    | { id: string; type: 'gallery'; media: number[] }
    | { id: string; type: 'button'; label: string; url: string }
    | { id: string; type: 'contact_form' }
    | { id: string; type: 'video'; url: string; caption: string }
    | { id: string; type: 'file'; document: number | null; label: string }
    | { id: string; type: 'columns'; columns: Block[][] };

export type BlockType = Block['type'];

export type PageSummary = {
    id: number;
    title: string;
    slug: string;
    language: string;
    translation_of: number | null;
    status: PageStatus;
    author: string | null;
    is_live: boolean;
    published_at: string | null;
    updated_at: string;
}

export type PageDetail = PageSummary & {
    content: Block[];
    seo_title: string;
    seo_description: string;
    noindex: boolean;
    created_at: string;
}

export type PageUpdate = Partial<Pick<
    PageDetail,
    'title' | 'slug' | 'content' | 'seo_title' | 'seo_description' | 'noindex'
>>

export default class PageRepository
{
    public async getPages(): Promise<PageSummary[]> {
        return apiFetch('/api/gestionara/pages/');
    }

    public async getPage(id: number): Promise<PageDetail> {
        return apiFetch(`/api/gestionara/pages/${id}/`);
    }

    public async createPage(title: string, slug: string, language: string): Promise<PageDetail> {
        return apiFetch('/api/gestionara/pages/', {
            method: 'POST',
            body: JSON.stringify({ title, slug, language }),
        });
    }

    // Copie la page en brouillon dans une autre langue, liée à la page d'origine
    public async translatePage(id: number, language: string): Promise<PageDetail> {
        return apiFetch(`/api/gestionara/pages/${id}/translate/`, {
            method: 'POST',
            body: JSON.stringify({ language }),
        });
    }

    public async updatePage(id: number, data: PageUpdate): Promise<PageDetail> {
        return apiFetch(`/api/gestionara/pages/${id}/`, {
            method: 'PATCH',
            body: JSON.stringify(data),
        });
    }

    public async deletePage(id: number): Promise<void> {
        return apiFetch(`/api/gestionara/pages/${id}/`, { method: 'DELETE' });
    }

    public async setStatus(id: number, status: PageStatus, publishedAt: string | null = null): Promise<PageDetail> {
        return apiFetch(`/api/gestionara/pages/${id}/status/`, {
            method: 'POST',
            body: JSON.stringify({ status, published_at: publishedAt }),
        });
    }
}
