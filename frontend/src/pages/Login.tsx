import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuthStore } from '../stores/authStore';
import { Shield, Mail, Lock, User, ArrowRight, AlertCircle } from 'lucide-react';

export default function Login() {
    const [isLogin, setIsLogin] = useState(true);
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const [fullName, setFullName] = useState('');
    const [role, setRole] = useState('candidate');
    const { login, register, isLoading, error, clearError } = useAuthStore();
    const navigate = useNavigate();

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        try {
            if (isLogin) {
                await login(email, password);
            } else {
                await register(email, password, fullName, role);
            }
            navigate('/dashboard');
        } catch (err) {
            // Error is handled in store
        }
    };

    return (
        <div className="min-h-screen flex items-center justify-center p-6" style={{
            background: 'radial-gradient(ellipse at top, #1a1a2e 0%, #0a0a0f 50%)'
        }}>
            <div className="w-full max-w-md">
                {/* Logo */}
                <div className="text-center mb-8 animate-fade-in">
                    <div className="inline-flex items-center justify-center w-16 h-16 rounded-2xl mb-4" style={{
                        background: 'var(--accent-gradient)',
                        boxShadow: '0 8px 32px rgba(99, 102, 241, 0.4)'
                    }}>
                        <Shield size={32} className="text-white" />
                    </div>
                    <h1 className="text-2xl font-bold">AI Assessment Platform</h1>
                    <p className="text-muted mt-2">Secure. Intelligent. Fair.</p>
                </div>

                {/* Form Card */}
                <div className="card animate-fade-in" style={{ animationDelay: '0.1s' }}>
                    {/* Tabs */}
                    <div className="flex gap-2 mb-6 p-1 rounded-lg" style={{ background: 'var(--bg-tertiary)' }}>
                        <button
                            onClick={() => { setIsLogin(true); clearError(); }}
                            className={`flex-1 py-2 px-4 rounded-md font-medium transition-all ${isLogin ? 'bg-gradient-to-r from-indigo-500 to-purple-500 text-white' : 'text-muted'
                                }`}
                        >
                            Sign In
                        </button>
                        <button
                            onClick={() => { setIsLogin(false); clearError(); }}
                            className={`flex-1 py-2 px-4 rounded-md font-medium transition-all ${!isLogin ? 'bg-gradient-to-r from-indigo-500 to-purple-500 text-white' : 'text-muted'
                                }`}
                        >
                            Sign Up
                        </button>
                    </div>

                    {/* Error Alert */}
                    {error && (
                        <div className="flex items-center gap-3 p-4 mb-6 rounded-lg" style={{
                            background: 'rgba(239, 68, 68, 0.1)',
                            border: '1px solid rgba(239, 68, 68, 0.3)'
                        }}>
                            <AlertCircle size={20} className="text-red-500" />
                            <span className="text-red-400 text-sm">{error}</span>
                        </div>
                    )}

                    <form onSubmit={handleSubmit}>
                        {!isLogin && (
                            <div className="mb-4">
                                <label className="label">Full Name</label>
                                <div className="relative">
                                    <User size={18} className="absolute left-4 top-1/2 -translate-y-1/2 text-muted" />
                                    <input
                                        type="text"
                                        value={fullName}
                                        onChange={(e) => setFullName(e.target.value)}
                                        className="input"
                                        style={{ paddingLeft: '44px' }}
                                        placeholder="John Doe"
                                        required={!isLogin}
                                    />
                                </div>
                            </div>
                        )}

                        <div className="mb-4">
                            <label className="label">Email</label>
                            <div className="relative">
                                <Mail size={18} className="absolute left-4 top-1/2 -translate-y-1/2 text-muted" />
                                <input
                                    type="email"
                                    value={email}
                                    onChange={(e) => setEmail(e.target.value)}
                                    className="input"
                                    style={{ paddingLeft: '44px' }}
                                    placeholder="you@example.com"
                                    required
                                />
                            </div>
                        </div>

                        <div className="mb-4">
                            <label className="label">Password</label>
                            <div className="relative">
                                <Lock size={18} className="absolute left-4 top-1/2 -translate-y-1/2 text-muted" />
                                <input
                                    type="password"
                                    value={password}
                                    onChange={(e) => setPassword(e.target.value)}
                                    className="input"
                                    style={{ paddingLeft: '44px' }}
                                    placeholder="••••••••"
                                    required
                                />
                            </div>
                        </div>

                        {!isLogin && (
                            <div className="mb-6">
                                <label className="label">Role</label>
                                <select
                                    value={role}
                                    onChange={(e) => setRole(e.target.value)}
                                    className="input"
                                >
                                    <option value="candidate">Candidate</option>
                                    <option value="reviewer">Reviewer</option>
                                </select>
                            </div>
                        )}

                        <button
                            type="submit"
                            disabled={isLoading}
                            className="btn btn-primary w-full"
                            style={{ marginTop: '8px' }}
                        >
                            {isLoading ? (
                                <span className="animate-pulse">Processing...</span>
                            ) : (
                                <>
                                    {isLogin ? 'Sign In' : 'Create Account'}
                                    <ArrowRight size={18} />
                                </>
                            )}
                        </button>
                    </form>
                </div>

                <p className="text-center text-muted text-sm mt-6">
                    By continuing, you agree to our Terms of Service and Privacy Policy.
                </p>
            </div>
        </div>
    );
}
