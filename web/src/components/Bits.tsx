import type { ReactNode } from 'react';
import type { Confidence, RoundRef, Verdict } from '../lib/types';
import {
  ci95,
  flagLabel,
  flagTone,
  patchBreakdown,
  patchList,
  pct,
  precisionMeta,
  SPLIT_STATUS,
  tierMeta,
  VERDICT_META,
} from '../lib/format';

export function VerdictPill({ verdict, size = 'md' }: { verdict: Verdict; size?: 'sm' | 'md' }) {
  const meta = VERDICT_META[verdict] ?? VERDICT_META.no_data;
  return (
    <span className={`verdict verdict--${meta.tone} verdict--${size}`} title={meta.blurb}>
      <span className="verdict-dot" aria-hidden="true" />
      {meta.short}
    </span>
  );
}

export function FlagRow({ flags, max = 4 }: { flags: string[]; max?: number }) {
  if (!flags.length) return null;
  const shown = flags.slice(0, max);
  const rest = flags.length - shown.length;
  return (
    <div className="flag-row">
      {shown.map((f) => (
        <span key={f} className={`flag flag--${flagTone(f)}`}>
          {flagLabel(f)}
        </span>
      ))}
      {rest > 0 && <span className="flag flag--info">+{rest}</span>}
    </div>
  );
}

/**
 * Frequency bar with the Wilson 95% CI whisker. Bar = observed share,
 * whisker = 95% interval, ticks at 0/25/50/75/100 %.
 */
export function WilsonBar({
  share,
  ci,
  showAxis = true,
  tone = 'blue',
}: {
  share: number;
  ci: [number, number];
  showAxis?: boolean;
  tone?: 'blue' | 'amber' | 'red' | 'green';
}) {
  const W = 400;
  const x = (p: number) => Math.max(0, Math.min(W, p * W));
  const fillW = Math.max(2, x(share));
  const lo = x(ci[0]);
  const hi = x(ci[1]);
  return (
    <svg
      className={`wbar wbar--${tone}`}
      viewBox={`0 0 ${W} ${showAxis ? 62 : 44}`}
      role="img"
      aria-label={`Frequency ${pct(share, 1)}, 95% CI ${ci95(ci)}`}
    >
      <rect x={0} y={14} width={W} height={12} className="wbar-track" />
      {/* tick guides */}
      {[0.25, 0.5, 0.75].map((p) => (
        <line key={p} x1={x(p)} x2={x(p)} y1={14} y2={26} className="wbar-guide" />
      ))}
      <rect x={0} y={14} width={fillW} height={12} className="wbar-fill" />
      <line x1={lo} x2={hi} y1={20} y2={20} className="wbar-ci-line" />
      <line x1={lo} x2={lo} y1={12} y2={28} className="wbar-ci-cap" />
      <line x1={hi} x2={hi} y1={12} y2={28} className="wbar-ci-cap" />
      <circle cx={x(share)} cy={20} r={5} className="wbar-dot" />
      {showAxis && (
        <g className="wbar-axis">
          {[0, 0.25, 0.5, 0.75, 1].map((p) => (
            <line key={p} x1={x(p)} x2={x(p)} y1={34} y2={38} className="wbar-tick" />
          ))}
          {[0, 0.5, 1].map((p) => (
            <text
              key={p}
              x={p === 1 ? W - 1 : x(p)}
              y={52}
              textAnchor={p === 0 ? 'start' : p === 1 ? 'end' : 'middle'}
              className="wbar-axis-lbl"
            >
              {Math.round(p * 100)}%
            </text>
          ))}
        </g>
      )}
    </svg>
  );
}

