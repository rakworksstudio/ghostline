import { useState } from 'react';
import { findTeam, loadCard, loadGeometry, loadIndex, useAsync } from '../lib/data';
import type { ScoutCard, TopSetup } from '../lib/types';
import { ci95, pct, precisionMixText, VERDICT_META } from '../lib/format';
import { Crumb, LoadingPanel, MissingPanel } from '../components/Shell';
import { MapSchematic, S } from '../components/MapSchematic';
import { ConfidencePanel, FlagRow, VerdictPill, WilsonBar } from '../components/Bits';
import { paths } from '../lib/router';
import type { GeometryPack } from '../lib/types';

function SetupMap({ setup, geo, mapName, meta }: { setup: TopSetup; geo?: GeometryPack | null; mapName: string; meta: Parameters<typeof MapSchematic>[0]['meta'] }) {
  return (
    <MapSchematic mapName={mapName} geo={geo?.maps[mapName] ?? null} meta={meta} detail="mini">
      <g>
        {setup.items.map((it, i) => {
          const x = it.u * S;
          const y = it.v * S;
          const anchorRight = it.u > 0.56;
          return (
            <g key={`${it.ability}-${i}`}>
              <line x1={x} y1={y} x2={anchorRight ? x - 54 : x + 54} y2={y - 28} className="mk-leader" />
              <g transform={`translate(${x.toFixed(1)} ${y.toFixed(1)})`} className="mk-item">
                {it.kind === 'placed' ? (
                  <rect x={-19} y={-19} width={38} height={38} transform="rotate(45)" className="mk-item-shape" />
                ) : (
                  <circle r={22} className="mk-item-shape mk-item-shape--thrown" />
                )}
                <text textAnchor="middle" dominantBaseline="central" className="mk-item-num">
                  {i + 1}
                </text>
              </g>
              <text
                x={anchorRight ? x - 62 : x + 62}
                y={y - 30}
                textAnchor={anchorRight ? 'end' : 'start'}
                className="mk-label"
              >
                {it.label} · {it.mean_t_s.toFixed(1)}s
              </text>
            </g>
          );
        })}
      </g>
    </MapSchematic>
  );
}

function SetupCard({
  setup,
  card,
  slug,
  geo,
  mapMeta,
  open,
  onToggle,
}: {
  setup: TopSetup;
  card: ScoutCard;
  slug: string;
  geo?: GeometryPack | null;
  mapMeta: Parameters<typeof MapSchematic>[0]['meta'];
  open: boolean;
  onToggle: () => void;
}) {
  const letter = setup.name.replace('Setup ', '');
  const conf = setup.confidence;
  const tone = VERDICT_META[conf.verdict]?.tone ?? 'muted';
  return (
    <article className={`setup-card setup-card--${tone}${open ? ' is-open' : ''}`}>
      <div className="setup-head">
        <div className="setup-id">
          <div className="setup-letter" aria-hidden="true">{letter}</div>
          <div className="setup-id-text">
            <div className="setup-name-row">
              <h3 className="setup-name">{setup.name}</h3>
              {setup.site && <span className="site-chip">→ {setup.site} SITE</span>}
            </div>
            <div className="setup-label">{setup.label}</div>
          </div>
        </div>
        <div className="setup-head-right">
          <VerdictPill verdict={conf.verdict} />
          <a className="btn btn--primary btn--sm" href={paths.ghost(slug, card.map, setup.name)}>
            Inspect on map <span aria-hidden="true">▶</span>
          </a>
        </div>
      </div>

      <div className="setup-body">
        <div className="setup-map">
          <SetupMap setup={setup} geo={geo} mapName={card.map} meta={mapMeta} />
          <div className="setup-map-cap mono">
            <span>CAST ORDER</span>
            <span>■ placed ● thrown</span>
          </div>
        </div>

        <div className="setup-data">
          <div className="setup-freq-row">
            <span className="big-pct">{pct(setup.frequency, 1)}</span>
            <span className="freq-frac">
              {setup.n}/{card.scope.rounds_with_setup} setup rounds
            </span>
            <span className="ci-tag">95% CI {ci95(conf.wilson95)}</span>
            <span className="ci-tag">{setup.series_spread} {setup.series_spread === 1 ? 'series' : 'series'}</span>
          </div>
          <WilsonBar
            share={setup.frequency}
            ci={conf.wilson95}
            tone={conf.verdict === 'real_habit' ? 'green' : conf.verdict === 'mixed' ? 'amber' : 'blue'}
          />
          <div className="item-chips">
            {setup.items.map((it, i) => (
              <span className="item-chip" key={`${it.ability}-${i}`} title={`${it.n_casts} casts in ${it.n_rounds} rounds · spread ${(it.spread_cm / 100).toFixed(1)} m · ${it.role}`}>
                <span className="item-chip-n">{i + 1}</span>
                <span>{it.label}</span>
                <span className="item-chip-t">@{it.mean_t_s.toFixed(1)}s</span>
                {it.n_casts > it.n_rounds && <span className="item-chip-x">×{Math.round(it.n_casts / it.n_rounds)}</span>}
              </span>
            ))}
          </div>
          <FlagRow flags={conf.flags} />
          <p className="setup-answer">{conf.answer}</p>
          <div className="setup-actions">
            <button type="button" className="btn btn--ghost btn--sm" onClick={onToggle} aria-expanded={open}>
              {open ? 'Hide confidence ▲' : 'Confidence & evidence ▼'}
            </button>
            <span className="mono setup-meta">n={conf.n} · {conf.hits} hits · eff. n {conf.effective_n.toFixed(0)}</span>
          </div>
        </div>
      </div>

      {open && <ConfidencePanel conf={conf} evidence={setup.evidence_rounds} medoid={setup.medoid} />}
    </article>
  );
}

