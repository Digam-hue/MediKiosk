import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiGet, apiPost } from '../../api/client';
import { DoctorQueueItem } from '../../types';
import { CardSkeleton } from '../../components/common/Skeleton';
import { ShieldAlert, CheckCircle2, Users, RefreshCw, Clock, UserPlus, Sparkles, Check } from 'lucide-react';

export const StaffPortal: React.FC = () => {
  const queryClient = useQueryClient();

  // New Patient Registration State
  const [showRegModal, setShowRegModal] = useState(false);
  const [regName, setRegName] = useState('');
  const [regUsername, setRegUsername] = useState('');
  const [regPassword, setRegPassword] = useState('patient123');
  const [regPhone, setRegPhone] = useState('');
  const [regGender, setRegGender] = useState('Male');
  const [regLang, setRegLang] = useState('English');
  const [registeredPid, setRegisteredPid] = useState<string | null>(null);

  // 1. Fetch Outpatient Triage Queue
  const { data: queue, isLoading: loadingQueue, refetch } = useQuery<DoctorQueueItem[]>({
    queryKey: ['staffQueue'],
    queryFn: () => apiGet<DoctorQueueItem[]>('/doctor/queue'),
    staleTime: 20 * 1000,
  });

  // Complete / Clear Visit Mutation (Optimistic Update)
  const completeVisitMutation = useMutation({
    mutationFn: async (visitId: string) => {
      return apiPost(`/visits/${visitId}/complete`);
    },
    onMutate: async (visitId) => {
      await queryClient.cancelQueries({ queryKey: ['staffQueue'] });
      const prev = queryClient.getQueryData<DoctorQueueItem[]>(['staffQueue']);
      if (prev) {
        queryClient.setQueryData<DoctorQueueItem[]>(
          ['staffQueue'],
          prev.filter((item) => item.visit_id !== visitId)
        );
      }
      return { prev };
    },
    onError: (err, visitId, context) => {
      if (context?.prev) {
        queryClient.setQueryData(['staffQueue'], context.prev);
      }
    },
    onSettled: () => {
      queryClient.invalidateQueries({ queryKey: ['staffQueue'] });
      queryClient.invalidateQueries({ queryKey: ['doctorQueue'] });
    },
  });

  // Register Patient Mutation
  const registerPatientMutation = useMutation({
    mutationFn: async () => {
      return apiPost<any>('/patients/register', {
        full_name: regName.trim(),
        username: regUsername.trim(),
        password: regPassword.trim(),
        phone: regPhone.trim() || null,
        gender: regGender,
        preferred_language: regLang,
      });
    },
    onSuccess: (data) => {
      setRegisteredPid(data.patient_id);
      queryClient.invalidateQueries({ queryKey: ['staffQueue'] });
      setRegName('');
      setRegUsername('');
      setRegPhone('');
    },
  });

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-6 space-y-6">
      {/* Hero Banner */}
      <div className="glass-card p-6 sm:p-8 rounded-3xl border border-indigo-500/30 bg-gradient-to-r from-indigo-950/30 via-dark-800 to-sky-950/20 shadow-xl">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <span className="text-xs font-bold uppercase tracking-widest text-indigo-400">
              Hospital Staff & Triage Management
            </span>
            <h1 className="text-2xl sm:text-3xl font-extrabold text-white">
              Live Outpatient Triage & Registration Queue
            </h1>
            <p className="text-xs text-slate-400 mt-1">
              Monitor active clinical queues, patient triage priorities, and register walk-in patients.
            </p>
          </div>
          <div className="flex items-center gap-3">
            <button
              onClick={() => setShowRegModal(!showRegModal)}
              className="px-4 py-2.5 rounded-2xl bg-brand-primary hover:bg-sky-400 text-white text-xs font-bold flex items-center gap-2 transition-all shadow-lg shadow-sky-500/20"
            >
              <UserPlus className="w-4 h-4" />
              <span>Register New Patient</span>
            </button>
            <button
              onClick={() => refetch()}
              className="px-4 py-2.5 rounded-2xl bg-dark-700 hover:bg-dark-600 border border-slate-700 text-slate-200 text-xs font-bold flex items-center gap-2"
            >
              <RefreshCw className="w-4 h-4" />
              <span>Refresh</span>
            </button>
          </div>
        </div>
      </div>

      {/* New Patient Registration Panel */}
      {showRegModal && (
        <div className="glass-card p-6 sm:p-8 rounded-3xl border border-brand-primary/40 bg-dark-800/90 space-y-6 animate-fadeIn">
          <div className="flex items-center justify-between">
            <h3 className="font-bold text-white text-base flex items-center gap-2">
              <UserPlus className="w-5 h-5 text-brand-sky" />
              <span>Register Walk-in Patient (Auto Patient ID Generator)</span>
            </h3>
            <button
              onClick={() => setShowRegModal(false)}
              className="text-xs text-slate-400 hover:text-slate-200"
            >
              ✕ Close
            </button>
          </div>

          <div className="grid sm:grid-cols-2 md:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-1">Full Name *</label>
              <input
                type="text"
                placeholder="e.g. Ramesh Reddy"
                value={regName}
                onChange={(e) => setRegName(e.target.value)}
                className="w-full px-3 py-2 rounded-xl bg-dark-700 border border-slate-700 text-white text-xs"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-1">Username *</label>
              <input
                type="text"
                placeholder="e.g. rameshreddy"
                value={regUsername}
                onChange={(e) => setRegUsername(e.target.value)}
                className="w-full px-3 py-2 rounded-xl bg-dark-700 border border-slate-700 text-white text-xs"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-1">Password</label>
              <input
                type="password"
                value={regPassword}
                onChange={(e) => setRegPassword(e.target.value)}
                className="w-full px-3 py-2 rounded-xl bg-dark-700 border border-slate-700 text-white text-xs"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-1">Phone Number</label>
              <input
                type="text"
                placeholder="e.g. 9876543210"
                value={regPhone}
                onChange={(e) => setRegPhone(e.target.value)}
                className="w-full px-3 py-2 rounded-xl bg-dark-700 border border-slate-700 text-white text-xs"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-1">Gender</label>
              <select
                value={regGender}
                onChange={(e) => setRegGender(e.target.value)}
                className="w-full px-3 py-2 rounded-xl bg-dark-700 border border-slate-700 text-white text-xs"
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
                className="w-full px-3 py-2 rounded-xl bg-dark-700 border border-slate-700 text-white text-xs"
              >
                <option value="English">English</option>
                <option value="Telugu">Telugu / తెలుగు</option>
                <option value="Hindi">Hindi / हिन्दी</option>
                <option value="Odia">Odia / ଓଡ଼ିଆ</option>
              </select>
            </div>
          </div>

          <div className="flex items-center justify-between flex-wrap gap-4 pt-2">
            <button
              onClick={() => registerPatientMutation.mutate()}
              disabled={registerPatientMutation.isPending || !regName.trim() || !regUsername.trim()}
              className="px-6 py-2.5 rounded-xl font-bold bg-brand-teal hover:bg-teal-400 text-white text-xs transition-all disabled:opacity-50 flex items-center gap-2"
            >
              <Sparkles className="w-4 h-4" />
              <span>Register Patient</span>
            </button>

            {registeredPid && (
              <div className="px-4 py-2 rounded-xl bg-emerald-500/20 border border-emerald-500/40 text-emerald-400 text-xs font-bold flex items-center gap-2">
                <Check className="w-4 h-4" />
                <span>Patient registered! Assigned ID: <strong>{registeredPid}</strong></span>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Queue items */}
      <div className="space-y-4">
        {loadingQueue ? (
          <CardSkeleton />
        ) : !queue || queue.length === 0 ? (
          <div className="glass-card p-12 rounded-3xl text-center space-y-2 border border-slate-700/80">
            <CheckCircle2 className="w-8 h-8 text-emerald-400 mx-auto" />
            <h3 className="text-base font-bold text-white">Queue Clear</h3>
            <p className="text-xs text-slate-400">No active outpatient cases waiting in queue.</p>
          </div>
        ) : (
          queue.map((item) => {
            const isRed = item.priority === 'RED' || item.priority === 'HIGH' || item.priority === 'EMERGENCY';

            return (
              <div
                key={item.visit_id}
                className="glass-card p-6 rounded-3xl border border-slate-700/80 hover:border-brand-primary/40 transition-all flex flex-wrap items-center justify-between gap-4"
              >
                <div className="flex items-center gap-4">
                  <div
                    className={`w-12 h-12 rounded-2xl flex items-center justify-center ${
                      isRed ? 'bg-rose-500/20 text-rose-400 animate-pulse' : 'bg-dark-700 text-brand-sky'
                    }`}
                  >
                    {isRed ? <ShieldAlert className="w-6 h-6" /> : <Users className="w-6 h-6" />}
                  </div>
                  <div>
                    <div className="flex items-center gap-2.5">
                      <span className="font-bold text-white text-base">
                        Patient {item.patient_id}
                      </span>
                      <span
                        className={`px-2.5 py-0.5 rounded-full text-[10px] font-extrabold ${
                          isRed
                            ? 'bg-rose-500/20 text-rose-400 border border-rose-500/40'
                            : 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/40'
                        }`}
                      >
                        {item.priority} PRIORITY
                      </span>
                    </div>
                    <div className="text-xs text-slate-400 flex items-center gap-3 mt-1">
                      <span>Visit ID: <strong className="font-mono text-slate-200">{item.visit_id}</strong></span>
                      <span>•</span>
                      <span>Department: <strong className="text-slate-200">{item.department || 'General Medicine'}</strong></span>
                      <span>•</span>
                      <span>Status: <strong className="text-slate-200">{item.status}</strong></span>
                    </div>
                  </div>
                </div>

                {/* Actions */}
                <button
                  onClick={() => completeVisitMutation.mutate(item.visit_id)}
                  disabled={completeVisitMutation.isPending}
                  className="px-5 py-2.5 rounded-xl font-bold bg-dark-700 hover:bg-emerald-600/20 hover:text-emerald-300 hover:border-emerald-500/40 border border-slate-700 text-slate-300 text-xs transition-all flex items-center gap-2"
                >
                  <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                  <span>Complete / Discharge</span>
                </button>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
};
