import React, { createContext, useContext, useState, useEffect } from 'react';
import { UserRole, UserSession } from '../types';
import { apiPost } from '../api/client';

interface AuthContextType {
  user: UserSession | null;
  role: UserRole | null;
  token: string | null;
  isAuthenticated: boolean;
  login: (username: string, password: string) => Promise<{ success: boolean; error?: string }>;
  register: (patientData: any) => Promise<{ success: boolean; error?: string; patient_id?: string }>;
  quickSwitchRole: (targetRole: UserRole) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const DEMO_CREDENTIALS: Record<UserRole, { u: string; p: string; label: string }> = {
  PATIENT: { u: 'patient1', p: 'patient123', label: 'Patient (patient1)' },
  DOCTOR: { u: 'dr_suresh', p: 'doctor123', label: 'General Medicine (dr_suresh)' },
  PHARMACIST: { u: 'pharm1', p: 'pharm123', label: 'Pharmacist (pharm1)' },
  STAFF: { u: 'staff1', p: 'staff123', label: 'Staff (staff1)' },
};

export const DOCTOR_ACCOUNTS: Array<{ u: string; p: string; name: string; dept: string; room: string; color: string }> = [
  { u: 'dr_anil',   p: 'doctor123', name: 'Dr. Anil Kumar',   dept: 'Dermatology',     room: 'Room 204', color: 'text-pink-400 border-pink-500/40 bg-pink-500/10' },
  { u: 'dr_priya',  p: 'doctor123', name: 'Dr. Priya Sharma', dept: 'Orthopedics',     room: 'Room 205', color: 'text-amber-400 border-amber-500/40 bg-amber-500/10' },
  { u: 'dr_ravi',   p: 'doctor123', name: 'Dr. Ravi Teja',    dept: 'Pulmonology',     room: 'Room 206', color: 'text-blue-400 border-blue-500/40 bg-blue-500/10' },
  { u: 'dr_meena',  p: 'doctor123', name: 'Dr. Meena Reddy',  dept: 'Dentistry',       room: 'Room 207', color: 'text-purple-400 border-purple-500/40 bg-purple-500/10' },
  { u: 'dr_arjun',  p: 'doctor123', name: 'Dr. Arjun Rao',    dept: 'Cardiology',      room: 'Room 208', color: 'text-red-400 border-red-500/40 bg-red-500/10' },
  { u: 'dr_kavya',  p: 'doctor123', name: 'Dr. Kavya Singh',  dept: 'ENT',             room: 'Room 209', color: 'text-cyan-400 border-cyan-500/40 bg-cyan-500/10' },
  { u: 'dr_suresh', p: 'doctor123', name: 'Dr. Suresh Babu',  dept: 'General Medicine',room: 'Room 201', color: 'text-emerald-400 border-emerald-500/40 bg-emerald-500/10' },
  { u: 'dr_rajesh', p: 'doctor123', name: 'Dr. Rajesh Vaidya',dept: 'Ayurvedic OPD',   room: 'Room 108', color: 'text-green-400 border-green-500/40 bg-green-500/10' },
  { u: 'doctor1',   p: 'doctor123', name: 'Dr. A. Sharma',    dept: 'Cardiology',      room: 'Room 101', color: 'text-orange-400 border-orange-500/40 bg-orange-500/10' },
];

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<UserSession | null>(() => {
    const saved = localStorage.getItem('medikiosk_user');
    return saved ? JSON.parse(saved) : null;
  });
  const [token, setToken] = useState<string | null>(() => localStorage.getItem('medikiosk_token'));

  useEffect(() => {
    if (user && token) {
      localStorage.setItem('medikiosk_user', JSON.stringify(user));
      localStorage.setItem('medikiosk_token', token);
    } else {
      localStorage.removeItem('medikiosk_user');
      localStorage.removeItem('medikiosk_token');
    }
  }, [user, token]);

  const login = async (username: string, password: string) => {
    try {
      const res = await apiPost<UserSession>('/auth/login', {
        username: username.trim(),
        password: password.trim(),
      });
      if (res && res.access_token) {
        setUser(res);
        setToken(res.access_token);
        return { success: true };
      }
      return { success: false, error: 'Invalid response from server' };
    } catch (err: any) {
      const msg = err.response?.data?.detail || err.message || 'Login failed';
      return { success: false, error: msg };
    }
  };

  const register = async (patientData: any) => {
    try {
      const res = await apiPost<any>('/patients/register', patientData);
      if (res && res.access_token) {
        setUser(res);
        setToken(res.access_token);
        return { success: true, patient_id: res.patient_id };
      }
      return { success: false, error: 'Registration failed' };
    } catch (err: any) {
      const msg = err.response?.data?.detail || err.message || 'Registration failed';
      return { success: false, error: msg };
    }
  };

  const quickSwitchRole = async (targetRole: UserRole) => {
    const cred = DEMO_CREDENTIALS[targetRole];
    if (cred) {
      await login(cred.u, cred.p);
    }
  };

  const logout = () => {
    setUser(null);
    setToken(null);
    localStorage.removeItem('medikiosk_user');
    localStorage.removeItem('medikiosk_token');
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        role: user?.role || null,
        token,
        isAuthenticated: !!token,
        login,
        register,
        quickSwitchRole,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};
