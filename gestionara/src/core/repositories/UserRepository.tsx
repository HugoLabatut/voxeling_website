/**
-> Gestionara - UserRepository.tsx
-> Users API
-> Copyright (c) Voxeling. All rights reserved.
**/

import { apiFetch } from '../api';

export type Profile = {
    username: string;
    first_name: string;
    last_name: string;
    email: string;
}

export type UserResponse = Profile & {
    language: string;
    name: string;
    is_staff: boolean;
    can_publish: boolean;
    can_review: boolean;
    validation_enabled: boolean;
    // Admin, or the "manage invoices" permission
    can_invoice: boolean;
}

export type ManagedUser = {
    id: number;
    username: string;
    first_name: string;
    last_name: string;
    email: string;
    is_staff: boolean;
    is_active: boolean;
    groups: string[];
    date_joined: string;
}

export type UserUpdate = Pick<
    ManagedUser,
    'username' | 'first_name' | 'last_name' | 'email' | 'is_staff' | 'is_active'
>

export default class UserRepository 
{
    public async getCurrentUser(): Promise<UserResponse>{
        const res = await fetch('/api/gestionara/me');
        if (!res.ok) {
            throw new Error(`HTTP ${res.status}`);
        }

        return res.json();
    }

    public async updateProfile(data: Partial<Omit<Profile, 'username'> & { language: string }>): Promise<UserResponse> {
        return apiFetch('/api/gestionara/me/', {
            method: 'PATCH',
            body: JSON.stringify(data),
        });
    }

    public async changePassword(old_password: string, new_password: string): Promise<void> {
        await apiFetch('/api/gestionara/me/password/', {
            method: 'POST',
            body: JSON.stringify({ old_password, new_password }),
        });
    }

    public async getUsers(): Promise<ManagedUser[]>{
        const res = await fetch('/api/gestionara/users/');
        if(!res.ok) {
            throw new Error(`HTTP ${res.status}`);
        }

        return res.json();
    }

    public async updateUser(id: number, data: UserUpdate): Promise<ManagedUser> {
        const csrfToken = document.cookie
            .split('; ')
            .find((cookie) => cookie.startsWith('csrftoken='))
            ?.split('=')[1];
        
        if (!csrfToken) {
            throw new Error('Jeton CSRF introuvable');
        }

        const response = await fetch(`/api/gestionara/users/${id}/`, {
            method: 'PATCH',
            credentials: 'same-origin',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': csrfToken,
            },
            body: JSON.stringify(data),
        });

        if (!response.ok) {
            throw new Error(`Erreur HTTP ${response.status}: ${await response.text()}`);
        }

        return response.json();
    }

    public async deleteUser(id: number): Promise<void> {
        const csrfToken = document.cookie
            .split('; ')
            .find((cookie) => cookie.startsWith('csrftoken='))
            ?.split('=')[1];
        
        if (!csrfToken) {
            throw new Error('Jeton CSRF introuvable');
        }

        const response = await fetch(`/api/gestionara/users/${id}/`, {
            method: 'DELETE',
            credentials: 'same-origin',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': csrfToken,
            },
            body: JSON.stringify(id),
        });

        if (!response.ok) {
            throw new Error(`Erreur HTTP ${response.status}: ${await response.text()}`);
        }
    }

    public async setUser(username: string, first_name: string, last_name: string, email: string) {
        const csrfToken = document.cookie
            .split('; ')
            .find((cookie) => cookie.startsWith('csrftoken='))
            ?.split('=')[1];
        
        if (!csrfToken) {
            throw new Error('Jeton CSRF introuvable');
        }

        const response = await fetch('/api/gestionara/users/', {
            method: 'POST',
            credentials: 'same-origin',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': csrfToken,
            },
            body: JSON.stringify({
                username,
                first_name,
                last_name,
                email,
            }),
        });

        if (!response.ok) {
            throw new Error(`Erreur HTTP ${response.status}: ${await response.text()}`);
        }

        return response.json();
    }
}