export function Playbook({ slug, map }: { slug: string; map: string }) {
  const indexState = useAsync(loadIndex, []);
  const geoState = useAsync(loadGeometry, []);
  const cardState = useAsync(() => loadCard(slug, map), [slug, map]);
  const [openSetup, setOpenSetup] = useState<string | null>(null);

  if (cardState.loading && !cardState.data) return <LoadingPanel label="Loading Scout Card…" />;
  if (cardState.error || !cardState.data) {
    return (
      <MissingPanel
        title="No Scout Card at this route"
        body={`We could not find a card for “${slug} / ${map}”. ${cardState.error ?? ''}`}
      />
    );
  }
  const card = cardState.data;
  const index = indexState.data;
  const geo = geoState.data;
  const team = index ? findTeam(index, slug) : undefined;
  const mapMeta = index?.maps[map];

  const setups = card.top_setups;
  const namedCount = card.top_setups.length + card.other_setups.length;
  const habitCount =
    card.top_setups.filter((s) => s.confidence.verdict === 'real_habit').length +
    card.other_setups.filter((s) => s.verdict === 'real_habit').length;
  const setupShare = card.scope.rounds_with_setup / Math.max(1, card.scope.defense_rounds);
  const mapOptions = team ? Object.keys(team.maps).sort() : [];

  return (
    <div className="page playbook-page">
      <div className="wrap">
        <Crumb
          items={[
            { label: 'Opponents', href: paths.landing() },
            { label: team?.name ?? card.team.name, href: paths.landing() },
            { label: card.map_display },
          ]}
        />

        <header className="page-head">
          <div className="page-head-main">
            <div className="eyebrow">
              <span className="eyebrow-idx">{card.self_scout ? 'SELF-SCOUT PLAYBOOK' : 'PLAYBOOK'}</span>
              <span>
                {card.scope.events.length} {card.scope.events.length === 1 ? 'event' : 'events'} · {card.scope.date_range[0]} → {card.scope.date_range[1]}
              </span>
            </div>
            <h1 className="page-title">
              {card.team.name} <span className="title-sep">·</span>{' '}
              <span className="title-map">{card.map_display}</span>
            </h1>
            <div className="meta-chips">
              <span className="meta-chip">{card.scope.defense_rounds} defence rounds</span>
              <span className="meta-chip">{card.scope.rounds_with_setup} with setup ({pct(setupShare)})</span>
              <span className="meta-chip">{card.scope.series_n} series</span>
              <span className="meta-chip">patches {card.scope.patches.join(', ') || '—'}</span>
              <span className="meta-chip">tracking {precisionMixText(card.scope.precision_mix)}</span>
            </div>
            <p className="page-headline">{card.headline}</p>
          </div>
          <div className="page-actions">
            <a className="btn btn--primary" href={paths.counter(slug, map)}>
              Compile counter-strat <span aria-hidden="true">→</span>
            </a>
            <a className="btn btn--ghost" href={paths.card(slug, map)}>
              Scout Card
            </a>
          </div>
        </header>

        {mapOptions.length > 1 && (
          <nav className="map-switch" aria-label="Switch map">
            <span className="map-switch-k mono">MAP</span>
            {mapOptions.map((m) => (
              <a
                key={m}
                href={paths.playbook(slug, m)}
                className={`map-switch-item${m === map ? ' is-active' : ''}`}
              >
                {team?.maps[m]?.map_display ?? m}
                {team?.maps[m]?.top_setup && (
                  <span className={`verdict-dot verdict-dot--${VERDICT_META[team.maps[m].top_setup!.verdict]?.tone ?? 'muted'}`} />
                )}
              </a>
            ))}
          </nav>
        )}

        <div className="kpi-strip">
          <div className="metric">
            <div className="metric-label">DEFENCE ROUNDS</div>
            <div className="metric-value">{card.scope.defense_rounds}</div>
            <div className="metric-sub">{card.scope.series_n} series · {card.scope.events.length} events</div>
          </div>
          <div className="metric">
            <div className="metric-label">ROUNDS WITH SETUP</div>
            <div className="metric-value">{card.scope.rounds_with_setup}</div>
            <div className="metric-sub">{pct(setupShare)} of defence rounds · 0–25 s window</div>
          </div>
          <div className="metric">
            <div className="metric-label">NAMED SETUPS</div>
            <div className="metric-value">{namedCount}</div>
            <div className="metric-sub">{setups.length} top · {card.other_setups.length} other · {pct(card.unclustered.share_of_setup_rounds)} unclustered</div>
          </div>
          <div className="metric">
            <div className="metric-label">REAL HABITS</div>
            <div className="metric-value metric-value--good">{habitCount}</div>
            <div className="metric-sub">survives Wilson + split-half + concentration checks</div>
          </div>
        </div>

        <div className="playbook-grid">
          <div className="setup-list">
            <div className="list-head">
              <span className="eyebrow eyebrow--plain">RECURRING SETUPS — CLICK TO INSPECT ON THE MAP</span>
              <span className="mono list-head-n">{setups.length} of {namedCount} named</span>
            </div>
            {setups.length === 0 && (
              <div className="empty-note">
                <strong>No named setup on this map yet.</strong> Every setup cluster on {card.team.name} {card.map_display} is a
                singleton (below the 2-round naming threshold). The site exposure and Gap Map on the counter-strat screen
                still apply.
              </div>
            )}
            {setups.map((s) => (
              <SetupCard
                key={s.name}
                setup={s}
                card={card}
                slug={slug}
                geo={geo}
                mapMeta={mapMeta}
                open={openSetup === s.name}
                onToggle={() => setOpenSetup(openSetup === s.name ? null : s.name)}
              />
            ))}
          </div>

          <aside className="playbook-side">
            <section className="side-card">
              <div className="side-card-k">HOW TO READ A VERDICT</div>
              <ul className="legend-list">
                {(['real_habit', 'likely_habit', 'mixed', 'noise'] as const).map((v) => (
                  <li key={v}>
                    <VerdictPill verdict={v} size="sm" />
                    <span>{VERDICT_META[v].blurb}</span>
                  </li>
                ))}
              </ul>
              <p className="side-note">
                Every share is k/n over rounds with ≥1 setup cast. The whisker on each bar is the Wilson 95% interval;
                the bar itself is the observed frequency.
              </p>
            </section>

            {card.other_setups.length > 0 && (
              <section className="side-card">
                <div className="side-card-k">OTHER NAMED SETUPS</div>
                <ul className="other-list">
                  {card.other_setups.slice(0, 10).map((o) => (
                    <li key={o.name}>
                      <div className="other-row">
                        <span className="other-name">{o.name.replace('Setup ', '')}</span>
                        <span className="other-label">{o.label}</span>
                        <span className="mono other-freq">{pct(o.frequency)}</span>
                      </div>
                      <div className="other-meta">
                        <span className="mono">{o.n} rounds · {o.series_spread} series</span>
                        <VerdictPill verdict={o.verdict} size="sm" />
                      </div>
                    </li>
                  ))}
                </ul>
                {card.other_setups.length > 10 && (
                  <p className="side-note">+{card.other_setups.length - 10} more named setups in the Scout Card JSON.</p>
                )}
              </section>
            )}

            <section className="side-card">
              <div className="side-card-k">UNCLUSTERED</div>
              <div className="unclustered">
                <span className="big-pct">{pct(card.unclustered.share_of_setup_rounds)}</span>
                <span className="unclustered-note">
                  {card.unclustered.n} of {card.scope.rounds_with_setup} setup rounds matched no named setup (tolerant
                  Jaccard below 0.40 within a 2.5 m UV tolerance).
                </span>
              </div>
            </section>

            <section className="side-card side-card--cta">
              <div className="side-card-k">NEXT STEP</div>
              <p>Turn the top setup into an attack plan: site exposure, 32×32 Gap Map, clear spots and a printable Scout Card.</p>
              <a className="btn btn--primary btn--sm btn--block" href={paths.counter(slug, map)}>
                Compile counter-strat <span aria-hidden="true">→</span>
              </a>
            </section>
          </aside>
        </div>
      </div>
    </div>
  );
}
