import type {
  AuditVerifyResponse,
  ClinicalRagResponse,
  DemoProfileSummary,
  InteractionCheckResponse,
  ShareCreateResponse,
  SharedDossierResponse,
  SubstanceItem,
  TimelineResponse,
  UserProfile,
} from "./types";

async function requestJson<T>(url: string, options?: RequestInit): Promise<T> {
  const token = localStorage.getItem("vitatwin_token");
  const headers = new Headers(options?.headers);
  if (!(options?.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  const res = await fetch(url, { ...options, headers });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Eroare de rețea" }));
    throw new Error(err.detail || `HTTP ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  getDemoProfiles: () => requestJson<DemoProfileSummary[]>("/api/labs/demo-profiles"),
  getTimeline: (profileKey: string) => requestJson<TimelineResponse>(`/api/labs/timeline/${profileKey}`),

  uploadLabPdf: (file: File, profileKey: string, reportDate: string) => {
    const form = new FormData();
    form.append("file", file);
    form.append("profile_key", profileKey);
    form.append("report_date", reportDate);
    return requestJson<TimelineResponse>("/api/labs/upload-pdf", { method: "POST", body: form });
  },

  getSubstances: () => requestJson<SubstanceItem[]>("/api/interactions/catalog"),
  checkInteractions: (profile_key: string, substance_ids: string[]) =>
    requestJson<InteractionCheckResponse>("/api/interactions/check", {
      method: "POST",
      body: JSON.stringify({ profile_key, substance_ids }),
    }),

  askClinicalRag: (profile_key: string, question: string) =>
    requestJson<ClinicalRagResponse>("/api/rag/ask", {
      method: "POST",
      body: JSON.stringify({ profile_key, question }),
    }),

  createDoctorShare: (profile_key: string, doctor_label: string, expire_minutes = 20) =>
    requestJson<ShareCreateResponse>("/api/share/create", {
      method: "POST",
      body: JSON.stringify({ profile_key, doctor_label, expire_minutes }),
    }),

  viewSharedAsDoctor: (token: string) => requestJson<SharedDossierResponse>(`/api/share/${token}`),

  revokeDoctorShare: (token: string) =>
    requestJson<{ revoked: boolean; token: string }>(`/api/share/${token}/revoke`, { method: "POST" }),

  verifyAuditChain: () => requestJson<AuditVerifyResponse>("/api/audit/verify"),

  register: (email: string, full_name: string, password: string, medical_notes: string) =>
    requestJson<{ access_token: string; user: UserProfile }>("/api/auth/register", {
      method: "POST",
      body: JSON.stringify({ email, full_name, password, medical_notes }),
    }),

  login: (email: string, password: string) =>
    requestJson<{ access_token: string; user: UserProfile }>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),

  updateEncryptedNotes: (medical_notes: string) =>
    requestJson<UserProfile>("/api/auth/notes", {
      method: "PUT",
      body: JSON.stringify({ medical_notes }),
    }),
};
