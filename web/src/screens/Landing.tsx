import { useEffect, useMemo, useState } from 'react';
import { FEATURED_SLUGS, findTeam, loadCard, loadGeometry, loadIndex, teamMapList, teamRealHabitCount, useAsync } from '../lib/data';
import type { PackIndex, ScoutCard, TeamIndex } from '../lib/types';
import { ci95, pct } from '../lib/format';
import { ErrorPanel, LoadingPanel, SectionHead } from '../components/Shell';
import { MapSchematic, S } from '../components/MapSchematic';
import { VerdictPill, WilsonBar } from '../components/Bits';
import { paths } from '../lib/router';

type FilterKey = 'all' | 'cloud9' | 'cloud9-gc' | 'featured';

const FILTERS: { key: FilterKey; label: string }[] = [
  { key: 'all', label: 'All teams' },
  { key: 'cloud9', label: 'Cloud9' },
  { key: 'cloud9-gc', label: 'Cloud9 GC' },
  { key: 'featured', label: 'Featured' },
];

function orderTeams(teams: TeamIndex[]): TeamIndex[] {
  const rank = (t: TeamIndex) => {
    const i = FEATURED_SLUGS.indexOf(t.slug);
    return i === -1 ? FEATURED_SLUGS.length : i;
  };
  return [...teams].sort((a, b) => rank(a) - rank(b) || a.name.localeCompare(b.name));
}

/** Top setup cast markers on a mini schematic. */
function SetupMarkers({ card, setupName }: { card: ScoutCard; setupName: string | null }) {
  const setup = card.top_setups.find((s) => s.name === setupName) ?? card.top_setups[0];
  if (!setup) return null;
  return (
    <g>
      {setup.items.map((it, i) => {
        const x = it.u * S;
        const y = it.v * S;
        return (
          <g key={`${it.ability}-${i}`} transform={`translate(${x.toFixed(1)} ${y.toFixed(1)})`} className="mk-item">
            {it.kind === 'placed' ? (
              <rect x={-17} y={-17} width={34} height={34} transform="rotate(45)" className="mk-item-shape" />
            ) : (
              <circle r={20} className="mk-item-shape mk-item-shape--thrown" />
            )}
            <text textAnchor="middle" dominantBaseline="central" className="mk-item-num">
              {i + 1}
            </text>
          </g>
        );
      })}
    </g>
  );
}

function TeamRailChip({ team, active, onSelect }: { team: TeamIndex; active: boolean; onSelect: () => void }) {
  const maps = Object.keys(team.maps).length;
  const habits = teamRealHabitCount(team);
  return (
    <button
      type="button"
      className={`team-chip${active ? ' is-active' : ''}`}
      onClick={onSelect}
      aria-pressed={active}
      data-slug={team.slug}
    >
      <span className="team-chip-name">{team.name}</span>
      <span className="team-chip-meta">
        <span>{maps} maps</span>
        <span className={habits > 0 ? 'team-chip-habit' : 'team-chip-habit is-zero'}>
          {habits} real {habits === 1 ? 'habit' : 'habits'}
        </span>
        {team.self_scout && <span className="tag tag--blue">MIRROR</span>}
      </span>
    </button>
  );
}

function MapCardSkeleton() {
  return (
    <div className="map-card map-card--skeleton" aria-hidden="true">
      <div className="sk sk-title" />
      <div className="sk sk-map" />
      <div className="sk sk-line" />
      <div className="sk sk-line sk-line--short" />
    </div>
  );
}

