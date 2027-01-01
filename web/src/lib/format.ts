import type { PatchRow, Verdict } from './types';

export function pct(x: number | null | undefined, digits = 0): string {
  if (x === null || x === undefined || Number.isNaN(x)) return '—';
  return `${(x * 100).toFixed(digits)}%`;
}

export function ci95(w: [number, number] | null | undefined): string {
  if (!w) return '—';
  return `${Math.round(w[0] * 100)}–${Math.round(w[1] * 100)}%`;
}

export function signed(x: number, digits = 1): string {
  return `${x > 0 ? '+' : ''}${x.toFixed(digits)}`;
}

export function fmtTime(t: number): string {
  return `${t.toFixed(1).padStart(4, '0')}s`;
}

export function fmtClock(t: number): string {
  return `${t.toFixed(2).padStart(5, '0')}`;
}

export function fmtDate(d: string | null | undefined): string {
  if (!d) return '—';
  const parts = d.split('-');
  if (parts.length !== 3) return d;
  const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const mi = Number(parts[1]) - 1;
  return `${months[mi] ?? parts[1]} ${Number(parts[2])}, ${parts[0]}`;
}

export function fmtShortDate(d: string | null | undefined): string {
  if (!d) return '—';
  const parts = d.split('-');
  if (parts.length !== 3) return d;
  return `${parts[0].slice(2)}-${parts[1]}-${parts[2]}`;
}

export interface VerdictMeta {
  label: string;
  short: string;
  tone: 'good' | 'ok' | 'warn' | 'muted' | 'bad';
  blurb: string;
}

export const VERDICT_META: Record<Verdict, VerdictMeta> = {
  real_habit: {
    label: 'Real habit',
    short: 'REAL HABIT',
    tone: 'good',
    blurb: 'Reproduces across series, split-half stable, not a one-match fluke.',
  },
  likely_habit: {
    label: 'Likely habit',
    short: 'LIKELY HABIT',
    tone: 'ok',
    blurb: 'Consistent signal, but one check (sample size, precision or spread) is still soft.',
  },
  mixed: {
    label: 'Mixed',
    short: 'MIXED',
    tone: 'warn',
    blurb: 'Real rounds, but the evidence carries a warning — read the flags before trusting it.',
  },
  noise: {
    label: 'Noise',
    short: 'NOISE',
    tone: 'muted',
    blurb: 'Small or unstable share — not something to plan around.',
  },
  patch_drift: {
    label: 'Patch drift',
    short: 'PATCH DRIFT',
    tone: 'bad',
    blurb: 'Share moved significantly between patch groups.',
  },
  no_data: {
    label: 'No data',
    short: 'NO DATA',
    tone: 'muted',
    blurb: 'No rounds with setup utility in the window.',
  },
};

export const FLAG_META: Record<string, { label: string; tone: 'warn' | 'info' }> = {
  single_match_concentration: { label: 'single-match concentration', tone: 'warn' },
  split_half_unstable: { label: 'split-half unstable', tone: 'warn' },
  split_half_partial: { label: 'split-half partial', tone: 'info' },
  split_half_insufficient: { label: 'split-half insufficient', tone: 'info' },
  low_precision_dominant: { label: '1 Hz tracking dominant', tone: 'info' },
  patch_drift: { label: 'patch drift', tone: 'warn' },
  patch_drift_untested: { label: 'patch drift untested', tone: 'info' },
  wide_ci: { label: 'wide 95% CI', tone: 'info' },
  small_sample: { label: 'small sample', tone: 'warn' },
  rare_share: { label: 'rare share', tone: 'info' },
  corridor_estimate: { label: 'straight-line corridor estimate', tone: 'info' },
};

export function flagLabel(flag: string): string {
  return FLAG_META[flag]?.label ?? flag.replace(/_/g, ' ');
}

export function flagTone(flag: string): 'warn' | 'info' {
  return FLAG_META[flag]?.tone ?? 'info';
}

