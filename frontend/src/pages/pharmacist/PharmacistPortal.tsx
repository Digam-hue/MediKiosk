import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiGet, apiPost } from '../../api/client';
import { MedicalDocument } from '../../types';
import { CardSkeleton } from '../../components/common/Skeleton';
import { Pill, Check, X, ShieldAlert, Sparkles, FileText } from 'lucide-react';

export const PharmacistPortal: React.FC = () => {
  const queryClient = useQueryClient();

  // 1. Fetch unverified documents / prescriptions
  const { data: unverifiedDocs, isLoading: loadingDocs, refetch } = useQuery<MedicalDocument[]>({
    queryKey: ['unverifiedDocs'],
    queryFn: () => apiGet<MedicalDocument[]>('/documents/unverified'),
    staleTime: 30 * 1000,
  });

  // Verify / Reject mutation
  const verifyDocMutation = useMutation({
    mutationFn: async ({ documentId, verified, meds }: { documentId: string; verified: boolean; meds?: any[] }) => {
      return apiPost(`/documents/${documentId}/verify`, {
        verified,
        structured_data: { medications: meds || [] },
      });
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['unverifiedDocs'] });
    },
  });

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-6 space-y-6">
      {/* Header */}
      <div className="glass-card p-6 sm:p-8 rounded-3xl border border-amber-500/30 bg-gradient-to-r from-amber-950/30 via-dark-800 to-teal-950/20 shadow-xl">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <span className="text-xs font-bold uppercase tracking-widest text-amber-400">
              Pharmacist Dispensation Console
            </span>
            <h1 className="text-2xl sm:text-3xl font-extrabold text-white">
              Prescription Verification Queue
            </h1>
            <p className="text-xs text-slate-400 mt-1">
              Verify AI-extracted prescriptions and OCR handwritten medication lists before dispensation.
            </p>
          </div>
          <div className="px-4 py-2 rounded-2xl bg-amber-500/20 text-amber-400 border border-amber-500/30 text-xs font-bold">
            {unverifiedDocs?.length || 0} Pending Verifications
          </div>
        </div>
      </div>

      {/* Queue items */}
      <div className="space-y-4">
        {loadingDocs ? (
          <CardSkeleton />
        ) : !unverifiedDocs || unverifiedDocs.length === 0 ? (
          <div className="glass-card p-12 rounded-3xl text-center space-y-2 border border-slate-700/80">
            <Sparkles className="w-8 h-8 text-brand-teal mx-auto" />
            <h3 className="text-base font-bold text-white">No Prescriptions Awaiting Verification</h3>
            <p className="text-xs text-slate-400">All outpatient prescriptions in queue have been processed.</p>
          </div>
        ) : (
          unverifiedDocs.map((doc) => {
            const meds = doc.structured_data?.medications || [];

            return (
              <div key={doc.document_id} className="glass-card p-6 rounded-3xl border border-slate-700/80 space-y-4">
                <div className="flex items-center justify-between flex-wrap gap-2">
                  <div className="flex items-center gap-3">
                    <Pill className="w-5 h-5 text-amber-400" />
                    <div>
                      <h4 className="font-bold text-white text-sm">
                        Document {doc.document_id} (Patient: {doc.patient_id})
                      </h4>
                      <p className="text-xs text-slate-400">Type: {doc.document_type}</p>
                    </div>
                  </div>
                  <span className="text-xs text-slate-400">
                    OCR Confidence: <strong>{((doc.ocr_confidence || 1) * 100).toFixed(1)}%</strong>
                  </span>
                </div>

                {/* Raw OCR Text */}
                {doc.raw_text && (
                  <div className="p-3 rounded-xl bg-dark-900/60 border border-slate-800 text-xs text-slate-300 font-mono">
                    <strong className="block text-[10px] text-slate-500 uppercase mb-1">Extracted OCR Text:</strong>
                    {doc.raw_text}
                  </div>
                )}

                {/* Action Buttons */}
                <div className="flex gap-3 pt-2">
                  <button
                    onClick={() => verifyDocMutation.mutate({ documentId: doc.document_id, verified: true, meds })}
                    disabled={verifyDocMutation.isPending}
                    className="px-5 py-2.5 rounded-xl font-bold bg-emerald-600 hover:bg-emerald-500 text-white text-xs transition-all flex items-center gap-2"
                  >
                    <Check className="w-4 h-4" />
                    <span>Confirm & Verify Dispensation</span>
                  </button>
                  <button
                    onClick={() => verifyDocMutation.mutate({ documentId: doc.document_id, verified: false })}
                    disabled={verifyDocMutation.isPending}
                    className="px-5 py-2.5 rounded-xl font-bold bg-rose-600/20 hover:bg-rose-600/30 text-rose-400 border border-rose-500/40 text-xs transition-all flex items-center gap-2"
                  >
                    <X className="w-4 h-4" />
                    <span>Reject</span>
                  </button>
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
};
