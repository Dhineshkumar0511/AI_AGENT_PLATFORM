import { useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useExamStore } from '../stores/examStore';
import { Camera, Monitor, AlertTriangle, CheckCircle, Shield, ArrowRight } from 'lucide-react';

export default function ConsentPage() {
    const { sessionId } = useParams();
    const { startSession, examId } = useExamStore();
    const [cameraPermission, setCameraPermission] = useState(false);
    const [screenPermission, setScreenPermission] = useState(false);
    const [consentChecked, setConsentChecked] = useState(false);
    const [loading, setLoading] = useState(false);
    const navigate = useNavigate();

    const requestCameraPermission = async () => {
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
            stream.getTracks().forEach(track => track.stop());
            setCameraPermission(true);
        } catch (error) {
            alert('Camera permission denied. Please allow camera access to proceed.');
        }
    };

    const requestScreenPermission = async () => {
        try {
            const stream = await navigator.mediaDevices.getDisplayMedia({ video: true });
            stream.getTracks().forEach(track => track.stop());
            setScreenPermission(true);
        } catch (error) {
            alert('Screen sharing permission denied. Please allow screen sharing to proceed.');
        }
    };

    const handleProceed = async () => {
        if (!cameraPermission || !screenPermission || !consentChecked) return;

        setLoading(true);
        try {
            await startSession(sessionId!);
            navigate(`/exam/${sessionId}`);
        } catch (error) {
            console.error('Failed to start session:', error);
        } finally {
            setLoading(false);
        }
    };

    const allPermissionsGranted = cameraPermission && screenPermission && consentChecked;

    return (
        <div className="min-h-screen flex items-center justify-center p-6" style={{
            background: 'radial-gradient(ellipse at top, #1a1a2e 0%, #0a0a0f 50%)'
        }}>
            <div className="w-full max-w-2xl">
                <div className="text-center mb-8">
                    <div className="inline-flex items-center justify-center w-16 h-16 rounded-2xl mb-4" style={{
                        background: 'var(--accent-gradient)',
                        boxShadow: '0 8px 32px rgba(99, 102, 241, 0.4)'
                    }}>
                        <Shield size={32} className="text-white" />
                    </div>
                    <h1 className="text-2xl font-bold">Proctoring Consent</h1>
                    <p className="text-muted mt-2">Please review and grant the required permissions</p>
                </div>

                <div className="card">
                    {/* Important Notice */}
                    <div className="flex items-start gap-4 p-4 rounded-lg mb-6" style={{
                        background: 'rgba(245, 158, 11, 0.1)',
                        border: '1px solid rgba(245, 158, 11, 0.3)'
                    }}>
                        <AlertTriangle size={24} className="text-yellow-500 flex-shrink-0 mt-0.5" />
                        <div>
                            <p className="font-medium text-yellow-400">Important</p>
                            <p className="text-sm text-muted mt-1">
                                This assessment uses AI-powered proctoring to ensure integrity. Your camera and screen
                                will be monitored throughout the exam. Any suspicious activity may be flagged for review.
                            </p>
                        </div>
                    </div>

                    {/* Permissions */}
                    <div className="space-y-4 mb-6">
                        <div className="flex items-center justify-between p-4 rounded-lg" style={{ background: 'var(--bg-tertiary)' }}>
                            <div className="flex items-center gap-3">
                                <Camera size={24} className="text-indigo-400" />
                                <div>
                                    <p className="font-medium">Camera Access</p>
                                    <p className="text-sm text-muted">Required for face detection</p>
                                </div>
                            </div>
                            {cameraPermission ? (
                                <CheckCircle size={24} className="text-green-500" />
                            ) : (
                                <button onClick={requestCameraPermission} className="btn btn-secondary py-2 px-4">
                                    Grant
                                </button>
                            )}
                        </div>

                        <div className="flex items-center justify-between p-4 rounded-lg" style={{ background: 'var(--bg-tertiary)' }}>
                            <div className="flex items-center gap-3">
                                <Monitor size={24} className="text-purple-400" />
                                <div>
                                    <p className="font-medium">Screen Sharing</p>
                                    <p className="text-sm text-muted">Required for activity monitoring</p>
                                </div>
                            </div>
                            {screenPermission ? (
                                <CheckCircle size={24} className="text-green-500" />
                            ) : (
                                <button onClick={requestScreenPermission} className="btn btn-secondary py-2 px-4">
                                    Grant
                                </button>
                            )}
                        </div>
                    </div>

                    {/* Consent Checkbox */}
                    <label className="flex items-start gap-3 p-4 rounded-lg cursor-pointer" style={{ background: 'var(--bg-tertiary)' }}>
                        <input
                            type="checkbox"
                            checked={consentChecked}
                            onChange={(e) => setConsentChecked(e.target.checked)}
                            className="mt-1"
                            style={{ width: '18px', height: '18px' }}
                        />
                        <div>
                            <p className="font-medium">I consent to proctoring</p>
                            <p className="text-sm text-muted mt-1">
                                I understand that my camera feed, screen, and behavior will be monitored and recorded
                                during this assessment. I agree to follow the exam rules and maintain academic integrity.
                            </p>
                        </div>
                    </label>

                    {/* Proceed Button */}
                    <button
                        onClick={handleProceed}
                        disabled={!allPermissionsGranted || loading}
                        className="btn btn-primary w-full mt-6"
                        style={{ opacity: allPermissionsGranted ? 1 : 0.5 }}
                    >
                        {loading ? (
                            <span className="animate-pulse">Starting Exam...</span>
                        ) : (
                            <>
                                Start Exam
                                <ArrowRight size={18} />
                            </>
                        )}
                    </button>
                </div>
            </div>
        </div>
    );
}
