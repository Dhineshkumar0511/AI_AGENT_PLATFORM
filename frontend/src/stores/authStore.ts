import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import axios from 'axios';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

interface User {
    id: string;
    email: string;
    full_name: string;
    role: string;
    proctoring_consent?: boolean;
}

interface AuthState {
    user: User | null;
    token: string | null;
    isLoading: boolean;
    error: string | null;
    login: (email: string, password: string) => Promise<void>;
    register: (email: string, password: string, fullName: string, role?: string) => Promise<void>;
    logout: () => void;
    clearError: () => void;
}

export const useAuthStore = create<AuthState>()(
    persist(
        (set) => ({
            user: null,
            token: null,
            isLoading: false,
            error: null,

            login: async (email: string, password: string) => {
                set({ isLoading: true, error: null });
                try {
                    const response = await axios.post(`${API_URL}/api/v1/auth/login`, { email, password });
                    const { access_token, user } = response.data;

                    axios.defaults.headers.common['Authorization'] = `Bearer ${access_token}`;
                    set({ user, token: access_token, isLoading: false });
                } catch (error: any) {
                    set({
                        error: error.response?.data?.detail || 'Login failed',
                        isLoading: false
                    });
                    throw error;
                }
            },

            register: async (email: string, password: string, fullName: string, role = 'candidate') => {
                set({ isLoading: true, error: null });
                try {
                    const response = await axios.post(`${API_URL}/api/v1/auth/register`, {
                        email,
                        password,
                        full_name: fullName,
                        role
                    });
                    const { access_token, user } = response.data;

                    axios.defaults.headers.common['Authorization'] = `Bearer ${access_token}`;
                    set({ user, token: access_token, isLoading: false });
                } catch (error: any) {
                    set({
                        error: error.response?.data?.detail || 'Registration failed',
                        isLoading: false
                    });
                    throw error;
                }
            },

            logout: () => {
                delete axios.defaults.headers.common['Authorization'];
                set({ user: null, token: null });
            },

            clearError: () => set({ error: null }),
        }),
        {
            name: 'auth-storage',
            partialize: (state) => ({ user: state.user, token: state.token }),
        }
    )
);

// Set token on app load
const token = useAuthStore.getState().token;
if (token) {
    axios.defaults.headers.common['Authorization'] = `Bearer ${token}`;
}