function MapCard({
  summary,
  card,
  geo,
  meta,
  slug,
  loading,
}: {
  summary: TeamIndex['maps'][string];
  card?: ScoutCard;
  geo: ReturnType<typeof useAsync<Awaited<ReturnType<typeof loadGeometry>>>>['data'];
  meta: PackIndex['maps'][string] | undefined;
  slug: string;
  loading: boolean;
}) {
  if (loading || !card) return <MapCardSkeleton />;
  const top = card.top_setups[0] ?? null;
  const mapGeo = geo?.maps[summary.map] ?? null;
  const href = paths.playbook(slug, summary.map);
  const topSetup = top;
  return (
    <a className={`map-card${topSetup ? '' : ' map-card--empty'}`} href={href} data-map={summary.map}>
      <div className="map-card-top">
        <span className="map-card-name">{summary.map_display}</span>
        <span className="map-card-meta">
          {summary.self_scout && <span className="tag tag--blue">MIRROR</span>}
          <span className="mono map-card-n">{summary.rounds_with_setup}/{summary.defense_rounds} setup rounds</span>
        </span>
      </div>
      <div className="map-card-thumb">
        <MapSchematic mapName={summary.map} geo={mapGeo} meta={meta} detail="mini">
          {topSetup && <SetupMarkers card={card} setupName={topSetup.name} />}
        </MapSchematic>
      </div>
      {topSetup ? (
        <>
          <div className="map-card-setup">
            <div className="map-card-setup-line">
              <span className="setup-badge">{topSetup.name.replace('Setup ', '')}</span>
              <span className="map-card-label">{topSetup.label}</span>
            </div>
            <div className="map-card-freq">
              <span className="big-pct">{pct(topSetup.frequency)}</span>
              <span className="ci-tag">95% CI {ci95(topSetup.confidence.wilson95)}</span>
            </div>
            <WilsonBar
              share={topSetup.frequency}
              ci={topSetup.confidence.wilson95}
              showAxis={false}
              tone={topSetup.confidence.verdict === 'real_habit' ? 'green' : 'blue'}
            />
            <div className="map-card-foot">
              <VerdictPill verdict={topSetup.confidence.verdict} size="sm" />
              <span className="mono map-card-n">
                {topSetup.n}/{card.scope.rounds_with_setup} · {topSetup.series_spread} {topSetup.series_spread === 1 ? 'series' : 'series'}
              </span>
            </div>
          </div>
          <div className="map-card-cta">
            Open playbook <span aria-hidden="true">→</span>
          </div>
        </>
      ) : (
        <div className="map-card-setup map-card-setup--empty">
          <div className="map-card-label">No named setup yet</div>
          <p className="map-card-empty-note">
            {summary.rounds_with_setup} setup rounds across {summary.series_n} series — below the 2-round naming
            threshold or too spread to cluster.
          </p>
          <div className="map-card-cta">
            Open card <span aria-hidden="true">→</span>
          </div>
        </div>
      )}
    </a>
  );
}

function HeroPreview({ index, geo }: { index: PackIndex; geo: ReturnType<typeof useAsync<Awaited<ReturnType<typeof loadGeometry>>>>['data'] }) {
  const featuredTeam = findTeam(index, 'cloud9-gc') ?? index.teams.find((t) => t.self_scout) ?? index.teams[0];
  const featuredMap =
    (featuredTeam.maps['lotus'] && 'lotus') ||
    Object.values(featuredTeam.maps).find((m) => m.top_setup?.verdict === 'real_habit')?.map ||
    Object.keys(featuredTeam.maps)[0];
  const summary = featuredTeam.maps[featuredMap];
  const cardState = useAsync(() => loadCard(featuredTeam.slug, featuredMap), [featuredTeam.slug, featuredMap]);
  const card = cardState.data;
  const top = card?.top_setups[0] ?? null;
  const mapGeo = geo?.maps[featuredMap] ?? null;

  return (
    <aside className="hero-card" aria-label="Featured Scout Card">
      <div className="hero-card-top">
        <span className="eyebrow eyebrow--plain">FEATURED CARD</span>
        <span className="tag tag--blue">SELF-SCOUT MIRROR</span>
      </div>
      <div className="hero-card-title">
        <span className="hero-card-team">{featuredTeam.name}</span>
        <span className="hero-card-sep">·</span>
        <span className="hero-card-map">{summary.map_display}</span>
      </div>
      <div className="hero-card-map">
        <MapSchematic mapName={featuredMap} geo={mapGeo} meta={index.maps[featuredMap]} detail="mini">
          {card && top && <SetupMarkers card={card} setupName={top.name} />}
        </MapSchematic>
        <div className="hero-card-corner">
          <span className="mono">{summary.series_n} SERIES</span>
          <span className="mono">{summary.rounds_with_setup} SETUP ROUNDS</span>
        </div>
      </div>
      {top ? (
        <div className="hero-card-body">
          <div className="hero-card-setup">
            <span className="setup-badge">{top.name.replace('Setup ', '')}</span>
            <span className="hero-card-label">{top.label}</span>
          </div>
          <WilsonBar share={top.frequency} ci={top.confidence.wilson95} showAxis={false} tone="blue" />
          <div className="hero-card-foot">
            <VerdictPill verdict={top.confidence.verdict} size="sm" />
            <span className="mono hero-card-meta">
              {top.n}/{card?.scope.rounds_with_setup} rounds · {pct(top.frequency)} · CI {ci95(top.confidence.wilson95)}
            </span>
          </div>
        </div>
      ) : (
        <div className="hero-card-body">
          <div className="sk sk-line" />
        </div>
      )}
      <div className="hero-card-actions">
        <a className="btn btn--primary btn--sm" href={paths.playbook(featuredTeam.slug, featuredMap)}>
          Open playbook <span aria-hidden="true">→</span>
        </a>
        <a className="btn btn--ghost btn--sm" href={paths.ghost(featuredTeam.slug, featuredMap, top?.name ?? 'Setup A')}>
          Ghost round
        </a>
      </div>
    </aside>
  );
}

