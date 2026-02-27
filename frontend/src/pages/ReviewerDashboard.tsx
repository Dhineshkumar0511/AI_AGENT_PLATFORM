import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuthStore } from '../stores/authStore';
import axios from 'axios';
import { Shield, AlertTriangle, CheckCircle, XCircle, Clock, User, Code, ArrowLeft, Eye, MessageSquare } from 'lucide-react';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

interface FlaggedSession {
    id: string;
    user_name: string;
    user_email: string;
    status: string;
    severity: string;
    started_at: string;
    submitted_at: string;
    total_score: number;
    warning_count: number;
    face_away_seconds: number;
    tab_switches: number;
}

interface SessionDetail {
    session: any;
    user: any;
    events: any[];
    answers: any[];
    audit_logs: any[];
    frames: string[];
}

export default function ReviewerDashboard() {
    const { user, logout } = useAuthStore();
    const navigate = useNavigate();
    const [sessions, setSessions] = useState<FlaggedSession[]>([]);
    const [selectedSession, setSelectedSession] = useState<string | null>(null);
    const [sessionDetail, setSessionDetail] = useState<SessionDetail | null>(null);
    const [loading, setLoading] = useState(true);
    const [reviewNotes, setReviewNotes] = useState('');
    const [submitting, setSubmitting] = useState(false);

    useEffect(() => {
        loadFlaggedSessions();
    }, []);

    const loadFlaggedSessions = async () => {
        try {
            const response = await axios.get(`${API_URL}/api/v1/reviewer/flagged`);
            setSessions(response.data);
        } catch (error) {
            console.error('Failed to load sessions:', error);
        } finally {
            setLoading(false);
        }
    };

    const loadSessionDetail = async (sessionId: string) => {
        try {
            const response = await axios.get(`${API_URL}/api/v1/reviewer/${sessionId}/detail`);
            setSessionDetail(response.data);
            setSelectedSession(sessionId);
        } catch (error) {
            console.error('Failed to load session detail:', error);
        }
    };

    const submitReview = async (decision: string) => {
        if (!selectedSession) return;
        setSubmitting(true);
        try {
            await axios.post(`${API_URL}/api/v1/reviewer/${selectedSession}/review`, {
                decision,
                notes: reviewNotes
            });
            setSelectedSession(null);
            setSessionDetail(null);
            setReviewNotes('');
            loadFlaggedSessions();
        } catch (error) {
            console.error('Failed to submit review:', error);
        } finally {
            setSubmitting(false);
        }
    };

    const sendToATS = async (sessionId: string) => {
        try {
            await axios.post(`${API_URL}/api/v1/webhooks/ats/${sessionId}`);
            alert('Report sent to ATS successfully!');
        } catch (error) {
            console.error('Failed to send to ATS:', error);
            alert('Failed to send report to ATS');
        }
    };

    const getSeverityColor = (severity: string) => {
        switch (severity) {
            case 'critical': return 'badge-error';
            case 'high': return 'badge-error';
            case 'medium': return 'badge-warning';
            default: return 'badge-info';
        }
    };

    return (
        <div className="min-h-screen" style={{ background: 'var(--bg-primary)' }}>
            {/* Header */}
            <header className="glass sticky top-0 z-50">
                <div className="container flex items-center justify-between py-4">
                    <div className="flex items-center gap-3">
                        <button onClick={() => navigate('/dashboard')} className="btn btn-secondary p-3">
                            <ArrowLeft size={18} />
                        </button>
                        <div className="w-10 h-10 rounded-xl flex items-center justify-center" style={{ background: 'var(--accent-gradient)' }}>
                            <Shield size={20} className="text-white" />
                        </div>
                        <span className="font-bold text-lg">Reviewer Dashboard</span>
                    </div>
                    <div className="flex items-center gap-3">
                        <span className="text-muted">{user?.email}</span>
                    </div>
                </div>
            </header>

            <main className="container py-8">
                {!selectedSession ? (
                    <>
                        <div className="mb-6">
                            <h1 className="text-2xl font-bold mb-2">Flagged Sessions</h1>
                            <p className="text-muted">Review sessions that have been flagged for potential integrity violations</p>
                        </div>

                        {loading ? (
                            <div className="text-center py-12 text-muted">Loading...</div>
                        ) : sessions.length === 0 ? (
                            <div className="card text-center py-12">
                                <CheckCircle size={48} className="mx-auto mb-4 text-green-500" />
                                <p className="text-lg font-medium">No flagged sessions</p>
                                <p className="text-muted">All sessions are clear!</p>
                            </div>
                        ) : (
                            <div className="space-y-4">
                                {sessions.map((session) => (
                                    <div key={session.id} className="card hover:border-indigo-500/50 transition-all cursor-pointer" onClick={() => loadSessionDetail(session.id)}>
                                        <div className="flex items-center justify-between">
                                            <div className="flex items-center gap-4">
                                                <div className="w-12 h-12 rounded-xl flex items-center justify-center" style={{ background: 'var(--bg-tertiary)' }}>
                                                    <User size={24} className="text-muted" />
                                                </div>
                                                <div>
                                                    <p className="font-bold">{session.user_name}</p>
                                                    <p className="text-sm text-muted">{session.user_email}</p>
                                                </div>
                                            </div>

                                            <div className="flex items-center gap-6">
                                                <div className="text-center">
                                                    <p className="text-sm text-muted">Score</p>
                                                    <p className="font-bold">{session.total_score?.toFixed(1) || '--'}%</p>
                                                </div>
                                                <div className="text-center">
                                                    <p className="text-sm text-muted">Warnings</p>
                                                    <p className="font-bold text-yellow-400">{session.warning_count}</p>
                                                </div>
                                                <div className="text-center">
                                                    <p className="text-sm text-muted">Face Away</p>
                                                    <p className="font-bold text-red-400">{session.face_away_seconds?.toFixed(0) || 0}s</p>
                                                </div>
                                                <div className="text-center">
                                                    <p className="text-sm text-muted">Tab Switches</p>
                                                    <p className="font-bold text-orange-400">{session.tab_switches}</p>
                                                </div>
                                                <span className={`badge ${getSeverityColor(session.severity)}`}>
                                                    {session.severity}
                                                </span>
                                                <button className="btn btn-secondary py-2 px-4">
                                                    <Eye size={16} />
                                                    Review
                                                </button>
                                            </div>
                                        </div>
                                    </div>
                                ))}
                            </div>
                        )}
                    </>
                ) : (
                    <>
                        <button onClick={() => { setSelectedSession(null); setSessionDetail(null); }} className="btn btn-secondary mb-6">
                            <ArrowLeft size={16} />
                            Back to List
                        </button>

                        {sessionDetail && (
                            <div className="grid grid-cols-3 gap-6">
                                {/* Main Content */}
                                <div className="col-span-2 space-y-6">
                                    {/* Candidate Info */}
                                    <div className="card">
                                        <h2 className="font-bold text-lg mb-4">Candidate Information</h2>
                                        <div className="grid grid-cols-2 gap-4">
                                            <div>
                                                <p className="text-sm text-muted">Name</p>
                                                <p className="font-medium">{sessionDetail.user?.name}</p>
                                            </div>
                                            <div>
                                                <p className="text-sm text-muted">Email</p>
                                                <p className="font-medium">{sessionDetail.user?.email}</p>
                                            </div>
                                            <div>
                                                <p className="text-sm text-muted">Score</p>
                                                <p className="font-medium">{sessionDetail.session?.total_score?.toFixed(1)}%</p>
                                            </div>
                                            <div>
                                                <p className="text-sm text-muted">Severity</p>
                                                <span className={`badge ${getSeverityColor(sessionDetail.session?.severity)}`}>
                                                    {sessionDetail.session?.severity}
                                                </span>
                                            </div>
                                        </div>
                                    </div>

                                    {/* Event Timeline */}
                                    <div className="card">
                                        <h2 className="font-bold text-lg mb-4">Event Timeline</h2>
                                        <div className="space-y-3 max-h-64 overflow-auto">
                                            {sessionDetail.events.map((event, i) => (
                                                <div key={i} className="flex items-center gap-3 p-3 rounded-lg" style={{ background: 'var(--bg-tertiary)' }}>
                                                    <div className={`w-2 h-2 rounded-full ${event.type.includes('warning') ? 'bg-yellow-500' :
                                                            event.type.includes('away') || event.type.includes('hidden') ? 'bg-red-500' :
                                                                'bg-green-500'
                                                        }`} />
                                                    <Clock size={14} className="text-muted" />
                                                    <span className="text-sm text-muted">{new Date(event.timestamp).toLocaleTimeString()}</span>
                                                    <span className="font-medium">{event.type.replace(/_/g, ' ')}</span>
                                                    {event.duration && <span className="text-sm text-muted">({event.duration}s)</span>}
                                                </div>
                                            ))}
                                        </div>
                                    </div>

                                    {/* Code Submissions */}
                                    <div className="card">
                                        <h2 className="font-bold text-lg mb-4">Code Submissions</h2>
                                        {sessionDetail.answers.filter(a => a.type === 'coding').map((answer, i) => (
                                            <div key={i} className="mb-4">
                                                <div className="flex items-center justify-between mb-2">
                                                    <span className="font-medium">Question {i + 1}</span>
                                                    <span className={`badge ${answer.score === answer.max_score ? 'badge-success' : 'badge-warning'}`}>
                                                        {answer.score}/{answer.max_score} pts
                                                    </span>
                                                </div>
                                                <pre className="p-4 rounded-lg text-sm overflow-auto" style={{ background: 'var(--bg-secondary)', maxHeight: '200px' }}>
                                                    {answer.code || 'No submission'}
                                                </pre>
                                            </div>
                                        ))}
                                    </div>
                                </div>

                                {/* Sidebar */}
                                <div className="space-y-6">
                                    {/* Agent Decisions */}
                                    <div className="card">
                                        <h2 className="font-bold text-lg mb-4">AI Agent Decisions</h2>
                                        <div className="space-y-3">
                                            {sessionDetail.audit_logs.map((log, i) => (
                                                <div key={i} className="p-3 rounded-lg" style={{ background: 'var(--bg-tertiary)' }}>
                                                    <div className="flex items-center justify-between mb-1">
                                                        <span className="text-sm font-medium">{log.agent}</span>
                                                        <span className="text-xs text-muted">{Math.round(log.confidence * 100)}%</span>
                                                    </div>
                                                    <p className="text-sm text-muted">{log.reason}</p>
                                                </div>
                                            ))}
                                        </div>
                                    </div>

                                    {/* Review Actions */}
                                    <div className="card">
                                        <h2 className="font-bold text-lg mb-4">Review Decision</h2>
                                        <textarea
                                            value={reviewNotes}
                                            onChange={(e) => setReviewNotes(e.target.value)}
                                            placeholder="Add review notes..."
                                            className="input mb-4"
                                            rows={4}
                                        />
                                        <div className="space-y-3">
                                            <button onClick={() => submitReview('approve')} disabled={submitting} className="btn btn-success w-full">
                                                <CheckCircle size={18} />
                                                Approve
                                            </button>
                                            <button onClick={() => submitReview('manual_interview')} disabled={submitting} className="btn btn-secondary w-full">
                                                <MessageSquare size={18} />
                                                Request Interview
                                            </button>
                                            <button onClick={() => submitReview('reject')} disabled={submitting} className="btn btn-danger w-full">
                                                <XCircle size={18} />
                                                Reject
                                            </button>
                                        </div>
                                        <button onClick={() => sendToATS(selectedSession)} className="btn btn-secondary w-full mt-4">
                                            Send to ATS
                                        </button>
                                    </div>
                                </div>
                            </div>
                        )}
                    </>
                )}
            </main>
        </div>
    );
}
