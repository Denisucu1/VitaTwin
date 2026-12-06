import { useEffect, useRef, useState } from "react";
import {
  Activity,
  BookOpenCheck,
  FileUp,
  HeartPulse,
  Lock,
  LogOut,
  Pill,
  ShieldCheck,
  X,
} from "lucide-react";
import { api } from "./api";
import { BiomarkerCard, BiomarkerTimelineChart } from "./components/BiomarkerTimelineCard";
import { ClinicalRagPanel } from "./components/ClinicalRagPanel";
import { InteractionsPanel } from "./components/InteractionsPanel";
import { SecurityAndQrPanel } from "./components/SecurityAndQrPanel";
import type {
  BiomarkerSeries,
  DemoProfileSummary,
  SharedDossierResponse,
  TimelineResponse,
  UserProfile,
} from "./types";

type TabId = "trends" | "interactions" | "rag" | "security";

export default function App() {
  const sharedToken = new URLSearchParams(window.location.search).get("share");

  const [profiles, setProfiles] = useState<DemoProfileSummary[]>([]);
  const [activeProfileKey, setActiveProfileKey] = useState<string>("ana_sportiva");
  const [timeline, setTimeline] = useState<TimelineResponse | null>(null);
  const [selectedSeries, setSelectedSeries] = useState<BiomarkerSeries | null>(null);
  const [activeTab, setActiveTab] = useState<TabId>("trends");
  const [error, setError] = useState<string>("");

  // Shared Doctor Read-Only Portal mode when URL contains ?share=<token>
  const [doctorPortal, setDoctorPortal] = useState<SharedDossierResponse | null>(null);

  // Auth & AES Notes Modal
  const [user, setUser] = useState<UserProfile | null>(() => {
    const raw = localStorage.getItem("vitatwin_user");
    return raw ? (JSON.parse(raw) as UserProfile) : null;
  });
  const [showAuthModal, setShowAuthModal] = useState(false);
  const [authMode, setAuthMode] = useState<"register" | "login">("register");
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");
  const [medNotes, setMedNotes] = useState("Alergie la penicilină; monitorizare anuală fier.");
  const fileRef = useRef<HTMLInputElement | null>(null);

  const loadTimeline = async (key: string) => {
    setError("");
    try {
      setActiveProfileKey(key);
      const data = await api.getTimeline(key);
      setTimeline(data);
      const flagged =
        data.biomarker_series.find((b) => b.trend_alert || b.latest_status !== "normal") ||
        data.biomarker_series[0] ||
        null;
      setSelectedSeries(flagged);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Nu am putut încărca dosarul.");
    }
  };

  useEffect(() => {
    if (sharedToken) {
      api
        .viewSharedAsDoctor(sharedToken)
        .then((res) => {
          setDoctorPortal(res);
          setTimeline(res.dossier);
          setSelectedSeries(res.dossier.biomarker_series[0] || null);
        })
        .catch((err) => setError(err instanceof Error ? err.message : "Linkul QR a expirat sau a fost revocat."));
      return;
    }
    api.getDemoProfiles().then(setProfiles).catch(() => {});
    loadTimeline("ana_sportiva");
  }, [sharedToken]);

  const handleUploadPdf = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError("");
    try {
      const updated = await api.uploadLabPdf(file, activeProfileKey, new Date().toISOString().slice(0, 10));
      setTimeline(updated);
      setSelectedSeries(updated.biomarker_series[0] || null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Eroare la citirea buletinului PDF.");
    } finally {
      e.target.value = "";
    }
  };

  const handleAuthSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      const res =
        authMode === "register"
          ? await api.register(email, fullName, password, medNotes)
          : await api.login(email, password);
      localStorage.setItem("vitatwin_token", res.access_token);
      localStorage.setItem("vitatwin_user", JSON.stringify(res.user));
      setUser(res.user);
      setShowAuthModal(false);
      setActiveTab("security");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Autentificare eșuată.");
    }
  };

  const TABS: Array<{ id: TabId; label: string; Icon: typeof Activity }> = [
    { id: "trends", label: "Evoluție 3 Ani & Viitor", Icon: Activity },
    { id: "interactions", label: "Pastile & Analize", Icon: Pill },
    { id: "rag", label: "Ghid Medical (RAG)", Icon: BookOpenCheck },
    { id: "security", label: "QR Medic & Sigiliu SHA-256", Icon: ShieldCheck },
  ];

  return (
    <div className="min-h-screen flex flex-col bg-slate-950 text-slate-100">
      {/* Top Navbar */}
      <header className="border-b border-slate-800 bg-slate-900/85 backdrop-blur sticky top-0 z-30">
        <div className="max-w-[1550px] mx-auto px-4 py-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-teal-500 to-emerald-600 flex items-center justify-center shadow-lg shadow-teal-500/20">
              <HeartPulse className="w-5 h-5 text-white" />
            </div>
            <div>
              <h1 className="text-base font-bold text-white">VitaTwin Digital Health</h1>
              <p className="text-[11px] text-slate-400">
                Geamăn Digital Medical • Regresie pe Ani, Interacțiuni Pastile, QR 20 Min & Audit SHA-256
              </p>
            </div>
          </div>

          {!sharedToken && (
            <div className="flex flex-wrap items-center gap-2">
              {profiles.map((p) => (
                <button
                  key={p.profile_key}
                  onClick={() => loadTimeline(p.profile_key)}
                  className={`px-3 py-1.5 rounded-lg text-xs font-medium transition cursor-pointer ${
                    activeProfileKey === p.profile_key
                      ? "bg-teal-600 text-white shadow shadow-teal-500/25"
                      : "bg-slate-800 hover:bg-slate-700 text-slate-300"
                  }`}
                >
                  {p.profile_key === "ana_sportiva"
                    ? "🏃‍♀️ Ana (23 ani)"
                    : p.profile_key === "alex_dev"
                      ? "💻 Alex (27 ani)"
                      : "💊 Elena (61 ani)"}
                </button>
              ))}

              <input ref={fileRef} type="file" accept=".pdf" onChange={handleUploadPdf} className="hidden" />
              <button
                onClick={() => fileRef.current?.click()}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold cursor-pointer"
              >
                <FileUp className="w-3.5 h-3.5" />
                Încarcă Analize PDF
              </button>

              {user ? (
                <div className="flex items-center gap-2 pl-2 border-l border-slate-800 text-xs">
                  <span className="text-teal-300 font-semibold">{user.full_name}</span>
                  <button
                    onClick={() => {
                      localStorage.removeItem("vitatwin_token");
                      localStorage.removeItem("vitatwin_user");
                      setUser(null);
                    }}
                    className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 cursor-pointer"
                  >
                    <LogOut className="w-3.5 h-3.5" />
                  </button>
                </div>
              ) : (
                <button
                  onClick={() => setShowAuthModal(true)}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-700 hover:border-teal-400 text-xs text-slate-200 cursor-pointer"
                >
                  <Lock className="w-3.5 h-3.5 text-amber-400" />
                  Cont / Criptare AES
                </button>
              )}
            </div>
          )}
        </div>
      </header>

      {doctorPortal && (
        <div className="bg-indigo-950/60 border-b border-indigo-500/40 px-4 py-2.5 text-center text-xs text-indigo-200">
          🩺 <strong>Mod Consult Medic (Read-Only)</strong> pentru {doctorPortal.doctor_label} • Accesul expiră automat
          în {Math.ceil(doctorPortal.remaining_seconds / 60)} minute!
        </div>
      )}

      {error && (
        <div className="max-w-[1550px] w-full mx-auto px-4 pt-3">
          <div className="rounded-xl bg-rose-950/50 border border-rose-500/40 px-4 py-3 text-xs text-rose-200">
            {error}
          </div>
        </div>
      )}

      {timeline && (
        <main className="flex-1 max-w-[1550px] w-full mx-auto p-4 grid grid-cols-1 lg:grid-cols-12 gap-4">
          {/* LEFT PANE: Patient Score + Biomarker Cards */}
          <section className="lg:col-span-4 space-y-3">
            <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-4 flex items-center justify-between">
              <div>
                <div className="text-[11px] uppercase tracking-wider text-teal-400 font-semibold">
                  Dosar Multi-Anual ({timeline.reports_count} buletine: 2024–2026)
                </div>
                <h2 className="text-base font-bold text-white mt-0.5">{timeline.patient_label}</h2>
              </div>
              <div className="text-right">
                <div className="text-[10px] text-slate-400 uppercase">Scor Vitalitate</div>
                <div className="text-2xl font-extrabold text-teal-400">{timeline.latest_health_score}/100</div>
              </div>
            </div>

            <div className="space-y-2">
              {timeline.biomarker_series.map((s) => (
                <BiomarkerCard
                  key={s.code}
                  series={s}
                  selected={selectedSeries?.code === s.code}
                  onSelect={() => {
                    setSelectedSeries(s);
                    setActiveTab("trends");
                  }}
                />
              ))}
            </div>
          </section>

          {/* RIGHT PANE: Interactive Clinical Studio */}
          <section className="lg:col-span-8 space-y-4">
            {!sharedToken && (
              <div className="flex flex-wrap gap-1.5 bg-slate-900/80 border border-slate-800 p-1.5 rounded-xl">
                {TABS.map(({ id, label, Icon }) => (
                  <button
                    key={id}
                    onClick={() => setActiveTab(id)}
                    className={`flex-1 min-w-[135px] inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-lg text-xs font-semibold transition cursor-pointer ${
                      activeTab === id
                        ? "bg-teal-600 text-white shadow"
                        : "text-slate-300 hover:bg-slate-800 hover:text-white"
                    }`}
                  >
                    <Icon className="w-3.5 h-3.5" />
                    {label}
                  </button>
                ))}
              </div>
            )}

            {activeTab === "trends" && (
              <div className="space-y-4">
                {selectedSeries && <BiomarkerTimelineChart series={selectedSeries} />}

                <div className="rounded-xl border border-slate-800 bg-slate-900/75 p-4 space-y-2.5">
                  <h3 className="text-sm font-semibold text-white">
                    Corelații Încrucișate între Analize ({timeline.clinical_correlations.length})
                  </h3>
                  {timeline.clinical_correlations.map((c, idx) => (
                    <div
                      key={idx}
                      className={`rounded-xl border p-3.5 space-y-1 ${
                        c.severity === "critical"
                          ? "border-rose-500/40 bg-rose-950/25"
                          : "border-amber-500/40 bg-amber-950/20"
                      }`}
                    >
                      <div className="text-xs font-bold text-white">{c.title}</div>
                      <p className="text-xs text-slate-200 leading-relaxed">{c.explanation}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {activeTab === "interactions" && (
              <InteractionsPanel
                profileKey={timeline.profile_key}
                defaultMedications={timeline.default_medications}
              />
            )}

            {activeTab === "rag" && <ClinicalRagPanel profileKey={timeline.profile_key} />}

            {activeTab === "security" && (
              <SecurityAndQrPanel
                profileKey={timeline.profile_key}
                user={user}
                onUserUpdated={setUser}
              />
            )}
          </section>
        </main>
      )}

      {/* Auth + AES Encryption Modal */}
      {showAuthModal && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-md rounded-2xl border border-slate-800 bg-slate-900 p-6 space-y-4">
            <div className="flex items-center justify-between">
              <span className="text-sm font-bold text-white">
                {authMode === "register" ? "Creează Cont Pacient (Bcrypt + AES)" : "Autentificare Pacient"}
              </span>
              <button onClick={() => setShowAuthModal(false)} className="text-slate-400 hover:text-white cursor-pointer">
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleAuthSubmit} className="space-y-3">
              {authMode === "register" && (
                <input
                  type="text"
                  required
                  placeholder="Nume complet (ex. Denis)"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white"
                />
              )}
              <input
                type="email"
                required
                placeholder="Email (ex. denis@vitatwin.ro)"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white"
              />
              <input
                type="password"
                required
                minLength={6}
                placeholder="Parolă (minim 6 caractere)"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white"
              />
              {authMode === "register" && (
                <textarea
                  rows={2}
                  value={medNotes}
                  onChange={(e) => setMedNotes(e.target.value)}
                  placeholder="Notiță medicală privată (va fi criptată cu AES în DB!)"
                  className="w-full bg-slate-950 border border-amber-500/40 rounded-xl p-2.5 text-xs text-amber-100"
                />
              )}
              <button
                type="submit"
                className="w-full py-2.5 rounded-xl bg-teal-600 hover:bg-teal-500 text-white text-xs font-semibold cursor-pointer"
              >
                {authMode === "register" ? "Criptează & Creează Contul" : "Intră în Cont"}
              </button>
            </form>

            <div className="text-center text-xs text-slate-400">
              {authMode === "register" ? "Ai deja cont? " : "Nu ai cont? "}
              <button
                onClick={() => setAuthMode(authMode === "register" ? "login" : "register")}
                className="text-teal-400 hover:underline cursor-pointer"
              >
                {authMode === "register" ? "Intră aici" : "Creează unul"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
