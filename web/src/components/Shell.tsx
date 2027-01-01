import type { ReactNode } from 'react';
import { paths } from '../lib/router';

export function BrandMark({ size = 26 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden="true" className="brand-mark">
      <path d="M4 26 L13 6 L17 14 L11 26 Z" fill="var(--blue)" />
      <path d="M15 26 L24 6 L28 14 L22 26 Z" fill="currentColor" opacity="0.92" />
      <rect x="4" y="28" width="24" height="2" fill="var(--amber)" />
    </svg>
  );
}

export function TopBar({ routeName }: { routeName: string }) {
  return (
    <header className="topbar">
      <div className="topbar-inner wrap">
        <a className="brand" href={paths.landing()} aria-label="GHOSTLINE home">
          <BrandMark />
          <span className="brand-text">
            <span className="brand-name">GHOSTLINE</span>
            <span className="brand-sub">Play their setup before they do.</span>
          </span>
        </a>
        <nav className="topnav" aria-label="Primary">
          <a
            className={`topnav-link${routeName === 'landing' || routeName === 'playbook' || routeName === 'ghost' || routeName === 'counter' || routeName === 'card' ? ' is-active' : ''}`}
            href={paths.landing()}
          >
            Opponents
          </a>
          <a
            className={`topnav-link${routeName === 'selfscout' ? ' is-active' : ''}`}
            href={paths.selfscout()}
          >
            Self-Scout Mirror
          </a>
        </nav>
        <div className="topbar-readout" aria-hidden="true">
          <span>GRID · VCT AMERICAS 2025</span>
          <span className="dot">+</span>
          <span>GC NA 2026</span>
        </div>
      </div>
    </header>
  );
}

export function Footer() {
  return (
    <footer className="footer">
      <div className="footer-inner wrap">
        <div className="footer-col">
          <div className="footer-brand">GHOSTLINE</div>
          <p>
            Opponent defensive-playbook reconstruction and counter-strat compiler for VALORANT
            coaches. Match data from the official GRID starter repository — aggregates and a
            bounded demo excerpt only, no raw feed is bundled.
          </p>
        </div>
        <div className="footer-col footer-meta">
          <div>Cloud9 × JetBrains · Sky&apos;s The Limit 2026 · Category 1 (VAL/GC Tactical Scouting)</div>
          <div>VALORANT is a trademark of Riot Games, Inc. Not endorsed by Riot Games.</div>
          <div>Built with JetBrains Junie CLI · graphs are our own, derived from the data.</div>
        </div>
      </div>
    </footer>
  );
}

export function Crumb({ items }: { items: { label: string; href?: string }[] }) {
  return (
    <nav className="crumb" aria-label="Breadcrumb">
      {items.map((it, i) => (
        <span key={`${it.label}-${i}`} className="crumb-item">
          {i > 0 && <span className="crumb-sep">/</span>}
          {it.href ? (
            <a href={it.href}>{it.label}</a>
          ) : (
            <span className="crumb-cur">{it.label}</span>
          )}
        </span>
      ))}
    </nav>
  );
}

export function LoadingPanel({ label = 'Loading pack data…' }: { label?: string }) {
  return (
    <div className="state-panel" role="status" aria-live="polite">
      <div className="state-spinner" aria-hidden="true" />
      <div className="state-title">{label}</div>
      <div className="state-sub">Reading aggregate packs from /packs</div>
    </div>
  );
}

export function ErrorPanel({
  title = 'Could not load the pack data',
  message,
  onRetry,
}: {
  title?: string;
  message?: string | null;
  onRetry?: () => void;
}) {
  return (
    <div className="state-panel state-panel--error" role="alert">
      <div className="state-kicker">DATA LINK LOST</div>
      <div className="state-title">{title}</div>
      {message && <div className="state-sub mono">{message}</div>}
      {onRetry && (
        <button type="button" className="btn btn--ghost" onClick={onRetry}>
          Retry
        </button>
      )}
    </div>
  );
}

export function MissingPanel({
  title,
  body,
  children,
}: {
  title: string;
  body: string;
  children?: ReactNode;
}) {
  return (
    <div className="state-panel state-panel--missing">
      <div className="state-kicker">NO CARD FOR THIS ROUTE</div>
      <div className="state-title">{title}</div>
      <div className="state-sub">{body}</div>
      <div className="state-actions">
        {children ?? (
          <a className="btn btn--primary" href={paths.landing()}>
            Back to team selector
          </a>
        )}
      </div>
    </div>
  );
}

export function SectionHead({
  index,
  kicker,
  title,
  aside,
}: {
  index: string;
  kicker?: string;
  title: string;
  aside?: ReactNode;
}) {
  return (
    <div className="sec-head">
      <div className="sec-head-main">
        <div className="eyebrow">
          <span className="eyebrow-idx">{index}</span>
          {kicker && <span>{kicker}</span>}
        </div>
        <h2 className="sec-title">{title}</h2>
      </div>
      {aside && <div className="sec-head-aside">{aside}</div>}
    </div>
  );
}