/** 0–100 exposure bar with the three tier zones (thin >= 60, balanced 42–60, stacked < 42). */
export function ExposureBar({ score, tier }: { score: number; tier: string }) {
  const W = 400;
  const v = Math.max(0, Math.min(100, score));
  const x = (s: number) => (s / 100) * W;
  return (
    <svg className="exbar" viewBox="0 0 400 40" role="img" aria-label={`Exposure ${score.toFixed(1)} of 100 — ${tier}`}>
      <rect x={0} y={12} width={W} height={12} className="exbar-track" />
      <rect x={0} y={12} width={x(42)} height={12} className="exbar-stacked" />
      <rect x={x(42)} y={12} width={x(18)} height={12} className="exbar-balanced" />
      <rect x={x(60)} y={12} width={x(40)} height={12} className="exbar-thin" />
      <rect x={x(42) - 1} y={6} width={2} height={24} className="exbar-div" />
      <rect x={x(60) - 1} y={6} width={2} height={24} className="exbar-div" />
      <line x1={x(v)} x2={x(v)} y1={4} y2={32} className="exbar-needle" />
      <circle cx={x(v)} cy={18} r={5} className="exbar-dot" />
      <text x={0} y={38} className="exbar-lbl" textAnchor="start">stacked</text>
      <text x={x(42)} y={38} className="exbar-lbl" textAnchor="middle">42</text>
      <text x={x(60)} y={38} className="exbar-lbl" textAnchor="middle">60</text>
      <text x={x(100)} y={38} className="exbar-lbl" textAnchor="end">thin →</text>
    </svg>
  );
}

export function Metric({ label, value, sub }: { label: string; value: ReactNode; sub?: ReactNode }) {
  return (
    <div className="metric">
      <div className="metric-label">{label}</div>
      <div className="metric-value">{value}</div>
      {sub && <div className="metric-sub">{sub}</div>}
    </div>
  );
}

function MiniPair({ a, b, max }: { a: number; b: number; max: number }) {
  const w = Math.max(0.0001, max);
  return (
    <div className="minipair" aria-hidden="true">
      <div className="minipair-row">
        <span className="minipair-cap">1st</span>
        <span className="minipair-track"><span className="minipair-fill" style={{ width: `${Math.min(100, (a / w) * 100)}%` }} /></span>
        <span className="minipair-val">{pct(a)}</span>
      </div>
      <div className="minipair-row">
        <span className="minipair-cap">2nd</span>
        <span className="minipair-track"><span className="minipair-fill minipair-fill--2" style={{ width: `${Math.min(100, (b / w) * 100)}%` }} /></span>
        <span className="minipair-val">{pct(b)}</span>
      </div>
    </div>
  );
}

