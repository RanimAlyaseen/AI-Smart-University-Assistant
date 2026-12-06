import { NavLink, Outlet } from 'react-router-dom';
import { useAuth } from '../api/authContext';
import { useT } from '../i18n/useT';
import { DevPanel } from './DevPanel';
import { SyntheticBanner } from '../components/Notices';
import { useSyntheticSeen } from '../components/synthetic';

export function AppShell() {
  const { t, toggle } = useT();
  const { auth, logout } = useAuth();
  const session = auth.status === 'signed_in' ? auth.session : null;
  const isAdmin = session?.user.role === 'admin';
  const synthetic = useSyntheticSeen() || session?.user.is_synthetic === true;
  const studentLinks: [string, string][] = [
    ['/', t.nav_dashboard], ['/records', t.nav_records], ['/timetable', t.nav_timetable], ['/gpa', t.nav_gpa],
    ['/graduation', t.nav_graduation], ['/assistant', t.nav_assistant], ['/plans', t.nav_plans], ['/profile', t.nav_profile],
  ];
  // Admins have no access to /me/* (PR-04); students have no access to /admin/*.
  const links: [string, string][] = isAdmin ? [['/admin', t.nav_admin]] : import.meta.env.DEV && import.meta.env.VITE_MOCK_MODE === 'true' ? [...studentLinks, ['/admin', `${t.nav_admin} (dev)`]] : studentLinks;
  return (
    <div className="min-h-screen bg-bg">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:start-2 focus:top-2 focus:z-50 focus:rounded-btn focus:bg-white focus:p-1 focus:text-primary">{t.skipToContent}</a>
      {synthetic && <SyntheticBanner />}
      <header className="flex flex-wrap items-center justify-between gap-2 bg-primaryDark px-3 py-1 text-white">
        <span className="text-base font-bold">{t.appName}</span>
        <div className="flex items-center gap-2 text-sm">
          {session && <span className="opacity-80">{session.user.email}</span>}
          <button className="rounded-btn border border-white/40 px-1 py-1" onClick={toggle}>{t.language}</button>
          <button className="rounded-btn bg-white px-1 py-1 font-semibold text-primaryDark" onClick={() => void logout()}>{t.signOut}</button>
        </div>
      </header>
      <div className="flex flex-col md:flex-row">
        <nav aria-label="Main" className="flex gap-1 overflow-x-auto border-line bg-white p-1 md:min-h-[calc(100vh-56px)] md:w-30 md:flex-col md:border-e">
          {links.map(([to, label]) => (
            <NavLink key={to} to={to} end={to === '/'}
              className={({ isActive }) => `whitespace-nowrap rounded-btn px-2 py-1 text-sm font-semibold ${isActive ? 'bg-soft text-primary' : 'text-muted hover:bg-bg'}`}>
              {label}
            </NavLink>
          ))}
        </nav>
        <main id="main" tabIndex={-1} className="mx-auto w-full min-w-0 max-w-[1200px] flex-1 p-3"><Outlet /></main>
      </div>
      <DevPanel />
    </div>
  );
}
