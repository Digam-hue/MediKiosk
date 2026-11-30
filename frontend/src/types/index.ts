export type UserRole = 'PATIENT' | 'DOCTOR' | 'PHARMACIST' | 'STAFF';

export interface UserSession {
  access_token: string;
  token_type: string;
  role: UserRole;
  username: string;
  full_name?: string;
  patient_id?: string;
  doctor_id?: string;
  user_id?: string;
}

export interface Patient {
  patient_id: string;
  name: string;
  username?: string;
  date_of_birth?: string;
  gender?: string;
  phone?: string;
  email?: string;
  preferred_language?: string;
  created_at?: string;
}

export interface VisitPrescriptionItem {
  medicine_name: string;
  dose: string;
  route?: string;
  frequency: string;
  duration: string;
  instructions?: string;
}

export interface VisitPrescription {
  prescription_id: string;
  status: string;
  doctor_id?: string;
  created_at?: string;
  items?: VisitPrescriptionItem[];
}

export interface VisitDocument {
  document_id: string;
  document_type: string;
  document_date?: string;
  ocr_confidence?: number;
  verified?: boolean;
  file_reference?: string;
}

export interface Visit {
  id?: number;
  visit_id: string;
  patient_id: string;
  doctor_id?: string;
  doctor_name?: string;
  visit_date?: string;
  department?: string;
  status?: string;
  priority?: string;
  current_complaint?: string;
  chief_complaint?: string;
  clinical_history?: any;
  prescriptions?: VisitPrescription[];
  documents?: VisitDocument[];
  created_at?: string;
}

export interface ClinicalQuestionOption {
  value: string;
  label: string;
}

export interface ClinicalSessionQuestion {
  question_id?: string;
  field_name: string;
  question_text?: string;
  prompt_text?: string;
  input_type: 'text' | 'yes_no' | 'single_choice' | 'multiple_choice' | 'scale' | 'number' | 'options';
  options?: ClinicalQuestionOption[];
  progress_current?: number;
  progress_total?: number;
  min_val?: number;
  max_val?: number;
}

export interface ClinicalSessionState {
  status?: string;
  visit_id?: string;
  patient_id?: string;
  next_question?: ClinicalSessionQuestion;
  current_question?: ClinicalSessionQuestion;
  is_completed?: boolean;
  completed?: boolean;
  history?: any;
  current_question_index?: number;
  total_questions?: number;
  triage_flag?: string;
  language?: string;
  collected_data?: Record<string, any>;
  summary_json?: Record<string, any>;
  dialogue?: Array<{ role: 'ai' | 'patient'; content: string; q_num?: number }>;
}

export interface MedicalTestParameter {
  test_name: string;
  canonical_name?: string;
  result_value?: string | number;
  value?: string | number;
  numeric_value?: number;
  val?: string | number;
  unit?: string;
  reference_range?: string;
  status?: 'NORMAL' | 'HIGH' | 'LOW' | 'ABNORMAL' | 'CRITICAL' | string;
  flag?: string;
  section?: string;
  confidence?: string;
}

export interface MedicalDocument {
  document_id: string;
  patient_id: string;
  visit_id?: string;
  document_type: string;
  document_date?: string;
  created_at?: string;
  ocr_confidence?: number;
  verified?: boolean;
  raw_text?: string;
  structured_data?: {
    tests?: MedicalTestParameter[];
    medications?: any[];
    summary?: string;
    impressions?: string;
  };
}

export interface PrescriptionItem {
  id?: number;
  prescription_id?: string;
  medicine_name?: string;
  medication?: string;
  dose?: string;
  dosage?: string;
  route?: string;
  frequency: string;
  duration: string;
  instructions?: string;
}

export interface Prescription {
  id?: number;
  prescription_id: string;
  patient_id: string;
  visit_id?: string;
  doctor_id?: string;
  created_at?: string;
  status?: string;
  items: PrescriptionItem[];
}

export interface DoctorQueueItem {
  visit_id: string;
  patient_id: string;
  patient_name?: string;
  department: string;
  priority: 'NORMAL' | 'HIGH' | 'RED' | 'EMERGENCY';
  status: string;
  created_at: string;
}

export type ConsultationMode = 'MODERN' | 'AYUSH';
export type AyushSystem = 'AYURVEDA' | 'YOGA_NATUROPATHY' | 'UNANI' | 'SIDDHA' | 'HOMOEOPATHY' | 'SOWA_RIGPA';

export interface ProvenanceField {
  patient_reported?: string;
  clinician_assessed?: string;
  ai_summarized?: string;
}

