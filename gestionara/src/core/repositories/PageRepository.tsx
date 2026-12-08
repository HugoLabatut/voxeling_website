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
    // Texte en HTML (format "html") ; sans format, texte brut d'avant la v0.9
    | { id: string; type: 'paragraph'; text: string; format?: 'html' }
    | { id: string; type: 'image'; media: number | null; caption: string; width?: number; align?: 'left' | 'center' | 'right' }
    // Descriptions des images, par identifiant de média
    // Grille par défaut ; en carrousel, défilement automatique toutes les `interval` secondes
    | { id: string; type: 'gallery'; media: number[]; captions?: Record<string, string>; layout?: 'carousel'; autoplay?: boolean; interval?: number }
    | { id: string; type: 'button'; label: string; url: string }
    | { id: string; type: 'contact_form' }
    | { id: string; type: 'video'; url: string; caption: string }
    | { id: string; type: 'file'; document: number | null; label: string }
    | { id: string; type: 'columns'; columns: Block[][] }
    | ModuleBlock;

// Bloc fourni par un module : type "<module>.<bloc>", données propres au module
export type ModuleBlock = { id: string; type: `${string}.${string}`; data: Record<string, unknown> };

export type BlockType = Block['type'];

export type CoreBlockType = Exclude<BlockType, ModuleBlock['type']>;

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
    // Code ajouté à la page publiée (administrateurs)
    custom_css: string;
    custom_js: string;
    created_at: string;
}

export type PageUpdate = Partial<Pick<
    PageDetail,
    'title' | 'slug' | 'content' | 'seo_title' | 'seo_description' | 'noindex' | 'custom_css' | 'custom_js'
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
