import React, { useState, useEffect, useRef } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useAuth } from '../../context/AuthContext';
import { apiGet, apiPost, fetchCachedTTSAudio, API_BASE, downloadDocumentFile, downloadPrescriptionPDF, getVisitDoctorRecommendation } from '../../api/client';
import { SUPPORTED_LANGUAGES, UI_STRINGS } from '../../i18n/strings';
import { ClinicalSessionState, ClinicalSessionQuestion, MedicalDocument, Visit, Prescription, PatientQueueStatus, DoctorRecommendation } from '../../types';
import { CardSkeleton, Skeleton } from '../../components/common/Skeleton';
import { FormattedMarkdown } from '../../components/common/FormattedMarkdown';
import { DoctorRecommendationCard } from '../../components/DoctorRecommendationCard';
import {
  Mic, MicOff, Volume2, VolumeX, Send, RefreshCw, Upload, CheckCircle2,
  AlertTriangle, FileText, Pill, Clock, Activity, Sparkles, ChevronRight, User, Download,
  ChevronDown, ChevronUp, Stethoscope, MessageSquare, Users, UserCheck, ShieldAlert, ArrowRight, Building, MapPin
} from 'lucide-react';

// ─── Universal Formatted Markdown Renderer for RAG Answers ────────────────────
const RagMarkdown: React.FC<{ text: string }> = ({ text }) => {
  return <FormattedMarkdown text={text} />;
};
// ─────────────────────────────────────────────────────────────────────────────