export interface DashavidhaPariksha {
  prakriti: string | ProvenanceField;
  vikriti: string | ProvenanceField;
  sara: string | ProvenanceField;
  samhanana: string | ProvenanceField;
  pramana: string | ProvenanceField;
  satmya: string | ProvenanceField;
  sattva: string | ProvenanceField;
  ahara_shakti: string | ProvenanceField;
  vyayama_shakti: string | ProvenanceField;
  vaya: string | ProvenanceField;
}

export interface AyushHistoryData {
  source: string;
  mode: string;
  system: AyushSystem | string;
  chief_complaint: string;
  dashavidha_pariksha: DashavidhaPariksha;
  ahara?: Record<string, any>;
  vihara?: Record<string, any>;
  nidana?: Record<string, any>;
  agni?: string | ProvenanceField;
  koshtha?: string | ProvenanceField;
  sleep?: Record<string, any>;
  bowel_habits?: Record<string, any>;
  lifestyle?: Record<string, any>;
  confirmed_by_patient: boolean;
  confirmed_at?: string;
}

export interface AyushReviewItem {
  label: string;
  value: string;
}

export interface AyushReviewResponse {
  items: AyushReviewItem[];
  confirmed: boolean;
  system: string;
  patient_id?: string;
  visit_id?: string;
}

export interface ClinicalSummary {
  patient_id: string;
  visit_id?: string;
  current_triage_flag: string;
  interview_status?: string;
  completed_questions?: number;
  total_questions?: number;
  chief_complaint?: string;
  hpi?: string;
  relevant_past_history?: string;
  relevant_previous_investigations?: string;
  previous_treatments?: string;
  family_personal_history?: string;
  medications?: string[];
  allergies?: string[];
  sources?: Array<{ source_id: string; type?: string; source_type?: string }>;
  ayush_history?: {
    system?: string;
    source?: string;
    confirmed_by_patient?: boolean;
    dashavidha_pariksha?: DashavidhaPariksha;
    dashavidha_summary?: string;
    dashavidha_table?: string;
    complaint_history?: Record<string, any>;
    ahara?: Record<string, any>;
    vihara?: Record<string, any>;
    agni?: string | ProvenanceField;
    koshtha?: string | ProvenanceField;
    sleep?: Record<string, any>;
    bowel_habits?: Record<string, any>;
    nidana?: Record<string, any>;
    current_complaint?: {
      chief_complaint?: string;
      duration?: string;
      hpi?: string;
      complaint_specific_answers?: Record<string, any>;
      associated_symptoms?: string;
      aggravating_factors?: string;
      relieving_factors?: string;
      red_flags?: string;
    };
    ai_synthesized_history?: string;
    missing_sections?: string[];
    clinician_notes?: {
      clinical_assessment?: string;
      ayurvedic_assessment?: string;
      provisional_diagnosis?: string;
      differential_diagnosis?: string;
      treatment_plan?: string;
      advice?: string;
      follow_up?: string;
      additional_notes?: string;
      assessed_by?: string;
      assessed_at?: string;
    };
    previous_assessments?: Record<string, {
      value: string;
      date?: string;
      visit_id?: string;
      assessed_by?: string;
    }>;
    formatted_text?: string;
  };
  clinician_notes?: Record<string, any>;
}

export interface RAGSource {
  source_id: string;
  type: string;
  date?: string;
  excerpt?: string;
  score?: number;
}

export interface RAGQueryResponse {
  patient_id: string;
  query: string;
  answer: string;
  sources: RAGSource[];
  confidence?: number;
}

export interface LabTrendPoint {
  date: string;
  document_id: string;
  value: number;
  unit: string;
  reference_range: string;
  status: string;
}

export interface PatientQueueStatus {
  in_queue: boolean;
  queue_position: number;
  patients_ahead: number;
  total_in_queue: number;
  visit_id?: string;
  status?: string;
  priority?: string;
  department?: string;
  doctor_id?: string;
  estimated_wait_minutes?: number;
  message?: string;
  message_te?: string;
  message_hi?: string;
  message_or?: string;
}

export interface DoctorRecommendation {
  recommendation_id: string;
  visit_id: string;
  hospital_id: string;
  hospital_name: string;
  recommended_department: string;
  recommended_specialization: string;
  doctor_id?: string;
  doctor_name?: string;
  room_number?: string;
  floor_number?: string;
  availability_status?: string;
  consultation_days?: string;
  consultation_time?: string;
  reason: string;
  triage_alert?: string;
  disclaimer: string;
  created_at?: string;
}
