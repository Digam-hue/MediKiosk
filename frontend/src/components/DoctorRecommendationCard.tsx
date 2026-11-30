import React from 'react';
import { UserCheck, MapPin, Building, AlertCircle, Clock, ShieldAlert, Sparkles, Navigation } from 'lucide-react';
import { DoctorRecommendation } from '../types';

interface DoctorRecommendationCardProps {
  recommendation: DoctorRecommendation | null | undefined;
  isLoading?: boolean;
  language?: string;
}

const DEPT_ICONS: Record<string, string> = {
  'dermatology': '🧴',
  'orthopedics': '🦴',
  'pulmonology': '🫁',
  'dentistry': '🦷',
  'cardiology': '🫀',
  'ent': '👂',
  'ayurvedic opd': '🌿',
  'ayurvedic medicine': '🌿',
  'general medicine': '🩺',
};

export const DoctorRecommendationCard: React.FC<DoctorRecommendationCardProps> = ({
  recommendation,
  isLoading,
  language = 'en'
}) => {
  if (isLoading) {
    return (
      <div className="glass-card p-6 rounded-3xl border border-sky-500/30 bg-gradient-to-r from-dark-900 via-sky-950/20 to-dark-900 animate-pulse space-y-4 shadow-xl">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 bg-slate-700 rounded-xl"></div>
          <div className="space-y-1.5 flex-1">
            <div className="h-4 bg-slate-700 rounded w-1/3"></div>
            <div className="h-3 bg-slate-800 rounded w-1/4"></div>
          </div>
        </div>
        <div className="h-16 bg-slate-800/80 rounded-2xl"></div>
        <div className="grid grid-cols-2 gap-3">
          <div className="h-20 bg-slate-800/60 rounded-xl"></div>
          <div className="h-20 bg-slate-800/60 rounded-xl"></div>
        </div>
      </div>
    );
  }

  // Safe fallback if recommendation is still loading or absent
  const rec: DoctorRecommendation = recommendation || {
    recommendation_id: 'REC-ROUTED',
    visit_id: 'VIS-CURRENT',
    hospital_id: 'HOSP-001',
    hospital_name: 'MediKiosk Demo Hospital',
    recommended_department: 'General Medicine',
    recommended_specialization: 'General Medicine',
    doctor_id: 'DOC107',
    doctor_name: 'Dr. Suresh Babu',
    room_number: '201',
    floor_number: '2nd Floor',
    availability_status: 'AVAILABLE',
    consultation_days: 'Mon-Sat',
    consultation_time: '09:00 AM - 05:00 PM',
    reason: 'Based on the intake information you provided, physician evaluation is recommended.',
    disclaimer: 'This recommendation is for hospital routing only and does not replace a doctor’s diagnosis.'
  };

  const deptKey = (rec.recommended_department || '').toLowerCase();
  const icon = DEPT_ICONS[deptKey] || '🩺';

  // Localized Strings
  const titles: Record<string, {
    heading: string;
    docLabel: string;
    roomLabel: string;
    bannerPrefix: string;
    disclaimer: string;
    emergency: string;
  }> = {
    en: {
      heading: 'AI Hospital Routing & Doctor Recommendation',
      docLabel: 'Recommended Doctor',
      roomLabel: 'Consultation Room',
      bannerPrefix: 'Based on the information you provided, please visit',
      disclaimer: 'This recommendation is for hospital routing only and does not replace a doctor’s diagnosis.',
      emergency: 'EMERGENCY ALERT: Immediate medical evaluation needed. Please notify hospital staff now.'
    },
    te: {
      heading: 'హాస్పిటల్ రూటింగ్ & డాక్టర్ సిఫార్సు',
      docLabel: 'సిఫార్సు చేయబడిన వైద్యులు',
      roomLabel: 'సంప్రదింపుల గది (Room)',
      bannerPrefix: 'మీరు అందించిన సమాచారం ఆధారంగా, దయచేసి సంప్రదించండి',
      disclaimer: 'ఈ సమాచారం హాస్పిటల్ నావిగేషన్ కోసం మాత్రమే. ఇది డాక్టర్ తుది రోగ నిర్ధారణ కాదు.',
      emergency: 'అత్యవసర హెచ్చరిక: తక్షణ వైద్య సహాయం అవసరం. దయచేసి వెంటనే సిబ్బందిని సంప్రదించండి.'
    },
    hi: {
      heading: 'अस्पताल रूटिंग एवं डॉक्टर अनुशंसा',
      docLabel: 'अनुशंसित डॉक्टर',
      roomLabel: 'परामर्श कक्ष (Room)',
      bannerPrefix: 'आपके द्वारा दी गई जानकारी के आधार पर, कृपया मिलें',
      disclaimer: 'यह सुझाव केवल अस्पताल मार्गदर्शन के लिए है, यह डॉक्टर का चिकित्सीय निदान नहीं है।',
      emergency: 'आपातकालीन सूचना: तत्काल चिकित्सा सहायता आवश्यक है। कृपया अस्पताल कर्मचारियों से संपर्क करें।'
    },
    or: {
      heading: 'ଡାକ୍ତରଖାନା ମାର୍ଗଦର୍ଶନ ଏବଂ ଡାକ୍ତର ସୁପାରିଶ',
      docLabel: 'ସୁପାରିଶ କରାଯାଇଥିବା ଡାକ୍ତର',
      roomLabel: 'ପରାମର୍ଶ କକ୍ଷ (Room)',
      bannerPrefix: 'ଆପଣ ପ୍ରଦାନ କରିଥିବା ସୂଚନା ଆଧାରରେ, ଦୟାକରି ଦେଖା କରନ୍ତୁ',
      disclaimer: 'ଏହି ସୁପାରିଶ କେବଳ ଡାକ୍ତରଖାନା ନାଭିଗେସନ୍ ପାଇଁ ଏବଂ ଏହା ଡାକ୍ତରଙ୍କ ନିଦାନ ନୁହେଁ।',
      emergency: 'ଜରୁରୀକାଳୀନ ସୂଚନା: ତୁରନ୍ତ ଡାକ୍ତରୀ ସହାୟତା ଆବଶ୍ୟକ। ଦୟାକରି କର୍ମଚାରୀଙ୍କ ସହିତ ଯୋଗାଯୋଗ କରନ୍ତୁ।'
    }
  };

  const t = titles[language] || titles.en;

  // Build the prominent guidance quote matching the prompt specification
  const guidanceQuote = language === 'te'
    ? `“మీరు అందించిన సమాచారం ఆధారంగా, దయచేసి ${rec.doctor_name || 'వైద్యులను'}, ${rec.recommended_department} విభాగం, గది ${rec.room_number || '201'}ను సందర్శించండి.”`
    : language === 'hi'
    ? `“आपके द्वारा प्रदान की गई जानकारी के आधार पर, कृपया ${rec.doctor_name || 'डॉक्टर'}, ${rec.recommended_department} विभाग, कक्ष ${rec.room_number || '201'} से परामर्श लें।”`
    : language === 'or'
    ? `“ଆପଣ ପ୍ରଦାନ କରିଥିବା ତଥ୍ୟ ଆଧାରରେ, ଦୟାକରି ${rec.doctor_name || 'ଡାକ୍ତର'}, ${rec.recommended_department} ବିଭାଗ, କୋଠରୀ ${rec.room_number || '201'} କୁ ଯାଆନ୍ତୁ।”`
    : `“Based on the information you provided, please visit ${rec.doctor_name || 'Doctor'}, ${rec.recommended_department} Department, Room ${rec.room_number || '201'}.”`;

  return (
    <div className="glass-card p-5 sm:p-7 rounded-3xl border border-sky-500/40 bg-gradient-to-br from-dark-900 via-sky-950/25 to-dark-850 shadow-2xl relative overflow-hidden space-y-5">
      {/* Ambient background accent */}
      <div className="absolute top-0 right-0 w-64 h-64 bg-sky-500/10 rounded-full blur-3xl pointer-events-none"></div>

      {/* Header Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-700/60 pb-3.5">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-2xl bg-gradient-to-tr from-brand-primary to-brand-teal flex items-center justify-center shadow-lg shadow-sky-500/20 shrink-0">
            <Navigation className="w-5 h-5 text-white" />
          </div>
          <div>
            <span className="text-[11px] font-extrabold uppercase tracking-widest text-brand-sky block">
              {t.heading}
            </span>
            <div className="text-xs text-slate-300 font-medium flex items-center gap-1.5">
              <Building className="w-3 h-3 text-slate-400" />
              <span>{rec.hospital_name || 'MediKiosk Demo Hospital'}</span>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <span className="px-3 py-1 rounded-full text-xs font-bold bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 flex items-center gap-1.5 shadow-sm">
            <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
            <span>{rec.availability_status || 'AVAILABLE'}</span>
          </span>
        </div>
      </div>

      {/* 🌟 PROMINENT ROUTING SUGGESTION CALLOUT BANNER (Exact User Requirement) */}
      <div className="p-4 sm:p-5 rounded-2xl bg-gradient-to-r from-sky-500/20 via-brand-primary/15 to-teal-500/20 border border-sky-500/40 shadow-inner flex items-start gap-3.5">
        <div className="p-2.5 rounded-xl bg-brand-primary/30 text-white border border-brand-primary/50 shrink-0 mt-0.5 shadow-sm">
          <Sparkles className="w-5 h-5 text-brand-sky" />
        </div>
        <div className="space-y-1 flex-1">
          <div className="flex items-center gap-2">
            <span className="text-[10px] font-black uppercase tracking-wider px-2 py-0.5 rounded-full bg-brand-primary/30 text-brand-sky border border-brand-primary/40">
              AI ROUTING SUGGESTION
            </span>
            <span className="text-[10px] text-slate-400 font-medium">Non-Diagnostic</span>
          </div>
          <p className="text-sm sm:text-base font-extrabold text-white leading-relaxed">
            {guidanceQuote}
          </p>
        </div>
      </div>

      {/* Emergency Red Flag Alert if present */}
      {rec.triage_alert && (
        <div className="p-3.5 rounded-2xl bg-rose-950/70 border border-rose-500/60 text-rose-200 text-xs flex items-center gap-3 animate-pulse shadow-lg">
          <ShieldAlert className="w-6 h-6 text-rose-400 shrink-0" />
          <div>
            <strong className="block text-rose-300 font-bold uppercase text-[11px]">Immediate Action Required</strong>
            <span>{rec.triage_alert}</span>
          </div>
        </div>
      )}

      {/* Doctor Details & Navigation Grid */}
      <div className="grid sm:grid-cols-2 gap-4">
        {/* Doctor & Department */}
        <div className="p-4 rounded-2xl bg-dark-900/90 border border-slate-700/80 space-y-2">
          <div className="flex items-center gap-2 text-xs text-slate-400">
            <UserCheck className="w-4 h-4 text-brand-sky" />
            <span className="font-semibold">{t.docLabel}</span>
          </div>

          <div className="space-y-1">
            <div className="text-base sm:text-lg font-extrabold text-white flex items-center gap-2">
              <span className="text-xl">{icon}</span>
              <span>{rec.doctor_name || 'Dr. Suresh Babu'}</span>
            </div>
            <div className="text-xs text-brand-teal font-semibold flex items-center gap-2 flex-wrap">
              <span className="px-2.5 py-0.5 rounded-full bg-brand-teal/10 border border-brand-teal/30">
                {rec.recommended_specialization || rec.recommended_department}
              </span>
              <span className="text-[11px] text-slate-400 font-mono px-2 py-0.5 rounded bg-dark-800 border border-slate-700">
                ID: {rec.doctor_id || 'DOC107'}
              </span>
            </div>
          </div>
        </div>

        {/* Room & Floor Navigation */}
        <div className="p-4 rounded-2xl bg-dark-900/90 border border-slate-700/80 space-y-2">
          <div className="flex items-center gap-2 text-xs text-slate-400">
            <MapPin className="w-4 h-4 text-emerald-400" />
            <span className="font-semibold">{t.roomLabel}</span>
          </div>

          <div className="space-y-1">
            <div className="text-base sm:text-lg font-extrabold text-emerald-300 flex items-center gap-2">
              <span>Room {rec.room_number || '201'}</span>
              <span className="text-xs font-normal text-slate-300">
                ({rec.floor_number || '2nd Floor'})
              </span>
            </div>
            <div className="text-[11px] text-slate-400 flex items-center gap-1.5">
              <Clock className="w-3.5 h-3.5 text-slate-500" />
              <span>{rec.consultation_days || 'Mon-Sat'}: {rec.consultation_time || '09:00 AM - 05:00 PM'}</span>
            </div>
          </div>
        </div>
      </div>

      {/* Clinical Reason for this Specialization */}
      {rec.reason && (
        <div className="p-3.5 rounded-2xl bg-dark-950/70 border border-slate-800/90 text-xs text-slate-300 flex items-start gap-2.5">
          <Sparkles className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
          <div className="space-y-0.5">
            <strong className="text-slate-200 font-semibold block text-[11px] uppercase tracking-wider">
              Routing Analysis:
            </strong>
            <p className="text-slate-300 leading-relaxed">{rec.reason}</p>
          </div>
        </div>
      )}

      {/* Mandatory Non-Diagnostic Routing Disclaimer */}
      <div className="pt-2 border-t border-slate-800/80 flex items-start gap-2 text-[11px] text-slate-400">
        <AlertCircle className="w-3.5 h-3.5 text-amber-400/80 shrink-0 mt-0.5" />
        <span className="italic font-medium text-slate-400">{t.disclaimer}</span>
      </div>
    </div>
  );
};
