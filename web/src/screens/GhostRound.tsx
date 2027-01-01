import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { findTeam, loadCard, loadGeometry, loadGhost, loadIndex, useAsync } from '../lib/data';
import type { CastRow, GhostPack } from '../lib/types';
import { ci95, fmtClock, pct, precisionMeta } from '../lib/format';
import { Crumb, LoadingPanel, MissingPanel } from '../components/Shell';
import { MapSchematic, S } from '../components/MapSchematic';
import { VerdictPill } from '../components/Bits';
import { paths } from '../lib/router';
import { abilityName, agentName } from '../lib/abilities';

const WINDOW_S = 25;

const LEGEND: { cls: string; glyph: string; label: string }[] = [
  { cls: 'lg-shape lg-placed', glyph: '', label: 'placed utility' },
  { cls: 'lg-shape lg-thrown', glyph: '', label: 'thrown utility (launch point)' },
  { cls: 'lg-arrow', glyph: '→', label: 'facing / launch vector' },
  { cls: 'lg-def', glyph: '', label: 'defender round-start' },
  { cls: 'lg-atk', glyph: '', label: 'attacker round-start' },
  { cls: 'lg-site', glyph: '◇', label: 'site anchor' },
  { cls: 'lg-plant', glyph: '⚑', label: 'plant (later in round)' },
];

function PrecisionBadge({ precision }: { precision: string | null | undefined }) {
  const m = precisionMeta(precision);
  return (
    <div className={`prec-badge prec-badge--${m.tone}`} title={m.blurb}>
      <span className="prec-badge-hz">{m.hz}</span>
      <span className="prec-badge-text">
        <strong>{m.label}</strong>
        <span>{m.hz === '5 Hz' ? '0.2 s samples · weight 1.0' : m.hz === '1 Hz' ? '1 s interpolated · weight 0.5' : 'precision unknown'}</span>
      </span>
    </div>
  );
}

function Arrow({ x, y, dx, dy, len }: { x: number; y: number; dx: number; dy: number; len: number }) {
  const n = Math.hypot(dx, dy);
  if (n < 1e-6) return null;
  const ux = dx / n;
  const uy = dy / n;
  const ex = x + ux * len;
  const ey = y + uy * len;
  const px = -uy;
  const py = ux;
  const head = 20;
  const tipX = ex + ux * head;
  const tipY = ey + uy * head;
  const b1x = ex + px * 9;
  const b1y = ey + py * 9;
  const b2x = ex - px * 9;
  const b2y = ey - py * 9;
  return (
    <g className="aim-arrow">
      <line x1={x} y1={y} x2={ex} y2={ey} />
      <polygon points={`${tipX.toFixed(1)},${tipY.toFixed(1)} ${b1x.toFixed(1)},${b1y.toFixed(1)} ${b2x.toFixed(1)},${b2y.toFixed(1)}`} />
    </g>
  );
}

function CastMarker({
  cast,
  index,
  active,
  age,
  selected,
  onSelect,
  label,
  flip,
  stagger,
}: {
  cast: CastRow;
  index: number;
  active: boolean;
  age: number;
  selected: boolean;
  onSelect: () => void;
  label: string;
  flip: boolean;
  stagger: number;
}) {
  const [t, agent, player, , kind, u, v, aimU, aimV, precision, quality] = cast;
  if (!active) return null;
  const x = u * S;
  const y = v * S;
  const placed = kind === 'placed';
  const fresh = age >= 0 && age < 0.8;
  const lx = flip ? x - 34 : x + 34;
  const ly = y + stagger;
  const anchor = flip ? 'end' : 'start';
  return (
    <g className={`cast${selected ? ' is-selected' : ''}${fresh ? ' is-fresh' : ''}`} onClick={onSelect}>
      {fresh && (
        <circle
          cx={x}
          cy={y}
          r={22 + age * 120}
          className="cast-pulse"
          style={{ opacity: Math.max(0, 0.75 - age * 0.9) }}
        />
      )}
      {selected && <circle cx={x} cy={y} r={46} className="cast-sel-ring" />}
      <Arrow x={x} y={y} dx={aimU} dy={aimV} len={78} />
      <g transform={`translate(${x.toFixed(1)} ${y.toFixed(1)})`}>
        {placed ? (
          <rect x={-17} y={-17} width={34} height={34} transform="rotate(45)" className="cast-shape" />
        ) : (
          <circle r={21} className="cast-shape cast-shape--thrown" />
        )}
        <text textAnchor="middle" dominantBaseline="central" className="cast-num">
          {index + 1}
        </text>
      </g>
      <text x={lx} y={ly} textAnchor={anchor} className="cast-label">
        {label}
        <tspan className="cast-label-t" dx={8}>
          {t.toFixed(2)}s
        </tspan>
      </text>
      <title>
        {`${label} · ${agentName(agent)} (${player}) · ${kind} · cast at ${t.toFixed(2)}s · tracking ${precisionMeta(precision).hz}${quality !== 'ok' ? ` · quality ${quality}` : ''}`}
      </title>
    </g>
  );
}

