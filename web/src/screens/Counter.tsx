import { useMemo, useState } from 'react';
import { findTeam, loadCard, loadGeometry, loadIndex, useAsync } from '../lib/data';
import type { GeometryPack, ScoutCard } from '../lib/types';
import { ci95, pct, tierMeta } from '../lib/format';
import { Crumb, LoadingPanel, MissingPanel, SectionHead } from '../components/Shell';
import { MapSchematic, S } from '../components/MapSchematic';
import { ExposureBar, FlagRow, TierPill, VerdictPill } from '../components/Bits';
import { paths } from '../lib/router';
import { HEAT_META, heatDataUrl, type HeatLayer } from '../lib/heat';
import { abilityName, agentName, PURPOSE_META } from '../lib/abilities';

type Layer = HeatLayer | 'spots';

function GapMapPanel({
  card,
  geo,
  mapMeta,
  layer,
  setLayer,
  selectedLane,
  setSelectedLane,
  hoverSpot,
  setHoverSpot,
}: {
  card: ScoutCard;
  geo?: GeometryPack | null;
  mapMeta: Parameters<typeof MapSchematic>[0]['meta'];
  layer: Layer;
  setLayer: (l: Layer) => void;
  selectedLane: number | null;
  setSelectedLane: (rank: number | null) => void;
  hoverSpot: number | null;
  setHoverSpot: (i: number | null) => void;
}) {
  const gm = card.gap_map;
  const lanes = gm.gap_lanes;
  const spots = card.clear_spots;

  const heatHref = useMemo(() => {
    if (layer === 'spots') return '';
    return heatDataUrl(gm[layer], gm.grid_n, layer);
  }, [gm, layer]);

  const attackerSpawn = geo?.maps[card.map]?.spawns?.attacker ?? null;
  const spotsShown = layer === 'spots' ? spots.map((_, i) => i) : hoverSpot !== null ? [hoverSpot] : [];
  const calloutLane = lanes.find((l) => l.rank === selectedLane) ?? lanes[0] ?? null;

  return (
    <div className="gap-map panel">
      <div className="gap-map-head">
        <div className="gap-map-title">
          <span className="mono gap-map-k">32×32 RASTER</span>
          <div className="seg" role="tablist" aria-label="Map layer">
            {(['gap', 'traffic', 'coverage', 'spots'] as Layer[]).map((l) => (
              <button
                key={l}
                type="button"
                role="tab"
                aria-selected={layer === l}
                className={`seg-item${layer === l ? ' is-active' : ''}`}
                onClick={() => setLayer(l)}
              >
                {l === 'spots' ? 'Clear spots' : HEAT_META[l].label}
              </button>
            ))}
          </div>
        </div>
        <p className="gap-map-blurb">
          {layer === 'spots'
            ? 'Attacker utility casts that clear the top setups — position at cast time, ≥2 rounds, clustered within 500 cm.'
            : HEAT_META[layer].blurb}
        </p>
      </div>

      <div className="gap-map-canvas">
        <MapSchematic
          mapName={card.map}
          geo={geo?.maps[card.map] ?? null}
          meta={mapMeta}
          detail="full"
          heat={heatHref ? { href: heatHref, opacity: 0.9 } : null}
          ariaLabel={`${card.team.name} ${card.map_display} gap map`}
        >
          {layer !== 'spots' && (
            <g className="lane-layer">
              {lanes.map((l) => {
                const x = l.u * S;
                const y = l.v * S;
                const active = selectedLane === l.rank;
                return (
                  <g
                    key={l.rank}
                    className={`lane${active ? ' is-active' : ''}`}
                    onMouseEnter={() => setSelectedLane(l.rank)}
                    onClick={() => setSelectedLane(l.rank)}
                  >
                    {attackerSpawn && (
                      <line
                        x1={(attackerSpawn[0] * S).toFixed(1)}
                        y1={(attackerSpawn[1] * S).toFixed(1)}
                        x2={x.toFixed(1)}
                        y2={y.toFixed(1)}
                        className="lane-line"
                      />
                    )}
                    <g transform={`translate(${x.toFixed(1)} ${y.toFixed(1)})`}>
                      <rect x={-19} y={-19} width={38} height={38} transform="rotate(45)" className="lane-badge" />
                      <text textAnchor="middle" dominantBaseline="central" className="lane-rank">
                        {l.rank}
                      </text>
                    </g>
                    <title>{`#${l.rank} ${l.label} — gap ${Math.round(l.gap * 100)}/100, coverage ${pct(l.coverage, 1)}, ${l.rounds_through} planted rounds through the corridor`}</title>
                  </g>
                );
              })}
            </g>
          )}

          <g className="spot-layer">
            {spotsShown.map((i) => {
              const s = spots[i];
              if (!s) return null;
              const x = s.u * S;
              const y = s.v * S;
              const flip = s.u > 0.58;
              return (
                <g
                  key={`${s.ability}-${i}`}
                  transform={`translate(${x.toFixed(1)} ${y.toFixed(1)})`}
                  className={`spot-marker${hoverSpot === i ? ' is-active' : ''}`}
                  onMouseEnter={() => setHoverSpot(i)}
                  onMouseLeave={() => setHoverSpot(null)}
                >
                  <circle r={24} className="spot-ring" />
                  <circle r={10} className="spot-core" />
                  <text x={flip ? -34 : 34} y={-22} textAnchor={flip ? 'end' : 'start'} className="spot-label">
                    {i + 1} · {abilityName(s.ability)} ({agentName(s.character)})
                  </text>
                  <title>{`#${i + 1} ${abilityName(s.ability)} · ${agentName(s.character)} · ${s.n_casts} casts in ${s.n_rounds} rounds vs ${s.against_setup}`}</title>
                </g>
              );
            })}
          </g>
        </MapSchematic>

        {layer !== 'spots' && calloutLane && (
          <div className="lane-callout" role="status" data-lane-callout={calloutLane.rank}>
            <span className="lane-callout-rank mono">{calloutLane.rank}</span>
            <span className="lane-callout-label">{calloutLane.label}</span>
            <span className="lane-callout-gap mono">GAP {Math.round(calloutLane.gap * 100)}</span>
            <span className="lane-callout-meta mono">
              {pct(calloutLane.coverage)} covered · {calloutLane.rounds_through} rounds
            </span>
          </div>
        )}

        {layer !== 'spots' && (
          <div className="heat-legend">
            <span className="mono heat-legend-k">{HEAT_META[layer].label.toUpperCase()}</span>
            <span className="heat-legend-bar heat-legend-bar--gap" data-layer={layer} />
            <span className="mono heat-legend-range">0 → 100</span>
          </div>
        )}
        {layer === 'spots' && spots.length === 0 && (
          <div className="gap-map-empty">
            No clear spot passed the 2-round threshold on this map. The site exposure and gap lanes still apply.
          </div>
        )}
      </div>
    </div>
  );
}

