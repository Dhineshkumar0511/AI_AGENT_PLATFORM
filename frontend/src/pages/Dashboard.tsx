import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuthStore } from '../stores/authStore';
import { useExamStore } from '../stores/examStore';
import { BookOpen, Clock, Shield, LogOut, Play, CheckCircle, Users } from 'lucide-react';
import axios from 'axios';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

interface Exam {
    id: string;
    title: string;
    description: string;
    time_limit_minutes: number;
    mcq_count: number;
    coding_count: number;
    proctoring_enabled: boolean;
}

export default function Dashboard() {
    const { user, logout } = useAuthStore();
    const { createSession } = useExamStore();
    const [exams, setExams] = useState<Exam[]>([]);
    const [loading, setLoading] = useState(true);
    const navigate = useNavigate();

    useEffect(() => {
        loadExams();
    }, []);

    const loadExams = async () => {
        try {
            const response = await axios.get(`${API_URL}/api/v1/exams/`);
            setExams(response.data);
        } catch (error) {
            console.error('Failed to load exams:', error);
        } finally {
            setLoading(false);
        }
    };

    const handleStartExam = async (examId: string) => {
        try {
            const sessionId = await createSession(examId);
            navigate(`/consent/${sessionId}`);
        } catch (error) {
            console.error('Failed to create session:', error);
        }
    };

    const handleLogout = () => {
        logout();
        navigate('/login');
    };

    return (
        <div className="min-h-screen" style={{ background: 'var(--bg-primary)' }}>
            {/* Header */}
            <header className="glass sticky top-0 z-50">
                <div className="container flex items-center justify-between py-4">
                    <div className="flex items-center gap-3">
                        <div className="w-10 h-10 rounded-xl flex items-center justify-center" style={{ background: 'var(--accent-gradient)' }}>
                            <Shield size={20} className="text-white" />
                        </div>
                        <span className="font-bold text-lg">AI Assessment</span>
                    </div>

                    <div className="flex items-center gap-4">
                        {user?.role === 'reviewer' || user?.role === 'admin' ? (
                            <button onClick={() => navigate('/reviewer')} className="btn btn-secondary">
                                <Users size={18} />
                                Reviewer Dashboard
                            </button>
                        ) : null}
                        <div className="flex items-center gap-3">
                            <div className="text-right">
                                <p className="font-medium">{user?.full_name}</p>
                                <p className="text-sm text-muted">{user?.email}</p>
                            </div>
                            <button onClick={handleLogout} className="btn btn-secondary p-3">
                                <LogOut size={18} />
                            </button>
                        </div>
                    </div>
                </div>
            </header>

            {/* Main Content */}
            <main className="container py-8">
                <div className="mb-8">
                    <h1 className="text-3xl font-bold mb-2">Welcome back, {user?.full_name?.split(' ')[0]}! 👋</h1>
                    <p className="text-muted">Ready to take your next assessment?</p>
                </div>

                {/* Stats */}
                <div className="grid grid-cols-3 gap-6 mb-8">
                    <div className="card">
                        <div className="flex items-center gap-4">
                            <div className="w-12 h-12 rounded-xl flex items-center justify-center" style={{ background: 'rgba(99, 102, 241, 0.15)' }}>
                                <BookOpen size={24} className="text-indigo-400" />
                            </div>
                            <div>
                                <p className="text-2xl font-bold">{exams.length}</p>
                                <p className="text-muted text-sm">Available Exams</p>
                            </div>
                        </div>
                    </div>
                    <div className="card">
                        <div className="flex items-center gap-4">
                            <div className="w-12 h-12 rounded-xl flex items-center justify-center" style={{ background: 'rgba(16, 185, 129, 0.15)' }}>
                                <CheckCircle size={24} className="text-green-400" />
                            </div>
                            <div>
                                <p className="text-2xl font-bold">0</p>
                                <p className="text-muted text-sm">Completed</p>
                            </div>
                        </div>
                    </div>
                    <div className="card">
                        <div className="flex items-center gap-4">
                            <div className="w-12 h-12 rounded-xl flex items-center justify-center" style={{ background: 'rgba(139, 92, 246, 0.15)' }}>
                                <Clock size={24} className="text-purple-400" />
                            </div>
                            <div>
                                <p className="text-2xl font-bold">--</p>
                                <p className="text-muted text-sm">Avg. Score</p>
                            </div>
                        </div>
                    </div>
                </div>

                {/* Exams */}
                <h2 className="text-xl font-bold mb-4">Available Assessments</h2>

                {loading ? (
                    <div className="text-center py-12">
                        <div className="animate-pulse text-muted">Loading exams...</div>
                    </div>
                ) : exams.length === 0 ? (
                    <div className="card text-center py-12">
                        <BookOpen size={48} className="mx-auto mb-4 text-muted" />
                        <p className="text-muted">No exams available at the moment.</p>
                    </div>
                ) : (
                    <div className="grid grid-cols-2 gap-6">
                        {exams.map((exam) => (
                            <div key={exam.id} className="card group hover:border-indigo-500/50 transition-all">
                                <div className="flex justify-between items-start mb-4">
                                    <div>
                                        <h3 className="text-lg font-bold mb-1">{exam.title}</h3>
                                        <p className="text-muted text-sm">{exam.description}</p>
                                    </div>
                                    {exam.proctoring_enabled && (
                                        <span className="badge badge-info">
                                            <Shield size={12} className="mr-1" />
                                            Proctored
                                        </span>
                                    )}
                                </div>

                                <div className="flex gap-4 mb-6 text-sm text-muted">
                                    <span className="flex items-center gap-1">
                                        <Clock size={14} />
                                        {exam.time_limit_minutes} min
                                    </span>
                                    <span>{exam.mcq_count} MCQs</span>
                                    <span>{exam.coding_count} Coding</span>
                                </div>

                                <button
                                    onClick={() => handleStartExam(exam.id)}
                                    className="btn btn-primary w-full group-hover:shadow-lg transition-all"
                                >
                                    <Play size={18} />
                                    Start Assessment
                                </button>
                            </div>
                        ))}
                    </div>
                )}
            </main>
        </div>
    );
}
