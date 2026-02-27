import { useEffect, useState, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useExamStore } from '../stores/examStore';
import Editor from '@monaco-editor/react';
import { Clock, ChevronLeft, ChevronRight, Send, Play, AlertTriangle, Video, CheckCircle, XCircle } from 'lucide-react';

export default function ExamSession() {
    const { sessionId } = useParams();
    const navigate = useNavigate();
    const { questions, currentQuestionIndex, setCurrentQuestion, answers, saveAnswer, submitAnswer, loadExam, submitExam, examId, runCode, status } = useExamStore();
    const [code, setCode] = useState('');
    const [selectedOption, setSelectedOption] = useState<number | null>(null);
    const [testResults, setTestResults] = useState<any>(null);
    const [isRunning, setIsRunning] = useState(false);
    const [isSubmitting, setIsSubmitting] = useState(false);
    const [timeRemaining, setTimeRemaining] = useState(3600);
    const [warning, setWarning] = useState<string | null>(null);
    const videoRef = useRef<HTMLVideoElement>(null);

    const currentQuestion = questions[currentQuestionIndex];

    useEffect(() => {
        if (examId && sessionId) {
            loadExam(examId, sessionId);
        }
        startCamera();
        return () => stopCamera();
    }, []);

    useEffect(() => {
        if (currentQuestion) {
            if (currentQuestion.question_type === 'coding') {
                setCode(answers[currentQuestion.id]?.code || currentQuestion.starter_code || '# Write your solution here\n');
                setTestResults(answers[currentQuestion.id]?.testResults || null);
            } else {
                setSelectedOption(answers[currentQuestion.id]?.selected ?? null);
            }
        }
    }, [currentQuestionIndex, currentQuestion]);

    useEffect(() => {
        const timer = setInterval(() => {
            setTimeRemaining((t) => Math.max(0, t - 1));
        }, 1000);
        return () => clearInterval(timer);
    }, []);

    // Tab visibility detection
    useEffect(() => {
        const handleVisibilityChange = () => {
            if (document.hidden) {
                setWarning('Tab switch detected! Please stay on this tab during the exam.');
                setTimeout(() => setWarning(null), 5000);
            }
        };
        document.addEventListener('visibilitychange', handleVisibilityChange);
        return () => document.removeEventListener('visibilitychange', handleVisibilityChange);
    }, []);

    const startCamera = async () => {
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ video: true });
            if (videoRef.current) {
                videoRef.current.srcObject = stream;
            }
        } catch (error) {
            console.error('Failed to start camera:', error);
        }
    };

    const stopCamera = () => {
        if (videoRef.current?.srcObject) {
            const stream = videoRef.current.srcObject as MediaStream;
            stream.getTracks().forEach(track => track.stop());
        }
    };

    const formatTime = (seconds: number) => {
        const m = Math.floor(seconds / 60);
        const s = seconds % 60;
        return `${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`;
    };

    const handleRunCode = async () => {
        if (!currentQuestion) return;
        setIsRunning(true);
        try {
            const result = await runCode(currentQuestion.id, code);
            setTestResults(result);
            saveAnswer(currentQuestion.id, { code, testResults: result });
        } catch (error) {
            console.error('Run failed:', error);
        } finally {
            setIsRunning(false);
        }
    };

    const handleSubmitAnswer = async () => {
        if (!currentQuestion) return;
        setIsSubmitting(true);
        try {
            if (currentQuestion.question_type === 'mcq') {
                await submitAnswer(currentQuestion.id, 'mcq', selectedOption?.toString());
                saveAnswer(currentQuestion.id, { selected: selectedOption });
            } else {
                const result = await submitAnswer(currentQuestion.id, 'coding', null, code);
                setTestResults(result);
                saveAnswer(currentQuestion.id, { code, testResults: result });
            }
            if (currentQuestionIndex < questions.length - 1) {
                setCurrentQuestion(currentQuestionIndex + 1);
            }
        } catch (error) {
            console.error('Submit failed:', error);
        } finally {
            setIsSubmitting(false);
        }
    };

    const handleFinalSubmit = async () => {
        if (confirm('Are you sure you want to submit your exam? This cannot be undone.')) {
            try {
                await submitExam();
                navigate('/dashboard');
            } catch (error) {
                console.error('Final submit failed:', error);
            }
        }
    };

    if (!currentQuestion) {
        return <div className="min-h-screen flex items-center justify-center">Loading...</div>;
    }

    return (
        <div className="min-h-screen flex flex-col" style={{ background: 'var(--bg-primary)' }}>
            {/* Warning Banner */}
            {warning && (
                <div className="fixed top-0 left-0 right-0 z-50 p-4 flex items-center justify-center gap-3" style={{
                    background: 'rgba(239, 68, 68, 0.9)',
                    backdropFilter: 'blur(10px)'
                }}>
                    <AlertTriangle size={20} />
                    <span className="font-medium">{warning}</span>
                </div>
            )}

            {/* Header */}
            <header className="glass sticky top-0 z-40 px-6 py-3 flex items-center justify-between">
                <div className="flex items-center gap-6">
                    <span className="font-bold">Question {currentQuestionIndex + 1} of {questions.length}</span>
                    <div className="flex gap-2">
                        {questions.map((_, i) => (
                            <button
                                key={i}
                                onClick={() => setCurrentQuestion(i)}
                                className={`w-8 h-8 rounded-lg text-sm font-medium transition-all ${i === currentQuestionIndex
                                        ? 'bg-indigo-500 text-white'
                                        : answers[questions[i]?.id]
                                            ? 'bg-green-500/20 text-green-400 border border-green-500/30'
                                            : 'bg-white/5 text-muted'
                                    }`}
                            >
                                {i + 1}
                            </button>
                        ))}
                    </div>
                </div>

                <div className="flex items-center gap-6">
                    {/* Timer */}
                    <div className={`flex items-center gap-2 px-4 py-2 rounded-lg ${timeRemaining < 300 ? 'bg-red-500/20 text-red-400' : 'bg-white/5'}`}>
                        <Clock size={18} />
                        <span className="font-mono font-bold">{formatTime(timeRemaining)}</span>
                    </div>

                    {/* Camera Preview */}
                    <div className="relative">
                        <video
                            ref={videoRef}
                            autoPlay
                            muted
                            playsInline
                            className="w-24 h-18 rounded-lg object-cover"
                            style={{ transform: 'scaleX(-1)' }}
                        />
                        <div className="absolute -top-1 -right-1 w-3 h-3 bg-red-500 rounded-full animate-pulse" />
                    </div>

                    <button onClick={handleFinalSubmit} className="btn btn-primary">
                        <Send size={16} />
                        Submit Exam
                    </button>
                </div>
            </header>

            {/* Main Content */}
            <main className="flex-1 flex">
                {/* Question Panel */}
                <div className="w-1/3 p-6 border-r" style={{ borderColor: 'var(--border)' }}>
                    <div className="mb-4">
                        <span className={`badge ${currentQuestion.difficulty === 'easy' ? 'badge-success' : currentQuestion.difficulty === 'medium' ? 'badge-warning' : 'badge-error'}`}>
                            {currentQuestion.difficulty}
                        </span>
                        <span className="badge badge-info ml-2">{currentQuestion.points} pts</span>
                    </div>

                    <h2 className="text-xl font-bold mb-4">{currentQuestion.title}</h2>
                    <p className="text-muted whitespace-pre-wrap">{currentQuestion.description}</p>

                    {currentQuestion.question_type === 'mcq' && currentQuestion.options && (
                        <div className="mt-6 space-y-3">
                            {currentQuestion.options.map((option, i) => (
                                <button
                                    key={i}
                                    onClick={() => setSelectedOption(i)}
                                    className={`w-full text-left p-4 rounded-lg border transition-all ${selectedOption === i
                                            ? 'border-indigo-500 bg-indigo-500/10'
                                            : 'border-white/10 hover:border-white/30'
                                        }`}
                                >
                                    <span className="font-medium mr-3">{String.fromCharCode(65 + i)}.</span>
                                    {option}
                                </button>
                            ))}
                        </div>
                    )}

                    {/* Navigation */}
                    <div className="flex gap-3 mt-8">
                        <button
                            onClick={() => setCurrentQuestion(Math.max(0, currentQuestionIndex - 1))}
                            disabled={currentQuestionIndex === 0}
                            className="btn btn-secondary flex-1"
                        >
                            <ChevronLeft size={18} />
                            Previous
                        </button>
                        <button
                            onClick={handleSubmitAnswer}
                            disabled={isSubmitting}
                            className="btn btn-primary flex-1"
                        >
                            {isSubmitting ? 'Saving...' : 'Save & Next'}
                            <ChevronRight size={18} />
                        </button>
                    </div>
                </div>

                {/* Code Editor Panel */}
                {currentQuestion.question_type === 'coding' && (
                    <div className="flex-1 flex flex-col">
                        <div className="flex-1 relative">
                            <Editor
                                height="100%"
                                defaultLanguage="python"
                                theme="vs-dark"
                                value={code}
                                onChange={(value) => setCode(value || '')}
                                options={{
                                    fontSize: 14,
                                    minimap: { enabled: false },
                                    lineNumbers: 'on',
                                    scrollBeyondLastLine: false,
                                    automaticLayout: true,
                                }}
                            />
                        </div>

                        {/* Output Panel */}
                        <div className="h-64 border-t p-4" style={{ borderColor: 'var(--border)', background: 'var(--bg-secondary)' }}>
                            <div className="flex items-center justify-between mb-3">
                                <h3 className="font-bold">Output</h3>
                                <button onClick={handleRunCode} disabled={isRunning} className="btn btn-secondary py-2 px-4">
                                    <Play size={16} />
                                    {isRunning ? 'Running...' : 'Run Code'}
                                </button>
                            </div>

                            {testResults && (
                                <div className="space-y-2 overflow-auto max-h-40">
                                    {testResults.test_results?.map((result: any, i: number) => (
                                        <div key={i} className={`p-3 rounded-lg ${result.passed ? 'bg-green-500/10' : 'bg-red-500/10'}`}>
                                            <div className="flex items-center gap-2 mb-1">
                                                {result.passed ? <CheckCircle size={16} className="text-green-400" /> : <XCircle size={16} className="text-red-400" />}
                                                <span className="font-medium">Test {i + 1}</span>
                                            </div>
                                            {!result.passed && (
                                                <div className="text-sm text-muted">
                                                    <p>Expected: {result.expected}</p>
                                                    <p>Got: {result.actual}</p>
                                                </div>
                                            )}
                                        </div>
                                    ))}
                                    {testResults.error && (
                                        <div className="p-3 rounded-lg bg-red-500/10 text-red-400">
                                            <pre className="text-sm whitespace-pre-wrap">{testResults.error}</pre>
                                        </div>
                                    )}
                                </div>
                            )}
                        </div>
                    </div>
                )}
            </main>
        </div>
    );
}