export function Counter({ slug, map }: { slug: string; map: string }) {
  const indexState = useAsync(loadIndex, []);
  const geoState = useAsync(loadGeometry, []);
  const cardState = useAsync(() => loadCard(slug, map), [slug, map]);
  const [layer, setLayer] = useState<Layer>('gap');
  const [hoverSpot, setHoverSpot] = useState<number | null>(null);
  const [selectedLane, setSelectedLane] = useState<number | null>(null);

  if (cardState.loading && !cardState.data) return <LoadingPanel label="Loading Scout Card…" />;
  if (cardState.error || !cardState.data) {
    return (
      <MissingPanel
        title="No Scout Card at this route"
        body={`Counter-strat data comes from a Scout Card. Nothing found for “${slug} / ${map}”. ${cardState.error ?? ''}`}
      />
    );
  }

  const card = cardState.data;
  const index = indexState.data;
  const geo = geoState.data;
  const team = index ? findTeam(index, slug) : undefined;
  const mapMeta = index?.maps[map];

  const lanes = card.gap_map.gap_lanes;
  const activeLane = selectedLane ?? lanes[0]?.rank ?? null;
  const rec = card.site_exposure.find((s) => s.site === card.recommended_site) ?? card.site_exposure[0] ?? null;
  const recMeta = rec ? tierMeta(rec.tier) : null;
  const spots = card.clear_spots;
  const setupLetters = card.top_setups.map((s) => s.name.replace('Setup ', ''));

  return (
    <div className="page counter-page">
      <div className="wrap">
        <Crumb
          items={[
            { label: 'Opponents', href: paths.landing() },
            { label: team?.name ?? card.team.name, href: paths.playbook(slug, map) },
            { label: `${card.map_display} · Playbook`, href: paths.playbook(slug, map) },
            { label: 'Counter-Strat' },
          ]}
        />

        <header className="page-head">
          <div className="page-head-main">
            <div className="eyebrow">
              <span className="eyebrow-idx">COUNTER-STRAT COMPILER</span>
              <span>{card.self_scout ? 'Self-scout — attack our own defence' : 'vs opponent defence'} · {card.scope.series_n} series · {card.scope.date_range[0]} → {card.scope.date_range[1]}</span>
            </div>
            <h1 className="page-title">
              {card.team.name} <span className="title-sep">·</span>{' '}
              <span className="title-map">{card.map_display}</span>
            </h1>
            <div className="meta-chips">
              <span className="meta-chip">{card.scope.rounds_with_setup} setup rounds</span>
              <span className="meta-chip">{card.top_setups.length + card.other_setups.length} named setups</span>
              <span className="meta-chip">{spots.length} clear spots</span>
              <span className="meta-chip">{lanes.length} gap lanes</span>
            </div>
          </div>
          <div className="page-actions">
            <a className="btn btn--primary" href={paths.card(slug, map)}>
              Print Scout Card <span aria-hidden="true">⤓</span>
            </a>
            <a className="btn btn--ghost" href={paths.playbook(slug, map)}>
              ← Playbook
            </a>
          </div>
        </header>

        {/* 01 — recommended attack */}
        {rec && (
          <section className={`callout callout--${recMeta?.tone ?? 'warn'}`} aria-label="Recommended attack site">
            <div className="callout-main">
              <div className="eyebrow eyebrow--plain">RECOMMENDED ATTACK</div>
              <div className="callout-site-row">
                <span className="callout-site">HIT {rec.site} SITE</span>
                <TierPill tier={rec.tier} />
              </div>
              <p className="callout-reason">{card.recommended_reason}</p>
              <div className="callout-facts">
                <div><span className="cf-v">{rec.attacker_wins}/{rec.attack_rounds}</span><span className="cf-k">attacker wins on planted rounds ({pct(rec.attacker_win_rate)})</span></div>
                <div><span className="cf-v">{pct(rec.utility_cover_share)}</span><span className="cf-k">of defence rounds have this site as their primary util cluster</span></div>
                <div><span className="cf-v">{lanes[0] ? Math.round(lanes[0].gap * 100) : '—'}</span><span className="cf-k">gap score on the weakest approach lane</span></div>
              </div>
            </div>
            <div className="callout-score">
              <div className="callout-score-k mono">EXPOSURE</div>
              <div className="callout-score-v">{rec.exposure_score.toFixed(1)}<span className="callout-score-u">/100</span></div>
              <ExposureBar score={rec.exposure_score} tier={rec.tier} />
              <div className="callout-score-note">{recMeta?.blurb}</div>
            </div>
          </section>
        )}

        {/* 02 — site exposure */}
        <SectionHead
          index="02"
          kicker="SITE EXPOSURE"
          title="Where does their defence get thin?"
          aside={<span className="mono sec-formula">exposure = 100 × (0.55 × (1 − util cover) + 0.45 × attacker win rate)</span>}
        />
        <div className="exposure-grid">
          {card.site_exposure.map((s) => {
            const t = tierMeta(s.tier);
            return (
              <article key={s.site} className={`exposure-card exposure-card--${t.tone}`}>
                <div className="exposure-top">
                  <div className="exposure-site-block">
                    <span className="exposure-site">{s.site}</span>
                    <span className="exposure-site-k mono">SITE</span>
                  </div>
                  <TierPill tier={s.tier} />
                </div>
                <div className="exposure-score-row">
                  <span className="exposure-score">{s.exposure_score.toFixed(1)}</span>
                  <span className="exposure-score-u">/100 exposure</span>
                </div>
                <ExposureBar score={s.exposure_score} tier={s.tier} />
                <dl className="exposure-facts">
                  <div>
                    <dt>Attacker plant wins</dt>
                    <dd>
                      <strong>{s.attacker_wins}/{s.attack_rounds}</strong> ({pct(s.attacker_win_rate)})
                      <span className="mono dd-sub">95% CI {ci95(s.wilson95)}</span>
                    </dd>
                  </div>
                  <div>
                    <dt>Utility cover</dt>
                    <dd>
                      <strong>{pct(s.utility_cover_share)}</strong> of {s.rounds} site rounds
                      <span className="mono dd-sub">{s.utility_rounds} primary-util rounds · {s.utility_items} casts</span>
                    </dd>
                  </div>
                  <div>
                    <dt>Rounds attributed</dt>
                    <dd><strong>{s.rounds}</strong><span className="mono dd-sub">{s.attack_rounds} planted at this site</span></dd>
                  </div>
                </dl>
                <p className="exposure-note">{t.blurb}</p>
              </article>
            );
          })}
        </div>

        {/* 03 — gap map */}
        <SectionHead
          index="03"
          kicker="GAP MAP · 32×32 RASTER"
          title="Where does no utility cover the entry?"
          aside={<span className="mono sec-formula">gap = traffic × (1 − coverage) · corridor estimate</span>}
        />
        <div className="gap-grid">
          <GapMapPanel
            card={card}
            geo={geo}
            mapMeta={mapMeta}
            layer={layer}
            setLayer={setLayer}
            selectedLane={activeLane}
            setSelectedLane={setSelectedLane}
            hoverSpot={hoverSpot}
            setHoverSpot={setHoverSpot}
          />

          <aside className="gap-side">
            <section className="side-card">
              <div className="side-card-k">
                TOP UNCOVERED LANES <span className="side-card-k-n mono">straight-line corridor estimate</span>
              </div>
              {lanes.length === 0 && <p className="side-note">No gap lane passed the threshold on this map (no planted rounds or no traffic raster).</p>}
              <ol className="lanes">
                {lanes.map((l) => (
                  <li key={l.rank}>
                    <button
                      type="button"
                      className={`lane-row${activeLane === l.rank ? ' is-active' : ''}`}
                      onMouseEnter={() => { setSelectedLane(l.rank); if (layer === 'spots') setLayer('gap'); }}
                      onFocus={() => setSelectedLane(l.rank)}
                      onClick={() => { setSelectedLane(l.rank); if (layer === 'spots') setLayer('gap'); }}
                    >
                      <span className="lane-row-rank">{l.rank}</span>
                      <span className="lane-row-main">
                        <span className="lane-row-label">{l.label}</span>
                        <span className="lane-row-meta mono">
                          site {l.site} · coverage {pct(l.coverage, 1)} · {l.rounds_through} planted rounds through
                        </span>
                        <span className="lane-row-bar">
                          <span className="lane-row-bar-fill" style={{ width: `${Math.round(l.gap * 100)}%` }} />
                        </span>
                      </span>
                      <span className="lane-row-gap">
                        <span className="lane-row-gap-v">{Math.round(l.gap * 100)}</span>
                        <span className="lane-row-gap-k mono">GAP</span>
                      </span>
                    </button>
                  </li>
                ))}
              </ol>
            </section>

            <section className="side-card side-card--note">
              <div className="side-card-k">HOW THE GAP MAP IS BUILT</div>
              <ul className="method-list">
                <li><b>Coverage</b> — {card.gap_map.method.coverage}</li>
                <li><b>Traffic</b> — {card.gap_map.method.traffic}</li>
                <li><b>Gap</b> — {card.gap_map.method.gap}.</li>
              </ul>
              <p className="side-note side-note--warn">
                Honesty note: GRID has no wall geometry. Every lane here is a straight-line spawn → plant
                corridor estimate, not a pathfinding route.
              </p>
            </section>
          </aside>
        </div>

        {/* 04 — clear spots */}
        <SectionHead
          index="04"
          kicker="CLEAR SPOTS"
          title="What actually breaks their top setups?"
          aside={<span className="mono sec-formula">≥2 rounds · 500 cm clustering · actual attacker casts</span>}
        />
        <div className="spots panel">
          <div className="spot-row spot-row--head" aria-hidden="true">
            <span className="spot-cell spot-cell--n">#</span>
            <span className="spot-cell spot-cell--util">UTILITY</span>
            <span className="spot-cell spot-cell--purpose">PURPOSE</span>
            <span className="spot-cell spot-cell--clears">WHAT IT CLEARS</span>
            <span className="spot-cell spot-cell--setup">VS SETUP</span>
            <span className="spot-cell spot-cell--evid">EVIDENCE</span>
            <span className="spot-cell spot-cell--win">ATK WIN RATE</span>
            <span className="spot-cell spot-cell--time">MEAN T</span>
          </div>
          {spots.length === 0 && (
            <div className="spots-empty">
              No clear spot passed the ≥2-round threshold on this map yet. The playbook and gap lanes above still apply.
            </div>
          )}
          {spots.map((s, i) => {
            const pm = PURPOSE_META[s.purpose] ?? { label: s.purpose, tone: 'entry' };
            return (
              <button
                type="button"
                key={`${s.ability}-${s.character}-${i}`}
                className={`spot-row spot-row--data${hoverSpot === i ? ' is-active' : ''}`}
                onMouseEnter={() => setHoverSpot(i)}
                onMouseLeave={() => setHoverSpot(null)}
                onFocus={() => setHoverSpot(i)}
                onBlur={() => setHoverSpot(null)}
                onClick={() => { setLayer('spots'); setHoverSpot(i); }}
                title={`cast at u ${s.u.toFixed(3)}, v ${s.v.toFixed(3)} · GRID x ${s.x.toFixed(0)}, y ${s.y.toFixed(0)} · spread ${(s.spread_cm / 100).toFixed(1)} m · ${s.n_casts} casts in ${s.n_rounds} rounds`}
              >
                <span className="spot-cell spot-cell--n" data-label="#">{i + 1}</span>
                <span className="spot-cell spot-cell--util" data-label="Utility">
                  <span className="spot-util">{abilityName(s.ability)}</span>
                  <span className="spot-agent">{agentName(s.character)}</span>
                </span>
                <span className="spot-cell spot-cell--purpose" data-label="Purpose">
                  <span className={`purpose purpose--${pm.tone}`}>{pm.label}</span>
                </span>
                <span className="spot-cell spot-cell--clears" data-label="Clears">{s.clears}</span>
                <span className="spot-cell spot-cell--setup" data-label="Vs setup">
                  <span className="spot-setup">{s.against_setup.replace('Setup ', '')}</span>
                  <span className="spot-setup-label">{s.against_setup_label}</span>
                </span>
                <span className="spot-cell spot-cell--evid mono" data-label="Evidence">
                  <strong>{s.n_casts} casts</strong> / {s.n_rounds} rounds<div className="tag-n">[n={s.n_rounds}]</div>
                </span>
                <span className="spot-cell spot-cell--win" data-label="Atk win rate">
                  <strong>{s.attacker_wins}/{s.n_rounds}</strong> ({pct(s.attacker_win_rate)})
                  <span className="winbar"><span className="winbar-fill" style={{ width: `${Math.round(s.attacker_win_rate * 100)}%` }} /></span>
                </span>
                <span className="spot-cell spot-cell--time mono" data-label="Mean t">{s.mean_t_s.toFixed(2)}s</span>
              </button>
            );
          })}
          {spots.length > 0 && (
            <div className="spots-foot mono">
              Hover a row to pin it on the map · click a row to switch the map to the clear-spots layer · n = rounds in which that cast cluster appears
            </div>
          )}
        </div>

        {/* 05 — evidence ledger */}
        <SectionHead
          index="05"
          kicker="EVIDENCE LEDGER"
          title="Every claim, with its n"
          aside={<span className="mono sec-formula">{card.claims.length} claims from this card</span>}
        />
        <ul className="claims">
          {card.claims.map((c, i) => (
            <li key={i} className="claim">
              <div className="claim-top">
                <span className="claim-idx mono">{String(i + 1).padStart(2, '0')}</span>
                <span className="mono claim-kind">{c.kind.replace(/_/g, ' ')}</span>
                {c.verdict && <VerdictPill verdict={c.verdict} size="sm" />}
                <span className="claim-n mono">[n={c.n}]</span>
              </div>
              <p className="claim-text">{c.claim}</p>
              <p className="claim-answer">{c.answer}</p>
              <FlagRow flags={c.flags} max={5} />
            </li>
          ))}
        </ul>

        <section className="counter-method panel">
          <div className="counter-method-k mono">METHOD & SOURCES</div>
          <div className="counter-method-grid">
            <div><b>Wilson</b> {card.confidence_method.wilson}</div>
            <div><b>Split-half</b> {card.confidence_method.split_half}</div>
            <div><b>Concentration</b> {card.confidence_method.concentration}</div>
            <div><b>Precision weights</b> 5 Hz {card.confidence_method.precision_weights['high-5hz']} · 1 Hz {card.confidence_method.precision_weights['low-1hz']} · unknown {card.confidence_method.precision_weights['unknown']}</div>
            <div><b>Patch drift</b> {card.confidence_method.patch_drift}</div>
            <div><b>Setup window</b> 0–25 s after freeze time ends, defender side, placeable setup utility only</div>
          </div>
          <div className="counter-method-foot mono">
            card generated {card.generated_at} · source: GRID VALORANT starter repo (VCT Americas 2025 + Game Changers NA 2026) · aggregates only — no raw feed rows ·
            {' '}{setupLetters.length ? `top setups: ${card.top_setups.map((s) => s.name).join(', ')}` : 'no named setups'}
          </div>
        </section>
      </div>
    </div>
  );
}
