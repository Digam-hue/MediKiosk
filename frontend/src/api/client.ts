import axios from 'axios';

export const API_BASE = import.meta.env.VITE_API_BASE || '/api/v1';

export const apiClient = axios.create({
  baseURL: API_BASE,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Interceptor to inject JWT token automatically
apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('medikiosk_token');
  if (token && config.headers) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
}, (error) => Promise.reject(error));

// Generic API caller helpers
export async function apiGet<T>(url: string, params?: any): Promise<T> {
  const res = await apiClient.get<T>(url, { params });
  return res.data;
}

export async function apiPost<T>(url: string, data?: any, isFormData: boolean = false): Promise<T> {
  const headers = isFormData ? { 'Content-Type': 'multipart/form-data' } : {};
  const res = await apiClient.post<T>(url, data, { headers, timeout: isFormData ? 120000 : 30000 });
  return res.data;
}

export async function apiGetBlob(url: string): Promise<Blob> {
  const token = localStorage.getItem('medikiosk_token');
  const headers: Record<string, string> = {};
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  const res = await axios.get(`${API_BASE}${url}`, {
    headers,
    responseType: 'blob',
    timeout: 30000,
  });
  return res.data;
}

export async function downloadDocumentFile(documentId: string, filename?: string) {
  try {
    const blob = await apiGetBlob(`/documents/${documentId}/download`);
    const blobUrl = window.URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = blobUrl;
    link.download = filename || `${documentId}.pdf`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    setTimeout(() => window.URL.revokeObjectURL(blobUrl), 1000);
  } catch (err) {
    console.warn('Authenticated blob download failed, opening direct link:', err);
    const token = localStorage.getItem('medikiosk_token');
    const directUrl = `${API_BASE}/documents/${documentId}/download${token ? `?token=${encodeURIComponent(token)}` : ''}`;
    window.open(directUrl, '_blank');
  }
}

export async function downloadPrescriptionPDF(prescriptionId: string, filename?: string) {
  try {
    const blob = await apiGetBlob(`/prescriptions/${prescriptionId}/pdf`);
    const blobUrl = window.URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = blobUrl;
    link.download = filename || `Prescription_${prescriptionId}.pdf`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    setTimeout(() => window.URL.revokeObjectURL(blobUrl), 1000);
  } catch (err) {
    console.warn('Authenticated prescription download failed, opening direct link:', err);
    const token = localStorage.getItem('medikiosk_token');
    const directUrl = `${API_BASE}/prescriptions/${prescriptionId}/pdf${token ? `?token=${encodeURIComponent(token)}` : ''}`;
    window.open(directUrl, '_blank');
  }
}

export async function queryPatientRAG(patientId: string, query: string) {
  return apiPost<any>(`/patients/${patientId}/query`, { query });
}

// Extract longitudinal lab parameter trends from document list
export function extractPatientLabTrends(docs: any[]): Record<string, any[]> {
  const trends: Record<string, any[]> = {};
  if (!Array.isArray(docs)) return trends;

  const sortedDocs = [...docs].sort((a, b) => {
    const da = new Date(a.document_date || a.created_at || 0).getTime();
    const db = new Date(b.document_date || b.created_at || 0).getTime();
    return da - db;
  });

  for (const doc of sortedDocs) {
    const dDate = (doc.document_date || doc.created_at || '').slice(0, 10) || 'Unknown';
    const sData = doc.structured_data || {};
    const tests = sData.tests || [];

    for (const t of tests) {
      const name = (t.canonical_name || t.test_name || '').trim();
      let rawVal = t.numeric_value ?? t.result_value ?? t.value ?? t.val;
      if (typeof rawVal === 'string') {
        const numMatch = rawVal.match(/[-+]?[0-9]*\.?[0-9]+/);
        rawVal = numMatch ? parseFloat(numMatch[0]) : null;
      }
      if (name && typeof rawVal === 'number' && !isNaN(rawVal)) {
        if (!trends[name]) trends[name] = [];
        trends[name].push({
          date: dDate,
          document_id: doc.document_id,
          value: rawVal,
          unit: t.unit || '',
          reference_range: t.reference_range || 'N/A',
          status: t.status || 'NORMAL',
        });
      }
    }
  }
  return trends;
}

// In-Memory Audio Object Cache for Instant TTS Playback
const ttsAudioBlobCache = new Map<string, string>();

export async function fetchCachedTTSAudio(
  text: string,
  language: string = 'en',
  rate: string = '+0%'
): Promise<string | null> {
  if (!text || !text.trim()) return null;
  const cacheKey = `${language}:${rate}:${text.trim()}`;
  if (ttsAudioBlobCache.has(cacheKey)) {
    return ttsAudioBlobCache.get(cacheKey)!;
  }

  try {
    const response = await axios.post(
      `${API_BASE}/voice/tts`,
      { text: text.trim(), language, rate },
      { responseType: 'blob', timeout: 3500 }
    );
    if (response.status === 200) {
      const blobUrl = URL.createObjectURL(response.data);
      ttsAudioBlobCache.set(cacheKey, blobUrl);
      return blobUrl;
    }
  } catch (err) {
    console.warn('Backend TTS failed, falling back to Web Speech API:', err);
  }
  return null;
}

export async function updateClinicianAyushAssessment(
  visitId: string,
  payload: {
    dashavidha_assessments?: Record<string, string>;
    clinician_notes?: Record<string, any>;
  }
): Promise<any> {
  return apiPost<any>(`/doctor/visits/${visitId}/ayush-assessment`, payload);
}

export async function getVisitDoctorRecommendation(visitId: string): Promise<any> {
  return apiGet<any>(`/recommendations/visit/${visitId}`);
}

export async function getDoctorDirectory(): Promise<any[]> {
  return apiGet<any[]>('/recommendations/doctors');
}