export const SPLIT_STATUS: Record<string, string> = {
  stable: 'stable',
  unstable: 'unstable',
  partial: 'partial',
  insufficient: 'insufficient n',
};

export const PRECISION_LABEL: Record<string, { label: string; hz: string; blurb: string; tone: 'good' | 'warn' | 'muted' }> = {
  'high-5hz': {
    label: '5 Hz tracking',
    hz: '5 Hz',
    blurb: 'Game Changers NA 2026 · position samples every 0.2 s (weight 1.0)',
    tone: 'good',
  },
  'low-1hz': {
    label: '1 Hz tracking',
    hz: '1 Hz',
    blurb: 'VCT Americas 2025 · position samples every 1 s, interpolated (weight 0.5)',
    tone: 'warn',
  },
  unknown: { label: 'Unknown tracking', hz: '—', blurb: 'precision not recorded (weight 0.25)', tone: 'muted' },
  low: { label: '1 Hz tracking', hz: '1 Hz', blurb: 'interpolated, 1 s samples', tone: 'warn' },
  high: { label: '5 Hz tracking', hz: '5 Hz', blurb: '0.2 s samples', tone: 'good' },
};

export function precisionMeta(p: string | null | undefined) {
  if (!p) return PRECISION_LABEL.unknown;
  if (p in PRECISION_LABEL) return PRECISION_LABEL[p];
  if (p.includes('5hz') || p === 'high') return PRECISION_LABEL.high;
  if (p.includes('1hz') || p === 'low') return PRECISION_LABEL.low;
  return PRECISION_LABEL.unknown;
}

export function precisionMixText(mix: Record<string, number>): string {
  const high = mix['high-5hz'] ?? 0;
  const low = mix['low-1hz'] ?? 0;
  const unknown = mix['unknown'] ?? 0;
  const parts: string[] = [];
  if (high) parts.push(`${high} @ 5 Hz`);
  if (low) parts.push(`${low} @ 1 Hz`);
  if (unknown) parts.push(`${unknown} unknown`);
  return parts.join(' · ') || '—';
}

export function tierMeta(tier: string): { label: string; tone: 'bad' | 'warn' | 'ok' | 'good'; blurb: string } {
  switch (tier) {
    case 'thin':
      return { label: 'Thin', tone: 'bad', blurb: 'Low utility cover + attackers win here — hit it.' };
    case 'balanced':
      return { label: 'Balanced', tone: 'warn', blurb: 'Mixed signal — exposure is contestable.' };
    case 'stacked':
      return { label: 'Stacked', tone: 'good', blurb: 'Utility-heavy defence — look elsewhere first.' };
    default:
      return { label: tier, tone: 'ok', blurb: '' };
  }
}

/** Patch ids for a confidence panel, e.g. "12.11, 13.01". Rows are objects — never join the rows directly. */
export function patchList(patches: PatchRow[] | null | undefined): string {
  if (!patches || patches.length === 0) return '—';
  return patches.map((p) => p.patch).join(', ');
}

/** Per-patch breakdown for the tooltip, e.g. "13.01: 4/11 (36%)". */
export function patchBreakdown(patches: PatchRow[] | null | undefined): string {
  if (!patches || patches.length === 0) return 'No patch rows';
  return patches.map((p) => `${p.patch}: ${p.hits}/${p.n} (${pct(p.share)})`).join(' · ');
}

export function humanList(items: string[], max = 3): string {
  if (items.length <= max) return items.join(' · ');
  return `${items.slice(0, max).join(' · ')} +${items.length - max} more`;
}

export function titleCase(s: string): string {
  return s.replace(/(^|[\s-])([a-z])/g, (_, a: string, b: string) => a + b.toUpperCase());
}

export function clamp(x: number, lo: number, hi: number): number {
  return Math.max(lo, Math.min(hi, x));
}
