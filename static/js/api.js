// api.js - Centralized API Service

const API_BASE_URL = '/api';

class ApiService {
    static getToken() {
        return localStorage.getItem('token');
    }

    static setAuth(token, user) {
        localStorage.setItem('token', token);
        localStorage.setItem('user', JSON.stringify(user));
    }

    static clearAuth() {
        localStorage.removeItem('token');
        localStorage.removeItem('user');
    }

    static getUser() {
        const userStr = localStorage.getItem('user');
        return userStr ? JSON.parse(userStr) : null;
    }

    static isAuthenticated() {
        return !!this.getToken();
    }

    static async request(endpoint, options = {}) {
        const url = `${API_BASE_URL}${endpoint}`;
        const headers = {
            ...options.headers,
        };

        const token = this.getToken();
        if (token) {
            headers['Authorization'] = `Bearer ${token}`;
        }

        // If body is FormData, don't set Content-Type (browser does it with boundary)
        if (options.body && !(options.body instanceof FormData)) {
            headers['Content-Type'] = 'application/json';
            options.body = JSON.stringify(options.body);
        }

        const config = {
            ...options,
            headers
        };

        try {
            const response = await fetch(url, config);
            const data = await response.json();
            
            if (!response.ok) {
                if (response.status === 401) {
                    this.clearAuth();
                    window.location.href = '/login';
                }
                throw new Error(data.message || 'Something went wrong');
            }
            
            return data;
        } catch (error) {
            console.error('API Error:', error);
            throw error;
        }
    }

    // Auth
    static login(email, password) {
        return this.request('/login', {
            method: 'POST',
            body: { email, password }
        });
    }

    static register(name, email, password) {
        return this.request('/register', {
            method: 'POST',
            body: { name, email, password }
        });
    }

    // Issues
    static getIssues() {
        return this.request('/issue/all');
    }

    static addIssue(formData) {
        return this.request('/issue/add', {
            method: 'POST',
            body: formData
        });
    }

    static updateIssueStatus(issueId, status) {
        return this.request('/issue/update', {
            method: 'PUT',
            body: { issue_id: issueId, status }
        });
    }
}

window.ApiService = ApiService;
