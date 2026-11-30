import React, { useState, useRef, useEffect } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiGet, apiPost, API_BASE, extractPatientLabTrends, downloadDocumentFile, downloadPrescriptionPDF, updateClinicianAyushAssessment } from '../../api/client';
import { DoctorQueueItem, Patient, Visit, MedicalDocument, ClinicalSummary, PrescriptionItem, Prescription } from '../../types';
import { CardSkeleton, Skeleton } from '../../components/common/Skeleton';
import { FormattedMarkdown } from '../../components/common/FormattedMarkdown';
import { useAuth } from '../../context/AuthContext';
import { DOCTOR_ACCOUNTS } from '../../context/AuthContext';
import {
  Users, Stethoscope, FileText, Activity, Pill, Mic, MicOff, Check,
  AlertTriangle, Sparkles, Download, Clock, Plus, Trash2, ArrowRight,
  ShieldAlert, Search, RefreshCw, ExternalLink, Calendar, ChevronDown,
  ChevronUp, CheckCircle2, UserCheck, Layers, Globe, Volume2, RotateCcw, FileAudio, Copy,
  Save, Edit3, X, Building2, MapPin
} from 'lucide-react';

interface DashavidhaParamConfig {
  key: string;
  label: string;
  sanskrit: string;
  desc: string;
  options: string[];
}

const DASHAVIDHA_CONFIG: DashavidhaParamConfig[] = [
  {
    key: 'prakriti',
    label: 'Prakriti',
    sanskrit: 'प्रकृति',
    desc: 'Constitutional baseline / physical-mental tendencies',
    options: ['Vata', 'Pitta', 'Kapha', 'Vata-Pitta', 'Pitta-Kapha', 'Vata-Kapha', 'Sama Prakriti'],
  },
  {
    key: 'vikriti',
    label: 'Vikriti',
    sanskrit: 'विकृति',
    desc: 'Current clinical morbidity / pathological dosha imbalance',
    options: ['Vataja Vriddhi', 'Pittaja Vriddhi', 'Kaphaja Vriddhi', 'Vata-Pitta Prakopa', 'Vata-Kapha Prakopa', 'Tridoshaja'],
  },
  {
    key: 'sara',
    label: 'Sara',
    sanskrit: 'सार',
    desc: 'Dhatu tissue vitality and constitutional essence',
    options: ['Pravara (Excellent)', 'Madhyama (Moderate)', 'Avara (Poor)'],
  },
  {
    key: 'samhanana',
    label: 'Samhanana',
    sanskrit: 'संहनन',
    desc: 'Body build, bone compactness & structural integrity',
    options: ['Susamhata (Compact/Strong)', 'Madhyama (Medium)', 'Heena (Thin/Weak)'],
  },
  {
    key: 'pramana',
    label: 'Pramana',
    sanskrit: 'प्रमाण',
    desc: 'Body measurements & proportionality',
    options: ['Pramana Yukta (Proportionate)', 'Ati-Sthula (Obese)', 'Ati-Krisha (Emaciated)'],
  },
  {
    key: 'satmya',
    label: 'Satmya',
    sanskrit: 'सात्म्य',
    desc: 'Adaptability, habituation and diet tolerance',
    options: ['Sarva Rasa Satmya (High Adaptability)', 'Madhyama Satmya', 'Eka Rasa Satmya (Restricted)'],
  },
  {
    key: 'sattva',
    label: 'Sattva',
    sanskrit: 'सत्त्व',
    desc: 'Mental strength, emotional stability & stress tolerance',
    options: ['Pravara Sattva (High Mental Strength)', 'Madhyama Sattva', 'Avara Sattva (Low Stress Tolerance)'],
  },
  {
    key: 'ahara_shakti',
    label: 'Ahara Shakti',
    sanskrit: 'आहार शक्ति',
    desc: 'Food intake capacity (Abhyavaharana) and digestive power (Jarana)',
    options: ['Pravara (High Capacity)', 'Madhyama (Moderate)', 'Avara (Low Capacity)'],
  },
  {
    key: 'vyayama_shakti',
    label: 'Vyayama Shakti',
    sanskrit: 'व्यायाम शक्ति',
    desc: 'Physical capacity, work endurance and stamina',
    options: ['Pravara (High Endurance)', 'Madhyama (Moderate)', 'Avara (Low/Easily Fatigued)'],
  },
  {
    key: 'vaya',
    label: 'Vaya',
    sanskrit: 'वय',
    desc: 'Age status & chronological-biological stage',
    options: ['Baala (Childhood)', 'Madhyama (Youth/Middle Age)', 'Vriddha (Elderly)'],
  },
];

