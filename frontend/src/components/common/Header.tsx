import React from 'react';
import { useAuth, DEMO_CREDENTIALS } from '../../context/AuthContext';
import { UserRole } from '../../types';
import { Activity, LogOut, Shield, User, HeartPulse, RefreshCw } from 'lucide-react';

export const Header: React.FC = () => {
  const { user, role, logout, quickSwitchRole } = useAuth();

  if (!user) return null;

  const roleColors: Record<UserRole, string> = {
    PATIENT: 'bg-sky-500/20 text-sky-400 border-sky-500/40',
    DOCTOR: 'bg-emerald-500/20 text-emerald-400 border-emerald-500/40',
    PHARMACIST: 'bg-amber-500/20 text-amber-400 border-amber-500/40',
    STAFF: 'bg-indigo-500/20 text-indigo-400 border-indigo-500/40',
  };

  return (
    <header className="sticky top-0 z-50 glass-panel border-b border-slate-700/50 px-4 sm:px-8 py-3 transition-all">
      <div className="max-w-7xl mx-auto flex flex-wrap items-center justify-between gap-4">
        {/* Brand */}
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-brand-primary to-brand-teal flex items-center justify-center shadow-lg shadow-sky-500/20">
            <HeartPulse className="w-6 h-6 text-white animate-pulse" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="font-extrabold text-xl tracking-tight text-white">MediKiosk</span>
              <span className="text-[10px] uppercase font-bold tracking-widest px-2 py-0.5 rounded-full bg-brand-primary/20 text-brand-sky border border-brand-primary/30">
                Ultra-Fast SPA
              </span>
            </div>
            <p className="text-xs text-slate-400 font-medium hidden sm:block">AI-Powered Outpatient Case-Taking & Diagnostics</p>
          </div>
        </div>

        {/* User Badge & Logout */}
        <div className="flex items-center gap-3">

          {/* User Badge */}
          <div className="hidden md:flex items-center gap-2 px-3 py-1.5 rounded-xl bg-dark-700/80 border border-slate-700/80 text-sm">
            <User className="w-4 h-4 text-brand-sky" />
            <span className="font-semibold text-slate-200">{user.full_name || user.username}</span>
            {user.patient_id && (
              <span className="text-xs px-1.5 py-0.5 rounded font-mono bg-dark-600 text-slate-300">
                {user.patient_id}
              </span>
            )}
            <span className={`text-[11px] font-bold px-2 py-0.5 rounded-full border ${roleColors[role || 'PATIENT']}`}>
              {role}
            </span>
          </div>

          {/* Logout */}
          <button
            onClick={logout}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-rose-500/10 hover:bg-rose-500/20 text-rose-400 border border-rose-500/30 text-xs font-semibold transition-all"
            title="Sign Out"
          >
            <LogOut className="w-4 h-4" />
            <span className="hidden sm:inline">Logout</span>
          </button>
        </div>
      </div>
    </header>
  );
};
