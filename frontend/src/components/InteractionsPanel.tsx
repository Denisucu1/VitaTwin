import { useEffect, useState } from "react";
import { AlertTriangle, FlaskConical, Pill } from "lucide-react";
import { api } from "../api";
import type { InteractionCheckResponse, SubstanceItem } from "../types";

interface Props {
  profileKey: string;
  defaultMedications: string[];
}

export function InteractionsPanel({ profileKey, defaultMedications }: Props) {
  const [catalog, setCatalog] = useState<SubstanceItem[]>([]);
  const [selected, setSelected] = useState<string[]>(defaultMedications);
  const [result, setResult] = useState<InteractionCheckResponse | null>(null);

  useEffect(() => {
    api.getSubstances().then(setCatalog).catch(() => {});
  }, []);

  useEffect(() => {
    setSelected(defaultMedications);
  }, [profileKey, defaultMedications]);

  useEffect(() => {
    api.checkInteractions(profileKey, selected).then(setResult).catch(() => {});
  }, [profileKey, selected]);

  const toggleItem = (id: string) => {
    setSelected((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
  };

  return (
    <div className="space-y-4">
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-3">
        <div className="flex items-center gap-2">
          <Pill className="w-4 h-4 text-teal-400" />
          <h3 className="text-sm font-semibold text-white">
            Selectează ce pastile, suplimente sau alimente iei în această perioadă:
          </h3>
        </div>

        <div className="flex flex-wrap gap-2">
          {catalog.map((sub) => {
            const active = selected.includes(sub.id);
            return (
              <button
                key={sub.id}
                onClick={() => toggleItem(sub.id)}
                className={`px-3 py-1.5 rounded-lg text-xs font-medium border transition cursor-pointer ${
                  active
                    ? "bg-teal-500/20 border-teal-400 text-teal-200"
                    : "bg-slate-950/70 border-slate-800 text-slate-400 hover:text-slate-200"
                }`}
              >
                {active ? "✓ " : "+ "}
                {sub.name}
              </button>
            );
          })}
        </div>
      </div>

      {result && (
        <>
          {/* Pairwise Collisions */}
          <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-3">
            <div className="flex items-center gap-2 text-xs font-semibold text-white">
              <AlertTriangle className="w-4 h-4 text-rose-400" />
              Conflicte între Pastile / Alimente luate împreună ({result.pair_conflicts.length})
            </div>

            {result.pair_conflicts.length === 0 ? (
              <p className="text-xs text-emerald-300">
                Niciun conflict direct detectat între elementele selectate!
              </p>
            ) : (
              result.pair_conflicts.map((c, idx) => (
                <div
                  key={idx}
                  className={`rounded-xl border p-3.5 space-y-1.5 ${
                    c.severity === "critical"
                      ? "border-rose-500/40 bg-rose-950/25"
                      : "border-amber-500/40 bg-amber-950/20"
                  }`}
                >
                  <div className="text-xs font-bold text-white">
                    ⚡ {c.item_a} + {c.item_b}: {c.title}
                  </div>
                  <p className="text-xs text-slate-200">{c.explanation}</p>
                  <p className="text-xs text-emerald-300 font-medium">💡 Ce să faci: {c.advice}</p>
                </div>
              ))
            )}
          </div>

          {/* Lab Interferences */}
          <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-3">
            <div className="flex items-center gap-2 text-xs font-semibold text-white">
              <FlaskConical className="w-4 h-4 text-amber-400" />
              Pastile / Suplimente care pot modifica rezultatul pe buletinul de analize (
              {result.lab_interferences.length})
            </div>

            {result.lab_interferences.length === 0 ? (
              <p className="text-xs text-slate-400">
                Niciunul din produsele selectate nu distorsionează analizele uzuale.
              </p>
            ) : (
              result.lab_interferences.map((item, idx) => (
                <div key={idx} className="rounded-xl border border-slate-800 bg-slate-950/70 p-3 space-y-1">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-semibold text-amber-300">
                      {item.substance} → {item.biomarker_name} ({item.direction})
                    </span>
                    {item.matches_patient_abnormality && (
                      <span className="text-[10px] px-2 py-0.5 rounded bg-rose-500/25 text-rose-200 font-bold">
                        Explică valoarea ta crescută!
                      </span>
                    )}
                  </div>
                  <p className="text-xs text-slate-300">{item.explanation}</p>
                </div>
              ))
            )}
          </div>
        </>
      )}
    </div>
  );
}
