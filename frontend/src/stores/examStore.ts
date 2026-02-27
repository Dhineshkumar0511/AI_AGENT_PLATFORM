import { create } from 'zustand';
import axios from 'axios';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

interface Question {
    id: string;
    question_type: 'mcq' | 'coding';
    title: string;
    description?: string;
    difficulty: string;
    options?: string[];
    starter_code?: string;
    points: number;
    order_index: number;
}

interface ExamState {
    sessionId: string | null;
    examId: string | null;
    questions: Question[];
    currentQuestionIndex: number;
    answers: Record<string, any>;
    timeRemaining: number;
    status: string;
    isLoading: boolean;
    error: string | null;

    createSession: (examId: string) => Promise<string>;
    startSession: (sessionId: string) => Promise<void>;
    loadExam: (examId: string, sessionId: string) => Promise<void>;
    setCurrentQuestion: (index: number) => void;
    saveAnswer: (questionId: string, answer: any) => void;
    submitAnswer: (questionId: string, answerType: string, content: any, code?: string) => Promise<any>;
    runCode: (questionId: string, code: string) => Promise<any>;
    submitExam: () => Promise<void>;
}

export const useExamStore = create<ExamState>((set, get) => ({
    sessionId: null,
    examId: null,
    questions: [],
    currentQuestionIndex: 0,
    answers: {},
    timeRemaining: 3600,
    status: 'pending',
    isLoading: false,
    error: null,

    createSession: async (examId: string) => {
        set({ isLoading: true, error: null });
        try {
            const response = await axios.post(`${API_URL}/api/v1/sessions/`, { exam_id: examId });
            const session = response.data;
            set({
                sessionId: session.id,
                examId,
                status: session.status,
                timeRemaining: session.time_limit_minutes * 60,
                isLoading: false
            });
            return session.id;
        } catch (error: any) {
            set({ error: error.response?.data?.detail || 'Failed to create session', isLoading: false });
            throw error;
        }
    },

    startSession: async (sessionId: string) => {
        set({ isLoading: true, error: null });
        try {
            await axios.post(`${API_URL}/api/v1/sessions/${sessionId}/start`, { consent_given: true });
            set({ status: 'in_progress', isLoading: false });
        } catch (error: any) {
            set({ error: error.response?.data?.detail || 'Failed to start session', isLoading: false });
            throw error;
        }
    },

    loadExam: async (examId: string, sessionId: string) => {
        set({ isLoading: true, error: null });
        try {
            const response = await axios.get(`${API_URL}/api/v1/exams/${examId}?session_id=${sessionId}`);
            set({
                questions: response.data.questions,
                examId,
                sessionId,
                isLoading: false
            });
        } catch (error: any) {
            set({ error: error.response?.data?.detail || 'Failed to load exam', isLoading: false });
            throw error;
        }
    },

    setCurrentQuestion: (index: number) => {
        set({ currentQuestionIndex: index });
    },

    saveAnswer: (questionId: string, answer: any) => {
        set((state) => ({
            answers: { ...state.answers, [questionId]: answer }
        }));
    },

    submitAnswer: async (questionId: string, answerType: string, content: any, code?: string) => {
        const { examId, sessionId } = get();
        try {
            const response = await axios.post(
                `${API_URL}/api/v1/exams/${examId}/answer?session_id=${sessionId}`,
                {
                    question_id: questionId,
                    answer_type: answerType,
                    answer_content: content,
                    code_submission: code
                }
            );
            return response.data;
        } catch (error: any) {
            throw error;
        }
    },

    runCode: async (questionId: string, code: string) => {
        const { examId, sessionId } = get();
        try {
            const response = await axios.post(
                `${API_URL}/api/v1/exams/${examId}/run-code?session_id=${sessionId}&question_id=${questionId}`,
                code,
                { headers: { 'Content-Type': 'text/plain' } }
            );
            return response.data;
        } catch (error: any) {
            throw error;
        }
    },

    submitExam: async () => {
        const { sessionId } = get();
        set({ isLoading: true });
        try {
            await axios.post(`${API_URL}/api/v1/sessions/${sessionId}/submit`);
            set({ status: 'submitted', isLoading: false });
        } catch (error: any) {
            set({ error: error.response?.data?.detail || 'Failed to submit exam', isLoading: false });
            throw error;
        }
    },
}));