export const PatientPortal: React.FC = () => {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const patientId = user?.patient_id || 'PAT-000001';
  const fullName = user?.full_name || user?.username || 'Patient';

  // Mode and Language State
  const [prefMode, setPrefMode] = useState<'voice' | 'text'>('voice');
  const [prefLang, setPrefLang] = useState<'en' | 'te' | 'or' | 'hi'>('te');
  const [activeTab, setActiveTab] = useState<'intake' | 'timeline' | 'rag' | 'upload' | 'visits' | 'prescriptions'>('intake');
  const [expandedVisitId, setExpandedVisitId] = useState<string | null>(null);

  // AYUSH & Consultation Mode State
  const [consultationMode, setConsultationMode] = useState<'MODERN' | 'AYUSH'>('MODERN');
  const [ayushSystem, setAyushSystem] = useState<'AYURVEDA' | 'YOGA_NATUROPATHY' | 'UNANI' | 'SIDDHA' | 'HOMOEOPATHY' | 'SOWA_RIGPA'>('AYURVEDA');
  const [ayushStarted, setAyushStarted] = useState<boolean>(false);
  const [isReviewOpen, setIsReviewOpen] = useState<boolean>(false);
  const [confirmedSuccess, setConfirmedSuccess] = useState<boolean>(false);

  const ui = UI_STRINGS[prefLang] || UI_STRINGS.en;

  // Active Visit Query
  const { data: visits, isLoading: loadingVisits } = useQuery<Visit[]>({
    queryKey: ['patientVisits', patientId],
    queryFn: () => apiGet<Visit[]>(`/patients/${patientId}/visits`),
    staleTime: 60 * 1000,
  });

  const activeVisit = visits && visits.length > 0
    ? (visits.find((v) => v.status !== 'COMPLETED') || visits[0])
    : null;
  const activeVisitId = activeVisit?.visit_id || `VIS-${patientId}`;

  // Check if active visit belongs to Ayurvedic OPD
  const isAyurvedicOpdVisit = Boolean(
    activeVisit?.department && (
      activeVisit.department.toLowerCase().includes('ayurved') ||
      activeVisit.department.toUpperCase() === 'AYUSH'
    )
  );

  // Initialize consultation mode based on active visit on initial load
  const hasInitializedModeRef = useRef(false);
  useEffect(() => {
    if (!hasInitializedModeRef.current && activeVisit) {
      hasInitializedModeRef.current = true;
      if (isAyurvedicOpdVisit) {
        setConsultationMode('AYUSH');
        setAyushSystem('AYURVEDA');
      } else {
        setConsultationMode('MODERN');
      }
    }
  }, [activeVisit, isAyurvedicOpdVisit]);

  // Real-Time Doctor Queue Position & Live Waiting Status Query (polls every 15s — reduced from 5s to lower server load)
  const { data: queueStatus, refetch: refetchQueueStatus, isFetching: fetchingQueueStatus } = useQuery<PatientQueueStatus>({
    queryKey: ['patientQueueStatus', patientId],
    queryFn: () => apiGet<PatientQueueStatus>(`/patients/${patientId}/queue-status`),
    refetchInterval: 15000,
    staleTime: 10000,
  });

  // Session Query with instant local caching & language key
  const { data: sessionData, isLoading: loadingSession, refetch: refetchSession } = useQuery<ClinicalSessionState>({
    queryKey: ['clinicalSession', activeVisitId, prefLang, consultationMode, ayushSystem],
    queryFn: async () => {
      try {
        const res = await apiPost<ClinicalSessionState>('/history/session/start', {
          patient_id: patientId,
          visit_id: activeVisitId,
          language: prefLang,
          initial_complaint: null,
          consultation_mode: consultationMode,
          ayush_system: ayushSystem,
        });
        return res;
      } catch (e) {
        console.warn('Session start fallback:', e);
        return {
          status: 'session_started',
          next_question: {
            field_name: consultationMode === 'AYUSH' ? 'ayush_chief_complaint' : 'chief_complaint',
            prompt_text: prefLang === 'te' 
              ? (consultationMode === 'AYUSH' ? 'ఈరోజు ఆయుష్ సంప్రదింపులకు రావడానికి మీ ప్రధాన ఆరోగ్య సమస్య ఏమిటి?' : 'నమస్కారం! ఈరోజు మీకు ఎలాంటి ఆరోగ్య సమస్య ఉంది?')
              : prefLang === 'hi'
              ? (consultationMode === 'AYUSH' ? 'आज आयुष परामर्श के लिए आने का आपका मुख्य स्वास्थ्य कारण क्या है?' : 'नमस्ते! आज आपको क्या स्वास्थ्य समस्या है?')
              : prefLang === 'or'
              ? (consultationMode === 'AYUSH' ? 'ଆଜି ଆୟୁଷ ପରାମର୍ଶ ପାଇଁ ଆସିବାର ମୁଖ୍ୟ ସ୍ୱାସ୍ଥ୍ୟ ସମସ୍ୟା କ\'ଣ?' : 'ନମସ୍କାର! ଆଜି ଆପଣଙ୍କର କି ସ୍ୱାସ୍ଥ୍ୟ ସମସ୍ୟା ଅଛି?')
              : (consultationMode === 'AYUSH' ? 'What health concern or primary symptom brings you to the AYUSH consultation today?' : 'Hello! What symptoms or health concerns do you have today?'),
            input_type: 'single_choice',
            progress_current: 1,
            progress_total: consultationMode === 'AYUSH' ? 10 : 5,
          },
          is_completed: false
        };
      }
    },
    staleTime: 10 * 1000,
  });

  // Current Active Question Resolution
  const currentQuestion: ClinicalSessionQuestion = sessionData?.next_question || sessionData?.current_question || {
    field_name: consultationMode === 'AYUSH' ? 'ayush_chief_complaint' : 'chief_complaint',
    prompt_text: prefLang === 'te' 
      ? (consultationMode === 'AYUSH' ? 'ఈరోజు ఆయుష్ సంప్రదింపులకు రావడానికి మీ ప్రధాన ఆరోగ్య సమస్య ఏమిటి?' : 'నమస్కారం! ఈరోజు మీకు ఎలాంటి ఆరోగ్య సమస్య ఉంది?')
      : prefLang === 'hi'
      ? (consultationMode === 'AYUSH' ? 'आज आयुष परामर्श के लिए आने का आपका मुख्य स्वास्थ्य कारण क्या है?' : 'नमस्ते! आज आपको क्या स्वास्थ्य समस्या है?')
      : prefLang === 'or'
      ? (consultationMode === 'AYUSH' ? 'ଆଜି ଆୟୁଷ ପରାମର୍ଶ ପାଇଁ ଆସିବାର ମୁଖ୍ୟ ସ୍ୱାସ୍ଥ୍ୟ ସମସ୍ୟା କ\'ଣ?' : 'ନମସ୍କାର! ଆଜି ଆପଣଙ୍କର କି ସ୍ୱାସ୍ଥ୍ୟ ସମସ୍ୟା ଅଛି?')
      : (consultationMode === 'AYUSH' ? 'What health concern or primary symptom brings you to the AYUSH consultation today?' : 'Hello! What symptoms or health concerns do you have today?'),
    input_type: (consultationMode === 'AYUSH' ? 'single_choice' : 'text') as any,
    options: [],
    question_text: '',
    progress_current: 1,
    progress_total: consultationMode === 'AYUSH' ? 10 : 5,
  };

  const questionPromptText = currentQuestion.prompt_text || currentQuestion.question_text || 'Please describe your symptoms:';
  const isCompleted = sessionData?.is_completed || sessionData?.completed;

  // Answer & Dialogue state
  const [inputText, setInputText] = useState('');
  const [isRecording, setIsRecording] = useState(false);
  const [audioLoading, setAudioLoading] = useState(false);
  const [audioPlaying, setAudioPlaying] = useState(false);
  const [transcriptInterim, setTranscriptInterim] = useState('');
  const [dialogue, setDialogue] = useState<Array<{ role: 'ai' | 'patient'; content: string; q_num?: number }>>([]);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  // Sync AI prompt into dialogue transcript
  useEffect(() => {
    if (questionPromptText && !isCompleted) {
      setDialogue((prev) => {
        if (prev.length > 0 && prev[prev.length - 1].content === questionPromptText) {
          return prev;
        }
        return [...prev, { role: 'ai', content: questionPromptText }];
      });
      if (prefMode === 'voice') {
        playNeuralTTS(questionPromptText);
      }
    }
  }, [questionPromptText, isCompleted, prefMode]);

  // Submit Answer Mutation (Optimistic response with multi-turn LLM memory)
  const submitAnswerMutation = useMutation({
    mutationFn: async ({ answer, targetField, isTouch, touchVal }: { answer: string; targetField: string; isTouch?: boolean; touchVal?: string }) => {
      // Build conversation history for LLM context
      const convHistory = dialogue.map((d) => ({
        role: d.role === 'patient' ? 'user' : 'assistant',
        content: d.content,
      }));

      return apiPost<ClinicalSessionState>(`/history/session/${activeVisitId}/message`, {
        patient_message: answer,
        target_field: targetField,
        is_touch_input: !!isTouch,
        touch_value: touchVal || null,
        language: prefLang,
        conversation_history: convHistory,
        consultation_mode: consultationMode,
      });
    },
    onMutate: async ({ answer }) => {
      // Optimistically append answer to dialogue transcript
      setDialogue((prev) => [...prev, { role: 'patient', content: answer }]);
      setInputText('');
      setTranscriptInterim('');
    },
    onSuccess: (data) => {
      queryClient.setQueryData(['clinicalSession', activeVisitId, prefLang, consultationMode, ayushSystem], data);
      queryClient.invalidateQueries({ queryKey: ['patientVisits', patientId] });
      queryClient.invalidateQueries({ queryKey: ['doctorQueue'] });
      queryClient.invalidateQueries({ queryKey: ['patientSummary'] });
      
      if ((data as any)?.is_review_ready) {
        setIsReviewOpen(true);
      }

      const nextQ = data?.next_question || data?.current_question;
      const textToSpeak = nextQ?.prompt_text || nextQ?.question_text;
      if (textToSpeak) {
        setDialogue((prev) => {
          if (prev.length > 0 && prev[prev.length - 1].content === textToSpeak) {
            return prev;
          }
          return [...prev, { role: 'ai', content: textToSpeak }];
        });
        if (prefMode === 'voice') {
          playNeuralTTS(textToSpeak);
        }
      }
    },
  });

  // Review Summary Query (Unified for AYUSH and Modern Clinical History)
  const { data: reviewData, refetch: refetchReview } = useQuery<any>({
    queryKey: ['sessionReviewData', activeVisitId, prefLang, consultationMode],
    queryFn: () => {
      const endpoint = consultationMode === 'AYUSH'
        ? `/history/ayush/session/${activeVisitId}/review?language=${prefLang}`
        : `/history/session/${activeVisitId}/review?language=${prefLang}`;
      return apiGet<any>(endpoint);
    },
    enabled: !!activeVisitId,
    staleTime: 1000,
  });

  // Final Patient Confirmation Mutation (Unified for Modern and AYUSH)
  const confirmSessionMutation = useMutation({
    mutationFn: async () => {
      const endpoint = consultationMode === 'AYUSH'
        ? `/history/ayush/session/${activeVisitId}/confirm`
        : `/history/session/${activeVisitId}/confirm`;
      return apiPost(endpoint, {});
    },
    onSuccess: (data: any) => {
      setConfirmedSuccess(true);
      setIsReviewOpen(false);
      queryClient.setQueryData(['clinicalSession', activeVisitId, prefLang, consultationMode, ayushSystem], data);
      if (data?.recommendation) {
        queryClient.setQueryData(['doctorRecommendation', activeVisitId], data.recommendation);
      }
      queryClient.invalidateQueries({ queryKey: ['patientVisits', patientId] });
      queryClient.invalidateQueries({ queryKey: ['doctorQueue'] });
      queryClient.invalidateQueries({ queryKey: ['patientSummary'] });
      queryClient.invalidateQueries({ queryKey: ['patientTimeline', patientId] });
      queryClient.invalidateQueries({ queryKey: ['doctorRecommendation', activeVisitId] });
      queryClient.invalidateQueries({ queryKey: ['patientQueueStatus'] });
    },
  });

  // Doctor Recommendation Query (AI & Rule-Assisted Specialization Routing)
  const { data: doctorRec, isLoading: loadingDoctorRec, refetch: refetchDoctorRec } = useQuery<DoctorRecommendation>({
    queryKey: ['doctorRecommendation', activeVisitId],
    queryFn: () => getVisitDoctorRecommendation(activeVisitId!),
    enabled: !!activeVisitId,
    staleTime: 30 * 1000,
  });

  // End Interview & Resume State
  const [isEndInterviewModalOpen, setIsEndInterviewModalOpen] = useState(false);
  const [isIncompleteState, setIsIncompleteState] = useState(false);
  const [incompleteMetadata, setIncompleteMetadata] = useState<{ completed_questions?: number; total_questions?: number } | null>(null);

  const interviewStatus = sessionData?.history?.metadata?.interview_status || (sessionData as any)?.interview_status;
  const isInterviewStopped = isIncompleteState || interviewStatus === 'INCOMPLETE';

  // End Interview Mutation
  const endInterviewMutation = useMutation({
    mutationFn: async () => {
      const endpoint = consultationMode === 'AYUSH'
        ? `/history/ayush/session/${activeVisitId}/end`
        : `/history/session/${activeVisitId}/end`;
      return apiPost<any>(endpoint, {});
    },
    onSuccess: (data: any) => {
      setIsEndInterviewModalOpen(false);
      setIsIncompleteState(true);
      setIncompleteMetadata({
        completed_questions: data?.completed_questions ?? data?.history?.metadata?.completed_questions ?? 0,
        total_questions: data?.total_questions ?? data?.history?.metadata?.total_questions ?? 0,
      });
      queryClient.setQueryData(['clinicalSession', activeVisitId, prefLang, consultationMode, ayushSystem], (old: any) => ({
        ...old,
        ...data,
        history: data.history || old?.history,
      }));
      queryClient.invalidateQueries({ queryKey: ['patientVisits', patientId] });
      queryClient.invalidateQueries({ queryKey: ['doctorQueue'] });
      queryClient.invalidateQueries({ queryKey: ['patientSummary'] });
    },
    onError: (err: any) => {
      console.error('Failed to end interview:', err);
      setIsEndInterviewModalOpen(false);
      alert('Could not save and end interview: ' + (err?.response?.data?.detail || err?.message || 'Please try again.'));
    },
  });

  // Resume Interview Mutation
  const resumeInterviewMutation = useMutation({
    mutationFn: async () => {
      const endpoint = consultationMode === 'AYUSH'
        ? `/history/ayush/session/${activeVisitId}/resume`
        : `/history/session/${activeVisitId}/resume`;
      return apiPost<any>(endpoint, {});
    },
    onSuccess: (data: any) => {
      setIsIncompleteState(false);
      setIncompleteMetadata(null);
      queryClient.setQueryData(['clinicalSession', activeVisitId, prefLang, consultationMode, ayushSystem], data);
      queryClient.invalidateQueries({ queryKey: ['patientVisits', patientId] });
      queryClient.invalidateQueries({ queryKey: ['doctorQueue'] });
      queryClient.invalidateQueries({ queryKey: ['patientSummary'] });
      const nextQ = data?.next_question || data?.current_question;
      const textToSpeak = nextQ?.prompt_text || nextQ?.question_text;
      if (textToSpeak && prefMode === 'voice') {
        playNeuralTTS(textToSpeak);
      }
    },
    onError: (err: any) => {
      console.error('Failed to resume interview:', err);
      alert('Could not resume interview: ' + (err?.response?.data?.detail || err?.message || 'Please try again.'));
    },
  });

  // High-Quality Multilingual Neural TTS Audio Synthesizer (Telugu, Hindi, Odia, English)
  const normalizeSpeechText = (raw: string, lang: string) => {
    if (!raw) return '';
    // Strip markdown formatting & brackets
    let cleaned = raw.replace(/[\*\_`#\[\]\(\)\{\}\<\>]/g, ' ');
    // Strip UI emojis
    cleaned = cleaned.replace(/[^\u0C00-\u0C7F\u0900-\u097F\u0B00-\u0B7F\u0020-\u007E\.,\?!:;'\-/\"]/g, ' ');
    if (lang === 'te') {
      cleaned = cleaned
        .replace(/\bBP\b/gi, 'బీపీ')
        .replace(/\bSugar\b/gi, 'షుగర్')
        .replace(/\b0\s*-\s*10\b/g, 'సున్నా నుండి పది')
        .replace(/\b0\s*నుండి\s*10\b/g, 'సున్నా నుండి పది')
        .replace(/\b1\s*-\s*2\b/g, 'ఒకటి నుండి రెండు')
        .replace(/\b2\s*-\s*3\b/g, 'రెండు నుండి మూడు');
    }
    return cleaned.replace(/\s+/g, ' ').trim();
  };

  const playNeuralTTS = async (text: string) => {
    if (!text) return;
    const cleanText = normalizeSpeechText(text, prefLang);
    if (!cleanText) return;

    setAudioLoading(true);
    try {
      const audioUrl = await fetchCachedTTSAudio(cleanText, prefLang, '+0%');
      if (audioUrl && audioRef.current) {
        audioRef.current.src = audioUrl;
        audioRef.current.playbackRate = 1.0;
        await audioRef.current.play();
        setAudioPlaying(true);
      } else if ('speechSynthesis' in window) {
        window.speechSynthesis.cancel();
        const utterance = new SpeechSynthesisUtterance(cleanText);
        const voices = window.speechSynthesis.getVoices();
        
        if (prefLang === 'te') {
          const teluguVoice = voices.find(v => 
            v.lang.toLowerCase().startsWith('te') || 
            v.name.toLowerCase().includes('telugu') ||
            v.lang.toLowerCase() === 'te-in' ||
            v.lang.toLowerCase() === 'te_in'
          );
          if (teluguVoice) {
            utterance.voice = teluguVoice;
            utterance.lang = teluguVoice.lang;
          } else {
            utterance.lang = 'te-IN';
          }
          utterance.rate = 0.95; // Natural cadence for Telugu
        } else if (prefLang === 'hi') {
          const hindiVoice = voices.find(v => v.lang.toLowerCase().startsWith('hi') || v.name.toLowerCase().includes('hindi'));
          if (hindiVoice) utterance.voice = hindiVoice;
          utterance.lang = 'hi-IN';
          utterance.rate = 0.95;
        } else if (prefLang === 'or') {
          utterance.lang = 'or-IN';
          utterance.rate = 0.95;
        } else {
          utterance.lang = 'en-IN';
          utterance.rate = 1.0;
        }

        utterance.onend = () => setAudioPlaying(false);
        utterance.onerror = () => setAudioPlaying(false);
        window.speechSynthesis.speak(utterance);
        setAudioPlaying(true);
      }
    } catch (e) {
      console.warn('TTS playback error (non-blocking fallback to text/touch):', e);
      setAudioPlaying(false);
    } finally {
      setAudioLoading(false);
    }
  };

  // Browser Speech Recognition & Audio Recorder for Live Microphones
  const recognitionRef = useRef<any>(null);
  const isRecordingRef = useRef<boolean>(false);
  const accumulatedFinalRef = useRef<string>('');
  const prefLangRef = useRef<string>(prefLang);
  prefLangRef.current = prefLang;
  const audioChunksRef = useRef<Blob[]>([]);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);

  const [isTranscribing, setIsTranscribing] = useState(false);

  const createRecognition = () => {
    if (!('webkitSpeechRecognition' in window) && !('SpeechRecognition' in window)) {
      return null;
    }
    const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    const rec = new SpeechRecognition();
    rec.continuous = true;
    rec.interimResults = true;
    rec.maxAlternatives = 1;
    const lang = prefLangRef.current;
    rec.lang = lang === 'te' ? 'te-IN' : lang === 'hi' ? 'hi-IN' : lang === 'or' ? 'or-IN' : 'en-IN';

    rec.onstart = () => {
      console.log('Patient speech recognition started');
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
        accumulatedFinalRef.current = (accumulatedFinalRef.current + ' ' + finalChunk).replace(/\s+/g, ' ').trim();
      }
      const fullSpokenText = (accumulatedFinalRef.current + ' ' + interimChunk).replace(/\s+/g, ' ').trim();

      setTranscriptInterim(fullSpokenText);
      setInputText(fullSpokenText);
    };

    rec.onerror = (e: any) => {
      console.warn('Patient speech recognition status:', e?.error);
      if (e?.error === 'not-allowed' || e?.error === 'service-not-allowed') {
        isRecordingRef.current = false;
        setIsRecording(false);
      }
    };

    rec.onend = () => {
      if (isRecordingRef.current) {
        setTimeout(() => {
          if (isRecordingRef.current) {
            try {
              const newRec = createRecognition();
              if (newRec) {
                recognitionRef.current = newRec;
                newRec.start();
              }
            } catch (err) {
              console.warn('Patient recognition restart:', err);
            }
          }
        }, 100);
      } else {
        setIsRecording(false);
      }
    };

    return rec;
  };

  const startVoiceRecording = async () => {
    // Fresh recording buffer for clean, accurate speech-to-text
    accumulatedFinalRef.current = '';
    isRecordingRef.current = true;
    setIsRecording(true);
    setTranscriptInterim('');
    setInputText('');
    audioChunksRef.current = [];

    // 1. MediaRecorder audio stream capture for Groq Whisper ASR
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ 
        audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } 
      });
      let mimeType = '';
      if (typeof MediaRecorder !== 'undefined') {
        if (MediaRecorder.isTypeSupported('audio/webm;codecs=opus')) {
          mimeType = 'audio/webm;codecs=opus';
        } else if (MediaRecorder.isTypeSupported('audio/webm')) {
          mimeType = 'audio/webm';
        } else if (MediaRecorder.isTypeSupported('audio/mp4')) {
          mimeType = 'audio/mp4';
        }
      }

      const mr = mimeType ? new MediaRecorder(stream, { mimeType }) : new MediaRecorder(stream);
      mediaRecorderRef.current = mr;
      mr.ondataavailable = (e) => {
        if (e.data && e.data.size > 0) {
          audioChunksRef.current.push(e.data);
        }
      };
      mr.start(100);
    } catch (err) {
      console.warn('MediaRecorder audio stream capture:', err);
    }

    // 2. Native SpeechRecognition for live real-time character typing feedback
    if ('webkitSpeechRecognition' in window || 'SpeechRecognition' in window) {
      try {
        if (recognitionRef.current) {
          try { recognitionRef.current.abort(); } catch (e) {}
        }
        const rec = createRecognition();
        if (rec) {
          recognitionRef.current = rec;
          rec.start();
        }
      } catch (err) {
        console.warn('Recognition start note:', err);
      }
    }
  };

  const stopVoiceRecording = async () => {
    isRecordingRef.current = false;
    setIsRecording(false);

    if (recognitionRef.current) {
      try {
        recognitionRef.current.stop();
      } catch (e) {}
    }

    const processSubmission = async (recordedBlob?: Blob) => {
      let finalSpoken = (inputText || transcriptInterim || accumulatedFinalRef.current).replace(/\s+/g, ' ').trim();
      if (finalSpoken.toLowerCase().includes('listening to microphone')) {
        finalSpoken = '';
      }

      // If we have recorded audio, transcribe with Groq Whisper for high accuracy multilingual STT
      if (recordedBlob && recordedBlob.size > 500) {
        setIsTranscribing(true);
        try {
          const formData = new FormData();
          formData.append('audio', recordedBlob, 'patient_voice.webm');
          if (prefLang && prefLang !== 'en') {
            formData.append('language', prefLang);
          }
          formData.append('model_quality', 'accurate');
          
          const res = await apiPost<{ transcript: string }>('/voice/transcribe', formData, true);
          if (res?.transcript && res.transcript.trim()) {
            finalSpoken = res.transcript.trim();
          }
        } catch (whisperErr) {
          console.warn('Whisper ASR error, using live transcript:', whisperErr);
        } finally {
          setIsTranscribing(false);
        }
      }

      if (finalSpoken && currentQuestion) {
        setInputText(finalSpoken);
        setTranscriptInterim(finalSpoken);
        submitAnswerMutation.mutate({
          answer: finalSpoken,
          targetField: currentQuestion.field_name,
        });
      }
    };

    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
      mediaRecorderRef.current.onstop = () => {
        const mime = mediaRecorderRef.current?.mimeType || 'audio/webm';
        const blob = new Blob(audioChunksRef.current, { type: mime });
        try {
          mediaRecorderRef.current?.stream?.getTracks().forEach(t => t.stop());
        } catch (e) {}
        processSubmission(blob);
      };
      try {
        mediaRecorderRef.current.stop();
      } catch (e) {
        processSubmission();
      }
    } else {
      processSubmission();
    }
  };

  // ── Document Upload State ──
  const [docType, setDocType] = useState('LAB_REPORT');
  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const [ocrResult, setOcrResult] = useState<MedicalDocument | null>(null);

  const uploadDocMutation = useMutation({
    mutationFn: async (file: File) => {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('patient_id', patientId);
      formData.append('document_type', docType);
      formData.append('visit_id', activeVisitId);
      return apiPost<MedicalDocument>('/documents/upload', formData, true);
    },
    onSuccess: (data) => {
      setOcrResult(data);
      queryClient.invalidateQueries({ queryKey: ['patientDocuments', patientId] });
    },
  });

  // Query patient documents
  const { data: patientDocs, isLoading: loadingDocs } = useQuery<MedicalDocument[]>({
    queryKey: ['patientDocuments', patientId],
    queryFn: () => apiGet<MedicalDocument[]>(`/patients/${patientId}/documents`),
    staleTime: 60 * 1000,
  });

  // Query patient prescriptions
  const { data: prescriptions, isLoading: loadingPrescriptions } = useQuery<Prescription[]>({
    queryKey: ['patientPrescriptions', patientId],
    queryFn: () => apiGet<Prescription[]>(`/patients/${patientId}/prescriptions`),
    staleTime: 60 * 1000,
  });

  // Query unified medical timeline (visits, documents, prescriptions chronologically)
  const { data: timelineData, isLoading: loadingTimeline } = useQuery<{ patient_id: string; total_events: number; events: any[] }>({
    queryKey: ['patientTimeline', patientId],
    queryFn: () => apiGet<any>(`/patients/${patientId}/timeline`),
    staleTime: 30 * 1000,
  });

  // Patient Consent state before initial intake
  const [consentAcknowledged, setConsentAcknowledged] = useState<boolean>(() => {
    return localStorage.getItem(`consent_ack_${patientId}`) === 'true';
  });

  // RAG Health Assistant State for Patient
  const [ragQuery, setRagQuery] = useState('');
  const [ragResult, setRagResult] = useState<any>(null);
  const [ragLoading, setRagLoading] = useState(false);

  const handlePatientRAG = async (queryText?: string) => {
    const q = (queryText || ragQuery).trim();
    if (!q || !patientId) return;
    setRagLoading(true);
    try {
      const res = await apiPost<any>(`/patients/${patientId}/query`, { query: q });
      setRagResult(res);
    } catch (e: any) {
      console.warn('Patient RAG query error:', e);
      setRagResult({
        answer: 'Could not retrieve answer. Please make sure your past records or documents are available.',
        sources: [],
      });
    } finally {
      setRagLoading(false);
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-6 space-y-6">
      {/* Hidden audio element for instant neural voice playback */}
      <audio ref={audioRef} onEnded={() => setAudioPlaying(false)} className="hidden" />

      {/* Patient Hero Banner with Live Queue Position Tracker */}
      <div className="glass-card p-6 sm:p-8 rounded-3xl border border-sky-500/30 bg-gradient-to-r from-sky-950/40 via-dark-800 to-teal-950/30 shadow-xl space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="space-y-1.5">
            <div className="flex flex-wrap items-center gap-2.5">
              <span className="text-xs font-bold uppercase tracking-widest text-brand-sky">
                {ui.pref_title}
              </span>
              {/* Real-time Queue Badge */}
              {queueStatus?.in_queue ? (
                <span className="inline-flex items-center gap-1.5 px-3 py-0.5 rounded-full bg-emerald-500/20 text-emerald-300 border border-emerald-500/40 text-[11px] font-extrabold animate-pulse">
                  <span className="w-2 h-2 rounded-full bg-emerald-400" />
                  <span>🎯 Token #{queueStatus.queue_position} in Doctor Queue ({queueStatus.patients_ahead === 0 ? 'Next in Line!' : `${queueStatus.patients_ahead} patient${queueStatus.patients_ahead > 1 ? 's' : ''} ahead`})</span>
                </span>
              ) : isCompleted ? (
                <span className="inline-flex items-center gap-1.5 px-3 py-0.5 rounded-full bg-brand-primary/20 text-brand-sky border border-brand-primary/30 text-[11px] font-bold">
                  <CheckCircle2 className="w-3 h-3 text-brand-teal" />
                  <span>Intake Triaged</span>
                </span>
              ) : null}
            </div>

            <h1 className="text-2xl sm:text-3xl font-extrabold text-white">
              Welcome, {fullName}
            </h1>
            <div className="flex flex-wrap items-center gap-3 text-xs text-slate-400">
              <span>Patient ID: <strong className="font-mono text-brand-sky">{patientId}</strong></span>
              <span>•</span>
              <span>Active Visit: <strong className="font-mono text-slate-200">{activeVisitId}</strong></span>
              {queueStatus?.in_queue && (
                <>
                  <span>•</span>
                  <span>Estimated Wait: <strong className="text-emerald-400 font-bold">~{queueStatus.estimated_wait_minutes} mins</strong></span>
                </>
              )}
            </div>
          </div>

          {/* Language & Interaction Mode Toggles */}
          <div className="flex flex-wrap items-center gap-2">
            {/* Mode Switch */}
            <div className="flex bg-dark-900/80 p-1 rounded-2xl border border-slate-700">
              <button
                onClick={() => setPrefMode('voice')}
                className={`flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-bold transition-all ${
                  prefMode === 'voice' ? 'bg-brand-primary text-white shadow-lg shadow-sky-500/20' : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                <Mic className="w-3.5 h-3.5" />
                <span>Voice AI</span>
              </button>
              <button
                onClick={() => setPrefMode('text')}
                className={`flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-bold transition-all ${
                  prefMode === 'text' ? 'bg-brand-primary text-white shadow-lg shadow-sky-500/20' : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                <FileText className="w-3.5 h-3.5" />
                <span>Text / Touch</span>
              </button>
            </div>

            {/* Language Selector */}
            <div className="flex bg-dark-900/80 p-1 rounded-2xl border border-slate-700">
              {SUPPORTED_LANGUAGES.map((lang) => (
                <button
                  key={lang.code}
                  onClick={() => setPrefLang(lang.code)}
                  className={`px-2.5 py-1.5 rounded-xl text-xs font-bold transition-all ${
                    prefLang === lang.code ? 'bg-brand-teal text-white shadow-lg shadow-teal-500/20' : 'text-slate-400 hover:text-slate-200'
                  }`}
                  title={lang.native}
                >
                  {lang.native}
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex border-b border-slate-800 gap-2 sm:gap-6 overflow-x-auto pb-px">
        {[
          { id: 'intake', label: `🩺 ${ui.title}` },
          { id: 'timeline', label: `📅 ${ui.tab_timeline || 'Medical Timeline'}` },
          { id: 'rag', label: '💬 Ask My Health Records (AI)' },
          { id: 'upload', label: '📑 Medical Document Upload' },
          { id: 'visits', label: '📋 Visit Timeline & History' },
          { id: 'prescriptions', label: '💊 My Prescriptions' },
        ].map((t) => (
          <button
            key={t.id}
            onClick={() => setActiveTab(t.id as any)}
            className={`pb-3 font-bold text-sm whitespace-nowrap transition-all border-b-2 ${
              activeTab === t.id
                ? 'border-brand-sky text-brand-sky'
                : 'border-transparent text-slate-400 hover:text-slate-200'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {/* ── TAB 1: CLINICAL INTAKE INTERVIEW ── */}
      {activeTab === 'intake' && (
        <div className="space-y-6">
          {/* Consultation Mode Switcher (Fully Restored: Modern Medical & Ayurvedic Intake) */}
          <div className="glass-card p-4 sm:p-5 rounded-2xl border border-slate-700/80 bg-gradient-to-r from-dark-900 via-dark-850 to-dark-900 flex flex-col md:flex-row items-start md:items-center justify-between gap-4 shadow-lg">
            <div className="space-y-1">
              <div className="flex items-center gap-2 flex-wrap">
                <span className="text-xs font-bold uppercase tracking-wider text-brand-teal">
                  {ui.consultation_mode_title || 'Consultation Mode'}
                </span>
                {activeVisit?.department && (
                  <span className={`px-2.5 py-0.5 rounded-full border text-[11px] font-bold flex items-center gap-1.5 ${
                    isAyurvedicOpdVisit 
                      ? 'bg-emerald-500/20 text-emerald-300 border-emerald-500/30' 
                      : 'bg-sky-500/20 text-sky-300 border-sky-500/30'
                  }`}>
                    <span>{isAyurvedicOpdVisit ? '🌿' : '🩺'}</span>
                    <span>OPD: {activeVisit.department}</span>
                  </span>
                )}
                {consultationMode === 'AYUSH' && !isAyurvedicOpdVisit && (
                  <span className="px-2 py-0.5 rounded-md bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 text-[10px] font-bold">
                    🌿 Ayurvedic OPD
                  </span>
                )}
              </div>
              <p className="text-xs text-slate-300">
                {consultationMode === 'AYUSH' ? ui.mode_ayush_desc : ui.mode_modern_desc}
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-2 w-full md:w-auto">
              <button
                id="mode-modern-btn"
                onClick={() => {
                  setConsultationMode('MODERN');
                  setIsReviewOpen(false);
                }}
                className={`flex-1 md:flex-none px-4 py-2 rounded-xl text-xs font-bold transition-all border flex items-center justify-center gap-2 cursor-pointer ${
                  consultationMode === 'MODERN'
                    ? 'bg-sky-600 text-white border-sky-400 shadow-lg shadow-sky-500/20 ring-1 ring-sky-400/50'
                    : 'bg-dark-800 text-slate-400 border-slate-700 hover:text-white hover:border-slate-500'
                }`}
              >
                <span>🩺</span>
                <span>{ui.mode_modern || 'Modern Clinical History'}</span>
              </button>
              <button
                id="mode-ayush-btn"
                onClick={() => {
                  setConsultationMode('AYUSH');
                  setAyushSystem('AYURVEDA');
                  setIsReviewOpen(false);
                }}
                className={`flex-1 md:flex-none px-4 py-2 rounded-xl text-xs font-bold transition-all border flex items-center justify-center gap-2 cursor-pointer ${
                  consultationMode === 'AYUSH'
                    ? 'bg-emerald-600 text-white border-emerald-400 shadow-lg shadow-emerald-500/20 ring-1 ring-emerald-400/50'
                    : 'bg-dark-800 text-slate-400 border-slate-700 hover:text-white hover:border-slate-500'
                }`}
              >
                <span>🌿</span>
                <span>{ui.mode_ayush || 'Ayurvedic Health History'}</span>
              </button>
            </div>
          </div>

          {/* Emergency Interrupt Warning if Red-flagged */}
          {(sessionData?.triage_flag === 'RED' || (sessionData as any)?.triage?.flag === 'RED' || (sessionData as any)?.status === 'EMERGENCY_HALTED') && (
            <div className="p-5 rounded-2xl bg-rose-950/50 border-2 border-rose-500 text-rose-200 text-xs font-bold flex items-center gap-4 shadow-xl animate-pulse">
              <ShieldAlert className="w-8 h-8 text-rose-400 shrink-0" />
              <div>
                <span className="text-sm font-extrabold uppercase text-rose-300 block mb-0.5">Emergency Triage Interruption</span>
                <span>{ui.emergency_alert}</span>
              </div>
            </div>
          )}

          {/* Yellow Priority Triage Notification */}
          {(sessionData?.triage_flag === 'YELLOW' || (sessionData as any)?.triage?.flag === 'YELLOW') && (
            <div className="p-4 rounded-2xl bg-amber-950/40 border border-amber-500/50 text-amber-200 text-xs font-bold flex items-center gap-3 shadow-lg">
              <ShieldAlert className="w-6 h-6 text-amber-400 shrink-0" />
              <div>
                <span className="text-xs font-extrabold uppercase text-amber-300 block">Priority Clinical Review</span>
                <span>Please continue. Your information will be given priority for clinical review by the physician.</span>
              </div>
            </div>
          )}

          {/* Clinical Review & Confirmation Modal (Modern & AYUSH) */}
          {isReviewOpen && reviewData && (
            <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-4">
              <div className="glass-card max-w-xl w-full p-6 sm:p-8 rounded-3xl border border-sky-500/40 bg-dark-900 space-y-6 shadow-2xl max-h-[90vh] overflow-y-auto">
                <div className="flex items-center justify-between border-b border-slate-700/60 pb-4">
                  <div className="flex items-center gap-3">
                    <span className="text-2xl">{consultationMode === 'AYUSH' ? '🌿' : '🩺'}</span>
                    <div>
                      <h3 className="text-lg font-bold text-white">
                        {consultationMode === 'AYUSH' ? (ui.review_title || 'Your Health History Review') : (ui.modern_review_title || 'Review Your Clinical History')}
                      </h3>
                      <p className="text-xs text-slate-400">
                        {consultationMode === 'AYUSH' ? (ui.review_subtitle || 'Please check your reported information before final submission') : (ui.modern_review_subtitle || 'Please check your symptoms and details before submitting to the doctor')}
                      </p>
                    </div>
                  </div>
                </div>

                <div className="space-y-2.5">
                  {reviewData.items && reviewData.items.map((it: any, idx: number) => (
                    <div key={idx} className="p-3.5 rounded-xl bg-dark-800 border border-slate-700 flex items-start justify-between gap-3 text-xs">
                      <span className="font-bold text-slate-300">{it.label}</span>
                      <span className="text-brand-sky font-semibold text-right max-w-[60%]">{it.value}</span>
                    </div>
                  ))}
                </div>

                {/* Routing & Doctor Preview */}
                {doctorRec && (
                  <div className="pt-1">
                    <DoctorRecommendationCard
                      recommendation={doctorRec}
                      isLoading={loadingDoctorRec}
                      language={prefLang}
                    />
                  </div>
                )}

                <div className="flex flex-col sm:flex-row gap-3 pt-2">
                  <button
                    onClick={() => confirmSessionMutation.mutate()}
                    disabled={confirmSessionMutation.isPending}
                    className="flex-1 py-3.5 px-4 rounded-xl bg-brand-primary hover:bg-sky-400 text-white font-bold text-xs flex items-center justify-center gap-2 shadow-lg shadow-sky-500/20 cursor-pointer transition-all"
                  >
                    <CheckCircle2 className="w-4 h-4" />
                    <span>{confirmSessionMutation.isPending ? 'Submitting...' : (ui.confirm_btn || 'Confirm & Submit to Doctor')}</span>
                  </button>
                  <button
                    onClick={() => setIsReviewOpen(false)}
                    className="py-3.5 px-4 rounded-xl bg-dark-800 hover:bg-dark-700 text-slate-300 border border-slate-700 font-bold text-xs cursor-pointer transition-all"
                  >
                    {ui.change_btn || 'Edit Answers'}
                  </button>
                </div>
              </div>
            </div>
          )}

          <div className="grid lg:grid-cols-12 gap-6">
            {/* Left / Main Interview Panel */}
            <div className="lg:col-span-8 space-y-6">
              {loadingSession ? (
                <CardSkeleton />
              ) : isCompleted ? (
                <div className="glass-card p-6 sm:p-8 rounded-3xl border border-emerald-500/40 space-y-6 animate-fadeIn">
                  {/* Header Success & Token */}
                  <div className="flex items-center justify-between flex-wrap gap-4 border-b border-slate-700/60 pb-5">
                    <div className="flex items-center gap-3.5">
                      <div className="w-12 h-12 rounded-2xl bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 flex items-center justify-center shrink-0">
                        <CheckCircle2 className="w-7 h-7" />
                      </div>
                      <div>
                        <h2 className="text-xl sm:text-2xl font-extrabold text-white">
                          {consultationMode === 'AYUSH' ? ui.ayush_completed : ui.intake_completed}
                        </h2>
                        <p className="text-xs text-slate-300">
                          {consultationMode === 'AYUSH'
                            ? 'Your structured Ayurvedic Dashavidha Pariksha, Ahara & Vihara history has been recorded for the physician.'
                            : 'Your intake responses have been triaged by AI and submitted to the doctor.'}
                        </p>
                        {consultationMode === 'AYUSH' && (
                          <div className="mt-2 flex items-center gap-2">
                            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-emerald-500/20 text-emerald-300 border border-emerald-500/40 text-xs font-bold">
                              <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
                              <span>{ui.confirmed_badge}</span>
                            </span>
                            <button
                              onClick={() => setIsReviewOpen(true)}
                              className="px-3 py-1 rounded-full bg-dark-700 hover:bg-dark-600 text-brand-teal border border-slate-600 text-xs font-bold transition-all cursor-pointer"
                            >
                              {ui.change_btn}
                            </button>
                          </div>
                        )}
                      </div>
                    </div>

                  <button
                    onClick={() => {
                      queryClient.invalidateQueries({ queryKey: ['patientQueueStatus'] });
                      refetchQueueStatus();
                    }}
                    className="px-3.5 py-1.5 rounded-xl bg-dark-700 hover:bg-dark-600 text-brand-sky border border-slate-600 text-xs font-bold flex items-center gap-1.5 transition-all cursor-pointer shadow-sm"
                  >
                    <RefreshCw className={`w-3.5 h-3.5 ${fetchingQueueStatus ? 'animate-spin' : ''}`} />
                    <span>Refresh Queue</span>
                  </button>
                </div>

                {/* 🩺 AI-Assisted Department & Doctor Recommendation Card */}
                <DoctorRecommendationCard
                  recommendation={doctorRec}
                  isLoading={loadingDoctorRec}
                  language={prefLang}
                />

                {/* 🎯 Real-Time Outpatient Queue Position & Patients Ahead Big Widget */}
                <div className="p-6 rounded-3xl bg-gradient-to-br from-dark-900 via-sky-950/40 to-dark-900 border border-sky-500/40 space-y-6 shadow-2xl">
                  <div className="flex items-center justify-between flex-wrap gap-2">
                    <span className="text-xs font-extrabold uppercase tracking-widest text-brand-sky flex items-center gap-2">
                      <Users className="w-4 h-4 text-brand-teal" />
                      <span>Live Outpatient Queue Tracker</span>
                    </span>
                    <span className="flex items-center gap-1.5 text-[11px] font-semibold text-emerald-400">
                      <span className="w-2 h-2 rounded-full bg-emerald-400 animate-ping" />
                      <span>Real-time OPD Broadcast</span>
                    </span>
                  </div>

                  {/* 3 Metric Cards: Position, Patients Ahead, Est Wait */}
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                    {/* Position */}
                    <div className="p-4 rounded-2xl bg-dark-800/90 border border-sky-500/30 text-center space-y-1">
                      <span className="text-xs font-semibold text-slate-400 block">Your Token / Position</span>
                      <div className="text-3xl sm:text-4xl font-black text-brand-sky">
                        #{queueStatus?.in_queue ? queueStatus.queue_position : 1}
                      </div>
                      <span className="text-[10px] font-bold text-slate-400 block">
                        {queueStatus?.in_queue && queueStatus.queue_position === 1 ? '🌟 YOU ARE NEXT!' : 'In Doctor Queue'}
                      </span>
                    </div>

                    {/* Patients Ahead */}
                    <div className="p-4 rounded-2xl bg-dark-800/90 border border-amber-500/30 text-center space-y-1">
                      <span className="text-xs font-semibold text-slate-400 block">Patients Ahead of You</span>
                      <div className="text-3xl sm:text-4xl font-black text-amber-400">
                        {queueStatus?.in_queue ? queueStatus.patients_ahead : 0}
                      </div>
                      <span className="text-[10px] font-bold text-slate-400 block">
                        {queueStatus?.in_queue && queueStatus.patients_ahead === 0
                          ? 'Zero ahead • Doctor ready'
                          : `${queueStatus?.patients_ahead ?? 0} patient${queueStatus?.patients_ahead !== 1 ? 's' : ''} before your turn`}
                      </span>
                    </div>

                    {/* Estimated Wait */}
                    <div className="p-4 rounded-2xl bg-dark-800/90 border border-emerald-500/30 text-center space-y-1">
                      <span className="text-xs font-semibold text-slate-400 block">Estimated Wait Time</span>
                      <div className="text-3xl sm:text-4xl font-black text-emerald-400">
                        ~{queueStatus?.in_queue ? queueStatus.estimated_wait_minutes : 5}
                        <span className="text-sm font-bold text-slate-400 ml-1">mins</span>
                      </div>
                      <span className="text-[10px] font-bold text-slate-400 block">
                        {queueStatus?.department || 'General Medicine'}
                      </span>
                    </div>
                  </div>

                  {/* 🚶 Visual Queue Sequence / Line Progression Diagram */}
                  <div className="p-4 rounded-2xl bg-dark-800/60 border border-slate-700/80 space-y-3">
                    <span className="text-[11px] font-bold text-slate-300 block uppercase tracking-wider">
                      Consultation Queue Progression Line:
                    </span>
                    <div className="flex items-center justify-between gap-2 overflow-x-auto py-2">
                      {/* Doctor Cabin */}
                      <div className="flex flex-col items-center gap-1 shrink-0 px-3 py-2 rounded-xl bg-teal-500/10 border border-teal-500/30 text-teal-300">
                        <Stethoscope className="w-5 h-5 text-brand-teal" />
                        <span className="text-[10px] font-bold">Doctor Cabin</span>
                      </div>

                      <ArrowRight className="w-4 h-4 text-slate-600 shrink-0" />

                      {/* Ahead Patients Icons */}
                      {(queueStatus?.patients_ahead ?? 0) > 0 ? (
                        <>
                          <div className="flex items-center gap-1.5 shrink-0 px-3 py-2 rounded-xl bg-dark-700 border border-slate-600 text-slate-300 text-xs">
                            <Users className="w-4 h-4 text-amber-400" />
                            <span className="text-[11px] font-semibold">{queueStatus?.patients_ahead} Ahead in Line</span>
                          </div>
                          <ArrowRight className="w-4 h-4 text-slate-600 shrink-0" />
                        </>
                      ) : null}

                      {/* YOU in queue */}
                      <div className="flex flex-col items-center gap-1 shrink-0 px-4 py-2 rounded-xl bg-brand-primary/20 border-2 border-brand-primary text-brand-sky font-bold shadow-lg shadow-sky-500/20 animate-pulse">
                        <UserCheck className="w-5 h-5 text-brand-sky" />
                        <span className="text-[11px]">YOU (#{queueStatus?.queue_position || 1})</span>
                      </div>

                      <ArrowRight className="w-4 h-4 text-slate-600 shrink-0" />

                      {/* Total Queue info */}
                      <div className="flex flex-col items-center gap-1 shrink-0 px-3 py-2 rounded-xl bg-dark-700/60 border border-slate-700 text-slate-400 text-[10px]">
                        <span>Total in OPD</span>
                        <strong className="text-white text-xs">{queueStatus?.total_in_queue || 1} Patients</strong>
                      </div>
                    </div>
                  </div>

                  {/* Localized Banner Notice */}
                  <div className="p-4 rounded-2xl bg-sky-950/30 border border-sky-500/30 flex items-start gap-3">
                    <ShieldAlert className="w-5 h-5 text-brand-sky shrink-0 mt-0.5" />
                    <div className="space-y-1 text-xs">
                      <strong className="block text-brand-sky font-bold">
                        {prefLang === 'te'
                          ? (queueStatus?.message_te || 'మీరు క్యూలో వేచి ఉన్నారు.')
                          : prefLang === 'hi'
                          ? (queueStatus?.message_hi || 'आप प्रतीक्षा कतार में हैं।')
                          : prefLang === 'or'
                          ? (queueStatus?.message_or || 'ଆପଣ ଧାଡ଼ିରେ ଅଛନ୍ତି।')
                          : (queueStatus?.message || `You are #${queueStatus?.queue_position || 1} in queue. ${queueStatus?.patients_ahead ?? 0} patients are ahead of you.`)}
                      </strong>
                      <p className="text-slate-300">
                        Please take a seat in the waiting lounge. When your turn arrives, the doctor will call you in for consultation.
                      </p>
                    </div>
                  </div>
                </div>

                {/* Actions */}
                <div className="pt-2 flex justify-center gap-3">
                  <button
                    onClick={() => {
                      queryClient.invalidateQueries({ queryKey: ['clinicalSession'] });
                      refetchSession();
                    }}
                    className="px-5 py-2.5 rounded-xl font-bold bg-dark-700 hover:bg-dark-600 text-slate-200 border border-slate-600 text-xs sm:text-sm flex items-center gap-2 cursor-pointer transition-all"
                  >
                    <RefreshCw className="w-4 h-4" />
                    <span>{ui.redo_intake}</span>
                  </button>
                </div>
              </div>
            ) : !consentAcknowledged ? (
              /* Dedicated Patient Consent & Privacy Notice (SIH Req #7) */
              <div className="glass-card p-6 sm:p-10 rounded-3xl border border-sky-500/40 bg-gradient-to-br from-dark-900 via-sky-950/20 to-dark-900 text-center space-y-6 animate-fadeIn shadow-2xl">
                <div className="w-16 h-16 mx-auto rounded-3xl bg-sky-500/20 text-brand-sky border border-sky-500/40 flex items-center justify-center text-3xl shadow-lg shadow-sky-500/10">
                  🛡️
                </div>
                <div className="space-y-2 max-w-xl mx-auto">
                  <h3 className="text-2xl sm:text-3xl font-extrabold text-white">
                    {ui.consent_title || 'Patient Consent & Privacy Notice'}
                  </h3>
                  <p className="text-sm text-slate-300 leading-relaxed">
                    {ui.consent_body || 'Your answers will be recorded and structured by clinical AI to assist your doctor during your consultation today. Your privacy and confidentiality are fully protected.'}
                  </p>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 max-w-md mx-auto text-left text-xs">
                  <div className="p-4 rounded-2xl bg-dark-800/80 border border-slate-700/80 flex items-center gap-3">
                    <span className="text-2xl">🔒</span>
                    <div>
                      <strong className="text-white block font-bold text-sm">Protected & Private</strong>
                      <span className="text-slate-400 text-xs">Only authorized hospital doctors view your history</span>
                    </div>
                  </div>
                  <div className="p-4 rounded-2xl bg-dark-800/80 border border-slate-700/80 flex items-center gap-3">
                    <span className="text-2xl">⚡</span>
                    <div>
                      <strong className="text-white block font-bold text-sm">Faster Consultation</strong>
                      <span className="text-slate-400 text-xs">Doctor receives a concise briefing before you enter</span>
                    </div>
                  </div>
                </div>

                <div className="pt-4 flex flex-col sm:flex-row items-center justify-center gap-4 max-w-md mx-auto">
                  <button
                    type="button"
                    onClick={() => {
                      localStorage.setItem(`consent_ack_${patientId}`, 'true');
                      setConsentAcknowledged(true);
                    }}
                    className="w-full sm:w-auto px-8 py-4 rounded-2xl bg-gradient-to-r from-sky-500 to-teal-500 hover:from-sky-400 hover:to-teal-400 text-white font-black text-sm shadow-xl shadow-sky-500/30 hover:scale-105 active:scale-95 transition-all cursor-pointer flex items-center justify-center gap-2"
                  >
                    <CheckCircle2 className="w-5 h-5" />
                    <span>{ui.consent_agree_btn || 'I Agree & Continue'}</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => setActiveTab('timeline')}
                    className="w-full sm:w-auto px-6 py-4 rounded-2xl bg-dark-800 hover:bg-dark-700 text-slate-400 hover:text-white border border-slate-700 text-xs font-bold transition-all cursor-pointer"
                  >
                    {ui.consent_cancel_btn || 'Cancel / Back'}
                  </button>
                </div>
              </div>
            ) : consultationMode === 'AYUSH' && !ayushStarted && (!sessionData?.history?.metadata?.answered_fields || sessionData.history.metadata.answered_fields.length === 0) ? (
              <div className="glass-card p-6 sm:p-10 rounded-3xl border border-emerald-500/40 bg-gradient-to-br from-dark-900 via-emerald-950/20 to-dark-900 text-center space-y-6 animate-fadeIn shadow-2xl">
                <div className="w-16 h-16 mx-auto rounded-3xl bg-emerald-500/20 text-emerald-300 border border-emerald-500/40 flex items-center justify-center text-3xl shadow-lg shadow-emerald-500/10">
                  🌿
                </div>
                <div className="space-y-2 max-w-lg mx-auto">
                  <h3 className="text-2xl sm:text-3xl font-extrabold text-white">
                    🌿 Ayurvedic Health History
                  </h3>
                  <p className="text-sm text-slate-300">
                    Let's understand your health, food habits, and daily routine.
                  </p>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 max-w-md mx-auto text-left text-xs">
                  <div className="p-4 rounded-2xl bg-dark-800/80 border border-slate-700/80 flex items-center gap-3.5">
                    <span className="text-3xl">🎤</span>
                    <div>
                      <strong className="text-white block font-bold text-sm">Speak</strong>
                      <span className="text-slate-400 text-xs">Answer in your own words</span>
                    </div>
                  </div>
                  <div className="p-4 rounded-2xl bg-dark-800/80 border border-slate-700/80 flex items-center gap-3.5">
                    <span className="text-3xl">👆</span>
                    <div>
                      <strong className="text-white block font-bold text-sm">Tap Your Answer</strong>
                      <span className="text-slate-400 text-xs">Large touch buttons on each question</span>
                    </div>
                  </div>
                </div>

                <div className="p-3 rounded-2xl bg-emerald-500/10 border border-emerald-500/25 max-w-md mx-auto text-xs text-emerald-300 font-bold">
                  ✨ You don't need to know any medical terms.
                </div>

                <div className="pt-2">
                  <button
                    onClick={() => setAyushStarted(true)}
                    className="px-8 py-4 rounded-2xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white font-black text-sm shadow-xl shadow-emerald-500/30 hover:scale-105 active:scale-95 transition-all cursor-pointer flex items-center gap-2 mx-auto"
                  >
                    <span>🌿</span>
                    <span>Start Health History</span>
                  </button>
                </div>
              </div>
            ) : isInterviewStopped ? (
              <div className="glass-card p-6 sm:p-8 rounded-3xl border border-amber-500/40 bg-gradient-to-br from-amber-950/20 via-dark-800 to-dark-900 space-y-6 text-center shadow-2xl animate-fadeIn">
                <div className="w-16 h-16 rounded-3xl bg-amber-500/20 border border-amber-500/40 text-amber-400 flex items-center justify-center text-3xl mx-auto shadow-lg shadow-amber-500/10">
                  ⏹
                </div>
                <div className="space-y-2 max-w-md mx-auto">
                  <span className="text-xs font-bold uppercase tracking-wider text-amber-400 px-3 py-1 rounded-full bg-amber-500/10 border border-amber-500/30">
                    {ui.interview_incomplete_banner || 'Interview Ended Early (Incomplete)'}
                  </span>
                  <h3 className="text-xl sm:text-2xl font-black text-white pt-1">
                    Your answers so far have been saved
                  </h3>
                  <p className="text-sm text-slate-300 leading-relaxed">
                    {ui.incomplete_status_msg || 'Your responses up to this point have been safely stored for the doctor. Unanswered questions remain not reported.'}
                  </p>
                </div>

                <div className="p-4 rounded-2xl bg-dark-900/80 border border-slate-700/80 max-w-sm mx-auto flex items-center justify-between text-xs">
                  <span className="text-slate-400 font-semibold">{ui.completed_ratio_label || 'Questions Completed'}:</span>
                  <span className="font-bold text-amber-300 font-mono text-sm">
                    {incompleteMetadata?.completed_questions ?? sessionData?.history?.metadata?.completed_questions ?? 0} / {incompleteMetadata?.total_questions ?? sessionData?.history?.metadata?.total_questions ?? 0}
                  </span>
                </div>

                <div className="pt-2 flex flex-col sm:flex-row gap-3 justify-center max-w-md mx-auto">
                  <button
                    type="button"
                    id="resume-interview-btn"
                    onClick={() => resumeInterviewMutation.mutate()}
                    disabled={resumeInterviewMutation.isPending}
                    className="flex-1 py-3.5 px-6 rounded-2xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white font-bold text-sm shadow-xl shadow-emerald-500/20 hover:scale-102 active:scale-98 transition-all cursor-pointer flex items-center justify-center gap-2"
                  >
                    <span>▶️</span>
                    <span>{resumeInterviewMutation.isPending ? 'Resuming...' : (ui.resume_interview_btn || '▶️ Resume Interview')}</span>
                  </button>
                </div>
              </div>
            ) : currentQuestion ? (
              <div className="glass-card p-6 sm:p-8 rounded-3xl border border-slate-700/80 space-y-6 relative overflow-hidden">
                {/* Question Header & Audio Control */}
                <div className="flex items-start justify-between gap-4">
                  <div className="space-y-1">
                    <span className="text-xs font-bold uppercase tracking-wider text-brand-sky flex items-center gap-1.5">
                      <Sparkles className="w-3.5 h-3.5 text-brand-teal" />
                      <span>{ui.ai_assistant} • {ui.question} {sessionData?.current_question_index || 1} {ui.of} {sessionData?.total_questions || 5}</span>
                    </span>
                    <h3 className="text-xl sm:text-2xl font-bold text-white leading-snug">
                      {questionPromptText}
                    </h3>
                  </div>

                  {/* Read Aloud Neural Voice Button */}
                  <button
                    onClick={() => playNeuralTTS(questionPromptText)}
                    disabled={audioLoading}
                    className={`p-3 rounded-2xl border transition-all ${
                      audioPlaying
                        ? 'bg-brand-primary text-white border-brand-sky animate-pulse'
                        : 'bg-dark-700/80 hover:bg-brand-primary/20 text-brand-sky border-slate-700'
                    }`}
                    title={ui.listen_btn}
                  >
                    <Volume2 className="w-5 h-5" />
                  </button>
                </div>

                {/* Voice Visualizer / Live Streaming Speech-to-Text Panel */}
                {prefMode === 'voice' && (
                  <div className="p-6 rounded-2xl bg-dark-900/80 border border-sky-500/30 text-center space-y-4 shadow-xl shadow-sky-500/5">
                    {/* Live Speech Waveform & Status */}
                    <div className="flex items-center justify-between px-2">
                      <div className="flex items-center gap-2">
                        <span className={`w-3 h-3 rounded-full ${isRecording ? 'bg-rose-500 animate-ping' : 'bg-slate-600'}`} />
                        <span className="text-xs font-bold uppercase tracking-wider text-slate-300">
                          {isRecording ? (
                            <span className="text-rose-400">🟢 Live Listening ({prefLang.toUpperCase()})... Speak now</span>
                          ) : (
                            <span className="text-slate-400">Voice AI Ready</span>
                          )}
                        </span>
                      </div>
                      <span className="text-[11px] px-2.5 py-0.5 rounded-full bg-brand-primary/20 text-brand-sky border border-brand-primary/30 font-semibold">
                        Real-time Speech-to-Text
                      </span>
                    </div>

                    {/* Animated Sound Waves */}
                    <div className="flex justify-center items-center gap-1.5 h-10 py-1">
                      {isRecording ? (
                        <>
                          <span className="w-1.5 bg-brand-sky rounded-full animate-wave-1" />
                          <span className="w-1.5 bg-brand-primary rounded-full animate-wave-2" />
                          <span className="w-1.5 bg-rose-500 rounded-full animate-wave-3" />
                          <span className="w-1.5 bg-brand-teal rounded-full animate-wave-4" />
                          <span className="w-1.5 bg-brand-sky rounded-full animate-wave-5" />
                          <span className="w-1.5 bg-rose-500 rounded-full animate-wave-2" />
                          <span className="w-1.5 bg-brand-primary rounded-full animate-wave-4" />
                        </>
                      ) : (
                        <span className="text-xs text-slate-500 font-medium">Click microphone button below to start speaking</span>
                      )}
                    </div>

                    {/* Big Interactive Microphone Button */}
                    <div className="flex justify-center gap-4 items-center">
                      <button
                        onClick={isRecording ? stopVoiceRecording : startVoiceRecording}
                        className={`px-6 py-3.5 rounded-2xl font-bold flex items-center gap-3 transition-all ${
                          isRecording
                            ? 'bg-rose-500 hover:bg-rose-600 text-white shadow-xl shadow-rose-500/40 animate-pulse active:scale-95'
                            : 'bg-gradient-to-r from-brand-primary to-brand-teal hover:from-sky-400 hover:to-teal-400 text-white shadow-xl shadow-sky-500/25 hover:scale-105 active:scale-95'
                        }`}
                      >
                        {isRecording ? (
                          <>
                            <MicOff className="w-6 h-6" />
                            <span className="text-sm">⏹️ Finish Speaking & Submit</span>
                          </>
                        ) : (
                          <>
                            <Mic className="w-6 h-6 animate-bounce" />
                            <span className="text-sm">🎙️ Tap to Speak (Live Recognition)</span>
                          </>
                        )}
                      </button>
                    </div>

                    {/* Real-time Streaming Live Text Box */}
                    <div className="p-4 rounded-2xl bg-dark-800/90 border border-slate-700 text-left min-h-[70px] flex flex-col justify-center transition-all">
                      <div className="text-[10px] font-bold uppercase tracking-wider text-brand-sky mb-1 flex items-center gap-1.5">
                        <Activity className="w-3.5 h-3.5 text-brand-teal" />
                        <span>Live Voice Stream (Printing as you talk):</span>
                      </div>
                      <div className="text-sm font-semibold text-white">
                        {isTranscribing ? (
                          <span className="text-teal-400 font-medium flex items-center gap-2 animate-pulse">
                            <Sparkles className="w-4 h-4 animate-spin text-brand-teal" />
                            Transcribing audio via Groq Whisper Turbo AI...
                          </span>
                        ) : transcriptInterim || inputText ? (
                          <span className="text-brand-sky animate-fadeIn font-mono">
                            "{transcriptInterim || inputText}"
                            {isRecording && <span className="inline-block w-2 h-4 bg-brand-sky ml-1 animate-pulse" />}
                          </span>
                        ) : (
                          <span className="text-slate-500 italic text-xs">
                            Start talking — your spoken words will appear here in real-time...
                          </span>
                        )}
                      </div>
                    </div>
                  </div>
                )}

                {/* Quick Touch Options & Severity Scale */}
                <div className="space-y-4 pt-2">
                  {/* Chief Complaint Quick Touch Tiles (SIH Req #8 & #38) */}
                  {(currentQuestion.field_name === 'chief_complaint' || currentQuestion.field_name === 'ayush_chief_complaint' || !sessionData?.history?.chief_complaint?.text) && (
                    <div className="p-4 rounded-2xl bg-dark-800/80 border border-slate-700 space-y-3">
                      <span className="text-xs font-bold text-brand-sky block">
                        {ui.cc_quick_title || 'Common Health Reasons (Tap to select):'}
                      </span>
                      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
                        {[
                          { id: 'fever', label: ui.cc_fever || '🌡️ Fever', val: 'Fever' },
                          { id: 'cough', label: ui.cc_cough || '🤧 Cough / Cold', val: 'Cough and cold' },
                          { id: 'headache', label: ui.cc_headache || '🤕 Headache', val: 'Headache' },
                          { id: 'stomach', label: ui.cc_stomach || '🤢 Stomach Pain', val: 'Stomach pain' },
                          { id: 'chest', label: ui.cc_chest || '🫀 Chest Pain', val: 'Chest pain' },
                          { id: 'breathing', label: ui.cc_breathing || '🫁 Breathing Problem', val: 'Difficulty in breathing' },
                          { id: 'pain', label: ui.cc_pain || '🦵 Body / Joint Pain', val: 'Body and joint pain' },
                          { id: 'other', label: ui.cc_other || '🩺 Other Problem', val: 'General health issue' },
                        ].map((tile) => (
                          <button
                            key={tile.id}
                            type="button"
                            onClick={() =>
                              submitAnswerMutation.mutate({
                                answer: tile.val,
                                targetField: currentQuestion.field_name,
                                isTouch: true,
                                touchVal: tile.val,
                              })
                            }
                            className="p-3 rounded-xl bg-dark-700 hover:bg-sky-500/20 hover:border-sky-400 border border-slate-600 text-slate-200 hover:text-white text-xs font-bold transition-all text-center flex items-center justify-center cursor-pointer shadow-sm hover:scale-[1.02] active:scale-95"
                          >
                            <span>{tile.label}</span>
                          </button>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Dynamic Options */}
                  {currentQuestion.options && currentQuestion.options.length > 0 && (
                    <div>
                      <span className="text-xs font-bold text-slate-400 block mb-2">{ui.touch_options}</span>
                      <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                        {currentQuestion.options.map((opt: any) => {
                          const labelText = typeof opt.label === 'object' ? (opt.label[prefLang] || opt.label.en || opt.value) : (opt.label || opt.value);
                          return (
                            <button
                              key={opt.value}
                              onClick={() =>
                                submitAnswerMutation.mutate({
                                  answer: String(labelText),
                                  targetField: currentQuestion.field_name,
                                  isTouch: true,
                                  touchVal: String(opt.value),
                                })
                              }
                              className="p-3 rounded-xl bg-dark-700/80 hover:bg-brand-primary/20 hover:border-brand-primary/40 border border-slate-700 text-slate-200 text-sm font-semibold transition-all text-center"
                            >
                              {labelText}
                            </button>
                          );
                        })}
                      </div>
                    </div>
                  )}

                  {/* Pain Severity Scale (0 to 10) if field is severity or scale */}
                  {(currentQuestion.field_name === 'severity' || currentQuestion.input_type === 'scale') && (
                    <div className="p-4 rounded-2xl bg-dark-800/80 border border-slate-700 space-y-2">
                      <span className="text-xs font-bold text-brand-sky block">📊 Rate Severity (0 = None, 10 = Extreme Pain):</span>
                      <div className="grid grid-cols-6 sm:grid-cols-11 gap-1.5">
                        {[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map((num) => (
                          <button
                            key={num}
                            onClick={() =>
                              submitAnswerMutation.mutate({
                                answer: `${num} out of 10`,
                                targetField: currentQuestion.field_name,
                                isTouch: true,
                                touchVal: String(num),
                              })
                            }
                            className={`py-2 rounded-xl text-xs font-bold border transition-all ${
                              num >= 7
                                ? 'bg-rose-500/20 text-rose-400 border-rose-500/40 hover:bg-rose-500/40'
                                : num >= 4
                                ? 'bg-amber-500/20 text-amber-400 border-amber-500/40 hover:bg-amber-500/40'
                                : 'bg-emerald-500/20 text-emerald-400 border-emerald-500/40 hover:bg-emerald-500/40'
                            }`}
                          >
                            {num}
                          </button>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Quick Duration Chips if field is duration */}
                  {(currentQuestion.field_name === 'duration_days' || currentQuestion.field_name === 'duration') && (
                    <div className="p-4 rounded-2xl bg-dark-800/80 border border-slate-700 space-y-2">
                      <span className="text-xs font-bold text-brand-sky block">⏱️ Quick Duration Select:</span>
                      <div className="flex flex-wrap gap-2">
                        {['1 day', '2 days', '3 days', '5 days', '1 week', '2 weeks', '1 month'].map((dur, i) => (
                          <button
                            key={i}
                            onClick={() =>
                              submitAnswerMutation.mutate({
                                answer: dur,
                                targetField: currentQuestion.field_name,
                                isTouch: true,
                                touchVal: String(i + 1),
                              })
                            }
                            className="px-3.5 py-1.5 rounded-xl bg-dark-700 hover:bg-brand-primary/20 border border-slate-700 text-xs font-semibold text-slate-200"
                          >
                            {dur}
                          </button>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Standard Text Box with Voice Toggle */}
                  <div className="flex gap-2 items-center">
                    <button
                      onClick={isRecording ? stopVoiceRecording : startVoiceRecording}
                      className={`p-3 rounded-xl font-bold flex items-center justify-center transition-all cursor-pointer shrink-0 ${
                        isRecording
                          ? 'bg-rose-500 hover:bg-rose-600 text-white shadow-lg shadow-rose-500/40 animate-pulse'
                          : 'bg-dark-700/90 hover:bg-brand-primary/20 text-brand-sky border border-slate-700 hover:border-brand-primary/40'
                      }`}
                      title={isRecording ? 'Stop & Submit Voice' : 'Tap to speak your answer'}
                    >
                      {isRecording ? <MicOff className="w-5 h-5" /> : <Mic className="w-5 h-5" />}
                    </button>
                    <input
                      type="text"
                      value={inputText}
                      onChange={(e) => setInputText(e.target.value)}
                      onKeyDown={(e) => {
                        if (e.key === 'Enter' && inputText.trim()) {
                          submitAnswerMutation.mutate({
                            answer: inputText.trim(),
                            targetField: currentQuestion.field_name,
                          });
                        }
                      }}
                      placeholder={isRecording ? "🔴 Listening... Speak now" : ui.type_box}
                      className={`flex-1 px-4 py-3 rounded-xl bg-dark-700/90 border text-white placeholder-slate-500 text-sm focus:outline-none transition-all ${
                        isRecording ? 'border-rose-500/60 ring-2 ring-rose-500/20' : 'border-slate-700 focus:border-brand-primary'
                      }`}
                    />
                    <button
                      onClick={() => {
                        if (inputText.trim()) {
                          submitAnswerMutation.mutate({
                            answer: inputText.trim(),
                            targetField: currentQuestion.field_name,
                          });
                        }
                      }}
                      disabled={submitAnswerMutation.isPending || !inputText.trim()}
                      className="px-5 py-3 rounded-xl font-bold bg-brand-primary hover:bg-sky-400 text-white text-sm transition-all disabled:opacity-50 flex items-center gap-1.5 cursor-pointer"
                    >
                      <Send className="w-4 h-4" />
                      <span>{ui.submit_btn}</span>
                    </button>
                  </div>

                  {/* End Interview Trigger */}
                  <div className="pt-4 border-t border-slate-700/60 flex items-center justify-center">
                    <button
                      type="button"
                      id="end-interview-btn"
                      onClick={() => setIsEndInterviewModalOpen(true)}
                      className="inline-flex items-center gap-2 px-5 py-2 rounded-xl text-xs font-bold text-rose-300 hover:text-white bg-rose-500/10 hover:bg-rose-500/25 border border-rose-500/30 transition-all cursor-pointer shadow-sm hover:scale-102"
                      title={ui.end_interview_btn || '⏹ End Interview'}
                    >
                      <span className="text-sm">⏹</span>
                      <span>{ui.end_interview_btn || '⏹ End Interview'}</span>
                    </button>
                  </div>
                </div>
              </div>
            ) : null}
          </div>

          {/* Right Sidebar: Live OPD Queue Status & Dialogue Log */}
          <div className="lg:col-span-4 space-y-4">
            {/* Live Queue Position Card */}
            <div className="glass-card p-5 rounded-3xl border border-sky-500/30 space-y-3 shadow-lg">
              <div className="flex items-center justify-between">
                <span className="text-xs font-extrabold uppercase tracking-wider text-brand-sky flex items-center gap-1.5">
                  <Users className="w-3.5 h-3.5 text-brand-teal" />
                  <span>Your Queue Status</span>
                </span>
                <span className="w-2 h-2 rounded-full bg-emerald-400 animate-ping" />
              </div>

              <div className="grid grid-cols-2 gap-2">
                <div className="p-3 rounded-2xl bg-dark-800/80 border border-slate-700 text-center">
                  <span className="text-[10px] text-slate-400 font-semibold block">Position</span>
                  <span className="text-2xl font-black text-brand-sky">
                    #{queueStatus?.in_queue ? queueStatus.queue_position : 1}
                  </span>
                </div>
                <div className="p-3 rounded-2xl bg-dark-800/80 border border-slate-700 text-center">
                  <span className="text-[10px] text-slate-400 font-semibold block">Patients Ahead</span>
                  <span className="text-2xl font-black text-amber-400">
                    {queueStatus?.in_queue ? queueStatus.patients_ahead : 0}
                  </span>
                </div>
              </div>

              <div className="text-[11px] text-slate-300 font-medium bg-dark-900/60 p-2.5 rounded-xl border border-slate-800 flex items-center justify-between">
                <span>⏱️ Est. Wait: <strong className="text-emerald-400">~{queueStatus?.in_queue ? queueStatus.estimated_wait_minutes : 5} mins</strong></span>
                <span className="text-[10px] text-slate-400">{queueStatus?.department || 'OPD-1'}</span>
              </div>
            </div>

            {/* Conversation Transcript Log */}
            <div className="glass-card p-5 rounded-3xl border border-slate-700/80 space-y-4 max-h-[400px] flex flex-col">
              <h4 className="text-xs font-bold uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
                <Clock className="w-3.5 h-3.5 text-brand-sky" />
                <span>Conversation Transcript</span>
              </h4>
              <div className="flex-1 overflow-y-auto space-y-3 pr-1">
                {dialogue.length === 0 ? (
                  <div className="text-center text-xs text-slate-500 py-8">
                    Transcript will appear as you interact.
                  </div>
                ) : (
                  dialogue.map((d, i) => (
                    <div
                      key={i}
                      className={`p-3 rounded-xl text-xs font-medium ${
                        d.role === 'patient'
                          ? 'bg-sky-500/10 border border-sky-500/30 text-sky-200 ml-4'
                          : 'bg-dark-700/80 border border-slate-700 text-slate-300 mr-4'
                      }`}
                    >
                      <strong className="block text-[10px] uppercase font-bold text-slate-400 mb-1">
                        {d.role === 'patient' ? 'You' : 'Clinical AI'}
                      </strong>
                      {d.content}
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>
        </div>
        </div>
      )}

      {/* ── TAB: RAG ASK MY HEALTH RECORDS ── */}
      {activeTab === 'rag' && (
        <div className="glass-card p-6 sm:p-8 rounded-3xl border border-slate-700/80 space-y-6">
          <div>
            <h3 className="text-lg font-bold text-white flex items-center gap-2">
              <Sparkles className="w-5 h-5 text-brand-teal" />
              <span>Ask My Health Records (AI Clinical Assistant)</span>
            </h3>
            <p className="text-xs text-slate-400 mt-1">
              Ask anything about your past visits, laboratory results, medications, and clinical summaries in your preferred language.
            </p>
          </div>

          {/* Quick Questions */}
          <div className="flex flex-wrap gap-2">
            {[
              'What were my latest blood test results?',
              'What medications are currently prescribed to me?',
              'Summarize my main health complaints from my visits.',
              'Do I have any documented drug allergies?',
            ].map((q, idx) => (
              <button
                key={idx}
                onClick={() => {
                  setRagQuery(q);
                  handlePatientRAG(q);
                }}
                className="px-3.5 py-1.5 rounded-xl bg-dark-700/80 hover:bg-brand-primary/20 hover:border-brand-primary/40 border border-slate-700 text-slate-300 text-xs transition-all text-left"
              >
                💡 {q}
              </button>
            ))}
          </div>

          {/* Query Input */}
          <div className="flex gap-2">
            <input
              type="text"
              value={ragQuery}
              onChange={(e) => setRagQuery(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handlePatientRAG()}
              placeholder="Ask a question about your medical history..."
              className="flex-1 px-4 py-3 rounded-xl bg-dark-700/90 border border-slate-700 text-white placeholder-slate-500 text-sm focus:outline-none focus:border-brand-primary"
            />
            <button
              onClick={() => handlePatientRAG()}
              disabled={ragLoading || !ragQuery.trim()}
              className="px-6 py-3 rounded-xl font-bold bg-brand-primary hover:bg-sky-400 text-white text-sm transition-all disabled:opacity-50 flex items-center gap-2"
            >
              {ragLoading ? (
                <span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
              ) : (
                <Sparkles className="w-4 h-4" />
              )}
              <span>Ask AI</span>
            </button>
          </div>

          {/* Answer Display */}
          {ragResult && (
            <div className="p-6 rounded-2xl bg-dark-900/90 border border-teal-500/40 space-y-4 animate-fadeIn">
              <div className="flex items-center justify-between">
                <span className="font-bold text-teal-400 text-xs uppercase tracking-wider flex items-center gap-1.5">
                  <Sparkles className="w-3.5 h-3.5" />
                  <span>Verified Medical Record Summary:</span>
                </span>
                <button
                  onClick={() => playNeuralTTS(ragResult.answer)}
                  className="p-2 rounded-xl bg-dark-700 hover:bg-dark-600 text-brand-sky text-xs flex items-center gap-1"
                >
                  <Volume2 className="w-4 h-4" />
                  <span>Listen</span>
                </button>
              </div>

              <div className="text-sm text-slate-200 leading-relaxed rag-answer">
                <RagMarkdown text={ragResult.answer} />
              </div>

              {ragResult.sources && ragResult.sources.length > 0 && (
                <div className="pt-3 border-t border-slate-800 space-y-2">
                  <span className="text-[11px] font-bold text-slate-400 block">Verified EMR Sources:</span>
                  <div className="space-y-1.5">
                    {ragResult.sources.map((s: any, idx: number) => (
                      <div key={idx} className="p-2.5 rounded-xl bg-dark-800 border border-slate-700/70 text-xs text-slate-300">
                        <div className="flex items-center justify-between font-mono text-[11px] text-brand-sky">
                          <span>📄 {s.source_id} ({s.source_type})</span>
                          {s.document_date && <span>{s.document_date}</span>}
                        </div>
                        {(s.snippet || s.content) && (
                          <p className="text-slate-400 mt-1 italic text-[11px]">
                            "{(s.snippet || s.content || '').substring(0, 120)}{(s.snippet || s.content || '').length > 120 ? '…' : ''}"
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

      {/* ── TAB 2: DOCUMENT UPLOAD & OCR ── */}
      {activeTab === 'upload' && (
        <div className="space-y-6">
          <div className="glass-card p-6 sm:p-8 rounded-3xl border border-slate-700/80 space-y-6">
            <h3 className="text-lg font-bold text-white flex items-center gap-2">
              <Upload className="w-5 h-5 text-brand-sky" />
              <span>Upload Medical Documents (Lab Report, X-Ray, Prescription)</span>
            </h3>

            <div className="grid md:grid-cols-3 gap-4">
              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1.5">Document Type</label>
                <select
                  value={docType}
                  onChange={(e) => setDocType(e.target.value)}
                  className="w-full px-3 py-2.5 rounded-xl bg-dark-700 border border-slate-700 text-white text-sm focus:outline-none focus:border-brand-primary"
                >
                  <option value="LAB_REPORT">Lab Report (CBC, Blood, Urine)</option>
                  <option value="PRESCRIPTION">Printed Prescription</option>
                  <option value="HANDWRITTEN_PRESCRIPTION">Handwritten Doctor Prescription</option>
                  <option value="XRAY">Diagnostic Imaging / X-Ray</option>
                  <option value="DISCHARGE_SUMMARY">Discharge Summary</option>
                </select>
              </div>

              <div className="md:col-span-2">
                <label className="block text-xs font-semibold text-slate-300 mb-1.5">Select PDF or Image</label>
                <input
                  type="file"
                  accept=".pdf,.png,.jpg,.jpeg"
                  onChange={(e) => setUploadFile(e.target.files?.[0] || null)}
                  className="w-full text-xs text-slate-400 file:mr-4 file:py-2 file:px-4 file:rounded-xl file:border-0 file:text-xs file:font-semibold file:bg-brand-primary/20 file:text-brand-sky hover:file:bg-brand-primary/30"
                />
              </div>
            </div>

            <button
              onClick={() => uploadFile && uploadDocMutation.mutate(uploadFile)}
              disabled={!uploadFile || uploadDocMutation.isPending}
              className="px-6 py-3 rounded-xl font-bold bg-brand-primary hover:bg-sky-400 text-white text-sm transition-all disabled:opacity-50 flex items-center gap-2"
            >
              {uploadDocMutation.isPending ? (
                <>
                  <span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  <span>Processing with OCR Pipeline...</span>
                </>
              ) : (
                <>
                  <Sparkles className="w-4 h-4" />
                  <span>Extract Document Data with AI</span>
                </>
              )}
            </button>

            {/* OCR Live Result */}
            {ocrResult && (
              <div className="p-5 rounded-2xl bg-dark-900/80 border border-teal-500/30 space-y-4">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-teal-400 text-sm">✓ Document Extracted Successfully</span>
                  <span className="text-xs text-slate-400">Confidence: <strong>{((ocrResult.ocr_confidence || 1) * 100).toFixed(1)}%</strong></span>
                </div>

                {ocrResult.structured_data?.tests && ocrResult.structured_data.tests.length > 0 && (
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs">
                      <thead>
                        <tr className="border-b border-slate-700 text-slate-400">
                          <th className="py-2">Parameter</th>
                          <th className="py-2">Value</th>
                          <th className="py-2">Ref Range</th>
                          <th className="py-2">Status</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-800">
                        {ocrResult.structured_data.tests.map((t, idx) => (
                          <tr key={idx} className="hover:bg-dark-800/50">
                            <td className="py-2 font-semibold text-slate-200">{t.test_name}</td>
                            <td className="py-2 font-mono text-brand-sky">{t.value} {t.unit}</td>
                            <td className="py-2 text-slate-400">{t.reference_range || 'N/A'}</td>
                            <td className="py-2">
                              <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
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
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Historical Documents List */}
          {patientDocs && patientDocs.length > 0 && (
            <div className="glass-card p-6 rounded-3xl border border-slate-700/80 space-y-4">
              <h4 className="font-bold text-white text-base">Your Uploaded Diagnostic Records</h4>
              <div className="space-y-3">
                {patientDocs.map((d) => (
                  <div key={d.document_id} className="p-4 rounded-2xl bg-dark-700/60 border border-slate-700 flex items-center justify-between flex-wrap gap-2">
                    <div className="flex items-center gap-3">
                      <FileText className="w-5 h-5 text-brand-sky" />
                      <div>
                        <span className="font-bold text-white text-sm">{d.document_type}</span>
                        <div className="text-xs text-slate-400 flex items-center gap-2">
                          <span>{d.document_id}</span>
                          <span>•</span>
                          <span>{d.document_date?.slice(0, 10) || d.created_at?.slice(0, 10)}</span>
                        </div>
                      </div>
                    </div>
                    <button
                      type="button"
                      onClick={() => downloadDocumentFile(d.document_id, `${d.document_type || 'Document'}_${d.document_id}.pdf`)}
                      className="px-3.5 py-1.5 rounded-xl bg-dark-800 hover:bg-dark-600 text-brand-sky border border-slate-700 text-xs font-bold transition-all flex items-center gap-1.5 cursor-pointer"
                    >
                      <Download className="w-3.5 h-3.5" />
                      <span>Download Original</span>
                    </button>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* ── TAB: UNIFIED MEDICAL TIMELINE ── */}
      {activeTab === 'timeline' && (
        <div className="space-y-6 animate-fade-in">
          <div className="glass-card p-6 sm:p-8 rounded-3xl border border-sky-500/30 bg-gradient-to-r from-sky-950/30 via-dark-800 to-dark-900 shadow-xl flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
            <div className="space-y-1">
              <div className="flex items-center gap-2">
                <span className="text-xs font-bold uppercase tracking-wider text-brand-sky">Longitudinal Records</span>
                <span className="px-2.5 py-0.5 rounded-full bg-brand-primary/20 text-brand-sky border border-brand-primary/30 text-[11px] font-bold">
                  {timelineData?.total_events || 0} Events
                </span>
              </div>
              <h3 className="text-xl sm:text-2xl font-extrabold text-white">Chronological Medical Timeline</h3>
              <p className="text-xs text-slate-300">
                A unified, chronological history of your outpatient visits, laboratory diagnostic reports, and physician prescriptions.
              </p>
            </div>

            <button
              onClick={() => setActiveTab('upload')}
              className="px-4 py-2.5 rounded-xl bg-brand-primary hover:bg-sky-400 text-white font-bold text-xs flex items-center gap-2 transition-all cursor-pointer shadow-lg shadow-sky-500/20 shrink-0"
            >
              <Upload className="w-4 h-4" />
              <span>Upload Previous Report</span>
            </button>
          </div>

          {loadingTimeline ? (
            <div className="space-y-3">
              <CardSkeleton />
              <CardSkeleton />
            </div>
          ) : !timelineData || !timelineData.events || timelineData.events.length === 0 ? (
            <div className="glass-card p-12 text-center rounded-3xl border border-slate-800 space-y-3">
              <Clock className="w-12 h-12 text-slate-600 mx-auto" />
              <h4 className="text-base font-bold text-white">No Medical Timeline Events Yet</h4>
              <p className="text-xs text-slate-400 max-w-sm mx-auto">
                Once you complete your clinical intake or upload previous lab reports, they will be arranged chronologically here.
              </p>
            </div>
          ) : (
            <div className="relative pl-6 sm:pl-8 space-y-6 before:absolute before:left-3 sm:before:left-4 before:top-3 before:bottom-3 before:w-0.5 before:bg-gradient-to-b before:from-sky-500 before:via-teal-500 before:to-slate-700">
              {timelineData.events.map((evt: any, idx: number) => {
                const isVisit = evt.event_type === 'VISIT';
                const isDoc = evt.event_type === 'DOCUMENT';
                const isRx = evt.event_type === 'PRESCRIPTION';

                return (
                  <div key={idx} className="relative group">
                    {/* Timeline Node Bullet */}
                    <div className={`absolute -left-6 sm:-left-8 top-1.5 w-6 h-6 rounded-full border-2 flex items-center justify-center text-xs shadow-md transition-all group-hover:scale-110 ${
                      isVisit
                        ? 'bg-sky-950 border-sky-400 text-sky-300'
                        : isDoc
                        ? 'bg-teal-950 border-teal-400 text-teal-300'
                        : 'bg-emerald-950 border-emerald-400 text-emerald-300'
                    }`}>
                      {isVisit ? '🩺' : isDoc ? '📑' : '💊'}
                    </div>

                    {/* Timeline Card */}
                    <div className="glass-card p-5 rounded-2xl border border-slate-700/80 bg-dark-900/80 hover:border-slate-600 hover:bg-dark-850 transition-all space-y-3 shadow-lg">
                      <div className="flex flex-wrap items-start justify-between gap-2">
                        <div className="space-y-1">
                          <div className="flex items-center gap-2 flex-wrap">
                            <span className="font-bold text-white text-sm">{evt.title}</span>
                            <span className={`px-2 py-0.5 rounded-md text-[10px] font-bold uppercase ${
                              isVisit
                                ? 'bg-sky-500/20 text-sky-300 border border-sky-500/30'
                                : isDoc
                                ? 'bg-teal-500/20 text-teal-300 border border-teal-500/30'
                                : 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/30'
                            }`}>
                              {evt.event_type}
                            </span>
                            {evt.triage && evt.triage !== 'GREEN' && (
                              <span className="px-2 py-0.5 rounded-md text-[10px] font-extrabold bg-rose-500/20 text-rose-300 border border-rose-500/30 animate-pulse">
                                🚨 {evt.triage}
                              </span>
                            )}
                            {evt.has_abnormal && (
                              <span className="px-2 py-0.5 rounded-md text-[10px] font-bold bg-amber-500/20 text-amber-300 border border-amber-500/30">
                                ⚠️ Abnormal Biomarkers
                              </span>
                            )}
                          </div>
                          <p className="text-xs text-slate-300">{evt.description}</p>
                        </div>

                        <div className="text-right shrink-0">
                          <span className="text-[11px] font-mono text-slate-400 block">
                            {evt.date && evt.date !== 'Date not available' ? evt.date.slice(0, 10) : 'Date not recorded'}
                          </span>
                          <span className="text-[10px] font-mono text-slate-500 block">
                            ID: {evt.source_id}
                          </span>
                        </div>
                      </div>

                      {/* Document Download Link if available */}
                      {evt.details?.download_url && (
                        <div className="pt-2 border-t border-slate-800 flex items-center justify-between">
                          <span className="text-[11px] text-slate-400">Source Document Traceability</span>
                          <button
                            type="button"
                            onClick={() => downloadDocumentFile(evt.source_id, `${evt.details?.document_type || 'Report'}_${evt.source_id}.pdf`)}
                            className="px-3 py-1.5 rounded-xl bg-dark-800 hover:bg-dark-700 text-brand-sky border border-slate-700 text-xs font-bold transition-all flex items-center gap-1.5 cursor-pointer"
                          >
                            <Download className="w-3.5 h-3.5" />
                            <span>View Source Document</span>
                          </button>
                        </div>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}

      {/* ── TAB 3: VISIT HISTORY ── */}
      {activeTab === 'visits' && (
        <div className="space-y-4 animate-fade-in">
          <div className="flex items-center justify-between">
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              <Clock className="w-4 h-4 text-brand-sky" />
              <span>Consultation & Visit Timeline</span>
            </h3>
            <span className="text-xs text-slate-400">
              {visits?.length || 0} visits on record • Click any visit to view details
            </span>
          </div>

          {loadingVisits ? (
            <div className="space-y-3">
              <CardSkeleton />
              <CardSkeleton />
            </div>
          ) : !visits || visits.length === 0 ? (
            <div className="p-8 text-center rounded-2xl bg-dark-900/50 border border-slate-800">
              <Clock className="w-8 h-8 text-slate-600 mx-auto mb-2" />
              <p className="text-slate-400 text-xs">No visit records found.</p>
            </div>
          ) : (
            <div className="space-y-3">
              {visits.map((v) => {
                const isExpanded = expandedVisitId === v.visit_id;
                const ch = v.clinical_history;
                const symptomsList = Array.isArray(ch?.symptoms) ? ch.symptoms : (ch?.hpi?.symptoms || []);
                const triageFlag = ch?.triage?.flag || v.priority || 'NORMAL';
                const redFlags = ch?.triage?.red_flags_detected || [];
                const dialogueTurns = ch?.dialogue_turns || [];

                return (
                  <div
                    key={v.visit_id}
                    className={`rounded-2xl border transition-all overflow-hidden ${
                      isExpanded
                        ? 'bg-dark-900/90 border-brand-sky/60 shadow-lg shadow-brand-sky/5'
                        : 'bg-dark-900/60 border-slate-800/80 hover:border-slate-700 hover:bg-dark-900/80'
                    }`}
                  >
                    {/* Clickable Header */}
                    <button
                      type="button"
                      onClick={() => setExpandedVisitId(isExpanded ? null : v.visit_id)}
                      className="w-full text-left p-4 sm:p-5 flex items-center justify-between gap-4 cursor-pointer select-none transition-colors"
                    >
                      <div className="flex items-center gap-3.5 min-w-0">
                        <div className={`w-10 h-10 rounded-xl flex items-center justify-center shrink-0 ${
                          v.status === 'COMPLETED'
                            ? 'bg-emerald-500/15 text-emerald-400 border border-emerald-500/30'
                            : 'bg-brand-primary/15 text-brand-sky border border-brand-primary/30'
                        }`}>
                          {v.status === 'COMPLETED' ? <CheckCircle2 className="w-5 h-5" /> : <Clock className="w-5 h-5" />}
                        </div>

                        <div className="min-w-0">
                          <div className="flex items-center gap-2 flex-wrap">
                            <span className="font-bold text-white text-sm">{v.visit_id}</span>
                            <span className={`px-2 py-0.5 rounded-md text-[10px] font-bold ${
                              v.status === 'COMPLETED'
                                ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30'
                                : 'bg-amber-500/20 text-amber-400 border border-amber-500/30'
                            }`}>
                              {v.status}
                            </span>
                            {v.department && (
                              <span className="px-2 py-0.5 rounded-md text-[10px] font-medium bg-dark-700 text-slate-300 border border-slate-700">
                                {v.department}
                              </span>
                            )}
                          </div>
                          <div className="text-xs text-slate-300 mt-1 truncate">
                            <span className="text-slate-400">Chief Complaint: </span>
                            <span className="font-medium text-slate-200">{v.chief_complaint || 'General Checkup'}</span>
                          </div>
                        </div>
                      </div>

                      <div className="flex items-center gap-3 shrink-0">
                        <div className="text-right hidden sm:block">
                          <div className="text-xs font-medium text-slate-300">
                            {v.created_at?.slice(0, 10) || v.visit_date?.slice(0, 10)}
                          </div>
                          <div className="text-[10px] text-slate-500">
                            {v.doctor_name || 'Dr. A. Sharma'}
                          </div>
                        </div>

                        <div className={`px-2.5 py-1 rounded-lg text-xs font-semibold flex items-center gap-1 transition-all ${
                          isExpanded ? 'bg-brand-sky/20 text-brand-sky' : 'bg-dark-800 text-slate-400 hover:text-white'
                        }`}>
                          <span className="hidden sm:inline">{isExpanded ? 'Hide Details' : 'View Details'}</span>
                          {isExpanded ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                        </div>
                      </div>
                    </button>

                    {/* Expanded Detailed Breakdown */}
                    {isExpanded && (
                      <div className="px-4 pb-5 sm:px-6 sm:pb-6 pt-2 border-t border-slate-800/80 space-y-4 animate-fade-in text-xs">
                        {/* Grid of Key Info */}
                        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 p-3 rounded-xl bg-dark-800/50 border border-slate-800">
                          <div>
                            <span className="text-slate-400 block text-[10px]">Department</span>
                            <span className="font-semibold text-white">{v.department || 'General Medicine'}</span>
                          </div>
                          <div>
                            <span className="text-slate-400 block text-[10px]">Attending Doctor</span>
                            <span className="font-semibold text-brand-sky">{v.doctor_name || 'Dr. A. Sharma (DOC-101)'}</span>
                          </div>
                          <div>
                            <span className="text-slate-400 block text-[10px]">Priority / Triage</span>
                            <span className={`font-semibold ${triageFlag === 'RED' || triageFlag === 'HIGH' ? 'text-rose-400' : 'text-emerald-400'}`}>
                              {triageFlag}
                            </span>
                          </div>
                          <div>
                            <span className="text-slate-400 block text-[10px]">Date & Time</span>
                            <span className="font-semibold text-slate-200">{v.created_at ? new Date(v.created_at).toLocaleString() : 'N/A'}</span>
                          </div>
                        </div>

                        {/* Clinical History & Symptoms Breakdown */}
                        <div className="p-4 rounded-xl bg-dark-800/30 border border-slate-800 space-y-3">
                          <div className="flex items-center justify-between">
                            <h4 className="font-bold text-slate-200 flex items-center gap-1.5 text-xs">
                              <Stethoscope className="w-3.5 h-3.5 text-brand-teal" />
                              <span>Clinical Intake Summary</span>
                            </h4>
                            {redFlags.length === 0 ? (
                              <span className="inline-flex items-center gap-1 text-[10px] text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded-full border border-emerald-500/20">
                                <CheckCircle2 className="w-3 h-3" /> No Red Flags
                              </span>
                            ) : (
                              <span className="inline-flex items-center gap-1 text-[10px] text-rose-400 bg-rose-500/10 px-2 py-0.5 rounded-full border border-rose-500/20">
                                <AlertTriangle className="w-3 h-3" /> Red Flags Detected ({redFlags.length})
                              </span>
                            )}
                          </div>

                          <div className="grid sm:grid-cols-2 gap-3">
                            <div>
                              <span className="text-slate-400 text-[11px] block">Chief Complaint:</span>
                              <p className="text-slate-200 font-medium mt-0.5">{v.chief_complaint || 'General Checkup'}</p>
                            </div>

                            {ch?.hpi && (
                              <div>
                                <span className="text-slate-400 text-[11px] block">Duration / Severity:</span>
                                <p className="text-slate-200 font-medium mt-0.5">
                                  {ch.hpi.duration || 'Not specified'} {ch.hpi.severity ? `• Severity: ${ch.hpi.severity}/10` : ''}
                                </p>
                              </div>
                            )}
                          </div>

                          {symptomsList && symptomsList.length > 0 && (
                            <div>
                              <span className="text-slate-400 text-[11px] block mb-1.5">Recorded Symptoms:</span>
                              <div className="flex flex-wrap gap-1.5">
                                {symptomsList.map((sym: any, sIdx: number) => (
                                  <span key={sIdx} className="px-2 py-0.5 rounded-md bg-brand-primary/15 text-brand-sky border border-brand-primary/30 text-[11px]">
                                    {typeof sym === 'string' ? sym : sym.name || sym.symptom || JSON.stringify(sym)}
                                  </span>
                                ))}
                              </div>
                            </div>
                          )}

                          {redFlags.length > 0 && (
                            <div className="p-2.5 rounded-lg bg-rose-500/10 border border-rose-500/20 text-rose-300 text-[11px]">
                              <strong>Red Flags: </strong> {redFlags.join(', ')}
                            </div>
                          )}

                          {/* Dialogue Turns / Transcript */}
                          {dialogueTurns.length > 0 && (
                            <details className="mt-2 text-slate-300">
                              <summary className="cursor-pointer text-[11px] text-brand-sky hover:underline flex items-center gap-1">
                                <MessageSquare className="w-3 h-3" />
                                <span>View Patient Intake Q&A Dialogue ({dialogueTurns.length} turns)</span>
                              </summary>
                              <div className="mt-2 space-y-1.5 pl-2 border-l-2 border-slate-700 max-h-48 overflow-y-auto pr-1">
                                {dialogueTurns.map((turn: any, tIdx: number) => (
                                  <div key={tIdx} className="text-[11px] space-y-0.5">
                                    {turn.question && <p className="text-slate-400"><strong>Q:</strong> {turn.question}</p>}
                                    {turn.answer && <p className="text-brand-sky font-medium"><strong>A:</strong> {turn.answer}</p>}
                                  </div>
                                ))}
                              </div>
                            </details>
                          )}
                        </div>

                        {/* Attached Prescriptions */}
                        {v.prescriptions && v.prescriptions.length > 0 && (
                          <div className="p-4 rounded-xl bg-dark-800/30 border border-slate-800 space-y-2.5">
                            <h4 className="font-bold text-slate-200 flex items-center gap-1.5 text-xs">
                              <Pill className="w-3.5 h-3.5 text-brand-teal" />
                              <span>Prescriptions Issued for this Visit</span>
                            </h4>
                            <div className="space-y-2">
                              {v.prescriptions.map((rx) => (
                                <div key={rx.prescription_id} className="p-3 rounded-lg bg-dark-900/60 border border-slate-700/80 flex items-center justify-between gap-3">
                                  <div>
                                    <span className="font-bold text-white text-xs">Rx #{rx.prescription_id}</span>
                                    <div className="text-[11px] text-slate-400 mt-0.5">
                                      {rx.items?.map((item: any) => `${item.medicine_name} (${item.dose})`).join(', ') || 'Medications prescribed'}
                                    </div>
                                  </div>
                                  <button
                                    type="button"
                                    onClick={() => downloadPrescriptionPDF(rx.prescription_id)}
                                    className="px-2.5 py-1 rounded-lg bg-brand-primary/20 hover:bg-brand-primary/30 text-brand-sky border border-brand-primary/40 text-[11px] font-bold flex items-center gap-1 cursor-pointer transition-all shrink-0"
                                  >
                                    <Download className="w-3 h-3" />
                                    <span>Download PDF</span>
                                  </button>
                                </div>
                              ))}
                            </div>
                          </div>
                        )}

                        {/* Attached Documents / Reports */}
                        {v.documents && v.documents.length > 0 && (
                          <div className="p-4 rounded-xl bg-dark-800/30 border border-slate-800 space-y-2.5">
                            <h4 className="font-bold text-slate-200 flex items-center gap-1.5 text-xs">
                              <FileText className="w-3.5 h-3.5 text-brand-sky" />
                              <span>Documents & Lab Reports Attached ({v.documents.length})</span>
                            </h4>
                            <div className="grid sm:grid-cols-2 gap-2">
                              {v.documents.map((doc) => (
                                <div key={doc.document_id} className="p-2.5 rounded-lg bg-dark-900/60 border border-slate-700/80 flex items-center justify-between gap-2">
                                  <div className="min-w-0">
                                    <span className="font-bold text-white text-xs block truncate">{doc.document_type}</span>
                                    <span className="text-[10px] text-slate-400">{doc.document_id}</span>
                                  </div>
                                  <button
                                    type="button"
                                    onClick={() => downloadDocumentFile(doc.document_id, `${doc.document_type}_${doc.document_id}.pdf`)}
                                    className="p-1.5 rounded-lg bg-dark-700 hover:bg-dark-600 text-brand-sky border border-slate-600 text-xs cursor-pointer transition-all shrink-0"
                                    title="Download Document"
                                  >
                                    <Download className="w-3.5 h-3.5" />
                                  </button>
                                </div>
                              ))}
                            </div>
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}

      {/* ── TAB 4: PRESCRIPTIONS ── */}
      {activeTab === 'prescriptions' && (
        <div className="space-y-4 animate-fade-in">
          <div className="flex items-center justify-between">
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              <div className="p-2 rounded-xl bg-teal-500/10 border border-teal-500/30 text-teal-400">
                <Pill className="w-4 h-4" />
              </div>
              <span>Official Signed Prescriptions</span>
            </h3>
            {prescriptions && prescriptions.length > 0 && (
              <span className="text-xs px-2.5 py-1 rounded-full bg-dark-800 text-teal-300 border border-teal-500/30 font-medium">
                {prescriptions.length} {prescriptions.length === 1 ? 'Record' : 'Records'}
              </span>
            )}
          </div>

          {loadingPrescriptions ? (
            <div className="space-y-3">
              <CardSkeleton />
              <CardSkeleton />
            </div>
          ) : !prescriptions || prescriptions.length === 0 ? (
            <div className="p-10 text-center rounded-2xl bg-dark-900/60 border border-slate-800/80 space-y-3">
              <div className="w-12 h-12 rounded-2xl bg-dark-800/80 border border-slate-700/80 flex items-center justify-center mx-auto text-slate-500">
                <Pill className="w-6 h-6 text-slate-500" />
              </div>
              <h4 className="text-sm font-semibold text-slate-300">No Prescriptions on Record</h4>
              <p className="text-xs text-slate-500 max-w-sm mx-auto">
                Any official prescriptions issued and signed by your physician during your clinical visits will appear here with full dosage instructions and downloadable official PDFs.
              </p>
            </div>
          ) : (
            <div className="space-y-4">
              {prescriptions.map((p) => {
                const medItems = p.items || [];
                const status = (p.status || 'FINAL').toUpperCase();
                const isFinal = status === 'FINAL' || status === 'SIGNED' || status === 'COMPLETED';

                return (
                  <div key={p.prescription_id} className="p-5 sm:p-6 rounded-2xl bg-dark-900/80 border border-slate-800/90 hover:border-slate-700/80 transition-all space-y-4 shadow-lg shadow-black/20">
                    {/* Prescription Header */}
                    <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-3 border-b border-slate-800/80">
                      <div className="flex items-start gap-3.5">
                        <div className="p-2.5 rounded-xl bg-teal-500/10 border border-teal-500/20 text-teal-400 shrink-0 mt-0.5">
                          <Pill className="w-5 h-5" />
                        </div>
                        <div className="space-y-1">
                          <div className="flex items-center gap-2 flex-wrap">
                            <h4 className="font-bold text-white text-sm tracking-wide">
                              Prescription #{p.prescription_id}
                            </h4>
                            <span className={`text-[10px] px-2 py-0.5 rounded-full font-bold uppercase tracking-wider ${
                              isFinal
                                ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/30'
                                : 'bg-amber-500/10 text-amber-400 border border-amber-500/30'
                            }`}>
                              {isFinal ? 'Signed & Verified' : status}
                            </span>
                          </div>
                          <div className="flex items-center gap-3 text-xs text-slate-400 flex-wrap">
                            <span>Doctor: <strong className="text-slate-300">{p.doctor_id || 'Attending Physician'}</strong></span>
                            {p.visit_id && (
                              <span>• Visit: <strong className="text-slate-300 font-mono">{p.visit_id}</strong></span>
                            )}
                            {p.created_at && (
                              <span>• {new Date(p.created_at).toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' })}</span>
                            )}
                          </div>
                        </div>
                      </div>

                      <button
                        type="button"
                        onClick={() => downloadPrescriptionPDF(p.prescription_id)}
                        className="px-4 py-2 rounded-xl bg-gradient-to-r from-sky-500/20 to-teal-500/20 hover:from-sky-500/30 hover:to-teal-500/30 text-brand-sky border border-sky-500/40 text-xs font-bold transition-all flex items-center gap-2 cursor-pointer shadow-sm shrink-0 self-start sm:self-center"
                      >
                        <Download className="w-3.5 h-3.5 text-teal-300" />
                        <span>Download Official PDF</span>
                      </button>
                    </div>

                    {/* Prescribed Medications Grid */}
                    {medItems.length === 0 ? (
                      <div className="p-4 rounded-xl bg-dark-800/40 border border-slate-800 text-xs text-slate-500 italic text-center">
                        No specific medication items listed on this prescription record.
                      </div>
                    ) : (
                      <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
                        {medItems.map((item, idx) => {
                          const medName = item.medicine_name || item.medication || `Medication #${idx + 1}`;
                          const doseStr = item.dose || item.dosage || '';
                          const routeStr = item.route || 'Oral';
                          const freqStr = item.frequency || 'As directed';
                          const durStr = item.duration || 'As prescribed';
                          const instructions = item.instructions;

                          return (
                            <div
                              key={idx}
                              className="p-3.5 rounded-xl bg-dark-800/70 border border-slate-700/70 hover:border-slate-600 transition-all space-y-2 flex flex-col justify-between"
                            >
                              <div className="space-y-1">
                                <div className="flex items-start justify-between gap-2">
                                  <span className="font-bold text-slate-100 text-xs leading-snug">
                                    {medName}
                                  </span>
                                  {routeStr && (
                                    <span className="text-[10px] px-1.5 py-0.5 rounded bg-dark-700 text-slate-400 border border-slate-600 shrink-0">
                                      {routeStr}
                                    </span>
                                  )}
                                </div>
                                {doseStr && (
                                  <div className="text-xs text-teal-300 font-medium">
                                    {doseStr}
                                  </div>
                                )}
                              </div>

                              <div className="pt-2 border-t border-slate-700/60 space-y-1.5 text-[11px]">
                                <div className="flex items-center justify-between text-slate-400">
                                  <span className="flex items-center gap-1">
                                    <Clock className="w-3 h-3 text-slate-500" />
                                    <span>{freqStr}</span>
                                  </span>
                                  <span className="font-mono text-slate-300 font-semibold bg-dark-700 px-1.5 py-0.5 rounded">
                                    {durStr}
                                  </span>
                                </div>
                                {instructions && (
                                  <div className="text-slate-400 italic text-[10px] bg-dark-900/50 p-1.5 rounded border border-slate-800">
                                    💡 {instructions}
                                  </div>
                                )}
                              </div>
                            </div>
                          );
                        })}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}

      {/* End Interview Confirmation Dialog Modal */}
      {isEndInterviewModalOpen && (
        <div 
          className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm animate-fadeIn"
          onClick={() => setIsEndInterviewModalOpen(false)}
        >
          <div 
            className="glass-card max-w-md w-full p-6 sm:p-7 rounded-3xl border border-rose-500/40 bg-dark-900/95 space-y-5 shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center gap-3 text-rose-400">
              <span className="text-3xl">⏹</span>
              <h3 className="text-lg font-extrabold text-white">
                {ui.end_interview_title || 'End this interview?'}
              </h3>
            </div>
            <p className="text-sm text-slate-300 leading-relaxed">
              {ui.end_interview_desc || 'Your answers so far will be saved. Unanswered questions will be marked as not reported.'}
            </p>
            <div className="flex flex-col sm:flex-row gap-3 pt-2">
              <button
                type="button"
                id="continue-interview-btn"
                onClick={() => setIsEndInterviewModalOpen(false)}
                className="flex-1 py-3 px-4 rounded-xl border border-slate-600 bg-slate-800 hover:bg-slate-700 text-white text-xs sm:text-sm font-semibold transition-all cursor-pointer text-center"
              >
                {ui.continue_interview_btn || 'Continue Interview'}
              </button>
              <button
                type="button"
                id="end-and-save-btn"
                onClick={() => endInterviewMutation.mutate()}
                disabled={endInterviewMutation.isPending}
                className="flex-1 py-3 px-4 rounded-xl bg-gradient-to-r from-rose-600 to-red-600 hover:from-rose-500 hover:to-red-500 text-white text-xs sm:text-sm font-bold shadow-lg shadow-rose-600/30 transition-all cursor-pointer text-center disabled:opacity-50"
              >
                {endInterviewMutation.isPending ? 'Saving...' : (ui.end_and_save_btn || 'End & Save')}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
