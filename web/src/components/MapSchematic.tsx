import type { ReactNode } from 'react';
import type { GeometryMap, MapMeta } from '../lib/types';

/** UV (0..1) -> the 1000-unit schematic coordinate space used by every SVG layer. */
export const S = 1000;

export function uvx(u: number): number {
  return u * S;
}
export function uvy(v: number): number {
  return v * S;
}

/** Closed SVG path for all footprint loops (even-odd fills islands and holes). */
export function footprintPath(loops: number[][][]): string {
  return loops
    .map((loop) => {
      if (!loop.length) return '';
      const pts = loop.map(([u, v]) => `${(u * S).toFixed(1)} ${(v * S).toFixed(1)}`);
      return `M${pts.join('L')}Z`;
    })
    .join(' ');
}

export interface MapSchematicProps {
  mapName: string;
  geo?: GeometryMap | null;
  meta?: MapMeta | null;
  detail?: 'full' | 'mini';
  className?: string;
  children?: ReactNode;
  interactive?: boolean;
  ariaLabel?: string;
  /** Optional raster heat layer (data URL) drawn between the footprint and the anchors. */
  heat?: { href: string; opacity?: number } | null;
}

/**
 * Our own schematic map: a data-derived occupancy footprint (all casts, plants
 * and round-start positions) with calibrated site and spawn anchors. No Riot
 * minimap artwork is used.
 */
export function MapSchematic({
  mapName,
  geo,
  meta,
  detail = 'full',
  className = '',
  children,
  interactive = false,
  ariaLabel,
  heat = null,
}: MapSchematicProps) {
  const loops = geo?.footprint ?? [];
  const path = footprintPath(loops);
  const sites = geo?.sites ?? Object.fromEntries(
    Object.entries(meta?.sites ?? {}).map(([k, v]) => [k, v.uv]),
  );
  const spawns = geo?.spawns ?? Object.fromEntries(
    Object.entries(meta?.spawns ?? {}).map(([k, v]) => [k, v.uv]),
  );
  const siteEntries = Object.entries(sites) as [string, [number, number]][];
  const spawnEntries = Object.entries(spawns) as [string, [number, number]][];

  return (
    <div
      className={`map-frame map-frame--${detail}${interactive ? ' map-frame--interactive' : ''} ${className}`}
      data-map={mapName}
    >
      <svg
        viewBox={`0 0 ${S} ${S}`}
        className={`map-svg map-svg--${detail}`}
        preserveAspectRatio="xMidYMid meet"
        role="img"
        aria-label={ariaLabel ?? `Schematic map of ${mapName}`}
      >
        {detail === 'full' && (
          <g className="map-cross" aria-hidden="true">
            <line x1={0} y1={S / 2} x2={S} y2={S / 2} />
            <line x1={S / 2} y1={0} x2={S / 2} y2={S} />
            <circle cx={S / 2} cy={S / 2} r={330} />
            <circle cx={S / 2} cy={S / 2} r={470} />
          </g>
        )}

        {path && (
          <g className="map-foot">
            <path d={path} className="map-foot-fill" fillRule="evenodd" />
            <path d={path} className="map-foot-glow" fillRule="evenodd" />
            <path d={path} className="map-foot-line" fillRule="evenodd" />
          </g>
        )}

        {heat && heat.href && (
          <image
            href={heat.href}
            x={0}
            y={0}
            width={S}
            height={S}
            preserveAspectRatio="none"
            className="map-heat"
            style={{ opacity: heat.opacity ?? 0.9 }}
          />
        )}

        <g className="map-spawns">
          {spawnEntries.map(([side, [u, v]]) => {
            const ang = Math.atan2(0.5 - v, 0.5 - u);
            const x = u * S;
            const y = v * S;
            const deg = (ang * 180) / Math.PI;
            return (
              <g key={side} transform={`translate(${x.toFixed(1)} ${y.toFixed(1)})`} className={`map-spawn map-spawn--${side}`}>
                <g transform={`rotate(${deg.toFixed(1)})`}>
                  <path d="M 16 0 L -9 -11 L -4 0 L -9 11 Z" />
                </g>
                {detail === 'full' && (
                  <text x={0} y={36} textAnchor="middle" className="map-spawn-lbl">
                    {side === 'defender' ? 'DEF SPAWN' : 'ATK SPAWN'}
                  </text>
                )}
              </g>
            );
          })}
        </g>

        <g className="map-sites">
          {siteEntries.map(([site, [u, v]]) => (
            <g key={site} transform={`translate(${(u * S).toFixed(1)} ${(v * S).toFixed(1)})`} className="map-site">
              <rect x={-23} y={-23} width={46} height={46} transform="rotate(45)" className="map-site-ring" />
              <text textAnchor="middle" dominantBaseline="central" className="map-site-letter">
                {site}
              </text>
            </g>
          ))}
        </g>

        {children}
      </svg>
    </div>
  );
}

/** Small label with a dark backdrop used inside map overlays. */
export function MapTag({
  x,
  y,
  children,
  anchor = 'start',
  tone = 'default',
  className = '',
}: {
  x: number;
  y: number;
  children: ReactNode;
  anchor?: 'start' | 'middle' | 'end';
  tone?: 'default' | 'amber' | 'blue' | 'red';
  className?: string;
}) {
  return (
    <text x={x} y={y} textAnchor={anchor} className={`map-tag map-tag--${tone} ${className}`}>
      {children}
    </text>
  );
}
