/**
-> Gestionara - api.tsx
-> API calls with the session and CSRF token
-> Copyright (c) Voxeling. All rights reserved.
**/

type ApiErrorBody = {
    detail?: string;
    [field: string]: unknown;
}

export function getCsrfToken(): string {
    return document.cookie
        .split('; ')
        .find((cookie) => cookie.startsWith('csrftoken='))
        ?.split('=')[1] ?? '';
}

// Turns a Django REST Framework error into a readable message
function formatApiError(status: number, body: ApiErrorBody | null): string {
    if (!body) {
        return `Erreur HTTP ${status}`;
    }
    if (typeof body.detail === 'string') {
        return body.detail;
    }

    const messages = Object.entries(body).map(([field, errors]) => {
        const text = Array.isArray(errors) ? errors.join(' ') : String(errors);
        return field === 'non_field_errors' ? text : `${field} : ${text}`;
    });
    return messages.join('\n') || `Erreur HTTP ${status}`;
}

export async function apiFetch<T>(url: string, options: RequestInit = {}): Promise<T> {
    const headers = new Headers(options.headers);
    const method = (options.method ?? 'GET').toUpperCase();

    if (method !== 'GET') {
        headers.set('X-CSRFToken', getCsrfToken());
    }
    if (typeof options.body === 'string') {
        headers.set('Content-Type', 'application/json');
    }

    const response = await fetch(url, {
        ...options,
        headers,
        credentials: 'same-origin',
    });

    if (!response.ok) {
        const body = await response.json().catch(() => null);
        throw new Error(formatApiError(response.status, body));
    }

    if (response.status === 204) {
        return undefined as T;
    }

    return response.json();
}
