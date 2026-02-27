import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { useAuthStore } from './stores/authStore';
import Login from './pages/Login';
import Dashboard from './pages/Dashboard';
import ExamSession from './pages/ExamSession';
import ReviewerDashboard from './pages/ReviewerDashboard';
import ConsentPage from './pages/ConsentPage';

function PrivateRoute({ children, roles }: { children: React.ReactNode; roles?: string[] }) {
    const { user, token } = useAuthStore();

    if (!token) {
        return <Navigate to="/login" />;
    }

    if (roles && user && !roles.includes(user.role)) {
        return <Navigate to="/dashboard" />;
    }

    return <>{children}</>;
}

function App() {
    return (
        <BrowserRouter>
            <Routes>
                <Route path="/login" element={<Login />} />
                <Route path="/dashboard" element={
                    <PrivateRoute>
                        <Dashboard />
                    </PrivateRoute>
                } />
                <Route path="/consent/:sessionId" element={
                    <PrivateRoute>
                        <ConsentPage />
                    </PrivateRoute>
                } />
                <Route path="/exam/:sessionId" element={
                    <PrivateRoute>
                        <ExamSession />
                    </PrivateRoute>
                } />
                <Route path="/reviewer" element={
                    <PrivateRoute roles={['reviewer', 'admin']}>
                        <ReviewerDashboard />
                    </PrivateRoute>
                } />
                <Route path="/" element={<Navigate to="/dashboard" />} />
            </Routes>
        </BrowserRouter>
    );
}

export default App;
