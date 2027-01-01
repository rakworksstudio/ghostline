import { useMemo } from 'react';
import { findTeam, loadCard, loadGeometry, loadIndex, useAsync } from '../lib/data';
import { ci95, pct, precisionMixText, tierMeta } from '../lib/format';
import { Crumb, LoadingPanel, MissingPanel } from '../components/Shell';
import { MapSchematic, S } from '../components/MapSchematic';
import { heatDataUrl } from '../lib/heat';
import { abilityName, agentName } from '../lib/abilities';
import { paths } from '../lib/router';

export function ScoutCardPrint({ slug, map }: { slug: string; map: string }) {
  const indexState = useAsync(loadIndex, []);
  const geoState = useAsync(loadGeometry, []);
  const cardState = useAsync(() => loadCard(slug, map), [slug, map]);

  const card = cardState.data;
  const heatHref = useMemo(() => {
    if (!card) return '';
    return heatDataUrl(card.gap_map.gap, card.gap_map.grid_n, 'gap');
  }, [card]);

  if (cardState.loading && !card) return <LoadingPanel label="Loading Scout Card…" />;
  if (cardState.error || !card) {
    return (
      <MissingPanel
        title="No Scout Card at this route"
        body={`Nothing to print for “${slug} / ${map}”. ${cardState.error ?? ''}`}
      />
    );
  }

  const index = indexState.data;
  const geo = geoState.data;
  const team = index ? findTeam(index, slug) : undefined;
  const mapMeta = index?.maps[map];
  const rec = card.site_exposure.find((s) => s.site === card.recommended_site) ?? null;
  const lanes = card.gap_map.gap_lanes.slice(0, 3);
  const spots = card.clear_spots.slice(0, 5);
  const claims = card.claims.slice(0, 5);

  return (
    <div className="card-page">
      <div className="wrap card-toolbar">
        <Crumb
          items={[
            { label: 'Opponents', href: paths.landing() },
            { label: team?.name ?? card.team.name, href: paths.playbook(slug, map) },
            { label: `${card.map_display} · Counter`, href: paths.counter(slug, map) },
            { label: 'Scout Card' },
          ]}
        />
        <div className="card-toolbar-actions">
          <span className="mono card-toolbar-note">A4 · 1 page · print at 100% scale</span>
          <a className="btn btn--ghost btn--sm" href={paths.counter(slug, map)}>
            ← Back to counter
          </a>
          <button type="button" className="btn btn--primary btn--sm" onClick={() => window.print()}>
            Print / Save PDF <span aria-hidden="true">⤓</span>
          </button>
        </div>
      </div>

      <div className="sheet-wrap">
        <article className="sheet" aria-label="Printable Scout Card">
          <header className="sh-head">
            <div className="sh-brand">
              <svg width="22" height="22" viewBox="0 0 32 32" aria-hidden="true">
                <path d="M4 26 L13 6 L17 14 L11 26 Z" fill="#00AEEF" />
                <path d="M15 26 L24 6 L28 14 L22 26 Z" fill="#0c1622" />
                <rect x="4" y="28" width="24" height="2" fill="#F59E0B" />
              </svg>
              <span className="sh-brand-name">GHOSTLINE</span>
              <span className="sh-brand-sub">SCOUT CARD</span>
            </div>
            <div className="sh-title">
              <span className="sh-team">{card.team.name}</span>
              <span className="sh-sep">·</span>
              <span className="sh-map">{card.map_display}</span>
              {card.self_scout && <span className="sh-tag">SELF-SCOUT MIRROR</span>}
            </div>
            <div className="sh-meta">
              <div>Defence to prep against · {card.scope.rounds_with_setup} setup rounds · {card.scope.series_n} series</div>
              <div>{card.scope.date_range[0]} → {card.scope.date_range[1]} · patches {card.scope.patches.join(', ') || '—'} · tracking {precisionMixText(card.scope.precision_mix)}</div>
            </div>
          </header>

          <p className="sh-headline">{card.headline}</p>

          {rec && (
            <section className="sh-callout">
              <div className="sh-callout-main">
                <div className="sh-k">RECOMMENDED ATTACK</div>
                <div className="sh-callout-site">
                  HIT {rec.site} SITE <span className="sh-callout-tier">{tierMeta(rec.tier).label.toUpperCase()}</span>
                  <span className="sh-callout-score">{rec.exposure_score.toFixed(1)}/100</span>
                </div>
                <div className="sh-callout-reason">{card.recommended_reason}</div>
              </div>
              <div className="sh-callout-sites">
                {card.site_exposure.map((s) => (
                  <div key={s.site} className="sh-site-row">
                    <span className="sh-site-letter">{s.site}</span>
                    <span className="sh-site-bar"><span style={{ width: `${Math.round(s.exposure_score)}%` }} /></span>
                    <span className="sh-site-val">{s.exposure_score.toFixed(0)} {tierMeta(s.tier).label.toLowerCase()}</span>
                  </div>
                ))}
              </div>
            </section>
          )}

          <div className="sh-grid2">
            <section className="sh-block">
              <div className="sh-k">TOP DEFENSIVE SETUPS</div>
              <div className="sh-table-wrap"><table className="sh-table">
                <thead>
                  <tr>
                    <th>Setup</th>
                    <th>Utility</th>
                    <th className="num">Rounds</th>
                    <th className="num">Share</th>
                    <th className="num">95% CI</th>
                    <th className="num">Series</th>
                    <th>Verdict</th>
                  </tr>
                </thead>
                <tbody>
                  {card.top_setups.map((s) => (
                    <tr key={s.name}>
                      <td className="strong">{s.name.replace('Setup ', '')}</td>
                      <td>{s.label}</td>
                      <td className="num mono">{s.n}/{s.confidence.n}</td>
                      <td className="num mono">{pct(s.frequency, 1)}</td>
                      <td className="num mono">{ci95(s.confidence.wilson95)}</td>
                      <td className="num mono">{s.series_spread}</td>
                      <td><span className={`sh-verdict sh-verdict--${s.confidence.verdict}`}>{s.confidence.verdict.replace('_', ' ')}</span></td>
                    </tr>
                  ))}
                  {card.top_setups.length === 0 && (
                    <tr><td colSpan={7}>No named setup passed the 2-round threshold on this map.</td></tr>
                  )}
                </tbody>
              </table></div>
              {card.other_setups.length > 0 && (
                <div className="sh-other">
                  <b>Other named setups:</b>{' '}
                  {card.other_setups.slice(0, 4).map((o) => `${o.name.replace('Setup ', '')} ${o.label} ${pct(o.frequency)} (${o.verdict.replace('_', ' ')})`).join(' · ')}
                </div>
              )}
            </section>

            <section className="sh-block sh-block--map">
              <div className="sh-k">GAP MAP · 32×32 · TOP LANES</div>
              <div className="sh-map-frame">
                <MapSchematic
                  mapName={map}
                  geo={geo?.maps[map] ?? null}
                  meta={mapMeta}
                  detail="full"
                  heat={heatHref ? { href: heatHref, opacity: 0.9 } : null}
                  className="sheet-map"
                >
                  <g>
                    {lanes.map((l) => (
                      <g key={l.rank} transform={`translate(${(l.u * S).toFixed(1)} ${(l.v * S).toFixed(1)})`}>
                        <rect x={-20} y={-20} width={40} height={40} transform="rotate(45)" className="sh-lane-badge" />
                        <text textAnchor="middle" dominantBaseline="central" className="sh-lane-rank">{l.rank}</text>
                      </g>
                    ))}
                  </g>
                </MapSchematic>
              </div>
              <ol className="sh-lanes">
                {lanes.map((l) => (
                  <li key={l.rank}>
                    <b>{l.rank}.</b> {l.label} — gap {Math.round(l.gap * 100)} · coverage {pct(l.coverage, 1)} · {l.rounds_through} rounds through
                  </li>
                ))}
                {lanes.length === 0 && <li>No gap lane passed the threshold on this map.</li>}
              </ol>
              <div className="sh-note">Lanes are straight-line spawn → plant corridor estimates (GRID has no wall geometry).</div>
            </section>
          </div>

          <section className="sh-block">
            <div className="sh-k">CLEAR SPOTS — WHAT BREAKS THE TOP SETUPS</div>
            <div className="sh-table-wrap"><table className="sh-table sh-table--spots">
              <thead>
                <tr>
                  <th>#</th>
                  <th>Utility</th>
                  <th>Purpose</th>
                  <th>vs Setup</th>
                  <th className="num">Evidence</th>
                  <th className="num">Atk win rate</th>
                  <th className="num">Mean t</th>
                </tr>
              </thead>
              <tbody>
                {spots.map((s, i) => (
                  <tr key={i}>
                    <td className="mono">{i + 1}</td>
                    <td><span className="strong">{abilityName(s.ability)}</span> <span className="dim">({agentName(s.character)})</span></td>
                    <td>{s.clears}</td>
                    <td className="mono">{s.against_setup.replace('Setup ', '')}</td>
                    <td className="num mono">{s.n_casts} casts / {s.n_rounds} rounds [n={s.n_rounds}]</td>
                    <td className="num mono">{s.attacker_wins}/{s.n_rounds} ({pct(s.attacker_win_rate)})</td>
                    <td className="num mono">{s.mean_t_s.toFixed(2)}s</td>
                  </tr>
                ))}
                {spots.length === 0 && (
                  <tr><td colSpan={7}>No clear spot passed the ≥2-round threshold on this map.</td></tr>
                )}
              </tbody>
            </table></div>
          </section>

          <section className="sh-cov">
            <div><span className="sh-cov-k">ROUNDS</span><b>{card.scope.rounds_with_setup}</b> with setup / {card.scope.defense_rounds} defence</div>
            <div><span className="sh-cov-k">SERIES</span><b>{card.scope.series_n}</b> · {card.scope.events.length} {card.scope.events.length === 1 ? 'event' : 'events'}</div>
            <div><span className="sh-cov-k">UNCLUSTERED</span><b>{pct(card.unclustered.share_of_setup_rounds)}</b> of setup rounds</div>
            <div><span className="sh-cov-k">TRACKING</span>{precisionMixText(card.scope.precision_mix)}</div>
            <div><span className="sh-cov-k">PATCHES</span>{card.scope.patches.join(', ') || '—'}</div>
          </section>

          <section className="sh-block sh-block--claims">
            <div className="sh-k">EVIDENCE LEDGER — EVERY CLAIM WITH ITS n</div>
            <ul className="sh-claims">
              {claims.map((c, i) => (
                <li key={i}>
                  <span className="sh-claim-n mono">[n={c.n}]</span> {c.claim}
                  {c.verdict ? ` — ${c.verdict.replace('_', ' ')}` : ''}
                </li>
              ))}
            </ul>
          </section>

          <footer className="sh-foot">
            <span>GHOSTLINE · Cloud9 × JetBrains Sky&apos;s The Limit 2026 · Category 1 (VAL/GC Tactical Scouting)</span>
            <span>Data: official GRID starter repo (VCT Americas 2025 + Game Changers NA 2026) · aggregates only · card {card.generated_at}</span>
            <span>Wilson 95% CI · split-half · single-series concentration · 5 Hz = 1.0 / 1 Hz = 0.5 precision weights · patch drift z-test</span>
          </footer>
        </article>
      </div>
    </div>
  );
}
