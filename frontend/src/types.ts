export interface DemoProfileSummary {
  profile_key: string;
  label: string;
  tagline: string;
  default_medications: string[];
}

export interface HistoryPoint {
  date: string;
  value: number;
  status: "low" | "normal" | "borderline" | "high";
}

export interface BiomarkerSeries {
  code: string;
  name: string;
  plain_role: string;
  unit: string;
  ref_min: number;
  ref_max: number;
  latest_value: number;
  latest_status: "low" | "normal" | "borderline" | "high";
  slope_per_month: number;
  projected_6m_value: number;
  months_until_out_of_range: number | null;
  trend_alert: string;
  history: HistoryPoint[];
}

export interface ClinicalCorrelation {
  severity: "warning" | "critical";
  title: string;
  explanation: string;
}

export interface TimelineResponse {
  profile_key: string;
  patient_label: string;
  default_medications: string[];
  reports_count: number;
  latest_health_score: number;
  biomarker_series: BiomarkerSeries[];
  clinical_correlations: ClinicalCorrelation[];
}

export interface SubstanceItem {
  id: string;
  name: string;
  category: string;
}

export interface PairConflict {
  item_a: string;
  item_b: string;
  severity: string;
  title: string;
  explanation: string;
  advice: string;
}

export interface LabInterference {
  substance: string;
  biomarker_code: string;
  biomarker_name: string;
  direction: string;
  matches_patient_abnormality: boolean;
  explanation: string;
}

export interface InteractionCheckResponse {
  selected_count: number;
  pair_conflicts: PairConflict[];
  lab_interferences: LabInterference[];
}

export interface ClinicalRagResponse {
  answer: string;
  citation_title: string;
  citation_source: string;
  doctor_questions: string[];
  grounded: boolean;
}

export interface ShareCreateResponse {
  token: string;
  profile_key: string;
  doctor_label: string;
  expires_at: string;
  revoked: boolean;
  views_count: number;
}

export interface SharedDossierResponse {
  doctor_label: string;
  expires_at: string;
  remaining_seconds: number;
  views_count: number;
  dossier: TimelineResponse;
}

export interface AuditEventItem {
  id: number;
  actor: string;
  action: string;
  resource: string;
  timestamp_iso: string;
  prev_hash: string;
  entry_hash: string;
}

export interface AuditVerifyResponse {
  valid: boolean;
  checked_count: number;
  broken_at_id: number | null;
  message: string;
  events: AuditEventItem[];
}

export interface UserProfile {
  id: number;
  email: string;
  full_name: string;
  medical_notes: string;
  encrypted_preview: string;
}
