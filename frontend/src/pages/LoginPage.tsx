import React, { useState } from 'react';
import { useAuth, DEMO_CREDENTIALS, DOCTOR_ACCOUNTS } from '../context/AuthContext';
import { UserRole } from '../types';
import {
  Sparkles, Shield, ArrowRight, Lock, User, Phone, Stethoscope,
  ChevronDown, ChevronUp, HeartPulse
} from 'lucide-react';

export const LoginPage: React.FC = () => {
  const { login, register } = useAuth();
  const [tab, setTab] = useState<'login' | 'register'>('login');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showDoctors, setShowDoctors] = useState(false);

  // Login form state
  const [username, setUsername] = useState('patient1');
  const [password, setPassword] = useState('patient123');

  // Register form state
  const [regName, setRegName] = useState('');
  const [regUsername, setRegUsername] = useState('');
  const [regPassword, setRegPassword] = useState('');
  const [regPhone, setRegPhone] = useState('');
  const [regGender, setRegGender] = useState('Male');
  const [regLang, setRegLang] = useState('te');

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!username || !password) { setError('Please enter username and password'); return; }
    setError(null);
    setLoading(true);
    const res = await login(username, password);
    setLoading(false);
    if (!res.success) setError(res.error || 'Login failed');
  };

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!regName || !regUsername || !regPassword) {
      setError('Full name, username, and password are required'); return;
    }
    setError(null);
    setLoading(true);
    const res = await register({
      full_name: regName.trim(),
      username: regUsername.trim(),
      password: regPassword.trim(),
      phone: regPhone.trim() || undefined,
      gender: regGender,
      preferred_language: regLang,
    });
    setLoading(false);
    if (!res.success) setError(res.error || 'Registration failed');
  };

  const quickFill = (u: string, p: string) => {
    setUsername(u);
    setPassword(p);
    setError(null);
    setShowDoctors(false);
  };

  const selectDemoAccount = (roleKey: UserRole) => {
    const cred = DEMO_CREDENTIALS[roleKey];
    quickFill(cred.u, cred.p);
  };

  return (
    <div className="min-h-[92vh] flex items-center justify-center p-4 sm:p-6">
      <div className="w-full max-w-5xl grid md:grid-cols-5 gap-8 items-start">

        {/* Left Hero Panel */}
        <div className="md:col-span-2 space-y-5 text-center md:text-left">
          <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-brand-primary/10 border border-brand-primary/30 text-brand-sky text-xs font-bold">
            <Sparkles className="w-3.5 h-3.5" />
            <span>AI-Driven Kiosk &amp; Hospital EMR</span>
          </div>

          <div className="flex items-center gap-3">
            <div className="w-12 h-12 rounded-2xl bg-gradient-to-tr from-brand-primary to-brand-teal flex items-center justify-center shadow-lg shadow-sky-500/20 shrink-0">
              <HeartPulse className="w-7 h-7 text-white" />
            </div>
            <div>
              <h1 className="text-3xl sm:text-4xl font-extrabold text-white tracking-tight">MediKiosk</h1>
              <p className="text-slate-400 text-xs mt-0.5">SIH-2026 | Smart Hospital OPD Suite</p>
            </div>
          </div>

          <p className="text-slate-400 text-sm leading-relaxed">
            Multilingual AI case-taking, smart triage, prescription dictation, Ayurveda OPD, and real-time doctor queue.
          </p>

          {/* Role Quick Access */}
          <div className="glass-card p-4 rounded-2xl border border-slate-700/60 text-left space-y-3">
            <div className="text-xs font-bold uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
              <Shield className="w-3.5 h-3.5 text-brand-teal" />
              <span>Quick Demo Access</span>
            </div>
            <div className="grid grid-cols-2 gap-2">
              {(['PATIENT', 'PHARMACIST', 'STAFF'] as UserRole[]).map((r) => (
                <button
                  key={r}
                  type="button"
                  onClick={() => selectDemoAccount(r)}
                  className="px-2.5 py-2 rounded-xl text-xs font-semibold bg-dark-700 hover:bg-brand-primary/20 hover:border-brand-primary/40 border border-slate-700 text-slate-200 transition-all text-left flex items-center justify-between"
                >
                  <span>{r.charAt(0) + r.slice(1).toLowerCase()}</span>
                  <ArrowRight className="w-3 h-3 text-slate-500" />
                </button>
              ))}
              <button
                type="button"
                onClick={() => selectDemoAccount('DOCTOR')}
                className="px-2.5 py-2 rounded-xl text-xs font-semibold bg-dark-700 hover:bg-emerald-500/20 hover:border-emerald-500/40 border border-slate-700 text-slate-200 transition-all text-left flex items-center justify-between"
              >
                <span>Doctor (Gen. Med)</span>
                <ArrowRight className="w-3 h-3 text-slate-500" />
              </button>
            </div>

            {/* Expandable Doctor Panel */}
            <div>
              <button
                type="button"
                onClick={() => setShowDoctors(!showDoctors)}
                className="w-full flex items-center justify-between text-xs font-bold text-brand-sky hover:text-sky-300 transition-all py-1"
              >
                <span className="flex items-center gap-1.5">
                  <Stethoscope className="w-3.5 h-3.5" />
                  All Hospital Doctors ({DOCTOR_ACCOUNTS.length})
                </span>
                {showDoctors ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
              </button>

              {showDoctors && (
                <div className="mt-2 space-y-1.5 max-h-60 overflow-y-auto pr-1">
                  {DOCTOR_ACCOUNTS.map((doc) => (
                    <button
                      key={doc.u}
                      type="button"
                      onClick={() => quickFill(doc.u, doc.p)}
                      className={`w-full px-3 py-2 rounded-xl text-left border transition-all hover:scale-[1.01] ${doc.color}`}
                    >
                      <div className="font-bold text-xs">{doc.name}</div>
                      <div className="text-[10px] opacity-70 flex items-center gap-2 mt-0.5">
                        <span>{doc.dept}</span>
                        <span>·</span>
                        <span>{doc.room}</span>
                        <span>·</span>
                        <span className="font-mono">{doc.u}</span>
                      </div>
                    </button>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Right Auth Card */}
        <div className="md:col-span-3 glass-card p-6 sm:p-8 rounded-3xl border border-slate-700/80 shadow-2xl relative overflow-hidden">
          {/* Decorative glow */}
          <div className="absolute -top-20 -right-20 w-52 h-52 bg-brand-primary/10 rounded-full blur-3xl pointer-events-none" />

          <div className="flex border-b border-slate-700/80 mb-6 gap-5">
            <button
              onClick={() => { setTab('login'); setError(null); }}
              className={`pb-3 font-bold text-sm sm:text-base transition-all relative ${
                tab === 'login' ? 'text-brand-sky border-b-2 border-brand-sky' : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              Sign In
            </button>
            <button
              onClick={() => { setTab('register'); setError(null); }}
              className={`pb-3 font-bold text-sm sm:text-base transition-all relative ${
                tab === 'register' ? 'text-brand-sky border-b-2 border-brand-sky' : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              Register Patient
            </button>
          </div>

          {error && (
            <div className="mb-4 p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-400 text-xs font-medium">
              {error}
            </div>
          )}

          {tab === 'login' ? (
            <form onSubmit={handleLogin} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1.5">
                  Username, Patient ID, or Doctor ID
                </label>
                <div className="relative">
                  <User className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
                  <input
                    type="text"
                    value={username}
                    onChange={(e) => setUsername(e.target.value)}
                    placeholder="e.g. patient1, dr_anil, DOC101, PAT-000001"
                    className="w-full pl-10 pr-4 py-2.5 rounded-xl bg-dark-700/90 border border-slate-700 text-white placeholder-slate-500 text-sm focus:outline-none focus:border-brand-primary transition-all"
                    required
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1.5">Password</label>
                <div className="relative">
                  <Lock className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
                  <input
                    type="password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="••••••••"
                    className="w-full pl-10 pr-4 py-2.5 rounded-xl bg-dark-700/90 border border-slate-700 text-white placeholder-slate-500 text-sm focus:outline-none focus:border-brand-primary transition-all"
                    required
                  />
                </div>
              </div>

              {/* Current selection preview */}
              {username && (
                <div className="flex items-center gap-2 px-3 py-2 rounded-xl bg-brand-primary/10 border border-brand-primary/20 text-xs text-brand-sky font-medium">
                  <User className="w-3.5 h-3.5 shrink-0" />
                  <span>Signing in as: <strong className="font-mono">{username}</strong></span>
                </div>
              )}

              <button
                type="submit"
                disabled={loading}
                className="w-full mt-2 py-3 rounded-xl font-bold text-white bg-gradient-to-r from-brand-accent to-brand-primary hover:from-teal-500 hover:to-sky-500 shadow-lg shadow-sky-500/20 active:scale-[0.99] transition-all flex items-center justify-center gap-2"
              >
                {loading ? (
                  <span className="inline-block w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                ) : (
                  <>
                    <span>Sign In to Portal</span>
                    <ArrowRight className="w-4 h-4" />
                  </>
                )}
              </button>

              <p className="text-center text-[11px] text-slate-500 pt-1">
                Doctors: password is <span className="font-mono text-slate-400">doctor123</span> · Patients: <span className="font-mono text-slate-400">patient123</span>
              </p>
            </form>
          ) : (
            <form onSubmit={handleRegister} className="space-y-3.5">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Full Name *</label>
                  <input
                    type="text"
                    value={regName}
                    onChange={(e) => setRegName(e.target.value)}
                    placeholder="e.g. Sai Anand"
                    className="w-full px-3 py-2 rounded-xl bg-dark-700/90 border border-slate-700 text-white text-sm focus:outline-none focus:border-brand-primary"
                    required
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Username *</label>
                  <input
                    type="text"
                    value={regUsername}
                    onChange={(e) => setRegUsername(e.target.value)}
                    placeholder="e.g. saianand"
                    className="w-full px-3 py-2 rounded-xl bg-dark-700/90 border border-slate-700 text-white text-sm focus:outline-none focus:border-brand-primary"
                    required
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Password *</label>
                  <input
                    type="password"
                    value={regPassword}
                    onChange={(e) => setRegPassword(e.target.value)}
                    placeholder="••••••••"
                    className="w-full px-3 py-2 rounded-xl bg-dark-700/90 border border-slate-700 text-white text-sm focus:outline-none focus:border-brand-primary"
                    required
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Phone Number</label>
                  <div className="relative">
                    <Phone className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-2.5" />
                    <input
                      type="tel"
                      value={regPhone}
                      onChange={(e) => setRegPhone(e.target.value)}
                      placeholder="e.g. 9876543210"
                      className="w-full pl-9 pr-3 py-2 rounded-xl bg-dark-700/90 border border-slate-700 text-white text-sm focus:outline-none focus:border-brand-primary"
                    />
                  </div>
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Gender</label>
                  <select
                    value={regGender}
                    onChange={(e) => setRegGender(e.target.value)}
                    className="w-full px-3 py-2 rounded-xl bg-dark-700 border border-slate-700 text-white text-sm focus:outline-none focus:border-brand-primary"
                  >
                    <option value="Male">Male</option>
                    <option value="Female">Female</option>
                    <option value="Other">Other</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Preferred Language</label>
                  <select
                    value={regLang}
                    onChange={(e) => setRegLang(e.target.value)}
                    className="w-full px-3 py-2 rounded-xl bg-dark-700 border border-slate-700 text-white text-sm focus:outline-none focus:border-brand-primary"
                  >
                    <option value="te">తెలుగు (Telugu)</option>
                    <option value="en">English</option>
                    <option value="hi">हिन्दी (Hindi)</option>
                    <option value="or">ଓଡ଼ିଆ (Odia)</option>
                  </select>
                </div>
              </div>

              <button
                type="submit"
                disabled={loading}
                className="w-full mt-2 py-3 rounded-xl font-bold text-white bg-gradient-to-r from-emerald-600 to-teal-500 hover:from-emerald-500 hover:to-teal-400 shadow-lg shadow-emerald-500/20 active:scale-[0.99] transition-all flex items-center justify-center gap-2"
              >
                {loading ? (
                  <span className="inline-block w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                ) : (
                  <>
                    <span>Create Patient Account</span>
                    <ArrowRight className="w-4 h-4" />
                  </>
                )}
              </button>
            </form>
          )}
        </div>
      </div>
    </div>
  );
};
