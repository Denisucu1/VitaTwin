import { TrendingDown, TrendingUp } from "lucide-react";
import type { BiomarkerSeries } from "../types";

interface Props {
  series: BiomarkerSeries;
  selected: boolean;
  onSelect: () => void;
}

const STATUS_BADGE = {
  normal: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
  borderline: "bg-amber-500/20 text-amber-300 border-amber-500/40",
  low: "bg-rose-500/20 text-rose-300 border-rose-500/40",
  high: "bg-rose-500/20 text-rose-300 border-rose-500/40",
};

const STATUS_LABEL = {
  normal: "OPTIM",
  borderline: "LA LIMITĂ",
  low: "SCĂZUT",
  high: "CRESCUT",
};

export function BiomarkerTimelineChart({ series }: { series: BiomarkerSeries }) {
  const allValues = [
    ...series.history.map((p) => p.value),
    series.projected_6m_value,
    series.ref_min,
    series.ref_max,
  ];
  const minVal = Math.min(...allValues) * 0.85;
  const maxVal = Math.max(...allValues) * 1.12 || 1;
  const span = Math.max(1e-3, maxVal - minVal);

  const width = 520;
  const height = 190;
  const padX = 44;
  const padY = 24;
  const innerW = width - padX * 2;
  const innerH = height - padY * 2;

  const totalPoints = series.history.length + 1; // +1 for the +6m future projection
  const xAt = (idx: number) => padX + (idx / Math.max(1, totalPoints - 1)) * innerW;
  const yAt = (val: number) => padY + innerH - ((val - minVal) / span) * innerH;

  const yRefMax = yAt(series.ref_max);
  const yRefMin = yAt(series.ref_min);

  const historyCoords = series.history.map((pt, i) => ({ x: xAt(i), y: yAt(pt.value), ...pt }));
  const projCoord = {
    x: xAt(series.history.length),
    y: yAt(series.projected_6m_value),
    value: series.projected_6m_value,
  };

  const polyPoints = historyCoords.map((c) => `${c.x},${c.y}`).join(" ");
  const lastHist = historyCoords[historyCoords.length - 1];

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-4 space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-sm font-bold text-white">{series.name}</h3>
          <p className="text-xs text-slate-400">{series.plain_role}</p>
        </div>
        <div className="text-right text-xs">
          <span className="text-slate-400">Interval normal: </span>
          <span className="font-mono font-semibold text-emerald-300">
            {series.ref_min} – {series.ref_max} {series.unit}
          </span>
        </div>
      </div>

      <svg viewBox={`0 0 ${width} ${height}`} className="w-full h-48 overflow-visible">
        {/* Shaded Healthy Reference Band */}
        <rect
          x={padX}
          y={Math.min(yRefMax, yRefMin)}
          width={innerW}
          height={Math.abs(yRefMin - yRefMax)}
          fill="rgba(16, 185, 129, 0.10)"
          stroke="rgba(16, 185, 129, 0.28)"
          strokeDasharray="4 4"
          rx={6}
        />

        {/* Historical Solid Trajectory */}
        <polyline fill="none" stroke="#14b8a6" strokeWidth={3} points={polyPoints} strokeLinecap="round" />

        {/* Future +6 Months Mathematical Projection (Dashed Line) */}
        {lastHist && (
          <line
            x1={lastHist.x}
            y1={lastHist.y}
            x2={projCoord.x}
            y2={projCoord.y}
            stroke="#f59e0b"
            strokeWidth={2.5}
            strokeDasharray="6 5"
          />
        )}

        {/* Historical Points */}
        {historyCoords.map((c, idx) => (
          <g key={idx}>
            <circle cx={c.x} cy={c.y} r={5.5} fill="#0f172a" stroke="#2dd4bf" strokeWidth={3} />
            <text x={c.x} y={c.y - 11} textAnchor="middle" className="fill-slate-100 text-[11px] font-bold">
              {c.value}
            </text>
            <text x={c.x} y={height - 4} textAnchor="middle" className="fill-slate-400 text-[10px]">
              {c.date.slice(0, 7)}
            </text>
          </g>
        ))}

        {/* Projected +6m Point */}
        <g>
          <circle cx={projCoord.x} cy={projCoord.y} r={5.5} fill="#f59e0b" />
          <text x={projCoord.x} y={projCoord.y - 11} textAnchor="middle" className="fill-amber-300 text-[11px] font-bold">
            ~{projCoord.value}
          </text>
          <text x={projCoord.x} y={height - 4} textAnchor="middle" className="fill-amber-300 text-[10px] font-semibold">
            Peste 6 luni
          </text>
        </g>
      </svg>

      {series.trend_alert && (
        <div className="rounded-lg bg-amber-950/35 border border-amber-500/40 p-2.5 text-xs text-amber-200">
          🔮 <span className="font-semibold">Predicție matematică: </span>
          {series.trend_alert}
        </div>
      )}
    </div>
  );
}

export function BiomarkerCard({ series, selected, onSelect }: Props) {
  const badge = STATUS_BADGE[series.latest_status];
  const label = STATUS_LABEL[series.latest_status];

  return (
    <div
      onClick={onSelect}
      className={`cursor-pointer rounded-xl border p-3.5 transition ${
        selected
          ? "border-teal-400 bg-teal-950/25 ring-1 ring-teal-400"
          : "border-slate-800 bg-slate-900/70 hover:border-slate-700"
      }`}
    >
      <div className="flex items-center justify-between gap-2">
        <span className="text-xs font-semibold text-slate-100 truncate">{series.name}</span>
        <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold border ${badge}`}>{label}</span>
      </div>

      <div className="flex items-baseline justify-between mt-2">
        <div>
          <span className="text-lg font-bold text-white">{series.latest_value}</span>
          <span className="text-xs text-slate-400 ml-1">{series.unit}</span>
        </div>

        <div className="flex items-center gap-1 text-[11px] text-slate-400">
          {series.slope_per_month < -0.05 ? (
            <TrendingDown className="w-3.5 h-3.5 text-amber-400" />
          ) : series.slope_per_month > 0.05 ? (
            <TrendingUp className="w-3.5 h-3.5 text-amber-400" />
          ) : null}
          <span>
            {series.slope_per_month > 0 ? "+" : ""}
            {series.slope_per_month}/lună
          </span>
        </div>
      </div>
    </div>
  );
}
