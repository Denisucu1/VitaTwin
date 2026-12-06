import { useEffect, useState } from "react";
import QRCode from "qrcode";
import { Ban, CheckCircle2, Eye, KeyRound, Lock, QrCode, ShieldAlert, ShieldCheck } from "lucide-react";
import { api } from "../api";
import type { AuditVerifyResponse, ShareCreateResponse, SharedDossierResponse, UserProfile } from "../types";

interface Props {
  profileKey: string;
  user: UserProfile | null;
  onUserUpdated: (user: UserProfile) => void;
}

export function SecurityAndQrPanel({ profileKey, user, onUserUpdated }: Props) {
  const [doctorLabel, setDoctorLabel] = useState("Dr. Andrei Popa (Medicină Internă)");
  const [share, setShare] = useState<ShareCreateResponse | null>(null);
  const [qrDataUrl, setQrDataUrl] = useState<string>("");
  const [doctorPreview, setDoctorPreview] = useState<SharedDossierResponse | null>(null);
  const [shareError, setShareError] = useState<string>("");

  const [audit, setAudit] = useState<AuditVerifyResponse | null>(null);
  const [notesDraft, setNotesDraft] = useState<string>(user?.medical_notes ?? "");
  const [notesSavedMsg, setNotesSavedMsg] = useState<string>("");

  useEffect(() => {
    setNotesDraft(user?.medical_notes ?? "");
  }, [user]);

  const refreshAudit = () => {
    api.verifyAuditChain().then(setAudit).catch(() => {});
  };

  useEffect(() => {
    refreshAudit();
  }, [profileKey]);

  const handleCreateQr = async () => {
    setShareError("");
    setDoctorPreview(null);
    const created = await api.createDoctorShare(profileKey, doctorLabel, 20);
    setShare(created);
    const shareUrl = `${window.location.origin}/?share=${created.token}`;
    const url = await QRCode.toDataURL(shareUrl, { width: 200, margin: 2 });
    setQrDataUrl(url);
    refreshAudit();
  };

  const handleSimulateDoctorScan = async () => {
    if (!share) return;
    setShareError("");
    try {
      const viewed = await api.viewSharedAsDoctor(share.token);
      setDoctorPreview(viewed);
      refreshAudit();
    } catch (err) {
      setDoctorPreview(null);
      setShareError(err instanceof Error ? err.message : "Acces respins");
      refreshAudit();
    }
  };

  const handleRevokeQr = async () => {
    if (!share) return;
    await api.revokeDoctorShare(share.token);
    setShare({ ...share, revoked: true });
    setDoctorPreview(null);
    refreshAudit();
  };

  const handleSaveEncryptedNotes = async () => {
    if (!user) return;
    const updated = await api.updateEncryptedNotes(notesDraft);
    localStorage.setItem("vitatwin_user", JSON.stringify(updated));
    onUserUpdated(updated);
    setNotesSavedMsg("Notițe criptate cu AES/Fernet și salvate în SQL!");
    setTimeout(() => setNotesSavedMsg(""), 2500);
    refreshAudit();
  };

  return (
    <div className="space-y-4">
      {/* 1. 20-Minute Expiring Doctor QR Sharing */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/75 p-4 space-y-3">
        <div className="flex items-center gap-2">
          <QrCode className="w-4 h-4 text-teal-400" />
          <h3 className="text-sm font-semibold text-white">
            Partajare Zero-Trust cu Medicul (Cod QR valabil exact 20 de minute)
          </h3>
        </div>

        <div className="flex flex-wrap gap-2">
          <input
            type="text"
            value={doctorLabel}
            onChange={(e) => setDoctorLabel(e.target.value)}
            className="flex-1 min-w-[220px] bg-slate-950 border border-slate-700 rounded-xl px-3 py-1.5 text-xs text-white"
            placeholder="Numele medicului (pentru jurnalul de audit)"
          />
          <button
            onClick={handleCreateQr}
            className="px-4 py-2 rounded-xl bg-teal-600 hover:bg-teal-500 text-white text-xs font-semibold cursor-pointer"
          >
            Generează Cod QR (20 min)
          </button>
        </div>

        {share && (
          <div className="rounded-xl border border-teal-500/30 bg-slate-950/80 p-4 flex flex-col md:flex-row items-center gap-4">
            {qrDataUrl && (
              <img
                src={qrDataUrl}
                alt="Doctor Access QR"
                className={`w-36 h-36 rounded-xl border-2 ${
                  share.revoked ? "opacity-30 grayscale border-rose-500" : "border-teal-400"
                }`}
              />
            )}
            <div className="flex-1 space-y-2 text-xs">
              <div className="flex items-center gap-2">
                <span className="font-semibold text-white">Destinatar: {share.doctor_label}</span>
                {share.revoked ? (
                  <span className="px-2 py-0.5 rounded bg-rose-500/20 text-rose-300 font-bold">REVOCAT</span>
                ) : (
                  <span className="px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-300 font-bold">ACTIV 20 MIN</span>
                )}
              </div>
              <p className="text-slate-400 break-all font-mono text-[11px]">
                Link unic: {window.location.origin}/?share={share.token}
              </p>

              <div className="flex flex-wrap gap-2 pt-1">
                <button
                  onClick={handleSimulateDoctorScan}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white font-semibold cursor-pointer"
                >
                  <Eye className="w-3.5 h-3.5" />
                  Simulează Scanarea de către Medic
                </button>
                {!share.revoked && (
                  <button
                    onClick={handleRevokeQr}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-rose-600 hover:bg-rose-500 text-white font-semibold cursor-pointer"
                  >
                    <Ban className="w-3.5 h-3.5" />
                    Oprește Accesul Acum!
                  </button>
                )}
              </div>
            </div>
          </div>
        )}

        {shareError && (
          <div className="rounded-lg bg-rose-950/40 border border-rose-500/40 p-3 text-xs text-rose-200 font-medium">
            🚫 {shareError}
          </div>
        )}

        {doctorPreview && (
          <div className="rounded-xl border border-indigo-500/40 bg-indigo-950/20 p-3.5 text-xs space-y-1.5">
            <div className="font-bold text-indigo-300">
              🩺 Vedere Read-Only deschisă de {doctorPreview.doctor_label} (Vizualizarea #{doctorPreview.views_count} •
              expiră în {Math.ceil(doctorPreview.remaining_seconds / 60)} min)
            </div>
            <p className="text-slate-300">
              Medicul vede cele {doctorPreview.dossier.reports_count} buletine și tendințele lui{" "}
              <strong>{doctorPreview.dossier.patient_label}</strong>, fără drept de modificare și fără acces la contul
              tău!
            </p>
          </div>
        )}
      </div>

      {/* 2. AES/Fernet Encrypted Notes Vault */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/75 p-4 space-y-2.5">
        <div className="flex items-center gap-2">
          <KeyRound className="w-4 h-4 text-amber-400" />
          <h3 className="text-sm font-semibold text-white">
            Seiful Personal Criptat cu AES/Fernet (în Baza de Date SQL)
          </h3>
        </div>
        {!user ? (
          <p className="text-xs text-slate-400">
            Apasă pe butonul <strong>Cont / Criptare AES</strong> din dreapta-sus ca să testezi cum notițele tale
            medicale se salvează criptate (`gAAAAA...`) în baza de date!
          </p>
        ) : (
          <div className="space-y-2">
            <textarea
              value={notesDraft}
              onChange={(e) => setNotesDraft(e.target.value)}
              rows={2}
              placeholder="Ex. Alergie la penicilină, istoric familial..."
              className="w-full bg-slate-950 border border-slate-700 rounded-xl p-2.5 text-xs text-white"
            />
            <div className="flex flex-wrap items-center justify-between gap-2">
              <button
                onClick={handleSaveEncryptedNotes}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-amber-600 hover:bg-amber-500 text-white text-xs font-semibold cursor-pointer"
              >
                <Lock className="w-3.5 h-3.5" />
                Criptează & Salvează
              </button>
              {user.encrypted_preview && (
                <span className="text-[11px] font-mono text-slate-400">
                  În tabelul SQL scrie doar: <span className="text-amber-300">{user.encrypted_preview}</span>
                </span>
              )}
            </div>
            {notesSavedMsg && <p className="text-xs text-emerald-400">{notesSavedMsg}</p>}
          </div>
        )}
      </div>

      {/* 3. Tamper-Evident SHA-256 Hash Chain Audit Trail */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/75 p-4 space-y-3">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-emerald-400" />
            <h3 className="text-sm font-semibold text-white">
              Jurnal de Audit cu Sigiliu Criptografic (SHA-256 Hash Chain)
            </h3>
          </div>
          <button
            onClick={refreshAudit}
            className="px-3 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs text-teal-300 font-semibold cursor-pointer"
          >
            Verifică Integritatea Acum
          </button>
        </div>

        {audit && (
          <>
            <div
              className={`rounded-lg p-2.5 text-xs flex items-center gap-2 border ${
                audit.valid
                  ? "bg-emerald-950/30 border-emerald-500/35 text-emerald-300"
                  : "bg-rose-950/40 border-rose-500/40 text-rose-300"
              }`}
            >
              {audit.valid ? <CheckCircle2 className="w-4 h-4 shrink-0" /> : <ShieldAlert className="w-4 h-4 shrink-0" />}
              <span>{audit.message}</span>
            </div>

            <div className="max-h-48 overflow-y-auto space-y-1.5 pr-1">
              {audit.events.map((ev) => (
                <div
                  key={ev.id}
                  className="rounded-lg bg-slate-950/80 border border-slate-800 px-3 py-2 text-[11px] flex flex-wrap items-center justify-between gap-2"
                >
                  <div>
                    <span className="font-mono text-teal-400 font-bold">#{ev.id}</span>{" "}
                    <span className="font-semibold text-slate-200">{ev.action}</span>{" "}
                    <span className="text-slate-400">de {ev.actor}</span>
                  </div>
                  <span className="font-mono text-[10px] text-slate-500">
                    SHA-256: {ev.entry_hash.slice(0, 14)}… (prev: {ev.prev_hash.slice(0, 8)}…)
                  </span>
                </div>
              ))}
            </div>
          </>
        )}
      </div>
    </div>
  );
}
