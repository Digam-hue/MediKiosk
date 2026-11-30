import React from 'react';
import { Navigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { UserRole } from '../../types';
import { ShieldAlert } from 'lucide-react';

interface RoleGuardProps {
  allowedRoles: UserRole[];
  children: React.ReactNode;
}

export const RoleGuard: React.FC<RoleGuardProps> = ({ allowedRoles, children }) => {
  const { user, role, isAuthenticated } = useAuth();

  if (!isAuthenticated || !user) {
    return <Navigate to="/login" replace />;
  }

  if (!role || !allowedRoles.includes(role)) {
    return (
      <div className="max-w-md mx-auto mt-16 p-6 rounded-2xl glass-panel border border-rose-500/40 text-center space-y-4">
        <div className="w-12 h-12 mx-auto rounded-full bg-rose-500/20 text-rose-400 flex items-center justify-center">
          <ShieldAlert className="w-6 h-6" />
        </div>
        <h2 className="text-xl font-bold text-white">403 — Unauthorized Access</h2>
        <p className="text-sm text-slate-300">
          Your account role (<span className="font-semibold text-rose-400">{role || 'UNKNOWN'}</span>) is not permitted to access this portal.
        </p>
        <button
          onClick={() => {
            const redirectMap: Record<UserRole, string> = {
              PATIENT: '/patient',
              DOCTOR: '/doctor',
              PHARMACIST: '/pharmacist',
              STAFF: '/staff',
            };
            window.location.href = role ? redirectMap[role] || '/patient' : '/patient';
          }}
          className="px-4 py-2 rounded-xl bg-brand-primary hover:bg-brand-primary/80 text-white font-medium text-sm transition-all"
        >
          Return to Your Dashboard
        </button>
      </div>
    );
  }

  return <>{children}</>;
};