export const DoctorPortal: React.FC = () => {
  const queryClient = useQueryClient();
  const { user } = useAuth();
  const loggedDoctorId = user?.doctor_id || 'DOC-101';
  const loggedDoctorName = user?.full_name || 'Doctor';
  // Find doctor details from DOCTOR_ACCOUNTS for displaying dept/room
  const docInfo = DOCTOR_ACCOUNTS.find(d => d.u === user?.username);

  // Selected Patient & Visit state
  const [selectedPatientId, setSelectedPatientId] = useState<string | null>(null);
  const [selectedVisitId, setSelectedVisitId] = useState<string | null>(null);
  const [sidebarTab, setSidebarTab] = useState<'queue' | 'all'>('queue');
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [debouncedSearch, setDebouncedSearch] = useState<string>('');
  const [activeTab, setActiveTab] = useState<'summary' | 'rag' | 'visits' | 'docs' | 'trends' | 'rx'>('summary');
  const [expandedVisitId, setExpandedVisitId] = useState<string | null>(null);
  const [actionSuccessMessage, setActionSuccessMessage] = useState<string | null>(null);

  // Debounce search
  useEffect(() => {
    const handler = setTimeout(() => {
      setDebouncedSearch(searchQuery.trim().toLowerCase());
    }, 200);
    return () => clearTimeout(handler);
  }, [searchQuery]);

  // Clear action message after 4s
  useEffect(() => {
    if (actionSuccessMessage) {
      const timer = setTimeout(() => setActionSuccessMessage(null), 4000);
      return () => clearTimeout(timer);
    }
  }, [actionSuccessMessage]);

  // 1. Fetch Doctor Outpatient Queue
  const { data: queue, isLoading: loadingQueue, refetch: refetchQueue, isFetching: fetchingQueue } = useQuery<DoctorQueueItem[]>({
    queryKey: ['doctorQueue'],
    queryFn: () => apiGet<DoctorQueueItem[]>('/doctor/queue'),
    staleTime: 5 * 1000,
    refetchInterval: 10 * 1000,
  });

  // Auto-select first patient in queue if current selected patient is not in queue
  useEffect(() => {
    if (sidebarTab === 'queue') {
      if (queue && queue.length > 0) {
        const exists = queue.some(q => q.patient_id === selectedPatientId);
        if (!exists) {
          setSelectedPatientId(queue[0].patient_id);
          setSelectedVisitId(queue[0].visit_id);
        }
      } else if (queue && queue.length === 0) {
        setSelectedPatientId(null);
        setSelectedVisitId(null);
      }
    }
  }, [queue, sidebarTab, selectedPatientId]);

  // 2. Fetch All Patients (for directory search)
  const { data: allPatients, isLoading: loadingAllPatients, refetch: refetchAllPatients } = useQuery<Patient[]>({
    queryKey: ['allPatientsList'],
    queryFn: () => apiGet<Patient[]>('/patients'),
    staleTime: 30 * 1000,
  });

  // Filter queue or all patients
  const filteredQueue = (queue || []).filter((q) => {
    if (!debouncedSearch) return true;
    return (
      q.patient_id.toLowerCase().includes(debouncedSearch) ||
      (q.patient_name && q.patient_name.toLowerCase().includes(debouncedSearch)) ||
      (q.visit_id && q.visit_id.toLowerCase().includes(debouncedSearch))
    );
  });

  const filteredAllPatients = (allPatients || []).filter((p) => {
    if (!debouncedSearch) return true;
    return (
      p.patient_id.toLowerCase().includes(debouncedSearch) ||
      p.name.toLowerCase().includes(debouncedSearch) ||
      (p.phone && p.phone.includes(debouncedSearch))
    );
  });

  // 3. Fetch Selected Patient Info
  const { data: patient, isLoading: loadingPatient, refetch: refetchPatient } = useQuery<Patient>({
    queryKey: ['patientDetail', selectedPatientId],
    queryFn: () => apiGet<Patient>(`/patients/${selectedPatientId}`),
    enabled: !!selectedPatientId,
    staleTime: 30 * 1000,
  });

  // 4. Fetch Patient Visits
  const { data: visits, isLoading: loadingVisits, refetch: refetchVisits } = useQuery<Visit[]>({
    queryKey: ['patientVisits', selectedPatientId],
    queryFn: () => apiGet<Visit[]>(`/patients/${selectedPatientId}/visits`),
    enabled: !!selectedPatientId,
    staleTime: 20 * 1000,
  });

  // Only active (waiting or in-progress) visits are considered active
  const activeVisits = visits?.filter(v => v.status !== 'COMPLETED' && v.status !== 'CANCELLED') || [];
  const activeVisit = activeVisits.length > 0
    ? (selectedVisitId ? activeVisits.find(v => v.visit_id === selectedVisitId) || activeVisits[0] : activeVisits[0])
    : null;
  const currentVisitId = activeVisit?.visit_id || selectedVisitId || (visits && visits.length > 0 ? visits[0].visit_id : undefined);

  // 5. Fetch Structured Clinical Summary (Groq AI)
  const { data: summary, isLoading: loadingSummary, refetch: refetchSummary, isFetching: fetchingSummary } = useQuery<ClinicalSummary>({
    queryKey: ['patientSummary', selectedPatientId, currentVisitId],
    queryFn: () => apiGet<ClinicalSummary>(`/doctor/patients/${selectedPatientId}/summary`, { visit_id: currentVisitId }),
    enabled: !!selectedPatientId,
    staleTime: 45 * 1000,
  });

  const currentVisit = visits?.find(v => v.visit_id === currentVisitId) || activeVisit;
  const isAyurvedicOpdVisit = Boolean(
    (currentVisit?.department && (
      currentVisit.department.toUpperCase().includes('AYURVED') ||
      currentVisit.department.toUpperCase() === 'AYUSH'
    )) ||
    Boolean(summary?.ayush_history)
  );

  const [summaryViewMode, setSummaryViewMode] = useState<'AUTO' | 'MODERN' | 'AYUSH'>('AUTO');
  const showAyurvedicSummary = summaryViewMode === 'AYUSH' || (summaryViewMode === 'AUTO' && isAyurvedicOpdVisit);

  // 6. Fetch Patient Documents
  const { data: documents, isLoading: loadingDocs, refetch: refetchDocs } = useQuery<MedicalDocument[]>({
    queryKey: ['patientDocs', selectedPatientId],
    queryFn: () => apiGet<MedicalDocument[]>(`/patients/${selectedPatientId}/documents`),
    enabled: !!selectedPatientId,
    staleTime: 30 * 1000,
  });

  // 7. Fetch Patient Prescriptions History
  const { data: prescriptions, refetch: refetchPrescriptions } = useQuery<Prescription[]>({
    queryKey: ['patientPrescriptions', selectedPatientId],
    queryFn: () => apiGet<Prescription[]>(`/patients/${selectedPatientId}/prescriptions`),
    enabled: !!selectedPatientId,
    staleTime: 30 * 1000,
  });

  // ── Prescription Voice Dictation & Real-Time Audio Transcription State ──
  const [dictationText, setDictationText] = useState('');
  const [docTranscriptInterim, setDocTranscriptInterim] = useState('');
  const [isDictating, setIsDictating] = useState(false);
  const [docLang, setDocLang] = useState<'en-IN' | 'en-US' | 'te-IN' | 'hi-IN'>('en-IN');
  const [prescriptionItems, setPrescriptionItems] = useState<PrescriptionItem[]>([]);
  const [finalizedPdfUrl, setFinalizedPdfUrl] = useState<string | null>(null);
  const [finalizedRxId, setFinalizedRxId] = useState<string | null>(null);

  // Clear prescription state when switching patient
  useEffect(() => {
    setDictationText('');
    setDocTranscriptInterim('');
    setPrescriptionItems([]);
    setFinalizedPdfUrl(null);
    setFinalizedRxId(null);
  }, [selectedPatientId]);

  // Parse Voice Dictation Mutation
  const parseDictationMutation = useMutation({
    mutationFn: async (text: string) => {
      return apiPost<any[]>('/prescriptions/voice-dictate', {
        patient_id: selectedPatientId,
        visit_id: currentVisitId || 'VIS-000001',
        doctor_id: loggedDoctorId,
        transcript: text,
      });
    },
    onSuccess: (data) => {
      if (Array.isArray(data) && data.length > 0) {
        const normalized = data.map((item) => ({
          medicine_name: item.medicine_name || item.medication || 'Medication',
          dose: item.dose || item.dosage || '500 mg',
          route: item.route || 'Oral',
          frequency: item.frequency || 'Twice daily',
          duration: item.duration || '3 days',
          instructions: item.instructions || 'After food',
        }));
        setPrescriptionItems(normalized);
        setActionSuccessMessage('Medications extracted and structured by AI!');
      }
    },
    onError: (err) => {
      console.warn('Voice parse fallback:', err);
    }
  });

  // Clinician Ayurvedic Assessment & Notes State
  const [clinicianAssessments, setClinicianAssessments] = useState<Record<string, string>>({});
  const [clinicianNotes, setClinicianNotes] = useState<{
    clinical_assessment: string;
    ayurvedic_assessment: string;
    provisional_diagnosis: string;
    differential_diagnosis: string;
    treatment_plan: string;
    advice: string;
    follow_up: string;
    additional_notes: string;
  }>({
    clinical_assessment: '',
    ayurvedic_assessment: '',
    provisional_diagnosis: '',
    differential_diagnosis: '',
    treatment_plan: '',
    advice: '',
    follow_up: '',
    additional_notes: '',
  });
  const [assessmentSavedSuccess, setAssessmentSavedSuccess] = useState(false);
  const [lastSavedInfo, setLastSavedInfo] = useState<{ at: string; by: string } | null>(null);
  const [expandedPatientResponses, setExpandedPatientResponses] = useState<Record<string, boolean>>({});
  const [editingParam, setEditingParam] = useState<string | null>(null);
  const [customParamText, setCustomParamText] = useState<string>('');

  // Sync state from summary when loaded or visit changes
  useEffect(() => {
    if (summary?.ayush_history) {
      const dp = summary.ayush_history.dashavidha_pariksha || {};
      const initialAssessments: Record<string, string> = {};
      [
        'prakriti', 'vikriti', 'sara', 'samhanana', 'pramana',
        'satmya', 'sattva', 'ahara_shakti', 'vyayama_shakti', 'vaya'
      ].forEach((key) => {
        const val = (dp as any)[key];
        const rawAssessed = (typeof val === 'object' && val !== null ? val.clinician_assessed : '') || '';
        initialAssessments[key] = (rawAssessed === 'Not assessed' ? '' : rawAssessed);
      });
      setClinicianAssessments(initialAssessments);

      const notes = summary.ayush_history.clinician_notes || summary.clinician_notes || {};
      setClinicianNotes({
        clinical_assessment: notes.clinical_assessment || '',
        ayurvedic_assessment: notes.ayurvedic_assessment || '',
        provisional_diagnosis: notes.provisional_diagnosis || '',
        differential_diagnosis: (notes as any).differential_diagnosis || '',
        treatment_plan: notes.treatment_plan || '',
        advice: notes.advice || '',
        follow_up: notes.follow_up || '',
        additional_notes: notes.additional_notes || '',
      });

      if (summary.ayush_history.clinician_notes?.assessed_at) {
        setLastSavedInfo({
          at: new Date(summary.ayush_history.clinician_notes.assessed_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
          by: summary.ayush_history.clinician_notes.assessed_by || 'doctor1',
        });
      }
    }
  }, [summary, currentVisitId]);

  // Save Clinician Ayurvedic Assessment Mutation
  const saveAyushAssessmentMutation = useMutation({
    mutationFn: async () => {
      if (!currentVisitId) throw new Error('No active visit selected');
      return updateClinicianAyushAssessment(currentVisitId, {
        dashavidha_assessments: clinicianAssessments,
        clinician_notes: clinicianNotes,
      });
    },
    onSuccess: () => {
      setAssessmentSavedSuccess(true);
      setLastSavedInfo({
        at: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        by: 'doctor1',
      });
      setTimeout(() => setAssessmentSavedSuccess(false), 4000);
      setActionSuccessMessage('Ayurvedic Clinician Assessment saved successfully!');
      queryClient.invalidateQueries({ queryKey: ['patientSummary', selectedPatientId, currentVisitId] });
      queryClient.invalidateQueries({ queryKey: ['patientVisits', selectedPatientId] });
    },
    onError: (err: any) => {
      alert('Failed to save clinician assessment: ' + (err.response?.data?.detail || err.message));
    }
  });

  // Finalize Prescription Mutation
  const finalizePrescriptionMutation = useMutation({
    mutationFn: async (items: PrescriptionItem[]) => {
      const formattedItems = items.map(item => ({
        medicine_name: (item.medicine_name || item.medication || 'Medication').trim(),
        dose: (item.dose || item.dosage || '500 mg').trim(),
        route: item.route || 'Oral',
        frequency: (item.frequency || 'OD').trim(),
        duration: (item.duration || '3 days').trim(),
        instructions: (item.instructions || 'After food').trim(),
      }));

      // 1. Create Draft
      const rxDraft = await apiPost<any>('/prescriptions', {
        patient_id: selectedPatientId,
        visit_id: currentVisitId || 'VIS-000001',
        doctor_id: loggedDoctorId,
        items: formattedItems,
      });

      if (rxDraft && rxDraft.prescription_id) {
        // 2. Confirm & Generate Official Signed PDF
        const confirmed = await apiPost<any>(`/prescriptions/${rxDraft.prescription_id}/confirm`, {
          items: formattedItems
        });
        return confirmed;
      }
      throw new Error('Failed to create draft prescription');
    },
    onSuccess: (res) => {
      const rxId = res.prescription_id;
      setFinalizedRxId(rxId);
      setFinalizedPdfUrl(`${API_BASE}/prescriptions/${rxId}/pdf`);
      setActionSuccessMessage(`Prescription ${rxId} finalized & official PDF generated!`);
      queryClient.invalidateQueries({ queryKey: ['patientPrescriptions', selectedPatientId] });
      queryClient.invalidateQueries({ queryKey: ['patientVisits', selectedPatientId] });
    },
    onError: (err: any) => {
      alert(`Error creating prescription: ${err?.response?.data?.detail || err.message}`);
    }
  });

  // Create New Visit Mutation (for patient who has no active visit)
  const createVisitMutation = useMutation({
    mutationFn: async () => {
      const dept = docInfo?.dept || 'General Medicine';
      return apiPost<Visit>('/visits', {
        patient_id: selectedPatientId,
        doctor_id: loggedDoctorId,
        department: dept,
        priority: 'NORMAL'
      });
    },
    onSuccess: (newV) => {
      setSelectedVisitId(newV.visit_id);
      setActionSuccessMessage(`New Consultation Visit ${newV.visit_id} started!`);
      queryClient.invalidateQueries({ queryKey: ['doctorQueue'] });
      queryClient.invalidateQueries({ queryKey: ['patientVisits', selectedPatientId] });
    }
  });

  // ── Speech Recognition Engine for Doctor Dictation with Continuous Streaming ──
  const docRecRef = useRef<any>(null);
  const isDocDictatingRef = useRef<boolean>(false);
  const docPrefixRef = useRef<string>('');
  const accumulatedDocFinalRef = useRef<string>('');
  const latestDictationTextRef = useRef<string>(dictationText);
  const docLangRef = useRef<string>(docLang);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);

  useEffect(() => {
    latestDictationTextRef.current = dictationText;
  }, [dictationText]);

  useEffect(() => {
    docLangRef.current = docLang;
  }, [docLang]);

  const createDocRecognition = () => {
    if (!('webkitSpeechRecognition' in window) && !('SpeechRecognition' in window)) {
      return null;
    }
    const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    const rec = new SpeechRecognition();
    rec.continuous = true;
    rec.interimResults = true;
    rec.maxAlternatives = 1;
    rec.lang = docLangRef.current || 'en-IN';

    rec.onstart = () => {
      console.log('Doc speech recognition started');
    };

    rec.onresult = (event: any) => {
      let finalChunk = '';
      let interimChunk = '';
      for (let i = event.resultIndex; i < event.results.length; ++i) {
        const item = event.results[i];
        if (item.isFinal) {
          finalChunk += item[0].transcript + ' ';
        } else {
          interimChunk += item[0].transcript;
        }
      }
      if (finalChunk) {
        accumulatedDocFinalRef.current = (accumulatedDocFinalRef.current + ' ' + finalChunk).replace(/\s+/g, ' ').trim();
      }
      const liveSpeech = (accumulatedDocFinalRef.current + ' ' + interimChunk).replace(/\s+/g, ' ').trim();
      const fullText = (docPrefixRef.current ? docPrefixRef.current + ' ' + liveSpeech : liveSpeech).replace(/\s+/g, ' ').trim();
      setDocTranscriptInterim(fullText);
      setDictationText(fullText);
      latestDictationTextRef.current = fullText;
    };

    rec.onerror = (e: any) => {
      console.warn('Doc dictation speech status:', e?.error);
      if (e?.error === 'not-allowed' || e?.error === 'service-not-allowed') {
        isDocDictatingRef.current = false;
        setIsDictating(false);
      }
    };

    rec.onend = () => {
      if (isDocDictatingRef.current) {
        setTimeout(() => {
          if (isDocDictatingRef.current) {
            try {
              const newRec = createDocRecognition();
              if (newRec) {
                docRecRef.current = newRec;
                newRec.start();
              }
            } catch (err) {
              console.warn('Doc recognition restart:', err);
            }
          }
        }, 100);
      } else {
        setIsDictating(false);
      }
    };

    return rec;
  };

  const startDocDictation = async () => {
    // Keep existing typed/spoken text as prefix so doctor can append new speech smoothly
    docPrefixRef.current = latestDictationTextRef.current.trim();
    accumulatedDocFinalRef.current = '';
    isDocDictatingRef.current = true;
    setIsDictating(true);
    setDocTranscriptInterim(docPrefixRef.current || '');

    // 1. Always start MediaRecorder audio capture for guaranteed Groq Whisper transcription
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      audioChunksRef.current = [];
      const mr = new MediaRecorder(stream, { mimeType: MediaRecorder.isTypeSupported('audio/webm') ? 'audio/webm' : 'audio/mp4' });
      mediaRecorderRef.current = mr;
      mr.ondataavailable = (e) => {
        if (e.data && e.data.size > 0) {
          audioChunksRef.current.push(e.data);
        }
      };
      mr.start(200);
    } catch (err) {
      console.warn('Microphone capture error:', err);
    }

    // 2. Start Web Speech recognition for live typing display (if browser supports it)
    if ('webkitSpeechRecognition' in window || 'SpeechRecognition' in window) {
      try {
        if (docRecRef.current) {
          try { docRecRef.current.abort(); } catch (e) {}
        }
        const rec = createDocRecognition();
        if (rec) {
          docRecRef.current = rec;
          rec.start();
        }
      } catch (err) {
        console.warn('Live SpeechRecognition start note:', err);
      }
    }
  };

  const stopDocDictation = () => {
    isDocDictatingRef.current = false;
    setIsDictating(false);

    if (docRecRef.current) {
      try {
        docRecRef.current.stop();
      } catch (e) {}
    }

    const processDocTranscription = (blob?: Blob) => {
      if (blob && blob.size > 500) {
        whisperTranscribeMutation.mutate(blob);
      } else {
        const currentTxt = (latestDictationTextRef.current || docTranscriptInterim).trim();
        if (currentTxt.length > 3 && !currentTxt.toLowerCase().includes('listening to microphone')) {
          parseDictationMutation.mutate(currentTxt);
        }
      }
    };

    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
      mediaRecorderRef.current.onstop = () => {
        const mime = mediaRecorderRef.current?.mimeType || 'audio/webm';
        const blob = new Blob(audioChunksRef.current, { type: mime });
        try {
          mediaRecorderRef.current?.stream?.getTracks().forEach(t => t.stop());
        } catch (e) {}
        processDocTranscription(blob);
      };
      try {
        mediaRecorderRef.current.stop();
      } catch (e) {
        processDocTranscription();
      }
    } else {
      processDocTranscription();
    }
  };

  // Whisper ASR Refinement Mutation (uses recorded audio or audio upload)
  const whisperTranscribeMutation = useMutation({
    mutationFn: async (audioBlob: Blob) => {
      const formData = new FormData();
      formData.append('audio', audioBlob, 'doctor_dictation.webm');
      if (docLang && !docLang.startsWith('en')) {
        formData.append('language', docLang.startsWith('te') ? 'te' : docLang.startsWith('hi') ? 'hi' : 'en');
      }
      formData.append('model_quality', 'accurate');
      return apiPost<{ transcript: string; model_used?: string }>('/voice/transcribe', formData, true);
    },
    onSuccess: (data) => {
      if (data?.transcript && data.transcript.trim()) {
        const prefix = docPrefixRef.current;
        const cleaned = (prefix ? prefix + ' ' + data.transcript : data.transcript).replace(/\s+/g, ' ').trim();
        setDictationText(cleaned);
        setDocTranscriptInterim(cleaned);
        latestDictationTextRef.current = cleaned;
        setActionSuccessMessage(`Transcribed via Groq Whisper (${data.model_used || 'Whisper Large V3'})!`);
        
        // Auto-parse structured medications immediately
        if (cleaned.length > 3) {
          parseDictationMutation.mutate(cleaned);
        }
      } else {
        const currentTxt = (latestDictationTextRef.current || docTranscriptInterim).trim();
        if (currentTxt.length > 3 && !currentTxt.toLowerCase().includes('listening to microphone')) {
          parseDictationMutation.mutate(currentTxt);
        }
      }
    },
    onError: (err: any) => {
      console.warn('Whisper ASR error:', err);
      const currentTxt = (latestDictationTextRef.current || docTranscriptInterim).trim();
      if (currentTxt.length > 3 && !currentTxt.toLowerCase().includes('listening to microphone')) {
        parseDictationMutation.mutate(currentTxt);
      }
    }
  });

  const handleWhisperRefine = () => {
    if (audioChunksRef.current.length > 0) {
      const blob = new Blob(audioChunksRef.current, { type: 'audio/webm' });
      whisperTranscribeMutation.mutate(blob);
    } else {
      alert('Please speak or record voice first to transcribe with Whisper ASR.');
    }
  };

  // Quick Preset Prescriptions
  const applyPreset = (presetName: string) => {
    if (presetName === 'fever') {
      setPrescriptionItems([
        { medicine_name: 'Dolo (Paracetamol)', dose: '650 mg', route: 'Oral', frequency: 'Twice daily (BD)', duration: '3 days', instructions: 'After food' },
        { medicine_name: 'Pantoprazole', dose: '40 mg', route: 'Oral', frequency: 'Once daily (OD)', duration: '3 days', instructions: 'Before breakfast' },
      ]);
      const txt = 'Dolo 650 mg twice daily for 3 days after food. Pantoprazole 40 mg once daily before breakfast.';
      setDictationText(txt);
      setDocTranscriptInterim(txt);
      latestDictationTextRef.current = txt;
    } else if (presetName === 'infection') {
      setPrescriptionItems([
        { medicine_name: 'Amoxicillin + Clavulanic Acid', dose: '625 mg', route: 'Oral', frequency: 'Twice daily (BD)', duration: '5 days', instructions: 'After meals' },
        { medicine_name: 'Dolo (Paracetamol)', dose: '650 mg', route: 'Oral', frequency: 'SOS (As needed)', duration: '5 days', instructions: 'For pain or fever' },
        { medicine_name: 'Probiotic Spores', dose: '2 Billion', route: 'Oral', frequency: 'Once daily (OD)', duration: '5 days', instructions: 'At bedtime' },
      ]);
      const txt = 'Amoxicillin Clav 625 mg twice daily for 5 days. Dolo 650 mg SOS for fever. Probiotic capsule once daily.';
      setDictationText(txt);
      setDocTranscriptInterim(txt);
      latestDictationTextRef.current = txt;
    } else if (presetName === 'cough') {
      setPrescriptionItems([
        { medicine_name: 'Levocetirizine + Montelukast', dose: '5mg/10mg', route: 'Oral', frequency: 'Once daily (OD)', duration: '5 days', instructions: 'At night after food' },
        { medicine_name: 'Dextromethorphan Syrup', dose: '10 ml', route: 'Oral', frequency: 'Thrice daily (TDS)', duration: '4 days', instructions: 'After food' },
      ]);
      const txt = 'Levocetirizine Montelukast once daily at night for 5 days. Cough syrup 10 ml thrice daily for 4 days.';
      setDictationText(txt);
      setDocTranscriptInterim(txt);
      latestDictationTextRef.current = txt;
    } else if (presetName === 'diabetes') {
      setPrescriptionItems([
        { medicine_name: 'Metformin Hydrochloride', dose: '500 mg', route: 'Oral', frequency: 'Twice daily (BD)', duration: '30 days', instructions: 'With breakfast and dinner' },
        { medicine_name: 'Glimepiride', dose: '1 mg', route: 'Oral', frequency: 'Once daily (OD)', duration: '30 days', instructions: 'Before breakfast' },
      ]);
      const txt = 'Metformin 500 mg twice daily with meals. Glimepiride 1 mg once daily before breakfast.';
      setDictationText(txt);
      setDocTranscriptInterim(txt);
      latestDictationTextRef.current = txt;
    }
  };

  // RAG Search State for Doctor
  const [ragQuery, setRagQuery] = useState('');
  const [ragResult, setRagResult] = useState<any>(null);
  const [ragLoading, setRagLoading] = useState(false);
  const [ragVoiceRecording, setRagVoiceRecording] = useState(false);
  const ragRecRef = useRef<any>(null);

  const startRagVoiceSearch = () => {
    if (!('webkitSpeechRecognition' in window) && !('SpeechRecognition' in window)) {
      alert('Speech recognition is not supported in this browser.');
      return;
    }
    const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    const rec = new SpeechRecognition();
    rec.continuous = false;
    rec.interimResults = true;
    rec.lang = docLangRef.current || 'en-IN';

    rec.onresult = (e: any) => {
      let text = '';
      for (let i = 0; i < e.results.length; i++) {
        text += e.results[i][0].transcript;
      }
      setRagQuery(text);
    };
    rec.onerror = () => setRagVoiceRecording(false);
    rec.onend = () => {
      setRagVoiceRecording(false);
      if (ragQuery.trim()) {
        handleRagSearch(ragQuery);
      }
    };
    ragRecRef.current = rec;
    setRagVoiceRecording(true);
    rec.start();
  };

  const stopRagVoiceSearch = () => {
    setRagVoiceRecording(false);
    if (ragRecRef.current) {
      try { ragRecRef.current.stop(); } catch (e) {}
    }
  };

  const handleRagSearch = async (queryToUse?: string) => {
    const q = queryToUse || ragQuery;
    if (!q.trim() || !selectedPatientId) return;
    setRagLoading(true);
    try {
      const res = await apiPost<any>(`/patients/${selectedPatientId}/query`, { query: q.trim() });
      setRagResult(res);
    } catch (e: any) {
      console.warn('RAG Query error:', e);
      setRagResult({
        answer: 'Could not retrieve query result. Please ensure records exist for this patient.',
        sources: [],
      });
    } finally {
      setRagLoading(false);
    }
  };

  // Complete Visit Mutation
  const completeVisitMutation = useMutation({
    mutationFn: async (visitId: string) => {
      return apiPost(`/visits/${visitId}/complete`);
    },
    onSuccess: () => {
      setSelectedVisitId(null);
      setActionSuccessMessage('Consultation marked as COMPLETED.');
      queryClient.invalidateQueries({ queryKey: ['doctorQueue'] });
      queryClient.invalidateQueries({ queryKey: ['allPatientsList'] });
      queryClient.invalidateQueries({ queryKey: ['patientVisits', selectedPatientId] });
      queryClient.invalidateQueries({ queryKey: ['patientDetail', selectedPatientId] });
      queryClient.invalidateQueries({ queryKey: ['patientSummary'] });
    },
  });

  // Extract Lab Trends
  const labTrends = extractPatientLabTrends(documents || []);
  const labTrendKeys = Object.keys(labTrends);
  const [selectedLabParam, setSelectedLabParam] = useState<string>('');

  useEffect(() => {
    if (labTrendKeys.length > 0 && (!selectedLabParam || !labTrends[selectedLabParam])) {
      setSelectedLabParam(labTrendKeys[0]);
    }
  }, [documents]);

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-6 space-y-6">
      {/* ── Doctor Profile & Department Queue Banner ── */}
      <div className="glass-card px-5 py-4 rounded-2xl border border-slate-700/70 flex flex-wrap items-center justify-between gap-3 shadow-lg">
        <div className="flex items-center gap-4">
          <div className="w-12 h-12 rounded-2xl bg-gradient-to-tr from-emerald-600 to-teal-500 flex items-center justify-center shadow-lg shadow-emerald-500/20 shrink-0">
            <Stethoscope className="w-6 h-6 text-white" />
          </div>
          <div>
            <div className="flex items-center gap-2 flex-wrap">
              <span className="text-base font-extrabold text-white">{loggedDoctorName}</span>
              <span className="text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded-full bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">
                DOCTOR PORTAL
              </span>
              {docInfo && (
                <span className="text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded-full bg-brand-primary/20 text-brand-sky border border-brand-primary/30">
                  {docInfo.dept}
                </span>
              )}
            </div>
            <div className="flex flex-wrap items-center gap-3 mt-1 text-xs text-slate-400">
              <span className="flex items-center gap-1"><Building2 className="w-3 h-3" /> MediKiosk Demo Hospital</span>
              {docInfo && <span className="flex items-center gap-1"><MapPin className="w-3 h-3" /> {docInfo.room}</span>}
              <span className="font-mono text-slate-500">{loggedDoctorId}</span>
            </div>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <div className="text-xs px-3 py-1.5 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 font-semibold">
            🔒 Isolated Department Queue
          </div>
        </div>
      </div>

      {/* Toast Notification Banner */}
      {actionSuccessMessage && (
        <div className="p-4 rounded-2xl bg-emerald-500/20 border border-emerald-500/50 text-emerald-300 font-semibold text-xs sm:text-sm flex items-center justify-between shadow-lg shadow-emerald-500/10 animate-fadeIn">
          <div className="flex items-center gap-2.5">
            <CheckCircle2 className="w-5 h-5 text-emerald-400 shrink-0" />
            <span>{actionSuccessMessage}</span>
          </div>
          <button
            onClick={() => setActionSuccessMessage(null)}
            className="text-xs text-emerald-400 hover:text-emerald-200"
          >
            ✕
          </button>
        </div>
      )}

      <div className="grid lg:grid-cols-12 gap-6">
        {/* ── Left Sidebar: Live Outpatient Queue & Directory ── */}
        <div className="lg:col-span-4 space-y-4">
          <div className="glass-card p-5 rounded-3xl border border-slate-700/80 space-y-4 shadow-xl">
            {/* Sidebar Tab Header */}
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <div className="flex gap-2">
                <button
                  onClick={() => setSidebarTab('queue')}
                  className={`px-3 py-1.5 rounded-xl text-xs font-bold transition-all flex items-center gap-1.5 ${
                    sidebarTab === 'queue'
                      ? 'bg-brand-primary text-white shadow-md shadow-sky-500/20'
                      : 'bg-dark-700/80 text-slate-400 hover:text-slate-200'
                  }`}
                >
                  <Users className="w-3.5 h-3.5" />
                  <span>Queue ({queue?.length || 0})</span>
                </button>

                <button
                  onClick={() => setSidebarTab('all')}
                  className={`px-3 py-1.5 rounded-xl text-xs font-bold transition-all flex items-center gap-1.5 ${
                    sidebarTab === 'all'
                      ? 'bg-brand-primary text-white shadow-md shadow-sky-500/20'
                      : 'bg-dark-700/80 text-slate-400 hover:text-slate-200'
                  }`}
                >
                  <Layers className="w-3.5 h-3.5" />
                  <span>All Patients</span>
                </button>
              </div>

              <button
                onClick={() => {
                  refetchQueue();
                  refetchAllPatients();
                }}
                disabled={fetchingQueue}
                className="p-1.5 rounded-lg bg-dark-700 hover:bg-dark-600 text-slate-400 hover:text-slate-200 transition-all text-xs"
                title="Refresh Patients"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${fetchingQueue ? 'animate-spin text-brand-sky' : ''}`} />
              </button>
            </div>

            {/* Debounced Search Box */}
            <div className="relative">
              <Search className="w-3.5 h-3.5 text-slate-500 absolute left-3 top-3" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder={sidebarTab === 'queue' ? 'Filter queue by name/ID...' : 'Search all patients by name, ID, phone...'}
                className="w-full pl-9 pr-3.5 py-2.5 rounded-xl bg-dark-700/80 border border-slate-700 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-brand-primary transition-all"
              />
              {searchQuery && (
                <button
                  onClick={() => setSearchQuery('')}
                  className="absolute right-3 top-2.5 text-xs text-slate-500 hover:text-slate-300"
                >
                  ✕
                </button>
              )}
            </div>

            {/* Patient List (Queue or All) */}
            <div className="space-y-2 max-h-[520px] overflow-y-auto pr-1">
              {sidebarTab === 'queue' ? (
                loadingQueue ? (
                  <div className="space-y-2">
                    <Skeleton className="h-16 w-full rounded-2xl" />
                    <Skeleton className="h-16 w-full rounded-2xl" />
                    <Skeleton className="h-16 w-full rounded-2xl" />
                  </div>
                ) : filteredQueue.length === 0 ? (
                  <div className="text-center text-xs text-slate-500 py-8 space-y-2">
                    <Users className="w-8 h-8 text-slate-600 mx-auto" />
                    <p>No patients currently waiting in queue.</p>
                    <button
                      onClick={() => setSidebarTab('all')}
                      className="text-brand-sky hover:underline font-bold text-xs"
                    >
                      Browse All Registered Patients →
                    </button>
                  </div>
                ) : (
                  filteredQueue.map((item) => {
                    const isSelected = selectedPatientId === item.patient_id;
                    const isRed = item.priority === 'RED' || item.priority === 'HIGH' || item.priority === 'EMERGENCY';

                    return (
                      <button
                        key={item.visit_id}
                        onClick={() => {
                          setSelectedPatientId(item.patient_id);
                          setSelectedVisitId(item.visit_id);
                          setRagResult(null);
                        }}
                        className={`w-full p-3.5 rounded-2xl text-left transition-all border ${
                          isSelected
                            ? 'bg-brand-primary/15 border-brand-primary/80 shadow-lg shadow-sky-500/10'
                            : 'bg-dark-700/60 hover:bg-dark-700 border-slate-700/70'
                        }`}
                      >
                        <div className="flex items-center justify-between mb-1">
                          <span className="font-mono font-bold text-xs text-brand-sky">
                            {item.patient_id}
                          </span>
                          <span
                            className={`px-2 py-0.5 rounded-full text-[10px] font-extrabold ${
                              isRed
                                ? 'bg-rose-500/20 text-rose-400 border border-rose-500/40 animate-pulse'
                                : 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/40'
                            }`}
                          >
                            {item.priority}
                          </span>
                        </div>
                        <div className="font-semibold text-xs text-slate-200 truncate">
                          {item.patient_name || 'Patient'}
                        </div>
                        <div className="text-[11px] text-slate-400 flex items-center justify-between mt-1">
                          <span className="truncate">{item.department || 'General Medicine'}</span>
                          <span className="font-mono text-[10px] text-slate-500">{item.visit_id}</span>
                        </div>
                      </button>
                    );
                  })
                )
              ) : (
                /* All Patients Directory */
                loadingAllPatients ? (
                  <div className="space-y-2">
                    <Skeleton className="h-14 w-full rounded-2xl" />
                    <Skeleton className="h-14 w-full rounded-2xl" />
                    <Skeleton className="h-14 w-full rounded-2xl" />
                  </div>
                ) : filteredAllPatients.length === 0 ? (
                  <div className="text-center text-xs text-slate-500 py-8">
                    No patients found matching your search.
                  </div>
                ) : (
                  filteredAllPatients.map((p) => {
                    const isSelected = selectedPatientId === p.patient_id;
                    return (
                      <button
                        key={p.patient_id}
                        onClick={() => {
                          setSelectedPatientId(p.patient_id);
                          setSelectedVisitId(null);
                          setRagResult(null);
                        }}
                        className={`w-full p-3 rounded-2xl text-left transition-all border ${
                          isSelected
                            ? 'bg-brand-primary/15 border-brand-primary/80 shadow-lg shadow-sky-500/10'
                            : 'bg-dark-700/60 hover:bg-dark-700 border-slate-700/70'
                        }`}
                      >
                        <div className="flex items-center justify-between mb-0.5">
                          <span className="font-mono font-bold text-xs text-brand-sky">
                            {p.patient_id}
                          </span>
                          <span className="text-[10px] text-slate-400">
                            {p.gender || 'N/A'}
                          </span>
                        </div>
                        <div className="font-semibold text-xs text-slate-200 truncate">
                          {p.name}
                        </div>
                        {p.phone && (
                          <div className="text-[10px] text-slate-400 mt-0.5">
                            📞 {p.phone}
                          </div>
                        )}
                      </button>
                    );
                  })
                )
              )}
            </div>
          </div>
        </div>

        {/* ── Right Panel: Clinical Workspace ── */}
        <div className="lg:col-span-8 space-y-6">
          {!selectedPatientId ? (
            <div className="glass-card p-12 rounded-3xl border border-slate-700/80 text-center space-y-4 max-w-lg mx-auto my-12 animate-fadeIn">
              <div className="w-16 h-16 rounded-2xl bg-brand-primary/10 border border-brand-primary/30 flex items-center justify-center mx-auto text-brand-sky">
                <UserCheck className="w-8 h-8" />
              </div>
              <div className="space-y-1">
                <h3 className="text-lg font-bold text-white">No Active Patient Selected</h3>
                <p className="text-xs text-slate-400">
                  {queue && queue.length === 0
                    ? 'All patient visits have been completed. There are currently no patients waiting in the outpatient queue.'
                    : 'Select a patient from the queue or search all registered patients to open their clinical workspace.'}
                </p>
              </div>
              {sidebarTab === 'queue' && (
                <button
                  onClick={() => setSidebarTab('all')}
                  className="px-4 py-2.5 rounded-xl bg-brand-primary hover:bg-sky-400 text-white text-xs font-bold transition-all inline-flex items-center gap-2 shadow-lg shadow-sky-500/20 cursor-pointer"
                >
                  <Layers className="w-4 h-4" />
                  <span>Browse All Registered Patients</span>
                </button>
              )}
            </div>
          ) : (
            <>
              {/* Patient Clinical Header Card */}
              <div className="glass-card p-6 rounded-3xl border border-slate-700/80 bg-gradient-to-r from-sky-950/30 via-dark-800 to-indigo-950/30 shadow-xl">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div className="space-y-2">
                <div className="flex flex-wrap items-center gap-3">
                  <h2 className="text-xl sm:text-2xl font-extrabold text-white">
                    {patient?.name || selectedPatientId}
                  </h2>
                  <span className="px-2.5 py-1 rounded-xl bg-brand-primary/20 text-brand-sky border border-brand-primary/30 text-xs font-mono font-bold">
                    {selectedPatientId}
                  </span>
                  {activeVisit?.priority && (
                    <span className={`px-2.5 py-0.5 rounded-full text-[11px] font-extrabold ${
                      activeVisit.priority === 'RED' || activeVisit.priority === 'HIGH' || activeVisit.priority === 'EMERGENCY'
                        ? 'bg-rose-500/20 text-rose-400 border border-rose-500/40 animate-pulse'
                        : 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/40'
                    }`}>
                      {activeVisit.priority}
                    </span>
                  )}
                </div>

                <div className="flex flex-wrap gap-x-5 gap-y-1 text-xs text-slate-400">
                  <span>Gender: <strong className="text-slate-200">{patient?.gender || 'N/A'}</strong></span>
                  <span>DOB: <strong className="text-slate-200">{patient?.date_of_birth || 'N/A'}</strong></span>
                  <span>Language: <strong className="text-slate-200">{patient?.preferred_language || 'English'}</strong></span>
                  <span>Phone: <strong className="text-slate-200">{patient?.phone || 'N/A'}</strong></span>
                </div>
              </div>

              {/* Consultation & Visit Actions */}
              <div className="flex flex-wrap items-center gap-2.5">
                {activeVisit ? (
                  <>
                    <div className="px-3 py-1.5 rounded-xl bg-dark-700 border border-slate-700 text-xs text-right">
                      <span className="text-slate-400 block text-[10px] uppercase font-bold">Active Consultation</span>
                      <span className="font-mono font-bold text-brand-sky">{activeVisit.visit_id}</span>
                    </div>

                    <button
                      onClick={() => completeVisitMutation.mutate(activeVisit.visit_id)}
                      disabled={completeVisitMutation.isPending}
                      className="px-3.5 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold transition-all flex items-center gap-1.5 shadow-lg shadow-emerald-600/20 cursor-pointer"
                      title="Mark Consultation Complete"
                    >
                      {completeVisitMutation.isPending ? (
                        <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                      ) : (
                        <Check className="w-3.5 h-3.5" />
                      )}
                      <span>Complete Visit</span>
                    </button>
                  </>
                ) : (
                  <button
                    onClick={() => createVisitMutation.mutate()}
                    disabled={createVisitMutation.isPending}
                    className="px-4 py-2 rounded-xl bg-brand-primary hover:bg-sky-400 text-white text-xs font-bold transition-all flex items-center gap-2 shadow-lg shadow-sky-500/20 cursor-pointer"
                  >
                    <Plus className="w-3.5 h-3.5" />
                    <span>Start Consultation</span>
                  </button>
                )}
              </div>
            </div>

            {/* Switch Active Visit (only if multiple ongoing active visits exist) */}
            {activeVisits.length > 1 && (
              <div className="mt-4 pt-3 border-t border-slate-700/50 flex flex-wrap items-center gap-2 text-xs">
                <span className="text-slate-400 font-semibold">Switch Active Visit:</span>
                <div className="flex flex-wrap gap-1.5">
                  {activeVisits.map((v) => (
                    <button
                      key={v.visit_id}
                      onClick={() => setSelectedVisitId(v.visit_id)}
                      className={`px-2.5 py-1 rounded-lg font-mono text-[11px] transition-all ${
                        (selectedVisitId || activeVisits[0].visit_id) === v.visit_id
                          ? 'bg-brand-sky text-dark-900 font-bold'
                          : 'bg-dark-700 text-slate-300 hover:bg-dark-600'
                      }`}
                    >
                      {v.visit_id} ({v.visit_date?.slice(0, 10) || 'Visit'})
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* 6 Doctor Clinical Tabs */}
          <div className="flex border-b border-slate-800 gap-2 sm:gap-4 overflow-x-auto pb-px">
            {[
              { id: 'summary', label: '📋 Clinical Overview' },
              { id: 'rag', label: '💬 AI Records Search (RAG)' },
              { id: 'visits', label: '🗓️ Visit History' },
              { id: 'docs', label: '📑 Medical Documents' },
              { id: 'trends', label: '📈 Biomarker Trends' },
              { id: 'rx', label: '💊 Prescriptions & Voice' },
            ].map((t) => (
              <button
                key={t.id}
                onClick={() => setActiveTab(t.id as any)}
                className={`pb-3 px-2 font-bold text-xs sm:text-sm whitespace-nowrap transition-all border-b-2 cursor-pointer ${
                  activeTab === t.id
                    ? 'border-brand-sky text-brand-sky shadow-sm'
                    : 'border-transparent text-slate-400 hover:text-slate-200'
                }`}
              >
                {t.label}
              </button>
            ))}
          </div>

          {/* ── TAB 1: CLINICAL OVERVIEW (GROQ AI SYNTHESIS) ── */}
          {activeTab === 'summary' && (
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <div className="text-xs text-slate-400">
                  AI-synthesized patient brief strictly grounded in intake responses and verified lab records.
                </div>
                <div className="flex items-center gap-3">
                  {/* View Mode Toggle: Auto / Modern / Ayurveda */}
                  <div className="flex items-center bg-dark-900/90 p-1 rounded-xl border border-slate-700/80 text-xs">
                    <button
                      onClick={() => setSummaryViewMode('AUTO')}
                      className={`px-2.5 py-1 rounded-lg font-bold transition-all ${
                        summaryViewMode === 'AUTO'
                          ? 'bg-slate-700 text-white shadow'
                          : 'text-slate-400 hover:text-slate-200'
                      }`}
                    >
                      Auto
                    </button>
                    <button
                      onClick={() => setSummaryViewMode('MODERN')}
                      className={`px-2.5 py-1 rounded-lg font-bold transition-all flex items-center gap-1 ${
                        summaryViewMode === 'MODERN'
                          ? 'bg-sky-600 text-white shadow shadow-sky-600/30'
                          : 'text-slate-400 hover:text-slate-200'
                      }`}
                    >
                      <span>🩺</span>
                      <span>Modern</span>
                    </button>
                    <button
                      onClick={() => setSummaryViewMode('AYUSH')}
                      className={`px-2.5 py-1 rounded-lg font-bold transition-all flex items-center gap-1 ${
                        summaryViewMode === 'AYUSH'
                          ? 'bg-emerald-600 text-white shadow shadow-emerald-600/30'
                          : 'text-slate-400 hover:text-slate-200'
                      }`}
                    >
                      <span>🌿</span>
                      <span>Ayurveda</span>
                    </button>
                  </div>

                  <button
                    onClick={() => refetchSummary()}
                    disabled={fetchingSummary}
                    className="px-3 py-1.5 rounded-xl bg-dark-700 hover:bg-dark-600 text-brand-sky border border-slate-700 text-xs font-bold flex items-center gap-1.5 transition-all cursor-pointer"
                  >
                    <RefreshCw className={`w-3 h-3 ${fetchingSummary ? 'animate-spin' : ''}`} />
                    <span>Refresh AI Brief</span>
                  </button>
                </div>
              </div>

              {loadingSummary ? (
                <CardSkeleton />
              ) : summary ? (
                <div className="space-y-4 animate-fadeIn">
                  {showAyurvedicSummary ? (
                    /* ── AYURVEDIC OPD DOCTOR WORKFLOW ── */
                    <div className="space-y-5">
                      {/* Section Header */}
                      <div className="glass-card p-4 sm:p-5 rounded-2xl border border-slate-700/80 bg-dark-850/90 shadow-md">
                        <div className="flex flex-wrap items-center justify-between gap-3 pb-3 border-b border-slate-700/60">
                          <div>
                            <div className="flex items-center gap-2">
                              <span className="text-xl">🌿</span>
                              <h2 className="text-base sm:text-lg font-bold text-white tracking-wide">
                                Ayurvedic Clinical Assessment
                              </h2>
                            </div>
                            <p className="text-xs text-slate-400 mt-0.5">
                              Patient history and clinician assessment
                            </p>
                          </div>

                          <div className="flex flex-wrap items-center gap-3">
                            {/* Small Provenance Legend */}
                            <div className="flex items-center gap-3 text-xs bg-dark-900/80 px-3 py-1.5 rounded-xl border border-slate-800">
                              <span className="flex items-center gap-1.5 text-sky-400 font-medium">
                                <span className="w-2 h-2 rounded-full bg-sky-400 inline-block"></span>
                                Patient reported
                              </span>
                              <span className="flex items-center gap-1.5 text-amber-400 font-medium">
                                <span className="w-2 h-2 rounded-full bg-amber-400 inline-block"></span>
                                Clinician assessed
                              </span>
                            </div>

                            {/* Interview Completion Badge */}
                            {summary.interview_status === 'INCOMPLETE' && (
                              <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-semibold bg-amber-500/15 text-amber-300 border border-amber-500/30">
                                <AlertTriangle className="w-3.5 h-3.5 text-amber-400" />
                                <span>Partial Intake ({summary.completed_questions ?? 0}/{summary.total_questions ?? 0})</span>
                              </span>
                            )}
                          </div>
                        </div>

                        {/* Intake Stopped Details if incomplete */}
                        {summary.interview_status === 'INCOMPLETE' && summary.ayush_history?.missing_sections && summary.ayush_history.missing_sections.length > 0 && (
                          <div className="mt-2.5 p-2.5 rounded-xl bg-amber-500/10 border border-amber-500/20 text-amber-200 text-xs flex flex-wrap items-center gap-2">
                            <span className="font-semibold text-[11px]">Unanswered sections:</span>
                            {summary.ayush_history.missing_sections.map((sec, i) => (
                              <span key={i} className="px-2 py-0.5 rounded bg-dark-900/80 text-amber-300 border border-amber-500/30 text-[10px]">
                                {sec}
                              </span>
                            ))}
                          </div>
                        )}
                      </div>

                      {/* Clinical Safety Card */}
                      <div className={`p-3.5 rounded-2xl border flex items-center gap-3 ${
                        summary.current_triage_flag === 'RED' || summary.current_triage_flag === 'HIGH' || summary.current_triage_flag === 'EMERGENCY'
                          ? 'bg-rose-500/15 border-rose-500/50 text-rose-300'
                          : 'bg-emerald-500/10 border-emerald-500/30 text-emerald-400'
                      }`}>
                        <ShieldAlert className="w-5 h-5 shrink-0" />
                        <div className="flex-1 text-xs">
                          {summary.current_triage_flag === 'RED' || summary.current_triage_flag === 'HIGH' || summary.current_triage_flag === 'EMERGENCY' ? (
                            <div>
                              <span className="font-extrabold text-sm text-rose-300 block">🚨 RED FLAG</span>
                              <span className="text-rose-200">Immediate clinical attention required. Patient should be assessed by clinical staff.</span>
                            </div>
                          ) : (
                            <div className="flex items-center justify-between">
                              <div>
                                <span className="font-bold text-emerald-300 block">🛡 Clinical Safety</span>
                                <span className="text-slate-300">Status: NORMAL &mdash; No emergency red flags detected during intake.</span>
                              </div>
                              <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-dark-900/60 border border-slate-700 text-slate-300">NORMAL</span>
                            </div>
                          )}
                        </div>
                      </div>

                      {/* Current Complaint & History of Present Illness */}
                      <div className="glass-card p-4 sm:p-5 rounded-2xl border border-slate-700/80 bg-dark-850/90 space-y-3 shadow-md">
                        <div className="flex items-center justify-between border-b border-slate-700/80 pb-2.5">
                          <div className="flex items-center gap-2">
                            <Stethoscope className="w-4 h-4 text-brand-sky" />
                            <h3 className="text-xs font-bold text-white uppercase tracking-wider">
                              Current Complaint & Clinical Intake
                            </h3>
                          </div>
                          <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-sky-500/10 text-sky-300 border border-sky-500/20">
                            ● Patient reported
                          </span>
                        </div>

                        <div className="grid sm:grid-cols-2 gap-3 text-xs">
                          <div className="p-2.5 rounded-xl bg-dark-900/70 border border-slate-700/80 space-y-1">
                            <span className="text-slate-400 font-semibold text-[11px] block">Chief Concern:</span>
                            <span className="text-white font-medium">
                              {summary.ayush_history?.current_complaint?.chief_complaint || summary.chief_complaint || 'Not reported'}
                            </span>
                          </div>

                          <div className="p-2.5 rounded-xl bg-dark-900/70 border border-slate-700/80 space-y-1">
                            <span className="text-slate-400 font-semibold text-[11px] block">Duration:</span>
                            <span className="text-slate-200">
                              {summary.ayush_history?.current_complaint?.duration || 'Reported during intake'}
                            </span>
                          </div>
                        </div>

                        <div className="p-3 rounded-xl bg-dark-900/60 border border-slate-700/80 space-y-1.5 text-xs">
                          <span className="text-slate-400 font-semibold text-[11px] block">Patient-Reported Details & HPI:</span>
                          <p className="text-slate-200 leading-relaxed">
                            {summary.ayush_history?.current_complaint?.hpi || summary.hpi || 'No further details reported.'}
                          </p>
                        </div>

                        <div className="grid sm:grid-cols-2 gap-3 text-xs">
                          <div className="p-2.5 rounded-xl bg-dark-900/70 border border-slate-700/80">
                            <span className="text-amber-400 font-semibold text-[11px] block">Aggravating Factors (Nidana):</span>
                            <span className="text-slate-300">
                              {summary.ayush_history?.current_complaint?.aggravating_factors || summary.ayush_history?.nidana?.patient_reported_triggers || 'None reported'}
                            </span>
                          </div>

                          <div className="p-2.5 rounded-xl bg-dark-900/70 border border-slate-700/80">
                            <span className="text-emerald-400 font-semibold text-[11px] block">Relieving Factors:</span>
                            <span className="text-slate-300">
                              {summary.ayush_history?.current_complaint?.relieving_factors || 'None reported'}
                            </span>
                          </div>
                        </div>
                      </div>

                      {/* Dashavidha Pariksha Compact Table */}
                      <div className="glass-card p-4 sm:p-5 rounded-2xl border border-slate-700/80 bg-dark-850/90 space-y-3.5 shadow-md">
                        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-700/80 pb-3">
                          <div>
                            <h3 className="text-sm font-bold text-emerald-300 uppercase tracking-wider">
                              Dashavidha Pariksha (दशविध परीक्षा)
                            </h3>
                            <p className="text-xs text-slate-400 pt-0.5">
                              10-fold Ayurvedic assessment &mdash; review patient intake and record optional clinician evaluation
                            </p>
                          </div>

                          {/* Assessment Status Pill */}
                          {(() => {
                            const assessedCount = DASHAVIDHA_CONFIG.filter((param) => {
                              const val = clinicianAssessments[param.key];
                              return Boolean(val && val.trim() && val.trim() !== 'Not assessed');
                            }).length;
                            return (
                              <div className="flex items-center gap-2">
                                <span className="text-xs text-slate-400">Clinician Assessment:</span>
                                <span className={`px-2.5 py-0.5 rounded-full text-xs font-bold border ${
                                  assessedCount === 0
                                    ? 'bg-slate-800/80 text-slate-400 border-slate-700'
                                    : assessedCount === 10
                                    ? 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40'
                                    : 'bg-amber-500/20 text-amber-300 border-amber-500/40'
                                }`}>
                                  {assessedCount === 0 ? 'Not yet assessed' : `${assessedCount} of 10 assessed`}
                                </span>
                              </div>
                            );
                          })()}
                        </div>

                        {/* Compact Table */}
                        <div className="overflow-x-auto rounded-xl border border-slate-700/80 bg-dark-900/90">
                          <table className="w-full text-left text-xs border-collapse">
                            <thead>
                              <tr className="border-b border-slate-700/80 bg-dark-800/90 text-slate-300">
                                <th className="py-2.5 px-3.5 font-bold text-[11px] uppercase tracking-wider text-emerald-300 w-1/4">
                                  Parameter
                                </th>
                                <th className="py-2.5 px-3.5 font-bold text-[11px] uppercase tracking-wider text-sky-300 w-5/12">
                                  <span className="flex items-center gap-1.5">
                                    <span className="w-1.5 h-1.5 rounded-full bg-sky-400 inline-block"></span>
                                    Patient Report
                                  </span>
                                </th>
                                <th className="py-2.5 px-3.5 font-bold text-[11px] uppercase tracking-wider text-amber-300 w-1/3">
                                  <span className="flex items-center gap-1.5">
                                    <span className="w-1.5 h-1.5 rounded-full bg-amber-400 inline-block"></span>
                                    Clinician Assessment
                                  </span>
                                </th>
                              </tr>
                            </thead>
                            <tbody className="divide-y divide-slate-800">
                              {DASHAVIDHA_CONFIG.map((param) => {
                                const rawParam = (summary.ayush_history?.dashavidha_pariksha as any)?.[param.key];
                                const patientReported = (
                                  typeof rawParam === 'object' && rawParam !== null
                                    ? rawParam.patient_reported
                                    : (rawParam || '')
                                ) || 'Not reported';

                                const isExpanded = Boolean(expandedPatientResponses[param.key]);
                                const isLongText = patientReported.length > 70;
                                const displayText = (isLongText && !isExpanded)
                                  ? `${patientReported.slice(0, 70)}...`
                                  : patientReported;

                                const currentAssessment = clinicianAssessments[param.key];
                                const isAssessed = Boolean(currentAssessment && currentAssessment.trim() && currentAssessment.trim() !== 'Not assessed');
                                const isEditing = editingParam === param.key;
                                const previousAssessment = summary.ayush_history?.previous_assessments?.[param.key];

                                return (
                                  <tr key={param.key} className="hover:bg-dark-800/50 transition-colors align-top">
                                    {/* 1. Parameter Name */}
                                    <td className="py-3 px-3.5">
                                      <div className="font-semibold text-slate-200">
                                        {param.label}
                                      </div>
                                      <div className="text-[11px] text-emerald-400/80 font-serif">
                                        {param.sanskrit}
                                      </div>
                                      <div className="text-[10px] text-slate-400 mt-0.5 leading-tight">
                                        {param.desc}
                                      </div>
                                    </td>

                                    {/* 2. Patient Report (Collapsible) */}
                                    <td className="py-3 px-3.5 text-slate-300">
                                      <p className="leading-relaxed">
                                        {displayText}
                                      </p>
                                      {isLongText && (
                                        <button
                                          type="button"
                                          onClick={() => setExpandedPatientResponses(prev => ({
                                            ...prev,
                                            [param.key]: !prev[param.key]
                                          }))}
                                          className="text-[10px] text-sky-400 hover:text-sky-300 mt-1 font-medium hover:underline inline-block"
                                        >
                                          {isExpanded ? 'Show less' : 'View full patient response'}
                                        </button>
                                      )}
                                    </td>

                                    {/* 3. Clinician Assessment (Clean / Inline / Optional) */}
                                    <td className="py-3 px-3.5">
                                      {isEditing ? (
                                        <div className="space-y-2 p-2.5 rounded-xl bg-dark-950 border border-amber-500/50">
                                          <div className="flex items-center justify-between">
                                            <span className="text-[11px] font-bold text-amber-400">Select or enter assessment:</span>
                                            <button
                                              type="button"
                                              onClick={() => setEditingParam(null)}
                                              className="p-1 text-slate-400 hover:text-white rounded"
                                            >
                                              <X className="w-3.5 h-3.5" />
                                            </button>
                                          </div>
                                          <div className="flex flex-wrap gap-1.5">
                                            {param.options.map((opt) => (
                                              <button
                                                key={opt}
                                                type="button"
                                                onClick={() => {
                                                  setClinicianAssessments(prev => ({ ...prev, [param.key]: opt }));
                                                  setEditingParam(null);
                                                }}
                                                className={`text-[11px] px-2 py-0.5 rounded-md border transition-all ${
                                                  clinicianAssessments[param.key] === opt
                                                    ? 'bg-amber-500/20 text-amber-300 border-amber-500/60 font-semibold'
                                                    : 'bg-dark-900 text-slate-300 border-slate-700 hover:border-amber-500/40 hover:text-white'
                                                }`}
                                              >
                                                {opt}
                                              </button>
                                            ))}
                                          </div>
                                          <div className="flex items-center gap-1.5 pt-1">
                                            <input
                                              type="text"
                                              value={customParamText}
                                              onChange={(e) => setCustomParamText(e.target.value)}
                                              placeholder="Or type custom assessment..."
                                              className="flex-1 bg-dark-900 border border-slate-700 focus:border-amber-500 focus:ring-1 focus:ring-amber-500 rounded-md px-2.5 py-1 text-xs text-amber-200 placeholder-slate-500 outline-none"
                                            />
                                            <button
                                              type="button"
                                              onClick={() => {
                                                if (customParamText.trim()) {
                                                  setClinicianAssessments(prev => ({ ...prev, [param.key]: customParamText.trim() }));
                                                }
                                                setEditingParam(null);
                                              }}
                                              className="px-2.5 py-1 text-xs bg-amber-600 hover:bg-amber-500 text-white rounded font-medium transition-colors"
                                            >
                                              Done
                                            </button>
                                            <button
                                              type="button"
                                              onClick={() => {
                                                setClinicianAssessments(prev => ({ ...prev, [param.key]: '' }));
                                                setEditingParam(null);
                                              }}
                                              className="px-2 py-1 text-xs text-slate-400 hover:text-rose-300 bg-dark-900 hover:bg-rose-500/10 border border-slate-700 rounded transition-colors"
                                              title="Clear to Not assessed"
                                            >
                                              Clear
                                            </button>
                                          </div>
                                        </div>
                                      ) : (
                                        <div className="space-y-1.5">
                                          {isAssessed ? (
                                            <div className="flex items-center justify-between gap-2">
                                              <span className="font-semibold text-emerald-300 text-xs flex items-center gap-1.5">
                                                <span className="text-emerald-400 font-bold">✓</span>
                                                <span>{currentAssessment}</span>
                                              </span>
                                              <button
                                                type="button"
                                                onClick={() => {
                                                  setEditingParam(param.key);
                                                  setCustomParamText(currentAssessment || '');
                                                }}
                                                className="px-2 py-0.5 text-[11px] text-slate-300 hover:text-white bg-dark-800 hover:bg-dark-700 rounded border border-slate-700 transition-colors font-medium"
                                              >
                                                Edit
                                              </button>
                                            </div>
                                          ) : (
                                            <div className="flex items-center justify-between gap-2">
                                              <span className="text-slate-400 text-xs italic">Not assessed</span>
                                              <button
                                                type="button"
                                                onClick={() => {
                                                  setEditingParam(param.key);
                                                  setCustomParamText('');
                                                }}
                                                className="px-2 py-0.5 text-[11px] text-amber-400 hover:text-amber-300 bg-amber-500/10 hover:bg-amber-500/20 rounded border border-amber-500/30 transition-colors font-medium"
                                              >
                                                Edit
                                              </button>
                                            </div>
                                          )}

                                          {/* Longitudinal Previous Assessment Support */}
                                          {previousAssessment && previousAssessment.value && (
                                            <div className="mt-1.5 pt-1.5 border-t border-slate-800 flex flex-wrap items-center justify-between gap-1 text-[11px] text-slate-400">
                                              <span className="text-slate-400">
                                                Previous: <strong className="text-slate-200">{previousAssessment.value}</strong>
                                                {previousAssessment.date && (
                                                  <span className="text-slate-500 ml-1">
                                                    ({new Date(previousAssessment.date).toLocaleDateString()})
                                                  </span>
                                                )}
                                              </span>
                                              <button
                                                type="button"
                                                onClick={() => setClinicianAssessments(prev => ({
                                                  ...prev,
                                                  [param.key]: previousAssessment.value
                                                }))}
                                                className="text-[10px] px-1.5 py-0.5 rounded bg-slate-800 hover:bg-slate-700 text-sky-300 hover:text-sky-200 border border-slate-700 transition-colors font-medium"
                                              >
                                                Keep previous assessment
                                              </button>
                                            </div>
                                          )}
                                        </div>
                                      )}
                                    </td>
                                  </tr>
                                );
                              })}
                            </tbody>
                          </table>
                        </div>
                      </div>

                      {/* Ahara & Vihara Compact Cards */}
                      <div className="grid sm:grid-cols-2 gap-4">
                        {/* 🍚 Ahara */}
                        <div className="glass-card p-4 rounded-2xl border border-slate-700/80 bg-dark-850/90 space-y-2.5">
                          <div className="flex items-center justify-between border-b border-slate-700/80 pb-2">
                            <span className="font-bold text-emerald-300 text-xs flex items-center gap-1.5">
                              <span>🍚 Ahara</span>
                            </span>
                            <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-sky-500/10 text-sky-300 border border-sky-500/20">
                              ● Patient reported
                            </span>
                          </div>
                          <div className="text-xs text-slate-300 space-y-1.5">
                            <div><strong className="text-slate-400">Diet:</strong> {summary.ayush_history?.ahara?.diet_type || 'Mixed'}</div>
                            <div><strong className="text-slate-400">Meal regularity:</strong> {summary.ayush_history?.ahara?.meal_regularity || 'Regular'}</div>
                            <div><strong className="text-slate-400">Appetite:</strong> {summary.ayush_history?.ahara?.appetite || 'Variable'}</div>
                            <div>
                              <strong className="text-slate-400">Digestion:</strong>{' '}
                              {typeof summary.ayush_history?.agni === 'object' && summary.ayush_history?.agni !== null
                                ? (summary.ayush_history.agni as any).patient_reported || 'Patient reported variable'
                                : String(summary.ayush_history?.agni || 'Patient reported variable')}
                            </div>
                            {summary.ayush_history?.ahara?.food_preferences && summary.ayush_history.ahara.food_preferences.length > 0 && (
                              <div><strong className="text-slate-400">Preferences:</strong> {summary.ayush_history.ahara.food_preferences.join(', ')}</div>
                            )}
                          </div>
                        </div>

                        {/* 🧘 Vihara */}
                        <div className="glass-card p-4 rounded-2xl border border-slate-700/80 bg-dark-850/90 space-y-2.5">
                          <div className="flex items-center justify-between border-b border-slate-700/80 pb-2">
                            <span className="font-bold text-teal-300 text-xs flex items-center gap-1.5">
                              <span>🧘 Vihara</span>
                            </span>
                            <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-sky-500/10 text-sky-300 border border-sky-500/20">
                              ● Patient reported
                            </span>
                          </div>
                          <div className="text-xs text-slate-300 space-y-1.5">
                            <div><strong className="text-slate-400">Physical activity:</strong> {summary.ayush_history?.vihara?.physical_activity || 'Moderate'}</div>
                            <div>
                              <strong className="text-slate-400">Sleep:</strong>{' '}
                              {typeof summary.ayush_history?.sleep === 'object' && summary.ayush_history?.sleep !== null
                                ? (summary.ayush_history.sleep as any).duration_hours || 'Disturbed'
                                : String(summary.ayush_history?.sleep || 'Disturbed')}
                            </div>
                            <div>
                              <strong className="text-slate-400">Bowel:</strong>{' '}
                              {typeof summary.ayush_history?.koshtha === 'object' && summary.ayush_history?.koshtha !== null
                                ? (summary.ayush_history.koshtha as any).patient_reported || 'Soft/frequent'
                                : String(summary.ayush_history?.koshtha || 'Soft/frequent')}
                            </div>
                            <div>
                              <strong className="text-slate-400">Triggers:</strong>{' '}
                              {summary.ayush_history?.current_complaint?.aggravating_factors || summary.ayush_history?.nidana?.patient_reported_triggers || 'Cold water, ice drinks, cold breeze'}
                            </div>
                          </div>
                        </div>
                      </div>

                      {/* AI-Synthesized Ayurvedic History Summary Card */}
                      <div className="glass-card p-4 rounded-2xl border border-slate-700/80 bg-dark-850/90 space-y-2">
                        <div className="flex items-center justify-between border-b border-slate-700/80 pb-2">
                          <span className="text-xs font-bold text-brand-sky flex items-center gap-1.5">
                            <Sparkles className="w-3.5 h-3.5 text-brand-teal" />
                            <span>AI-Synthesized Ayurvedic History</span>
                          </span>
                          <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-slate-800 text-slate-400 border border-slate-700">
                            SUMMARY ONLY
                          </span>
                        </div>
                        <p className="text-xs text-slate-300 leading-relaxed italic">
                          "{summary.ayush_history?.ai_synthesized_history || 'Patient reported cough/cold or breathing discomfort with recent onset. Patient also reported sensitivity to cold drinks/cold breeze, variable appetite, disturbed sleep and moderate physical activity.'}"
                        </p>
                        <p className="text-[11px] text-slate-400 pt-1 border-t border-slate-800">
                          <strong>AI summarizes patient-reported information only. It does not diagnose Prakriti, Vikriti, Dosha, Dhatu or disease.</strong>
                        </p>
                      </div>

                      {/* Clinician Assessment & Notes Form */}
                      <div className="glass-card p-4 sm:p-5 rounded-2xl border border-slate-700/80 bg-dark-850/90 space-y-4">
                        <div className="flex items-center justify-between border-b border-slate-700/80 pb-3">
                          <div className="flex items-center gap-2">
                            <Edit3 className="w-4 h-4 text-amber-400" />
                            <h3 className="text-sm font-bold text-white uppercase tracking-wider">
                              Clinician Assessment & Notes
                            </h3>
                          </div>
                          <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-amber-500/10 text-amber-300 border border-amber-500/20 font-bold">
                            ● Clinician assessed
                          </span>
                        </div>

                        <div className="space-y-3.5 text-xs">
                          <div>
                            <label className="font-semibold text-slate-300 block mb-1">
                              Clinical Assessment
                            </label>
                            <textarea
                              rows={2}
                              value={clinicianNotes.clinical_assessment}
                              onChange={(e) => setClinicianNotes(prev => ({ ...prev, clinical_assessment: e.target.value }))}
                              placeholder="Enter general clinical examination and observations..."
                              className="w-full bg-dark-950 border border-slate-700 rounded-xl p-3 text-xs text-white placeholder-slate-500 focus:border-amber-500 outline-none"
                            />
                          </div>

                          <div>
                            <label className="font-semibold text-amber-300 block mb-1">
                              Ayurvedic Clinician Assessment
                            </label>
                            <textarea
                              rows={2}
                              value={clinicianNotes.ayurvedic_assessment}
                              onChange={(e) => setClinicianNotes(prev => ({ ...prev, ayurvedic_assessment: e.target.value }))}
                              placeholder="Enter your clinical Ayurvedic assessment..."
                              className="w-full bg-dark-950 border border-slate-700 rounded-xl p-3 text-xs text-amber-200 placeholder-slate-500 focus:border-amber-500 outline-none"
                            />
                          </div>

                          <div className="grid sm:grid-cols-2 gap-3">
                            <div>
                              <label className="font-semibold text-slate-300 block mb-1">
                                Provisional Diagnosis
                              </label>
                              <input
                                type="text"
                                value={clinicianNotes.provisional_diagnosis}
                                onChange={(e) => setClinicianNotes(prev => ({ ...prev, provisional_diagnosis: e.target.value }))}
                                placeholder="E.g., Kasa (Vata-Kaphaja)..."
                                className="w-full bg-dark-950 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white placeholder-slate-500 focus:border-amber-500 outline-none"
                              />
                            </div>

                            <div>
                              <label className="font-semibold text-slate-300 block mb-1">
                                Differential Diagnosis
                              </label>
                              <input
                                type="text"
                                value={clinicianNotes.differential_diagnosis}
                                onChange={(e) => setClinicianNotes(prev => ({ ...prev, differential_diagnosis: e.target.value }))}
                                placeholder="E.g., Shwasa, Rajayakshma..."
                                className="w-full bg-dark-950 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white placeholder-slate-500 focus:border-amber-500 outline-none"
                              />
                            </div>
                          </div>

                          <div>
                            <label className="font-semibold text-slate-300 block mb-1">
                              Treatment Plan
                            </label>
                            <textarea
                              rows={2}
                              value={clinicianNotes.treatment_plan}
                              onChange={(e) => setClinicianNotes(prev => ({ ...prev, treatment_plan: e.target.value }))}
                              placeholder="E.g., Deepana-Pachana, Shamana aushadhi, Swedana..."
                              className="w-full bg-dark-950 border border-slate-700 rounded-xl p-3 text-xs text-white placeholder-slate-500 focus:border-amber-500 outline-none"
                            />
                          </div>

                          <div>
                            <label className="font-semibold text-slate-300 block mb-1">
                              Pathya-Apathya & Lifestyle Advice
                            </label>
                            <textarea
                              rows={2}
                              value={clinicianNotes.advice}
                              onChange={(e) => setClinicianNotes(prev => ({ ...prev, advice: e.target.value }))}
                              placeholder="E.g., Warm water, avoid cold items and daytime sleep, pranayama..."
                              className="w-full bg-dark-950 border border-slate-700 rounded-xl p-3 text-xs text-white placeholder-slate-500 focus:border-amber-500 outline-none"
                            />
                          </div>

                          <div className="grid sm:grid-cols-2 gap-3">
                            <div>
                              <label className="font-semibold text-slate-300 block mb-1">
                                Follow-up
                              </label>
                              <input
                                type="text"
                                value={clinicianNotes.follow_up}
                                onChange={(e) => setClinicianNotes(prev => ({ ...prev, follow_up: e.target.value }))}
                                placeholder="E.g., Review after 7 days..."
                                className="w-full bg-dark-950 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white placeholder-slate-500 focus:border-amber-500 outline-none"
                              />
                            </div>

                            <div>
                              <label className="font-semibold text-slate-300 block mb-1">
                                Additional Notes
                              </label>
                              <input
                                type="text"
                                value={clinicianNotes.additional_notes}
                                onChange={(e) => setClinicianNotes(prev => ({ ...prev, additional_notes: e.target.value }))}
                                placeholder="Optional notes..."
                                className="w-full bg-dark-950 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white placeholder-slate-500 focus:border-amber-500 outline-none"
                              />
                            </div>
                          </div>
                        </div>

                        {/* Save Clinician Assessment Primary Action */}
                        <div className="pt-3 flex flex-wrap items-center justify-between gap-3 border-t border-slate-700/80">
                          <div className="text-xs">
                            {assessmentSavedSuccess && (
                              <span className="text-emerald-400 font-bold flex items-center gap-1">
                                <Check className="w-3.5 h-3.5" />
                                <span>Assessment saved</span>
                              </span>
                            )}
                            {lastSavedInfo && (
                              <div className="text-[11px] text-slate-400">
                                Last saved: {lastSavedInfo.at} | Doctor: {lastSavedInfo.by}
                              </div>
                            )}
                          </div>

                          <button
                            onClick={() => saveAyushAssessmentMutation.mutate()}
                            disabled={saveAyushAssessmentMutation.isPending}
                            className="px-5 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white font-bold text-xs flex items-center gap-2 shadow-lg shadow-emerald-600/20 cursor-pointer disabled:opacity-50 transition-all"
                          >
                            <Save className="w-4 h-4" />
                            <span>{saveAyushAssessmentMutation.isPending ? 'Saving...' : '💾 Save Clinician Assessment'}</span>
                          </button>
                        </div>
                      </div>
                    </div>
                  ) : (
                    /* ── MODERN MEDICINE DOCTOR WORKFLOW ── */
                    <div className="space-y-4">
                      {/* Triage Banner */}
                      <div
                        className={`p-4 rounded-2xl border flex items-center gap-3 ${
                          summary.current_triage_flag === 'RED' || summary.current_triage_flag === 'HIGH' || summary.current_triage_flag === 'EMERGENCY'
                            ? 'bg-rose-500/10 border-rose-500/40 text-rose-400'
                            : 'bg-emerald-500/10 border-emerald-500/30 text-emerald-400'
                        }`}
                      >
                        <ShieldAlert className="w-6 h-6 shrink-0" />
                        <div>
                          <h4 className="font-extrabold text-sm">
                            TRIAGE STATUS: {summary.current_triage_flag} PRIORITY
                          </h4>
                          <p className="text-xs text-slate-300">
                            Synthesized strictly from patient intake questionnaire and verified laboratory records. Non-diagnostic overview.
                          </p>
                        </div>
                      </div>

                      {/* Incomplete Intake Status Banner */}
                      {summary.interview_status === 'INCOMPLETE' && (
                        <div className="p-4 rounded-2xl border border-amber-500/40 bg-amber-500/10 text-amber-300 flex items-center justify-between gap-3 shadow-md animate-fadeIn">
                          <div className="flex items-center gap-3">
                            <AlertTriangle className="w-6 h-6 text-amber-400 shrink-0" />
                            <div>
                              <h4 className="font-extrabold text-sm flex items-center gap-2">
                                <span>INTERVIEW STATUS: INCOMPLETE</span>
                                <span className="text-xs px-2.5 py-0.5 rounded-full bg-amber-500/20 border border-amber-500/40 text-amber-200 font-bold">
                                  Stopped Early by Patient
                                </span>
                              </h4>
                              <p className="text-xs text-slate-300 pt-0.5">
                                Completed: <strong className="text-amber-200 font-bold">{summary.completed_questions ?? 0}</strong> / <strong className="text-amber-200 font-bold">{summary.total_questions ?? 0}</strong> questions. Unanswered fields remain NOT_REPORTED.
                              </p>
                            </div>
                          </div>
                        </div>
                      )}

                      {/* Summary Cards */}
                      {[
                        { label: '🩺 Chief Complaint', val: summary.chief_complaint },
                        { label: '📖 History of Present Illness (HPI)', val: summary.hpi },
                        { label: '📋 Relevant Past Medical & Surgical History', val: summary.relevant_past_history },
                        { label: '🧪 Previous Investigations & Significant Lab Findings', val: summary.relevant_previous_investigations },
                        { label: '💉 Previous Treatments & Interventions', val: summary.previous_treatments },
                        { label: '👨‍👩‍👧 Family & Personal History', val: summary.family_personal_history },
                      ].map((sec, idx) => (
                        sec.val ? (
                          <div key={idx} className="glass-card p-5 rounded-2xl border border-slate-700/70 space-y-2 shadow-sm">
                            <span className="text-xs font-bold uppercase tracking-wider text-brand-sky block">
                              {sec.label}
                            </span>
                            <FormattedMarkdown text={sec.val} />
                          </div>
                        ) : null
                      ))}
                    </div>
                  )}

                  {/* Dual Card: Medications & Known Allergies */}
                  <div className="grid sm:grid-cols-2 gap-4">
                    <div className="glass-card p-5 rounded-2xl border border-sky-500/30 space-y-2">
                      <span className="text-xs font-bold uppercase tracking-wider text-brand-sky flex items-center gap-1.5">
                        <Pill className="w-4 h-4 text-brand-sky" />
                        <span>Current / Prior Medications</span>
                      </span>
                      {summary.medications && summary.medications.length > 0 ? (
                        <div className="text-xs text-slate-300 space-y-1">
                          {summary.medications.map((m, i) => (
                            <div key={i} className="flex items-start gap-2">
                              <span className="w-1.5 h-1.5 rounded-full bg-brand-sky mt-1.5 shrink-0" />
                              <div className="flex-1">
                                <FormattedMarkdown text={m} />
                              </div>
                            </div>
                          ))}
                        </div>
                      ) : (
                        <p className="text-xs text-slate-500">None documented in current records</p>
                      )}
                    </div>

                    <div className="glass-card p-5 rounded-2xl border border-rose-500/40 bg-rose-950/10 space-y-2">
                      <span className="text-xs font-bold uppercase tracking-wider text-rose-400 flex items-center gap-1.5">
                        <AlertTriangle className="w-4 h-4 text-rose-400" />
                        <span>Known Drug Allergies</span>
                      </span>
                      {summary.allergies && summary.allergies.length > 0 ? (
                        <div className="text-xs text-rose-300 space-y-1 font-bold">
                          {summary.allergies.map((a, i) => (
                            <div key={i} className="flex items-start gap-2">
                              <span className="text-rose-400">⚠️</span>
                              <div className="flex-1">
                                <FormattedMarkdown text={a} />
                              </div>
                            </div>
                          ))}
                        </div>
                      ) : (
                        <p className="text-xs text-emerald-400 font-semibold flex items-center gap-1">
                          <Check className="w-3.5 h-3.5" />
                          <span>No known drug allergies documented</span>
                        </p>
                      )}
                    </div>
                  </div>

                  {/* Grounding Sources */}
                  {summary.sources && summary.sources.length > 0 && (
                    <div className="p-4 rounded-2xl bg-dark-800/80 border border-slate-700 text-xs text-slate-400">
                      <span className="font-bold text-slate-300 block mb-2">📎 Grounding Sources Used:</span>
                      <div className="flex flex-wrap gap-2">
                        {summary.sources.map((s, i) => (
                          <span key={i} className="px-2.5 py-1 rounded-lg bg-dark-700 border border-slate-600 font-mono text-[11px] text-brand-sky">
                            {s.source_id} ({(s as any).type || (s as any).source_type || 'EMR'})
                          </span>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              ) : (
                <div className="glass-card p-8 rounded-3xl text-center text-slate-400 text-sm space-y-3">
                  <FileText className="w-10 h-10 text-slate-600 mx-auto" />
                  <p>No clinical summary recorded yet for this patient.</p>
                  <p className="text-xs text-slate-500">Patient needs to complete symptom intake or have clinical history uploaded.</p>
                </div>
              )}
            </div>
          )}

          {/* ── TAB 2: RAG AI CLINICAL RECORDS SEARCH ── */}
          {activeTab === 'rag' && (
            <div className="glass-card p-6 rounded-3xl border border-slate-700/80 space-y-6 shadow-xl">
              <div>
                <h3 className="font-bold text-white text-base flex items-center gap-2">
                  <Sparkles className="w-5 h-5 text-brand-teal" />
                  <span>AI Patient Record Intelligence (RAG Search)</span>
                </h3>
                <p className="text-xs text-slate-400 mt-1">
                  Query the patient's entire longitudinal history, lab results, discharge summaries, and prescriptions using grounded vector search.
                </p>
              </div>

              {/* Quick Prompt Badges */}
              <div className="flex flex-wrap gap-2">
                {[
                  'What are the patient’s latest blood test results?',
                  'Summarize all past complaints and duration.',
                  'Does the patient have hypertension or diabetes?',
                  'What medications were prescribed previously?',
                ].map((q, idx) => (
                  <button
                    key={idx}
                    onClick={() => {
                      setRagQuery(q);
                      handleRagSearch(q);
                    }}
                    className="px-3 py-1.5 rounded-xl bg-dark-700/80 hover:bg-brand-primary/20 hover:border-brand-primary/40 border border-slate-700 text-slate-300 text-xs transition-all text-left cursor-pointer"
                  >
                    💡 {q}
                  </button>
                ))}
              </div>

              {/* Query Input with Live Voice Search */}
              <div className="flex gap-2">
                <div className="relative flex-1">
                  <input
                    type="text"
                    value={ragQuery}
                    onChange={(e) => setRagQuery(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && handleRagSearch()}
                    placeholder="Ask any question about this patient's medical records (or tap mic to speak)..."
                    className="w-full pl-4 pr-12 py-3 rounded-xl bg-dark-700/90 border border-slate-700 text-white placeholder-slate-500 text-xs focus:outline-none focus:border-brand-primary"
                  />
                  <button
                    type="button"
                    onClick={ragVoiceRecording ? stopRagVoiceSearch : startRagVoiceSearch}
                    className={`absolute right-2.5 top-1/2 -translate-y-1/2 p-1.5 rounded-lg transition-all ${
                      ragVoiceRecording
                        ? 'bg-rose-500 text-white animate-pulse'
                        : 'bg-dark-600 hover:bg-brand-primary/20 text-brand-sky hover:text-white'
                    }`}
                    title={ragVoiceRecording ? 'Listening... click to stop' : 'Speak search query'}
                  >
                    {ragVoiceRecording ? <MicOff className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
                  </button>
                </div>
                <button
                  onClick={() => handleRagSearch()}
                  disabled={ragLoading || !ragQuery.trim()}
                  className="px-5 py-3 rounded-xl font-bold bg-brand-primary hover:bg-sky-400 text-white text-xs transition-all disabled:opacity-50 flex items-center gap-2 cursor-pointer shadow-md shadow-sky-500/20"
                >
                  {ragLoading ? (
                    <span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  ) : (
                    <Sparkles className="w-4 h-4" />
                  )}
                  <span>Search EMR</span>
                </button>
              </div>

              {/* RAG Answer Display */}
              {ragResult && (
                <div className="p-5 rounded-2xl bg-dark-900/90 border border-teal-500/30 space-y-4 animate-fadeIn">
                  <div className="flex items-center justify-between">
                    <span className="font-bold text-teal-400 text-xs uppercase tracking-wider flex items-center gap-1.5">
                      <Sparkles className="w-3.5 h-3.5" />
                      <span>Synthesized Clinical Answer:</span>
                    </span>
                  </div>

                  <div className="text-sm text-slate-200 leading-relaxed">
                    <FormattedMarkdown text={ragResult.answer} />
                  </div>

                  {ragResult.sources && ragResult.sources.length > 0 && (
                    <div className="pt-3 border-t border-slate-800 space-y-2">
                      <span className="text-[11px] font-bold text-slate-400 block">Verified EMR Grounding Sources:</span>
                      <div className="space-y-2">
                        {ragResult.sources.map((s: any, idx: number) => (
                          <div key={idx} className="p-3 rounded-xl bg-dark-800 border border-slate-700/70 text-xs text-slate-300">
                            <div className="flex items-center justify-between font-mono text-[11px] text-brand-sky mb-1">
                              <span>📄 {s.source_id} ({s.source_type || s.type || 'Document'})</span>
                              {s.document_date && <span>{s.document_date}</span>}
                            </div>
                            {(s.snippet || s.excerpt || s.content) && (
                              <p className="text-slate-400 italic text-[11px]">
                                "{s.snippet || s.excerpt || s.content}"
                              </p>
                            )}
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}

          {/* ── TAB 3: VISIT HISTORY ── */}
          {activeTab === 'visits' && (
            <div className="space-y-4">
              {loadingVisits ? (
                <CardSkeleton />
              ) : !visits || visits.length === 0 ? (
                <div className="glass-card p-8 rounded-3xl text-center text-slate-400 text-sm space-y-3">
                  <Calendar className="w-10 h-10 text-slate-600 mx-auto" />
                  <p>No visits recorded for this patient.</p>
                  <button
                    onClick={() => createVisitMutation.mutate()}
                    className="px-4 py-2 rounded-xl bg-brand-primary text-white text-xs font-bold"
                  >
                    + Create First Visit
                  </button>
                </div>
              ) : (
                visits.map((v) => {
                  const isExpanded = expandedVisitId === v.visit_id;
                  const isCurrent = currentVisitId === v.visit_id;

                  return (
                    <div
                      key={v.visit_id}
                      className={`glass-card p-5 rounded-2xl border transition-all space-y-3 ${
                        isCurrent
                          ? 'border-brand-primary/80 bg-brand-primary/5 shadow-md shadow-sky-500/10'
                          : 'border-slate-700/70'
                      }`}
                    >
                      <div className="flex items-center justify-between flex-wrap gap-2">
                        <div className="flex items-center gap-3">
                          <h4 className="font-bold text-white text-sm flex items-center gap-2">
                            <span>🗓️ Visit {v.visit_id}</span>
                            <span className="text-xs text-slate-400">({v.visit_date?.slice(0, 10)})</span>
                          </h4>
                          {isCurrent && (
                            <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-brand-primary/20 text-brand-sky border border-brand-primary/40">
                              {v.status === 'COMPLETED' ? 'Selected Record' : 'Active Consultation'}
                            </span>
                          )}
                        </div>

                        <div className="flex items-center gap-2">
                          <span className={`px-2.5 py-0.5 rounded-full text-xs font-bold ${
                            v.priority === 'RED' || v.priority === 'HIGH' || v.priority === 'EMERGENCY'
                              ? 'bg-rose-500/20 text-rose-400 border border-rose-500/40'
                              : 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/40'
                          }`}>
                            {v.priority || 'NORMAL'}
                          </span>

                          <span className="px-2.5 py-0.5 rounded-full text-xs font-bold bg-dark-700 text-slate-300 border border-slate-600">
                            {v.status || 'WAITING'}
                          </span>

                          <button
                            onClick={() => setExpandedVisitId(isExpanded ? null : v.visit_id)}
                            className="p-1.5 rounded-lg bg-dark-700 hover:bg-dark-600 text-slate-300"
                            title={isExpanded ? 'Collapse' : 'Expand Details'}
                          >
                            {isExpanded ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                          </button>
                        </div>
                      </div>

                      <div className="text-xs text-slate-300 flex flex-wrap gap-4">
                        <span><strong>Department:</strong> {v.department || 'General Medicine'}</span>
                        <span><strong>Attending:</strong> {v.doctor_name || 'Dr. A. Sharma'}</span>
                        <span><strong>Chief Complaint:</strong> {v.chief_complaint || 'Routine consultation'}</span>
                      </div>

                      {/* Expandable Visit Detail */}
                      {isExpanded && (
                        <div className="mt-3 pt-3 border-t border-slate-700/60 space-y-3 animate-fadeIn text-xs">
                          {v.clinical_history && (
                            <div className="p-3 rounded-xl bg-dark-800/80 border border-slate-700/70 space-y-1">
                              <span className="font-bold text-brand-sky block">Clinical Intake Details:</span>
                              <pre className="text-[11px] text-slate-300 whitespace-pre-wrap font-sans">
                                {JSON.stringify(v.clinical_history, null, 2)}
                              </pre>
                            </div>
                          )}

                          {v.prescriptions && v.prescriptions.length > 0 && (
                            <div className="space-y-2">
                              <span className="font-bold text-slate-300 block">Prescriptions in this visit:</span>
                              {v.prescriptions.map((p) => (
                                <div key={p.prescription_id} className="p-3 rounded-xl bg-dark-800 border border-slate-700 flex items-center justify-between">
                                  <div>
                                    <span className="font-mono font-bold text-brand-sky">{p.prescription_id}</span>
                                    <span className="text-slate-400 ml-2">({p.status})</span>
                                  </div>
                                  <button
                                    onClick={() => downloadPrescriptionPDF(p.prescription_id)}
                                    className="px-2.5 py-1 rounded-lg bg-emerald-600/80 hover:bg-emerald-500 text-white text-[11px] font-bold flex items-center gap-1"
                                  >
                                    <Download className="w-3 h-3" />
                                    <span>Download PDF</span>
                                  </button>
                                </div>
                              ))}
                            </div>
                          )}
                        </div>
                      )}
                    </div>
                  );
                })
              )}
            </div>
          )}

          {/* ── TAB 4: MEDICAL DOCUMENTS & OCR ── */}
          {activeTab === 'docs' && (
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <span className="text-xs text-slate-400">
                  All laboratory investigations, radiographs, and clinical documents uploaded for this patient.
                </span>
                <button
                  onClick={() => refetchDocs()}
                  className="px-3 py-1.5 rounded-xl bg-dark-700 hover:bg-dark-600 text-brand-sky border border-slate-700 text-xs font-bold flex items-center gap-1.5 transition-all cursor-pointer"
                >
                  <RefreshCw className="w-3 h-3" />
                  <span>Refresh Documents</span>
                </button>
              </div>

              {loadingDocs ? (
                <CardSkeleton />
              ) : !documents || documents.length === 0 ? (
                <div className="glass-card p-8 rounded-3xl text-center text-slate-400 text-sm space-y-2">
                  <FileText className="w-10 h-10 text-slate-600 mx-auto" />
                  <p>No diagnostic documents uploaded for this patient yet.</p>
                </div>
              ) : (
                documents.map((doc) => {
                  const tests = doc.structured_data?.tests || [];
                  const abnormalTests = tests.filter(
                    (t) => t.status === 'HIGH' || t.status === 'LOW' || t.status === 'CRITICAL' || t.status === 'ABNORMAL'
                  );

                  return (
                    <div key={doc.document_id} className="glass-card p-5 rounded-2xl border border-slate-700/70 space-y-4 shadow-sm">
                      <div className="flex items-center justify-between flex-wrap gap-2">
                        <div>
                          <span className="font-bold text-white text-sm">📑 {doc.document_type}</span>
                          <span className="ml-2 px-2 py-0.5 rounded bg-brand-primary/20 text-brand-sky font-mono text-xs">
                            {doc.document_id}
                          </span>
                          {doc.document_date && (
                            <span className="ml-2 text-xs text-slate-400">
                              ({doc.document_date.slice(0, 10)})
                            </span>
                          )}
                        </div>
                        <div className="flex items-center gap-3">
                          <span className="text-xs text-slate-400">
                            OCR: <strong>{((doc.ocr_confidence || 1) * 100).toFixed(1)}%</strong>
                          </span>
                          <button
                            type="button"
                            onClick={() => downloadDocumentFile(doc.document_id, `${doc.document_type || 'Document'}_${doc.document_id}.pdf`)}
                            className="px-3 py-1.5 rounded-lg bg-dark-700 hover:bg-dark-600 text-brand-sky border border-slate-700 text-xs font-bold flex items-center gap-1.5 transition-all cursor-pointer shadow-sm"
                          >
                            <Download className="w-3.5 h-3.5" />
                            <span>Download / View</span>
                          </button>
                        </div>
                      </div>

                      {/* Abnormal parameters highlighted box */}
                      {abnormalTests.length > 0 && (
                        <div className="p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/30 text-xs text-rose-300 space-y-1">
                          <strong className="block font-bold text-rose-400">⚠️ {abnormalTests.length} Abnormal / Out-of-Range Parameter(s) Detected:</strong>
                          <div className="flex flex-wrap gap-2.5 pt-1">
                            {abnormalTests.map((t, idx) => {
                              const v = t.result_value ?? t.value ?? t.numeric_value ?? t.val ?? '';
                              return (
                                <span key={idx} className="font-semibold bg-rose-500/20 px-2.5 py-1 rounded-lg border border-rose-500/40 text-xs flex items-center gap-1.5">
                                  <span>•</span>
                                  <span>{t.test_name}:</span>
                                  <strong className="text-white font-mono">{v ? `${v} ${t.unit || ''}`.trim() : 'Abnormal'}</strong>
                                  <span className="text-rose-400 font-bold">({t.status})</span>
                                </span>
                              );
                            })}
                          </div>
                        </div>
                      )}

                      {/* Test parameters with HIGH/LOW badges */}
                      {tests.length > 0 && (
                        <div className="overflow-x-auto">
                          <table className="w-full text-left text-xs">
                            <thead>
                              <tr className="border-b border-slate-700 text-slate-400">
                                <th className="py-2.5 font-bold">Test Name</th>
                                <th className="py-2.5 font-bold">Value</th>
                                <th className="py-2.5 font-bold">Reference Range</th>
                                <th className="py-2.5 font-bold">Clinical Flag</th>
                              </tr>
                            </thead>
                            <tbody className="divide-y divide-slate-800">
                              {tests.map((t, i) => {
                                const v = t.result_value ?? t.value ?? t.numeric_value ?? t.val;
                                const valStr = v !== undefined && v !== null && v !== '' ? String(v) : '—';

                                return (
                                  <tr key={i} className="hover:bg-dark-700/30 transition-colors">
                                    <td className="py-2.5 font-semibold text-slate-200">{t.test_name}</td>
                                    <td className="py-2.5 font-mono text-brand-sky font-bold">
                                      {valStr} {t.unit || ''}
                                    </td>
                                    <td className="py-2.5 text-slate-400">{t.reference_range || 'N/A'}</td>
                                    <td className="py-2.5">
                                      <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold ${
                                        t.status === 'HIGH' || t.status === 'CRITICAL'
                                          ? 'bg-rose-500/20 text-rose-400 border border-rose-500/40'
                                          : t.status === 'LOW'
                                          ? 'bg-amber-500/20 text-amber-400 border border-amber-500/40'
                                          : 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/40'
                                      }`}>
                                        {t.status || 'NORMAL'}
                                      </span>
                                    </td>
                                  </tr>
                                );
                              })}
                            </tbody>
                          </table>
                        </div>
                      )}
                    </div>
                  );
                })
              )}
            </div>
          )}

          {/* ── TAB 5: BIOMARKER TRENDS ── */}
          {activeTab === 'trends' && (
            <div className="glass-card p-6 rounded-3xl border border-slate-700/80 space-y-6 shadow-xl">
              <div>
                <h3 className="font-bold text-white text-base flex items-center gap-2">
                  <Activity className="w-5 h-5 text-brand-sky" />
                  <span>Longitudinal Biomarker & Lab Trends</span>
                </h3>
                <p className="text-xs text-slate-400 mt-1">
                  Chronological progression of repeated diagnostic parameters across all verified patient records.
                </p>
              </div>

              {labTrendKeys.length === 0 ? (
                <div className="p-8 text-center text-xs text-slate-400 space-y-2">
                  <Activity className="w-8 h-8 text-slate-600 mx-auto" />
                  <p>No repeated laboratory parameters found in uploaded documents.</p>
                  <p className="text-slate-500">Upload multiple lab reports to generate trend curves.</p>
                </div>
              ) : (
                <div className="space-y-6">
                  {/* Parameter Selector */}
                  <div className="flex flex-wrap items-center gap-3">
                    <label className="text-xs font-bold text-slate-300">Select Parameter:</label>
                    <select
                      value={selectedLabParam}
                      onChange={(e) => setSelectedLabParam(e.target.value)}
                      className="px-3.5 py-2 rounded-xl bg-dark-700 border border-slate-700 text-xs text-white focus:outline-none focus:border-brand-primary"
                    >
                      {labTrendKeys.map((k) => (
                        <option key={k} value={k}>
                          {k} ({labTrends[k].length} data point{labTrends[k].length > 1 ? 's' : ''})
                        </option>
                      ))}
                    </select>
                  </div>

                  {/* Summary Metric Cards */}
                  {selectedLabParam && labTrends[selectedLabParam] && (
                    <div className="space-y-4">
                      {(() => {
                        const pts = labTrends[selectedLabParam];
                        const latest = pts[pts.length - 1];
                        const baseline = pts[0];
                        const delta = latest.value - baseline.value;

                        return (
                          <>
                            <div className="grid sm:grid-cols-3 gap-4">
                              <div className="p-4 rounded-2xl bg-dark-700/60 border border-slate-700 text-center">
                                <span className="text-xs text-slate-400 block mb-1">Latest Value ({latest.date})</span>
                                <span className="text-2xl font-extrabold text-brand-sky">
                                  {latest.value} {latest.unit}
                                </span>
                                <span className={`text-[10px] font-bold block mt-1 ${
                                  latest.status === 'HIGH' ? 'text-rose-400' : latest.status === 'LOW' ? 'text-amber-400' : 'text-emerald-400'
                                }`}>
                                  {latest.status} (Ref: {latest.reference_range})
                                </span>
                              </div>

                              <div className="p-4 rounded-2xl bg-dark-700/60 border border-slate-700 text-center">
                                <span className="text-xs text-slate-400 block mb-1">Baseline ({baseline.date})</span>
                                <span className="text-2xl font-extrabold text-slate-200">
                                  {baseline.value} {baseline.unit}
                                </span>
                                <span className="text-[10px] text-slate-400 block mt-1">
                                  Initial Document
                                </span>
                              </div>

                              <div className="p-4 rounded-2xl bg-dark-700/60 border border-slate-700 text-center">
                                <span className="text-xs text-slate-400 block mb-1">Longitudinal Delta</span>
                                <span className={`text-2xl font-extrabold ${delta > 0 ? 'text-rose-400' : delta < 0 ? 'text-emerald-400' : 'text-slate-300'}`}>
                                  {delta > 0 ? `+${delta.toFixed(2)}` : delta.toFixed(2)} {latest.unit}
                                </span>
                                <span className="text-[10px] text-slate-400 block mt-1">
                                  Net Progression
                                </span>
                              </div>
                            </div>

                            {/* Chronological points list */}
                            <div className="p-4 rounded-2xl bg-dark-800 border border-slate-700 space-y-2">
                              <span className="text-xs font-bold text-slate-300 block">Chronological Progression:</span>
                              <div className="space-y-2">
                                {pts.map((pt, idx) => (
                                  <div key={idx} className="flex items-center justify-between p-2.5 rounded-xl bg-dark-700/70 border border-slate-700 text-xs">
                                    <div className="flex items-center gap-3">
                                      <span className="font-mono text-brand-sky font-bold">{pt.date}</span>
                                      <span className="text-slate-300">{selectedLabParam}: <strong>{pt.value} {pt.unit}</strong></span>
                                    </div>
                                    <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold ${
                                      pt.status === 'HIGH' ? 'bg-rose-500/20 text-rose-400' : pt.status === 'LOW' ? 'bg-amber-500/20 text-amber-400' : 'bg-emerald-500/20 text-emerald-400'
                                    }`}>
                                      {pt.status}
                                    </span>
                                  </div>
                                ))}
                              </div>
                            </div>
                          </>
                        );
                      })()}
                    </div>
                  )}
                </div>
              )}
            </div>
          )}

          {/* ── TAB 6: PRESCRIPTIONS & LIVE VOICE DICTATION STUDIO ── */}
          {activeTab === 'rx' && (
            <div className="glass-card p-6 sm:p-8 rounded-3xl border border-slate-700/80 space-y-6 shadow-xl">
              {/* Studio Header */}
              <div className="flex items-center justify-between flex-wrap gap-4 border-b border-slate-700/60 pb-4">
                <div>
                  <h3 className="font-bold text-white text-base sm:text-lg flex items-center gap-2">
                    <Pill className="w-5 h-5 text-brand-teal" />
                    <span>Prescription Dictation & Real-Time Audio Transcription</span>
                  </h3>
                  <p className="text-xs text-slate-400 mt-0.5">
                    Dictate medication regimens naturally (e.g., "Dolo 650 mg twice daily for 3 days"). Real-time speech-to-text prints words live as you speak.
                  </p>
                </div>

                {/* Language Selector for Doctor */}
                <div className="flex items-center gap-2 bg-dark-800/80 p-1.5 rounded-2xl border border-slate-700">
                  <span className="text-[11px] font-bold text-slate-400 pl-2 flex items-center gap-1">
                    <Globe className="w-3.5 h-3.5 text-brand-sky" />
                    <span>Dictation Language:</span>
                  </span>
                  <select
                    value={docLang}
                    onChange={(e) => setDocLang(e.target.value as any)}
                    className="px-2.5 py-1 rounded-xl bg-dark-700 text-xs font-semibold text-white border border-slate-600 focus:outline-none focus:border-brand-primary"
                  >
                    <option value="en-IN">🇮🇳 English (India / Medical)</option>
                    <option value="en-US">🇺🇸 English (US)</option>
                    <option value="te-IN">🇮🇳 Telugu (తెలుగు)</option>
                    <option value="hi-IN">🇮🇳 Hindi (हिन्दी)</option>
                  </select>
                </div>
              </div>

              {/* 🎙️ Voice Visualizer & Real-Time Live Streaming Audio Transcription Panel */}
              <div className="p-6 rounded-2xl bg-dark-900/90 border border-sky-500/30 text-center space-y-5 shadow-xl shadow-sky-500/5">
                {/* Live Microphone Status Beacon */}
                <div className="flex items-center justify-between px-2 flex-wrap gap-2">
                  <div className="flex items-center gap-2">
                    <span className={`w-3 h-3 rounded-full ${isDictating ? 'bg-rose-500 animate-ping' : 'bg-slate-600'}`} />
                    <span className="text-xs font-bold uppercase tracking-wider text-slate-300">
                      {isDictating ? (
                        <span className="text-rose-400">🟢 Doctor Mic Active • Live Transcribing ({docLang})... Speak now</span>
                      ) : (
                        <span className="text-slate-400">Doctor Voice AI Ready</span>
                      )}
                    </span>
                  </div>
                  <span className="text-[11px] px-3 py-1 rounded-full bg-brand-primary/20 text-brand-sky border border-brand-primary/30 font-semibold flex items-center gap-1.5">
                    <Activity className="w-3.5 h-3.5 text-brand-teal" />
                    <span>Continuous Speech-to-Text</span>
                  </span>
                </div>

                {/* Animated Audio Equalizer Sound Waves */}
                <div className="flex justify-center items-center gap-1.5 h-10 py-1">
                  {isDictating ? (
                    <>
                      <span className="w-1.5 bg-brand-sky rounded-full animate-wave-1" />
                      <span className="w-1.5 bg-brand-primary rounded-full animate-wave-2" />
                      <span className="w-1.5 bg-rose-500 rounded-full animate-wave-3" />
                      <span className="w-1.5 bg-brand-teal rounded-full animate-wave-4" />
                      <span className="w-1.5 bg-brand-sky rounded-full animate-wave-5" />
                      <span className="w-1.5 bg-rose-500 rounded-full animate-wave-2" />
                      <span className="w-1.5 bg-brand-primary rounded-full animate-wave-4" />
                      <span className="w-1.5 bg-emerald-400 rounded-full animate-wave-1" />
                      <span className="w-1.5 bg-brand-sky rounded-full animate-wave-3" />
                    </>
                  ) : (
                    <span className="text-xs text-slate-500 font-medium">Click microphone button below to start dictating medications or clinical instructions</span>
                  )}
                </div>

                {/* Main Interactive Dictation Buttons */}
                <div className="flex justify-center items-center flex-wrap gap-3">
                  <button
                    onClick={isDictating ? stopDocDictation : startDocDictation}
                    className={`px-6 py-3 rounded-2xl font-bold flex items-center gap-2.5 transition-all cursor-pointer ${
                      isDictating
                        ? 'bg-rose-500 hover:bg-rose-600 text-white shadow-xl shadow-rose-500/40 animate-pulse active:scale-95'
                        : 'bg-gradient-to-r from-brand-primary to-brand-teal hover:from-sky-400 hover:to-teal-400 text-white shadow-xl shadow-sky-500/25 hover:scale-105 active:scale-95'
                    }`}
                  >
                    {isDictating ? (
                      <>
                        <MicOff className="w-5 h-5" />
                        <span className="text-xs sm:text-sm">⏹️ Finish Dictation</span>
                      </>
                    ) : (
                      <>
                        <Mic className="w-5 h-5 animate-bounce" />
                        <span className="text-xs sm:text-sm">🎙️ Start Voice Dictation (Live Speech-to-Text)</span>
                      </>
                    )}
                  </button>

                  {/* Groq Whisper High-Accuracy Refinement Button */}
                  <button
                    onClick={handleWhisperRefine}
                    disabled={whisperTranscribeMutation.isPending || isDictating}
                    className="px-4 py-3 rounded-2xl bg-dark-700 hover:bg-dark-600 text-brand-sky text-xs font-bold border border-slate-700 flex items-center gap-1.5 transition-all cursor-pointer disabled:opacity-50"
                    title="Run Groq Whisper-large-v3-turbo for precision medical drug spelling"
                  >
                    {whisperTranscribeMutation.isPending ? (
                      <RefreshCw className="w-4 h-4 animate-spin text-brand-sky" />
                    ) : (
                      <FileAudio className="w-4 h-4 text-brand-sky" />
                    )}
                    <span>{whisperTranscribeMutation.isPending ? 'Transcribing with Whisper...' : '⚡ Refine with Whisper ASR'}</span>
                  </button>

                  {/* Clear Button */}
                  {dictationText && (
                    <button
                      onClick={() => {
                        setDictationText('');
                        setDocTranscriptInterim('');
                        latestDictationTextRef.current = '';
                        accumulatedDocFinalRef.current = '';
                      }}
                      className="px-3.5 py-3 rounded-2xl bg-dark-800 hover:bg-dark-700 text-slate-400 hover:text-rose-400 text-xs font-bold border border-slate-700 transition-all cursor-pointer"
                      title="Clear transcript"
                    >
                      <RotateCcw className="w-4 h-4" />
                    </button>
                  )}
                </div>

                {/* 📄 Real-Time Streaming Live Voice Printing Box */}
                <div className="p-4 sm:p-5 rounded-2xl bg-dark-800/95 border border-slate-700 text-left min-h-[85px] flex flex-col justify-center transition-all shadow-inner">
                  <div className="text-[10px] font-bold uppercase tracking-wider text-brand-sky mb-1.5 flex items-center justify-between">
                    <div className="flex items-center gap-1.5">
                      <Activity className="w-3.5 h-3.5 text-brand-teal" />
                      <span>Live Voice Stream (Printing as you talk):</span>
                    </div>
                    {isDictating && (
                      <span className="text-rose-400 font-mono text-[10px] animate-pulse">● REC LIVE</span>
                    )}
                  </div>

                  <div className="text-xs sm:text-sm font-semibold text-white leading-relaxed">
                    {docTranscriptInterim || dictationText ? (
                      <span className="text-brand-sky animate-fadeIn font-mono">
                        "{docTranscriptInterim || dictationText}"
                        {isDictating && <span className="inline-block w-2 h-4 bg-brand-sky ml-1 animate-pulse align-middle" />}
                      </span>
                    ) : (
                      <span className="text-slate-500 italic text-xs">
                        Say medication names and instructions (e.g. "Dolo 650 mg twice daily for 3 days after food. Pantoprazole 40 mg once daily before breakfast"). Words will print live on screen in real-time...
                      </span>
                    )}
                  </div>
                </div>
              </div>

              {/* Dictation Input & AI Parse Toolbar */}
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <label className="block text-xs font-semibold text-slate-300">Dictation Transcript / Prescription Instructions</label>
                  <span className="text-[11px] text-slate-400">Edit text freely or click 'Parse Medications with AI'</span>
                </div>
                <textarea
                  rows={3}
                  value={dictationText}
                  onChange={(e) => {
                    setDictationText(e.target.value);
                    setDocTranscriptInterim(e.target.value);
                    latestDictationTextRef.current = e.target.value;
                  }}
                  placeholder="e.g. Dolo 650 mg twice daily for 3 days after food. Amoxicillin 500 mg thrice daily for 5 days."
                  className="w-full p-3.5 rounded-xl bg-dark-700/80 border border-slate-700 text-white text-xs focus:outline-none focus:border-brand-primary"
                />
              </div>

              {/* Action buttons & Presets */}
              <div className="flex flex-wrap items-center justify-between gap-3">
                <button
                  onClick={() => parseDictationMutation.mutate(dictationText)}
                  disabled={parseDictationMutation.isPending || !dictationText.trim()}
                  className="px-5 py-2.5 rounded-xl font-bold bg-brand-teal hover:bg-teal-400 text-white text-xs transition-all disabled:opacity-50 flex items-center gap-2 cursor-pointer shadow-md shadow-teal-500/20"
                >
                  {parseDictationMutation.isPending ? (
                    <RefreshCw className="w-4 h-4 animate-spin" />
                  ) : (
                    <Sparkles className="w-4 h-4" />
                  )}
                  <span>Parse Medications with AI (Groq)</span>
                </button>

                {/* Quick Prescription Presets */}
                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-xs text-slate-400 font-semibold">Quick Presets:</span>
                  <button
                    onClick={() => applyPreset('fever')}
                    className="px-2.5 py-1 rounded-lg bg-dark-700 hover:bg-dark-600 text-slate-300 text-[11px] font-semibold border border-slate-700 cursor-pointer"
                  >
                    🤒 Fever (Dolo 650)
                  </button>
                  <button
                    onClick={() => applyPreset('infection')}
                    className="px-2.5 py-1 rounded-lg bg-dark-700 hover:bg-dark-600 text-slate-300 text-[11px] font-semibold border border-slate-700 cursor-pointer"
                  >
                    🦠 Antibiotic
                  </button>
                  <button
                    onClick={() => applyPreset('cough')}
                    className="px-2.5 py-1 rounded-lg bg-dark-700 hover:bg-dark-600 text-slate-300 text-[11px] font-semibold border border-slate-700 cursor-pointer"
                  >
                    🫁 Cough / Allergy
                  </button>
                  <button
                    onClick={() => applyPreset('diabetes')}
                    className="px-2.5 py-1 rounded-lg bg-dark-700 hover:bg-dark-600 text-slate-300 text-[11px] font-semibold border border-slate-700 cursor-pointer"
                  >
                    🩸 Diabetes
                  </button>
                </div>
              </div>

              {/* Editable Medication Table */}
              <div className="space-y-3 pt-2">
                <div className="flex items-center justify-between">
                  <h4 className="font-bold text-white text-xs uppercase tracking-wider text-slate-400">
                    Prescribed Medication Items ({prescriptionItems.length})
                  </h4>
                  <button
                    onClick={() =>
                      setPrescriptionItems([
                        ...prescriptionItems,
                        { medicine_name: '', dose: '', route: 'Oral', frequency: '', duration: '', instructions: '' },
                      ])
                    }
                    className="px-3 py-1.5 rounded-lg bg-dark-700 hover:bg-dark-600 text-xs font-semibold text-brand-sky border border-slate-700 flex items-center gap-1 cursor-pointer"
                  >
                    <Plus className="w-3.5 h-3.5" />
                    <span>Add Medication</span>
                  </button>
                </div>

                <div className="space-y-2">
                  {prescriptionItems.length === 0 && (
                    <div className="p-8 rounded-2xl bg-dark-700/30 border border-dashed border-slate-700 text-center space-y-2">
                      <Pill className="w-8 h-8 text-slate-500 mx-auto" />
                      <p className="text-xs font-semibold text-slate-300">No medications added yet</p>
                      <p className="text-[11px] text-slate-500 max-w-sm mx-auto">
                        Speak into the microphone above to dictate prescriptions with AI, or click <strong>+ Add Medication</strong> to write manually.
                      </p>
                    </div>
                  )}
                  {prescriptionItems.map((item, idx) => (
                    <div key={idx} className="grid grid-cols-1 sm:grid-cols-6 gap-2 p-3 rounded-2xl bg-dark-700/60 border border-slate-700 items-center">
                      <div className="sm:col-span-2">
                        <label className="text-[10px] text-slate-400 block mb-0.5">Medicine Name</label>
                        <input
                          type="text"
                          placeholder="e.g. Paracetamol"
                          value={item.medicine_name || item.medication || ''}
                          onChange={(e) => {
                            const copy = [...prescriptionItems];
                            copy[idx].medicine_name = e.target.value;
                            setPrescriptionItems(copy);
                          }}
                          className="w-full px-3 py-1.5 rounded-lg bg-dark-800 border border-slate-600 text-xs text-white"
                        />
                      </div>

                      <div>
                        <label className="text-[10px] text-slate-400 block mb-0.5">Dosage</label>
                        <input
                          type="text"
                          placeholder="e.g. 650 mg"
                          value={item.dose || item.dosage || ''}
                          onChange={(e) => {
                            const copy = [...prescriptionItems];
                            copy[idx].dose = e.target.value;
                            setPrescriptionItems(copy);
                          }}
                          className="w-full px-3 py-1.5 rounded-lg bg-dark-800 border border-slate-600 text-xs text-white"
                        />
                      </div>

                      <div>
                        <label className="text-[10px] text-slate-400 block mb-0.5">Frequency</label>
                        <input
                          type="text"
                          placeholder="e.g. Twice daily"
                          value={item.frequency || ''}
                          onChange={(e) => {
                            const copy = [...prescriptionItems];
                            copy[idx].frequency = e.target.value;
                            setPrescriptionItems(copy);
                          }}
                          className="w-full px-3 py-1.5 rounded-lg bg-dark-800 border border-slate-600 text-xs text-white"
                        />
                      </div>

                      <div>
                        <label className="text-[10px] text-slate-400 block mb-0.5">Duration</label>
                        <input
                          type="text"
                          placeholder="e.g. 5 days"
                          value={item.duration || ''}
                          onChange={(e) => {
                            const copy = [...prescriptionItems];
                            copy[idx].duration = e.target.value;
                            setPrescriptionItems(copy);
                          }}
                          className="w-full px-3 py-1.5 rounded-lg bg-dark-800 border border-slate-600 text-xs text-white"
                        />
                      </div>

                      <div className="flex gap-2 items-end">
                        <div className="flex-1">
                          <label className="text-[10px] text-slate-400 block mb-0.5">Instructions</label>
                          <input
                            type="text"
                            placeholder="e.g. After food"
                            value={item.instructions || ''}
                            onChange={(e) => {
                              const copy = [...prescriptionItems];
                              copy[idx].instructions = e.target.value;
                              setPrescriptionItems(copy);
                            }}
                            className="w-full px-3 py-1.5 rounded-lg bg-dark-800 border border-slate-600 text-xs text-white"
                          />
                        </div>
                        <button
                          onClick={() => setPrescriptionItems(prescriptionItems.filter((_, i) => i !== idx))}
                          className="p-2 rounded-lg bg-rose-500/20 text-rose-400 hover:bg-rose-500/30 transition-all cursor-pointer shrink-0"
                          title="Delete medication"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>
                    </div>
                  ))}
                </div>

                <button
                  onClick={() => finalizePrescriptionMutation.mutate(prescriptionItems)}
                  disabled={finalizePrescriptionMutation.isPending || prescriptionItems.length === 0}
                  className="w-full mt-4 py-3 rounded-2xl font-bold bg-gradient-to-r from-emerald-600 to-teal-500 hover:from-emerald-500 hover:to-teal-400 text-white text-sm shadow-lg shadow-emerald-500/20 transition-all flex items-center justify-center gap-2 cursor-pointer disabled:opacity-50"
                >
                  {finalizePrescriptionMutation.isPending ? (
                    <RefreshCw className="w-4 h-4 animate-spin" />
                  ) : (
                    <Check className="w-4 h-4" />
                  )}
                  <span>Finalize & Generate Official PDF Prescription</span>
                </button>

                {/* Finalized Prescription Download Actions */}
                {(finalizedPdfUrl || finalizedRxId) && (
                  <div className="p-5 rounded-2xl bg-emerald-500/10 border border-emerald-500/40 flex items-center justify-between flex-wrap gap-3 animate-fadeIn">
                    <div className="flex items-center gap-2 text-xs font-bold text-emerald-400">
                      <CheckCircle2 className="w-5 h-5 text-emerald-400" />
                      <span>Prescription {finalizedRxId} finalized & stored in EMR!</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        onClick={() => finalizedRxId && downloadPrescriptionPDF(finalizedRxId)}
                        className="px-4 py-2 rounded-xl bg-emerald-500 hover:bg-emerald-600 text-white text-xs font-bold flex items-center gap-1.5 transition-all cursor-pointer shadow-md"
                      >
                        <Download className="w-3.5 h-3.5" />
                        <span>Download PDF</span>
                      </button>
                      <button
                        type="button"
                        onClick={() => window.open(`${API_BASE}/prescriptions/${finalizedRxId}/pdf`, '_blank')}
                        className="px-3.5 py-2 rounded-xl bg-dark-700 hover:bg-dark-600 text-slate-200 text-xs font-bold flex items-center gap-1.5 border border-slate-600 cursor-pointer"
                      >
                        <ExternalLink className="w-3.5 h-3.5" />
                        <span>Open in Tab</span>
                      </button>
                    </div>
                  </div>
                )}
              </div>

              {/* Past Prescriptions History */}
              {prescriptions && prescriptions.length > 0 && (
                <div className="pt-4 border-t border-slate-700 space-y-3">
                  <h4 className="font-bold text-white text-xs uppercase tracking-wider text-slate-400">
                    Past Finalized Prescriptions ({prescriptions.length})
                  </h4>
                  <div className="space-y-2">
                    {prescriptions.map((rx) => (
                      <div
                        key={rx.prescription_id}
                        className="p-3.5 rounded-2xl bg-dark-700/70 border border-slate-700 flex items-center justify-between flex-wrap gap-2"
                      >
                        <div className="space-y-1">
                          <div className="flex items-center gap-2">
                            <span className="font-mono font-bold text-xs text-brand-sky">{rx.prescription_id}</span>
                            <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-500/20 text-emerald-400">
                              {rx.status}
                            </span>
                          </div>
                          <p className="text-[11px] text-slate-400">
                            {rx.items?.map(i => `${i.medicine_name || (i as any).medication} (${i.dose || (i as any).dosage})`).join(', ') || 'Medications prescribed'}
                          </p>
                        </div>
                        <button
                          type="button"
                          onClick={() => downloadPrescriptionPDF(rx.prescription_id)}
                          className="px-3 py-1.5 rounded-xl bg-dark-800 hover:bg-dark-600 text-brand-sky text-xs font-bold border border-slate-600 flex items-center gap-1.5 cursor-pointer"
                        >
                          <Download className="w-3 h-3" />
                          <span>PDF</span>
                        </button>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </>
      )}
    </div>
  </div>
</div>
);
};
