import { useState } from "react";
import { BookOpenCheck, Send, Stethoscope } from "lucide-react";
import { api } from "../api";
import type { ClinicalRagResponse } from "../types";

interface Props {
  profileKey: string;
}

const QUICK_PROMPTS = [
  "De ce obosesc ușor chiar dacă Hemoglobina încă e în limite?",
  "Cum pot scădea Colesterolul LDL și Glicemia natural?",
  "De ce a crescut TGP-ul la ficat sau Creatinina?",
  "Cum se ia corect Vitamina D?",
];

export function ClinicalRagPanel({ profileKey }: Props) {
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [reply, setReply] = useState<ClinicalRagResponse | null>(null);

  const ask = async (q: string) => {
    const trimmed = q.trim();
    if (!trimmed || loading) return;
    setLoading(true);
    setQuestion("");
    try {
      const res = await api.askClinicalRag(profileKey, trimmed);
      setReply(res);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-4">
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-3">
        <div className="flex items-center gap-2">
          <BookOpenCheck className="w-4 h-4 text-teal-400" />
          <h3 className="text-sm font-semibold text-white">
            Întreabă Ghidul Medical Verificat (RAG cu Sursă + Întrebări pentru Doctor)
          </h3>
        </div>

        <div className="flex flex-wrap gap-1.5">
          {QUICK_PROMPTS.map((p) => (
            <button
              key={p}
              onClick={() => ask(p)}
              className="text-[11px] px-2.5 py-1 rounded-full bg-slate-800 hover:bg-teal-600/35 border border-slate-700 text-slate-200 transition cursor-pointer"
            >
              {p}
            </button>
          ))}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            ask(question);
          }}
          className="flex gap-2"
        >
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Întreabă pe română simplă despre analizele tale..."
            className="flex-1 bg-slate-950 border border-slate-700 rounded-xl px-3.5 py-2 text-xs text-white focus:outline-none focus:border-teal-500"
          />
          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-teal-600 hover:bg-teal-500 text-white text-xs font-semibold cursor-pointer"
          >
            <Send className="w-3.5 h-3.5" />
            {loading ? "Caut..." : "Întreabă"}
          </button>
        </form>
      </div>

      {reply && (
        <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-4 space-y-4">
          <div className="text-xs text-slate-200 whitespace-pre-line leading-relaxed">{reply.answer}</div>

          <div className="rounded-lg bg-slate-950/70 border border-teal-500/30 p-2.5 text-[11px] text-teal-300">
            📚 <span className="font-semibold">Sursă verificată: </span>
            {reply.citation_title} — <em>{reply.citation_source}</em>
          </div>

          <div className="rounded-xl bg-indigo-950/25 border border-indigo-500/30 p-3.5 space-y-2">
            <div className="flex items-center gap-1.5 text-xs font-semibold text-indigo-300">
              <Stethoscope className="w-4 h-4" />3 Întrebări pregătite să i le pui medicului la consultație:
            </div>
            <ul className="list-disc list-inside space-y-1 text-xs text-slate-200">
              {reply.doctor_questions.map((dq, i) => (
                <li key={i}>{dq}</li>
              ))}
            </ul>
          </div>
        </div>
      )}
    </div>
  );
}