export function Landing() {
  const indexState = useAsync(loadIndex, []);
  const geoState = useAsync(loadGeometry, []);
  const index = indexState.data;
  const geo = geoState.data;

  const [filter, setFilter] = useState<FilterKey>('all');
  const [query, setQuery] = useState('');
  const [slug, setSlug] = useState<string>('cloud9-gc');
  const [cards, setCards] = useState<Record<string, ScoutCard> | null>(null);

  const ordered = useMemo(() => (index ? orderTeams(index.teams) : []), [index]);
  const visibleTeams = useMemo(() => {
    const q = query.trim().toLowerCase();
    let list = ordered;
    if (filter === 'cloud9') list = ordered.filter((t) => t.slug === 'cloud9');
    else if (filter === 'cloud9-gc') list = ordered.filter((t) => t.slug === 'cloud9-gc');
    else if (filter === 'featured') list = ordered.filter((t) => FEATURED_SLUGS.includes(t.slug));
    if (q) list = list.filter((t) => t.name.toLowerCase().includes(q) || t.slug.includes(q));
    return list;
  }, [ordered, filter, query]);

  const team = index ? findTeam(index, slug) ?? visibleTeams[0] ?? ordered[0] : undefined;

  useEffect(() => {
    if (!visibleTeams.length) return;
    if (!visibleTeams.some((t) => t.slug === slug)) setSlug(visibleTeams[0].slug);
  }, [visibleTeams, slug]);

  useEffect(() => {
    if (!team) return;
    let alive = true;
    setCards(null);
    const maps = Object.keys(team.maps);
    Promise.all(maps.map((m) => loadCard(team.slug, m).then((c) => [m, c] as const)))
      .then((entries) => {
        if (alive) setCards(Object.fromEntries(entries));
      })
      .catch(() => {
        if (alive) setCards({});
      });
    return () => {
      alive = false;
    };
  }, [team]);

  if (indexState.loading && !index) return <LoadingPanel label="Loading team & map index…" />;
  if (indexState.error || !index) {
    return <ErrorPanel message={indexState.error} onRetry={indexState.reload} />;
  }

  const mapList = team ? teamMapList(team) : [];
  const totalDefense = team ? Object.values(team.maps).reduce((a, m) => a + m.defense_rounds, 0) : 0;
  const totalSetup = team ? Object.values(team.maps).reduce((a, m) => a + m.rounds_with_setup, 0) : 0;
  const habits = team ? teamRealHabitCount(team) : 0;

  return (
    <div className="landing">
      <section className="hero wrap">
        <div className="hero-copy">
          <div className="eyebrow">
            <span className="eyebrow-idx">VAL/GC TACTICAL SCOUTING</span>
            <span>DEFENSIVE PLAYBOOK RECONSTRUCTION</span>
          </div>
          <h1 className="hero-title">
            Play their <span className="hero-hl">setup</span>
            <br />
            before they do.
          </h1>
          <p className="lead">
            GHOSTLINE rebuilds every defensive round from official GRID match data into the exact
            utility setups a team rehearses — frequency, <span className="mono-inline">n</span>, 95% CI
            and a confidence verdict on every number — then compiles the counter-strat and a
            printable one-page Scout Card.
          </p>
          <div className="hero-ctas">
            <a className="btn btn--primary" href="#coverage">
              Browse opponents <span aria-hidden="true">↓</span>
            </a>
            <a className="btn btn--ghost" href={paths.selfscout()}>
              Self-Scout Mirror <span aria-hidden="true">→</span>
            </a>
          </div>
          <div className="hero-stats">
            <div className="hero-stat">
              <div className="hero-stat-v">{index.pool.series_processed}</div>
              <div className="hero-stat-k">series · {index.pool.games} games</div>
            </div>
            <div className="hero-stat">
              <div className="hero-stat-v">{index.pool.rounds.toLocaleString('en-US')}</div>
              <div className="hero-stat-k">rounds reconstructed</div>
            </div>
            <div className="hero-stat">
              <div className="hero-stat-v">{index.pool.setup_casts.toLocaleString('en-US')}</div>
              <div className="hero-stat-k">setup casts mapped</div>
            </div>
            <div className="hero-stat">
              <div className="hero-stat-v">{index.counts.teams}</div>
              <div className="hero-stat-k">teams · {index.counts.cards} Scout Cards</div>
            </div>
          </div>
        </div>
        <HeroPreview index={index} geo={geo} />
      </section>

      <section className="coverage wrap" id="coverage">
        <SectionHead
          index="01"
          kicker="TEAM–MAP COVERAGE"
          title="Pick the opponent. Open the map."
          aside={
            <div className="coverage-aside mono">
              {index.maps ? `${Object.keys(index.maps).length} maps calibrated` : ''} · {index.counts.cards} cards ·{' '}
              {index.counts.self_scout_cards} self-scout
            </div>
          }
        />

        <div className="filter-row">
          <div className="chips" role="tablist" aria-label="Team filter">
            {FILTERS.map((f) => {
              const count =
                f.key === 'all'
                  ? ordered.length
                  : f.key === 'featured'
                    ? ordered.filter((t) => FEATURED_SLUGS.includes(t.slug)).length
                    : 1;
              return (
                <button
                  key={f.key}
                  type="button"
                  role="tab"
                  aria-selected={filter === f.key}
                  className={`chip${filter === f.key ? ' is-active' : ''}`}
                  onClick={() => setFilter(f.key)}
                >
                  {f.label} <span className="chip-n">{count}</span>
                </button>
              );
            })}
          </div>
          <label className="search">
            <span className="search-icon" aria-hidden="true">⌕</span>
            <input
              type="search"
              placeholder="Filter 37 teams…"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              aria-label="Filter teams by name"
            />
          </label>
        </div>

        <div className="team-rail" role="list">
          {visibleTeams.length === 0 && (
            <div className="team-rail-empty">
              No team matches “{query}”. <button type="button" className="link-btn" onClick={() => { setQuery(''); setFilter('all'); }}>Clear filter</button>
            </div>
          )}
          {visibleTeams.map((t) => (
            <TeamRailChip key={t.slug} team={t} active={t.slug === team?.slug} onSelect={() => setSlug(t.slug)} />
          ))}
        </div>

        {team && (
          <>
            <div className="team-head">
              <div>
                <div className="team-head-kicker mono">
                  {team.self_scout ? 'SELF-SCOUT TARGET' : 'OPPONENT'} · {Object.keys(team.maps).length} MAPS
                </div>
                <h3 className="team-head-name">{team.name}</h3>
                <div className="team-head-meta mono">
                  {totalDefense} defence rounds · {totalSetup} with setup · {habits} real{' '}
                  {habits === 1 ? 'habit' : 'habits'}
                </div>
              </div>
              {team.self_scout && (
                <a className="btn btn--ghost btn--sm team-mirror-btn" href={paths.selfscout()}>
                  Open Self-Scout Mirror <span aria-hidden="true">→</span>
                </a>
              )}
            </div>

            <div className="map-grid">
              {mapList.map((summary) => (
                <MapCard
                  key={summary.map}
                  summary={summary}
                  card={cards?.[summary.map]}
                  geo={geo}
                  meta={index.maps[summary.map]}
                  slug={team.slug}
                  loading={cards === null}
                />
              ))}
            </div>

            <p className="coverage-note">
              Map thumbnails are our own schematic footprints derived from {index.pool.setup_casts.toLocaleString('en-US')} defensive setup casts,
              {' '}59,901 attacker entry casts, {index.pool.rounds_with_plant.toLocaleString('en-US')} bomb plants and round-start positions — not Riot
              minimap artwork. Amber markers are the top setup&apos;s cast positions (1 = earliest cast).
            </p>
          </>
        )}
      </section>
    </div>
  );
}

export { SetupMarkers };