export function ConfidencePanel({
  conf,
  evidence,
  medoid,
}: {
  conf: Confidence;
  evidence?: RoundRef[];
  medoid?: RoundRef | null;
}) {
  const conc = conf.concentration;
  const prec = conf.precision;
  const patch = conf.patch;
  const rows: (RoundRef & { isMedoid?: boolean })[] = [];
  if (medoid) rows.push({ ...medoid, isMedoid: true });
  for (const r of evidence ?? []) rows.push(r);

  return (
    <div className="conf-panel">
      <div className="conf-answer">
        <span className="conf-answer-k">READ</span>
        <span>{conf.answer}</span>
      </div>

      <div className="conf-grid">
        <div className="conf-cell">
          <div className="conf-cell-k">WILSON 95% CI</div>
          <div className="conf-cell-v">{ci95(conf.wilson95)}</div>
          <div className="conf-cell-s">± {(conf.ci_half_width * 100).toFixed(1)} percentage points · {conf.hits}/{conf.n} rounds</div>
        </div>
        <div className="conf-cell">
          <div className="conf-cell-k">SPLIT-HALF · {SPLIT_STATUS[conf.split_half.status] ?? conf.split_half.status}</div>
          <MiniPair
            a={conf.split_half.share_first}
            b={conf.split_half.share_second}
            max={Math.max(conf.split_half.share_first, conf.split_half.share_second, conf.share)}
          />
          <div className="conf-cell-s">
            {conf.split_half.n_first} early rounds vs {conf.split_half.n_second} late · {conf.split_half.reproduced ? 'reproduced in both halves' : 'not reproduced in both halves'}
          </div>
        </div>
        <div className="conf-cell">
          <div className="conf-cell-k">CONCENTRATION</div>
          <div className={`conf-cell-v${conc.warning ? ' is-warn' : ''}`}>{pct(conc.top_series_share)} from one series</div>
          <div className="conf-cell-s">
            {conc.top_series_hits} hits in series {conc.top_series_id} · {conc.distinct_series} series, {conc.distinct_games} games total · leave-top-out {pct(conc.leave_top_series_out_share, 1)}
          </div>
        </div>
        <div className="conf-cell">
          <div className="conf-cell-k">TRACKING PRECISION</div>
          <div className={`conf-cell-v${prec.warning ? ' is-warn' : ''}`}>
            {prec.high_n} @ 5 Hz · {prec.low_n} @ 1 Hz
          </div>
          <div className="conf-cell-s">
            weighted share {pct(prec.weighted_share, 1)} (CI {ci95(prec.weighted_wilson95)}) · n<sub>eff</sub> {prec.effective_n.toFixed(1)}
          </div>
        </div>
        <div className="conf-cell conf-cell--wide" title={patchBreakdown(patch.patches)}>
          <div className="conf-cell-k">PATCH DRIFT</div>
          {patch.drift === null ? (
            <div className="conf-cell-s">
              Not testable — patches {patchList(patch.patches)} · latest patch {patch.latest_patch ?? '—'}: {pct(patch.latest_share, 1)} ({patch.n_early} early vs {patch.n_late} late rounds)
            </div>
          ) : (
            <div className="conf-cell-s">
              {patch.drift ? 'Significant drift' : 'No significant drift'} · early {pct(patch.share_early ?? 0, 1)} ({patch.n_early}) vs late {pct(patch.share_late ?? 0, 1)} ({patch.n_late}) · z {patch.z?.toFixed(2) ?? '—'}, p {patch.p_value?.toFixed(3) ?? '—'} · patches {patchList(patch.patches)}
            </div>
          )}
        </div>
      </div>

      {rows.length > 0 && (
        <div className="evid">
          <div className="evid-head">
            <span className="conf-cell-k">EVIDENCE ROUNDS</span>
            <span className="evid-count">{rows.length} shown · hardest evidence first</span>
          </div>
          <div className="evid-scroll">
            <table className="evid-table">
              <thead>
                <tr>
                  <th>Round</th>
                  <th>Date</th>
                  <th>Event</th>
                  <th>Patch</th>
                  <th>Tracking</th>
                  <th>Result</th>
                  <th>Plant</th>
                  <th>Match</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r, i) => (
                  <tr key={`${r.series_id}-${r.game_number}-${r.round}-${i}`} className={r.isMedoid ? 'is-medoid' : ''}>
                    <td className="mono">
                      {r.isMedoid ? '★ ' : ''}G{r.game_number} · R{r.round}
                    </td>
                    <td className="mono">{r.date}</td>
                    <td>{r.event.replace('VCT Americas - ', 'VCT ').replace('Game Changers NA - ', 'GC ')}</td>
                    <td className="mono">{r.patch}</td>
                    <td className="mono">{precisionMeta(r.precision).hz}</td>
                    <td className={r.defender_won ? 'td-def' : 'td-atk'}>{r.defender_won ? 'DEF won' : 'ATK won'}</td>
                    <td className="mono">{r.plant_site ?? '—'}</td>
                    <td className="mono">{r.isMedoid ? 'medoid' : r.similarity !== undefined && r.similarity !== null ? `sim ${r.similarity.toFixed(2)}` : '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}

export function TierPill({ tier }: { tier: string }) {
  const meta = tierMeta(tier);
  return <span className={`tierpill tierpill--${meta.tone}`}>{meta.label}</span>;
}
