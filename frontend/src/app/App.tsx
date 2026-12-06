import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider } from './AuthProvider';
import { useAuth } from '../api/authContext';
import { I18nProvider } from '../i18n/I18n';
import { AppShell } from './AppShell';
import { RouteErrorBoundary } from './RouteErrorBoundary';
import { Loading } from '../components/States';
import Login from '../features/auth/LoginPage';
import Dashboard from '../features/dashboard/DashboardPage';
import Records from '../features/records/RecordsPage';
import Timetable from '../features/timetable/TimetablePage';
import Gpa from '../features/gpa/GpaPage';
import Graduation from '../features/graduation/GraduationPage';
import Assistant from '../features/assistant/AssistantPage';
import { PlanDetail, PlansList } from '../features/planner/PlannerPage';
import Profile from '../features/profile/ProfilePage';
import Admin from '../features/admin/AdminPage';

function Routed() {
  const { auth } = useAuth();
  if (auth.status === 'checking') return <Loading />;
  if (auth.status === 'anon') return <Login />;
  const isAdmin = auth.session.user.role === 'admin';
  return (
    <Routes>
      <Route element={<AppShell />}>
        {isAdmin ? (
          <>
            <Route path="/admin" element={<RouteErrorBoundary><Admin /></RouteErrorBoundary>} />
            <Route path="*" element={<Navigate to="/admin" replace />} />
          </>
        ) : (
          <>
            <Route index element={<RouteErrorBoundary><Dashboard /></RouteErrorBoundary>} />
            <Route path="/records" element={<RouteErrorBoundary><Records /></RouteErrorBoundary>} />
            <Route path="/timetable" element={<RouteErrorBoundary><Timetable /></RouteErrorBoundary>} />
            <Route path="/gpa" element={<RouteErrorBoundary><Gpa /></RouteErrorBoundary>} />
            <Route path="/graduation" element={<RouteErrorBoundary><Graduation /></RouteErrorBoundary>} />
            <Route path="/assistant" element={<RouteErrorBoundary><Assistant /></RouteErrorBoundary>} />
            <Route path="/plans" element={<RouteErrorBoundary><PlansList /></RouteErrorBoundary>} />
            <Route path="/plans/:planId" element={<RouteErrorBoundary><PlanDetail /></RouteErrorBoundary>} />
            <Route path="/profile" element={<RouteErrorBoundary><Profile /></RouteErrorBoundary>} />
            {import.meta.env.DEV && import.meta.env.VITE_MOCK_MODE === 'true' && <Route path="/admin" element={<RouteErrorBoundary><Admin /></RouteErrorBoundary>} />}
            <Route path="*" element={<Navigate to="/" replace />} />
          </>
        )}
      </Route>
    </Routes>
  );
}

export default function App() {
  return <I18nProvider><AuthProvider><BrowserRouter><Routed /></BrowserRouter></AuthProvider></I18nProvider>;
}
