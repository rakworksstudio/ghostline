export type HeatLayer = 'gap' | 'traffic' | 'coverage';

type Stop = [number, number, number, number, number]; // t, r, g, b, a

const RAMPS: Record<HeatLayer, Stop[]> = {
  gap: [
    [0.0, 8, 13, 20, 0],
    [0.12, 255, 176, 32, 40],
    [0.35, 255, 150, 40, 130],
    [0.62, 255, 106, 62, 195],
    [0.85, 255, 72, 72, 230],
    [1.0, 255, 226, 210, 245],
  ],
  traffic: [
    [0.0, 8, 13, 20, 0],
    [0.12, 0, 110, 170, 50],
    [0.4, 0, 174, 239, 140],
    [0.75, 79, 210, 255, 200],
    [1.0, 200, 244, 255, 235],
  ],
  coverage: [
    [0.0, 8, 13, 20, 0],
    [0.12, 20, 120, 95, 50],
    [0.4, 46, 230, 168, 140],
    [0.75, 120, 245, 200, 195],
    [1.0, 225, 255, 240, 235],
  ],
};

function sample(stops: Stop[], v: number): [number, number, number, number] {
  const x = Math.max(0, Math.min(1, v));
  for (let i = 1; i < stops.length; i += 1) {
    const a = stops[i - 1];
    const b = stops[i];
    if (x <= b[0]) {
      const t = (x - a[0]) / Math.max(1e-6, b[0] - a[0]);
      return [
        Math.round(a[1] + (b[1] - a[1]) * t),
        Math.round(a[2] + (b[2] - a[2]) * t),
        Math.round(a[3] + (b[3] - a[3]) * t),
        Math.round(a[4] + (b[4] - a[4]) * t),
      ];
    }
  }
  const last = stops[stops.length - 1];
  return [last[1], last[2], last[3], last[4]];
}

/** Render a 32×32 value raster (0..100, row-major v_row*grid+u_col) to a data URL. */
export function heatDataUrl(values: number[], gridN: number, layer: HeatLayer): string {
  const cv = document.createElement('canvas');
  cv.width = gridN;
  cv.height = gridN;
  const ctx = cv.getContext('2d');
  if (!ctx) return '';
  const img = ctx.createImageData(gridN, gridN);
  const stops = RAMPS[layer];
  for (let i = 0; i < gridN * gridN; i += 1) {
    const v = (values[i] ?? 0) / 100;
    const [r, g, b, a] = sample(stops, v);
    img.data[i * 4] = r;
    img.data[i * 4 + 1] = g;
    img.data[i * 4 + 2] = b;
    img.data[i * 4 + 3] = a;
  }
  ctx.putImageData(img, 0, 0);
  return cv.toDataURL('image/png');
}

export const HEAT_META: Record<HeatLayer, { label: string; blurb: string; unit: string }> = {
  gap: {
    label: 'Gap',
    blurb: 'traffic × (1 − coverage) — the least-covered approach lanes for their utility.',
    unit: 'gap score 0–100',
  },
  traffic: {
    label: 'Traffic',
    blurb: 'straight-line corridor estimate: attacker spawn → observed plant, last 65% of the corridor.',
    unit: 'corridor traffic 0–100',
  },
  coverage: {
    label: 'Coverage',
    blurb: 'Gaussian kernel (σ 550 cm) over every defender setup cast, precision-weighted.',
    unit: 'utility coverage 0–100',
  },
};