export function GhostRound({ slug, map, setup: setupParam }: { slug: string; map: string; setup: string }) {
  const indexState = useAsync(loadIndex, []);
  const geoState = useAsync(loadGeometry, []);
  const cardState = useAsync(() => loadCard(slug, map), [slug, map]);
  const cardForGhost = cardState.data;
  const ghostState = useAsync(() => {
    // wait for the card; cards without a named setup have no ghost excerpt
    if (!cardForGhost || cardForGhost.top_setups.length === 0) return null;
    return loadGhost(slug, map).catch(() => null);
  }, [slug, map, cardForGhost]);

  const card = cardForGhost;
  const ghost: GhostPack | null = ghostState.data ?? null;
  const index = indexState.data;
  const geo = geoState.data;
  const team = index ? findTeam(index, slug) : undefined;

  const setupName = setupParam;
  const cardSetup = card?.top_setups.find((s) => s.name === setupName) ?? card?.top_setups[0] ?? null;
  const ghostSetup = ghost?.setups.find((s) => s.name === (cardSetup?.name ?? setupName)) ?? ghost?.setups[0] ?? null;

  const [roundIdx, setRoundIdx] = useState(0);
  const [t, setT] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState<1 | 0.5 | 2>(1);
  const [selectedCast, setSelectedCast] = useState<number | null>(null);
  const scrubRef = useRef<HTMLDivElement | null>(null);

  const windowS = ghost?.window_s ?? WINDOW_S;
  const round = ghostSetup?.rounds[roundIdx] ?? null;

  useEffect(() => {
    setRoundIdx(0);
    setT(0);
    setPlaying(false);
    setSelectedCast(null);
  }, [slug, map, setupName]);

  useEffect(() => {
    setT(0);
    setPlaying(false);
    setSelectedCast(null);
  }, [roundIdx]);

  // animation loop
  useEffect(() => {
    if (!playing) return;
    let raf = 0;
    let last = performance.now();
    const step = (now: number) => {
      const dt = Math.min(0.1, (now - last) / 1000);
      last = now;
      setT((prev) => Math.min(windowS, prev + dt * speed));
      raf = requestAnimationFrame(step);
    };
    raf = requestAnimationFrame(step);
    return () => cancelAnimationFrame(raf);
  }, [playing, speed, windowS]);

  useEffect(() => {
    if (playing && t >= windowS - 1e-6) setPlaying(false);
  }, [playing, t, windowS]);

  const seek = useCallback((value: number) => {
    setT(Math.max(0, Math.min(windowS, value)));
  }, [windowS]);

  const togglePlay = useCallback(() => {
    setPlaying((p) => {
      if (!p && t >= windowS - 1e-6) setT(0);
      return !p;
    });
  }, [t, windowS]);

  const replay = useCallback(() => {
    setT(0);
    setSelectedCast(null);
    setPlaying(true);
  }, []);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null;
      if (target && (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA')) return;
      if (e.code === 'Space') {
        e.preventDefault();
        togglePlay();
      } else if (e.key === 'ArrowLeft') {
        setPlaying(false);
        setT((v) => Math.max(0, v - 0.5));
      } else if (e.key === 'ArrowRight') {
        setPlaying(false);
        setT((v) => Math.min(windowS, v + 0.5));
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [togglePlay, windowS]);

  const posFromEvent = (clientX: number) => {
    const el = scrubRef.current;
    if (!el) return 0;
    const rect = el.getBoundingClientRect();
    const ratio = Math.max(0, Math.min(1, (clientX - rect.left) / rect.width));
    return ratio * windowS;
  };

  const onScrubDown = (e: React.PointerEvent<HTMLDivElement>) => {
    e.currentTarget.setPointerCapture(e.pointerId);
    setPlaying(false);
    seek(posFromEvent(e.clientX));
  };
  const onScrubMove = (e: React.PointerEvent<HTMLDivElement>) => {
    if (e.buttons === 1 && e.currentTarget.hasPointerCapture(e.pointerId)) {
      seek(posFromEvent(e.clientX));
    }
  };

  const casts = round?.casts ?? [];
  const activeCount = useMemo(() => casts.filter((c) => c[0] <= t + 1e-9).length, [casts, t]);

  if (cardState.loading && !card) return <LoadingPanel label="Loading Ghost Round…" />;
  if (cardState.error || !card) {
    return (
      <MissingPanel
        title="No Scout Card at this route"
        body={`Ghost Round data belongs to a Scout Card. Nothing found for “${slug} / ${map}”.`}
      />
    );
  }

  const setupList = card.top_setups;
  if (!cardSetup) {
    return (
      <MissingPanel
        title="This card has no named setup"
        body={`${card.team.name} on ${card.map_display} has no named setup cluster to replay. Try the counter-strat instead.`}
      >
        <a className="btn btn--primary" href={paths.counter(slug, map)}>
          Compile counter-strat <span aria-hidden="true">→</span>
        </a>
      </MissingPanel>
    );
  }

  const conf = cardSetup.confidence;

  return (
    <div className="page ghost-page">
      <div className="wrap">
        <Crumb
          items={[
            { label: 'Opponents', href: paths.landing() },
            { label: team?.name ?? card.team.name, href: paths.playbook(slug, map) },
            { label: `${card.map_display} · Playbook`, href: paths.playbook(slug, map) },
            { label: `Ghost Round · ${cardSetup.name}` },
          ]}
        />

        <header className="ghost-head">
          <div className="ghost-head-main">
            <div className="eyebrow">
              <span className="eyebrow-idx">GHOST ROUND</span>
              <span>{card.team.name} · {card.map_display} · first {windowS.toFixed(0)} s after freeze time ends</span>
            </div>
            <h1 className="page-title">
              {cardSetup.name} <span className="title-sep">—</span>{' '}
              <span className="title-map">{cardSetup.label}</span>
            </h1>
            <div className="ghost-head-meta">
              <VerdictPill verdict={conf.verdict} />
              <span className="mono">
                {cardSetup.n}/{card.scope.rounds_with_setup} setup rounds · {pct(cardSetup.frequency, 1)} · 95% CI {ci95(conf.wilson95)} · {cardSetup.series_spread} series
              </span>
            </div>
          </div>
          <div className="ghost-head-actions">
            <div className="setup-switch" role="group" aria-label="Switch setup">
              {setupList.map((s) => (
                <a
                  key={s.name}
                  href={paths.ghost(slug, map, s.name)}
                  className={`setup-switch-item${s.name === cardSetup.name ? ' is-active' : ''}`}
                  title={`${s.name} — ${s.label}`}
                >
                  {s.name.replace('Setup ', '')}
                </a>
              ))}
            </div>
            <a className="btn btn--ghost btn--sm" href={paths.playbook(slug, map)}>
              ← Playbook
            </a>
          </div>
        </header>

        <div className="ghost-grid">
          <div className="ghost-main">
            <section className="stage" aria-label="Ghost round viewer">
              <div className="stage-head">
                <div className="round-pills">
                  <span className="mono stage-k">ROUND</span>
                  {ghostSetup ? (
                    ghostSetup.rounds.map((r, i) => (
                      <button
                        key={`${r.series_id}-${r.game_number}-${r.round}`}
                        type="button"
                        className={`round-pill${i === roundIdx ? ' is-active' : ''}`}
                        onClick={() => setRoundIdx(i)}
                      >
                        <span className="round-pill-r">G{r.game_number} · R{r.round}</span>
                        <span className="round-pill-m mono">
                          {r.medoid ? 'MEDOID' : `SIM ${(r.similarity ?? 0).toFixed(2)}`}
                        </span>
                      </button>
                    ))
                  ) : (
                    <span className="mono stage-note">No excerpt bundled for this setup</span>
                  )}
                  {ghostSetup && ghostSetup.evidence_n > ghostSetup.sampled_n && (
                    <span className="mono stage-note">
                      {ghostSetup.sampled_n} sampled of {ghostSetup.evidence_n} evidence rounds
                    </span>
                  )}
                </div>
                {round && <PrecisionBadge precision={round.precision} />}
              </div>

              <div className="stage-map">
                <MapSchematic
                  mapName={map}
                  geo={geo?.maps[map] ?? null}
                  meta={index?.maps[map]}
                  detail="full"
                  ariaLabel={`Schematic map of ${card.map_display} with the ${cardSetup.name} ghost round`}
                >
                  {round && (
                    <g className="ghost-overlay">
                      {/* round-start standing pips */}
                      <g className="standing-layer">
                        {round.standing.map((p, i) => {
                          const [side, agent, player, u, v] = p;
                          return (
                            <g key={`${side}-${agent}-${player}-${i}`} transform={`translate(${(u * S).toFixed(1)} ${(v * S).toFixed(1)})`} className={`stand stand--${side}`}>
                              {side === 'd' ? <circle r={15} className="stand-shape" /> : <circle r={12} className="stand-shape stand-shape--atk" />}
                              <title>{`${player} · ${agentName(agent)} · ${side === 'd' ? 'defender' : 'attacker'} · round-start position`}</title>
                            </g>
                          );
                        })}
                      </g>

                      {/* plant marker (happens later in the round — context only) */}
                      {round.plant && (() => {
                        const plantText = `PLANT${round.plant[2] ? ` · SITE ${round.plant[2]}` : ''} (LATER)`;
                        const anchor = round.plant[0] > 0.58 ? 'end' : round.plant[0] < 0.24 ? 'start' : 'middle';
                        const lx = anchor === 'end' ? 34 : anchor === 'start' ? -34 : 0;
                        return (
                          <g transform={`translate(${(round.plant[0] * S).toFixed(1)} ${(round.plant[1] * S).toFixed(1)})`} className="plant-marker">
                            <circle r={30} className="plant-ring" />
                            <path d="M 0 -24 L 9 -10 L 0 -13 L -9 -10 Z" className="plant-flag" />
                            <text x={lx} y={anchor === 'middle' ? 58 : -34} textAnchor={anchor} className="plant-lbl">
                              {plantText}
                            </text>
                          </g>
                        );
                      })()}

                      {/* cast markers */}
                      {casts.map((c, i) => {
                        const age = t - c[0];
                        const flip = c[5] > 0.56;
                        return (
                          <CastMarker
                            key={`${i}-${c[0]}`}
                            cast={c}
                            index={i}
                            active={age >= -1e-9}
                            age={age}
                            selected={selectedCast === i}
                            onSelect={() => setSelectedCast(selectedCast === i ? null : i)}
                            label={abilityName(c[3], ghost?.ability_labels)}
                            flip={flip}
                            stagger={(i % 2 === 0 ? -1 : 1) * 22}
                          />
                        );
                      })}
                    </g>
                  )}
                </MapSchematic>

                <div className="stage-hud stage-hud--tl mono">
                  <span>{card.map_display.toUpperCase()}</span>
                  <span className="stage-hud-sep">/</span>
                  <span>{round ? `G${round.game_number} R${round.round}` : '—'}</span>
                </div>
                <div className="stage-hud stage-hud--tr mono">
                  {round ? (round.medoid ? 'MEDOID ROUND' : `MATCH SIM ${(round.similarity ?? 0).toFixed(2)}`) : ''}
                </div>
                <div className="stage-hud stage-hud--bl">
                  <span className="stage-clock mono">T+ {fmtClock(t)}s</span>
                  <span className="stage-clock-sub mono">/ {windowS.toFixed(0)}.0 s window</span>
                </div>
                <div className="stage-legend" aria-hidden="true">
                  <div className="stage-legend-k mono">LEGEND</div>
                  {LEGEND.map((l) => (
                    <div className="legend-item" key={l.label}>
                      {l.glyph ? <span className={`lg ${l.cls}`}>{l.glyph}</span> : <span className={`lg ${l.cls}`} />}
                      <span>{l.label}</span>
                    </div>
                  ))}
                </div>
                {!round && (
                  <div className="stage-empty">
                    <div className="state-kicker">NO EXCERPT</div>
                    <p>
                      The Ghost Round excerpt for this setup is not bundled. Re-run
                      <span className="mono"> python -m pipeline.ghost_samples</span> to rebuild it.
                    </p>
                  </div>
                )}
              </div>

              <div className="transport">
                <div className="transport-row">
                  <button type="button" className="play-btn" onClick={togglePlay} aria-label={playing ? 'Pause' : 'Play'}>
                    {playing ? (
                      <svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">
                        <rect x="5" y="4" width="5" height="16" fill="currentColor" />
                        <rect x="14" y="4" width="5" height="16" fill="currentColor" />
                      </svg>
                    ) : (
                      <svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">
                        <path d="M6 3 L21 12 L6 21 Z" fill="currentColor" />
                      </svg>
                    )}
                    <span>{playing ? 'PAUSE' : 'PLAY'}</span>
                  </button>
                  <button type="button" className="btn btn--ghost btn--sm" onClick={replay}>
                    ↺ Replay
                  </button>
                  <div className="seg seg--speed" role="group" aria-label="Playback speed">
                    {([0.5, 1, 2] as const).map((s) => (
                      <button
                        key={s}
                        type="button"
                        className={`seg-item${speed === s ? ' is-active' : ''}`}
                        onClick={() => setSpeed(s)}
                      >
                        {s}×
                      </button>
                    ))}
                  </div>
                  <div className="transport-readout mono">
                    <span className="transport-readout-v">{activeCount}/{casts.length}</span>
                    <span>casts played</span>
                  </div>
                </div>

                <div
                  className="scrub"
                  ref={scrubRef}
                  role="slider"
                  tabIndex={0}
                  aria-label="Round timeline, seconds after freeze time ends"
                  aria-valuemin={0}
                  aria-valuemax={windowS}
                  aria-valuenow={Number(t.toFixed(2))}
                  onPointerDown={onScrubDown}
                  onPointerMove={onScrubMove}
                  onKeyDown={(e) => {
                    if (e.key === 'ArrowLeft') {
                      e.preventDefault();
                      setPlaying(false);
                      seek(t - 0.5);
                    } else if (e.key === 'ArrowRight') {
                      e.preventDefault();
                      setPlaying(false);
                      seek(t + 0.5);
                    }
                  }}
                >
                  <div className="scrub-track">
                    <div className="scrub-fill" style={{ width: `${(t / windowS) * 100}%` }} />
                  </div>
                  {[0, 5, 10, 15, 20, 25].map((sec) => (
                    <div key={sec} className="scrub-tick" style={{ left: `${(sec / windowS) * 100}%` }}>
                      <span className="mono">{sec}s</span>
                    </div>
                  ))}
                  {casts.map((c, i) => (
                    <button
                      key={`${i}-${c[0]}`}
                      type="button"
                      className={`scrub-pin${c[0] <= t + 1e-9 ? ' is-past' : ''}${selectedCast === i ? ' is-selected' : ''}`}
                      style={{ left: `${(c[0] / windowS) * 100}%` }}
                      title={`${abilityName(c[3], ghost?.ability_labels)} · ${c[0].toFixed(2)}s`}
                      onClick={(e) => {
                        e.stopPropagation();
                        setPlaying(false);
                        seek(Math.max(0, c[0] - 0.05));
                        setSelectedCast(i);
                      }}
                    >
                      <span>{i + 1}</span>
                    </button>
                  ))}
                  <div className="scrub-thumb" style={{ left: `${(t / windowS) * 100}%` }} />
                </div>
                <div className="transport-hint mono">SPACE play/pause · ← → step 0.5 s · click a pin to jump to that cast</div>
              </div>
            </section>

            <div className="ghost-legend panel">
              {LEGEND.map((l) => (
                <div className="legend-item" key={l.label}>
                  {l.glyph ? <span className={`lg ${l.cls}`}>{l.glyph}</span> : <span className={`lg ${l.cls}`} />}
                  {l.label}
                </div>
              ))}
            </div>
          </div>

          <aside className="ghost-rail">
            {round && (
              <section className="rail-card">
                <div className="rail-card-k">ROUND</div>
                <dl className="facts">
                  <div><dt>Event</dt><dd>{round.event?.replace('VCT Americas - ', 'VCT ').replace('Game Changers NA - ', 'GC ')}</dd></div>
                  <div><dt>Date</dt><dd className="mono">{round.date}</dd></div>
                  <div><dt>Series · game · round</dt><dd className="mono">{round.series_id} · G{round.game_number} · R{round.round}</dd></div>
                  <div><dt>Patch</dt><dd className="mono">{round.patch}</dd></div>
                  <div><dt>Round result</dt><dd className={round.defender_won ? 'td-def' : 'td-atk'}>{round.defender_won ? 'Defence won' : 'Attack won'}</dd></div>
                  <div><dt>Plant</dt><dd>{round.plant ? `site ${round.plant[2] ?? '—'} (after setup window)` : 'no plant'}</dd></div>
                  <div><dt>Sample role</dt><dd>{round.medoid ? 'medoid — most typical round of the cluster' : `similarity ${(round.similarity ?? 0).toFixed(2)} to the medoid`}</dd></div>
                </dl>
              </section>
            )}

            <section className="rail-card">
              <div className="rail-card-k">
                CAST LOG <span className="rail-card-k-n mono">{casts.length} in {windowS.toFixed(0)} s</span>
              </div>
              {casts.length === 0 && <p className="side-note">No defensive setup cast in the window for this round.</p>}
              <ol className="castlog">
                {casts.map((c, i) => {
                  const [, agent, player, ability, kind, , , , , precision, quality] = c;
                  const active = c[0] <= t + 1e-9;
                  return (
                    <li key={`${i}-${c[0]}`}>
                      <button
                        type="button"
                        className={`castlog-row${active ? ' is-past' : ''}${selectedCast === i ? ' is-selected' : ''}`}
                        onClick={() => {
                          setPlaying(false);
                          seek(Math.max(0, c[0] - 0.05));
                          setSelectedCast(i);
                        }}
                      >
                        <span className="castlog-n">{i + 1}</span>
                        <span className="castlog-time mono">{c[0].toFixed(2)}s</span>
                        <span className="castlog-main">
                          <span className="castlog-ability">{abilityName(ability, ghost?.ability_labels)}</span>
                          <span className="castlog-sub">
                            {agentName(agent)} · {player} · {kind}
                            {quality !== 'ok' ? ` · ⚠ ${quality}` : ''}
                          </span>
                        </span>
                        <span className={`castlog-prec mono castlog-prec--${precisionMeta(precision).tone}`}>{precisionMeta(precision).hz}</span>
                      </button>
                    </li>
                  );
                })}
              </ol>
            </section>

            {round && (
              <section className="rail-card">
                <div className="rail-card-k">
                  ROUND-START STANDING <span className="rail-card-k-n mono">{round.standing.length} players</span>
                </div>
                <div className="stand-cols">
                  <div>
                    <div className="stand-col-k stand-col-k--d">DEF</div>
                    <ul>
                      {round.standing.filter((p) => p[0] === 'd').map((p) => (
                        <li key={`${p[2]}-${p[1]}`}><span className="stand-agent">{agentName(p[1])}</span> <span className="stand-player">{p[2]}</span></li>
                      ))}
                    </ul>
                  </div>
                  <div>
                    <div className="stand-col-k stand-col-k--a">ATK</div>
                    <ul>
                      {round.standing.filter((p) => p[0] === 'a').map((p) => (
                        <li key={`${p[2]}-${p[1]}`}><span className="stand-agent">{agentName(p[1])}</span> <span className="stand-player">{p[2]}</span></li>
                      ))}
                    </ul>
                  </div>
                </div>
              </section>
            )}

            <section className="rail-card rail-card--note">
              <div className="rail-card-k">WHAT THIS RECONSTRUCTION IS</div>
              <p>
                Each marker is the caster&apos;s position at the moment the ability was used (GRID ability
                supplement, interpolated to the cast). Thrown utility lands further along the arrow — the feed
                has no landing point, so the arrow is facing / launch direction only. Round-start standing is
                the freeze-time full state; the feed carries no movement trace.
              </p>
            </section>

            <a className="btn btn--primary btn--block" href={paths.counter(slug, map)}>
              Compile counter-strat <span aria-hidden="true">→</span>
            </a>
          </aside>
        </div>
      </div>
    </div>
  );
}
