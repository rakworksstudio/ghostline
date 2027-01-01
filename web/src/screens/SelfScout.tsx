import { useEffect, useMemo, useState } from 'react';
import { loadCard, loadGeometry, loadIndex, loadSelfScout, useAsync } from '../lib/data';
import type { GeometryPack, PackIndex, ScoutCard } from '../lib/types';
import { ci95, pct } from '../lib/format';
import { Crumb, ErrorPanel, LoadingPanel, SectionHead } from '../components/Shell';
import { MapSchematic, S } from '../components/MapSchematic';
import { TierPill, VerdictPill, WilsonBar } from '../components/Bits';
import { paths } from '../lib/router';

interface TeamCards {
  [slug: string]: { [map: string]: ScoutCard };
}

function SelfMapRow({
  card,
  geo,
  index,
  slug,
}: {
  card: ScoutCard;
  geo?: GeometryPack | null;
  index?: PackIndex | null;
  slug: string;
}) {
  const top = card.top_setups[0] ?? null;
  const rec = card.site_exposure.find((s) => s.site === card.recommended_site) ?? null;
  return (
    <article className="self-row">
      <a className="self-row-map" href={paths.playbook(slug, card.map)} aria-label={`Open ${card.map_display} playbook`}>
        <MapSchematic mapName={card.map} geo={geo?.maps[card.map] ?? null} meta={index?.maps[card.map]} detail="mini">
          {top && (
            <g>
              {top.items.map((it, i) => (
                <g key={i} transform={`translate(${(it.u * S).toFixed(1)} ${(it.v * S).toFixed(1)})`}>
                  {it.kind === 'placed' ? (
                    <rect x={-18} y={-18} width={36} height={36} transform="rotate(45)" className="mk-item-shape" />
                  ) : (
                    <circle r={21} className="mk-item-shape mk-item-shape--thrown" />
                  )}
                </g>
              ))}
            </g>
          )}
        </MapSchematic>
        <span className="self-row-mapname">{card.map_display}</span>
      </a>

      <div className="self-row-body">
        {top ? (
          <>
            <div className="self-row-title">
              <span className="setup-badge">{top.name.replace('Setup ', '')}</span>
              <span className="self-row-label">{top.label}</span>
            </div>
            <WilsonBar
              share={top.frequency}
              ci={top.confidence.wilson95}
              showAxis={false}
              tone={top.confidence.verdict === 'real_habit' ? 'green' : top.confidence.verdict === 'mixed' ? 'amber' : 'blue'}
            />
            <div className="self-row-meta">
              <VerdictPill verdict={top.confidence.verdict} size="sm" />
              <span className="mono">
                {top.n}/{card.scope.rounds_with_setup} · {pct(top.frequency)} · CI {ci95(top.confidence.wilson95)} · {top.series_spread} series
              </span>
            </div>
          </>
        ) : (
          <div className="self-row-empty">
            No named setup — {card.scope.rounds_with_setup} setup rounds over {card.scope.series_n} series.
          </div>
        )}
        <div className="self-row-foot">
          {rec ? (
            <a className="self-vuln" href={paths.counter(slug, card.map)} title={card.recommended_reason ?? ''}>
              <span className="self-vuln-k mono">EXPOSED</span>
              <span className="self-vuln-site">{rec.site}</span>
              <span className="self-vuln-score mono">{rec.exposure_score.toFixed(0)}/100</span>
              <TierPill tier={rec.tier} />
            </a>
          ) : (
            <span className="self-vuln self-vuln--none mono">no exposure data</span>
          )}
          <span className="self-row-links">
            <a href={paths.playbook(slug, card.map)}>Playbook</a>
            <a href={paths.counter(slug, card.map)}>Counter</a>
            {top && <a href={paths.ghost(slug, card.map, top.name)}>Ghost</a>}
          </span>
        </div>
      </div>
    </article>
  );
}

export function SelfScout() {
  const indexState = useAsync(loadIndex, []);
  const geoState = useAsync(loadGeometry, []);
  const selfState = useAsync(loadSelfScout, []);
  const [cards, setCards] = useState<TeamCards | null>(null);

  useEffect(() => {
    const self = selfState.data;
    if (!self) return;
    let alive = true;
    const jobs: Promise<void>[] = [];
    const next: TeamCards = {};
    for (const team of self.teams) {
      next[team.slug] = {};
      for (const m of team.maps) {
        jobs.push(
          loadCard(team.slug, m.map).then((card) => {
            next[team.slug][m.map] = card;
          }),
        );
      }
    }
    Promise.all(jobs).then(() => {
      if (alive) setCards(next);
    });
    return () => {
      alive = false;
    };
  }, [selfState.data]);

  const alerts = useMemo(() => {
    if (!cards) return [];
    const list: { slug: string; team: string; map: string; mapDisplay: string; setup: ScoutCard['top_setups'][number] }[] = [];
    for (const [slug, byMap] of Object.entries(cards)) {
      for (const card of Object.values(byMap)) {
        for (const s of card.top_setups) {
          if (s.confidence.verdict === 'real_habit' || s.confidence.verdict === 'likely_habit') {
            list.push({ slug, team: card.team.name, map: card.map, mapDisplay: card.map_display, setup: s });
          }
        }
      }
    }
    const rank: Record<string, number> = { real_habit: 0, likely_habit: 1 };
    list.sort((a, b) => rank[a.setup.confidence.verdict] - rank[b.setup.confidence.verdict] || b.setup.frequency - a.setup.frequency);
    return list;
  }, [cards]);

  if (selfState.loading && !selfState.data) return <LoadingPanel label="Loading Self-Scout Mirror…" />;
  if (selfState.error || !selfState.data) {
    return <ErrorPanel title="Self-Scout index unavailable" message={selfState.error} onRetry={selfState.reload} />;
  }
  const self = selfState.data;
  const geo = geoState.data;
  const index = indexState.data;

  return (
    <div className="page selfscout-page">
      <div className="wrap">
        <Crumb items={[{ label: 'Opponents', href: paths.landing() }, { label: 'Self-Scout Mirror' }]} />

        <header className="page-head">
          <div className="page-head-main">
            <div className="eyebrow">
              <span className="eyebrow-idx">SELF-SCOUT MIRROR</span>
              <span>SAME ENGINE · OUR OWN DEFENCE · {self.teams.reduce((a, t) => a + t.maps.length, 0)} CARDS</span>
            </div>
            <h1 className="page-title">
              Know your own tells <span className="title-sep">before</span> <span className="title-map">they do.</span>
            </h1>
            <p className="page-headline">
              The Counter-Strat Compiler run on Cloud9 and Cloud9 GC&apos;s own defensive rounds: every habitual setup
              they will default to, how predictable it is, and which site an opponent would hit first.
            </p>
          </div>
          <div className="page-actions">
            <a className="btn btn--ghost" href={paths.landing()}>
              ← Opponent selector
            </a>
          </div>
        </header>

        {alerts.length > 0 && (
          <section className="alerts" aria-label="Predictable habits">
            <div className="alerts-k">
              <span className="eyebrow eyebrow--plain">PREDICTABILITY ALERTS</span>
              <span className="mono alerts-n">{alerts.length} real or likely habits in our own defence</span>
            </div>
            <div className="alerts-grid">
              {alerts.slice(0, 6).map((a) => (
                <a
                  key={`${a.slug}-${a.map}-${a.setup.name}`}
                  className="alert-card"
                  href={paths.ghost(a.slug, a.map, a.setup.name)}
                >
                  <div className="alert-card-top">
                    <VerdictPill verdict={a.setup.confidence.verdict} size="sm" />
                    <span className="mono alert-card-share">{pct(a.setup.frequency)}</span>
                  </div>
                  <div className="alert-card-team">{a.team} · {a.mapDisplay}</div>
                  <div className="alert-card-label">
                    {a.setup.name.replace('Setup ', '')} — {a.setup.label}
                  </div>
                  <div className="mono alert-card-meta">
                    {a.setup.n}/{a.setup.confidence.n} rounds · CI {ci95(a.setup.confidence.wilson95)} · {a.setup.series_spread} series
                  </div>
                </a>
              ))}
            </div>
          </section>
        )}

        <SectionHead
          index="01"
          kicker="SIDE-BY-SIDE MIRROR"
          title="Cloud9 · Cloud9 GC — self-vulnerability"
          aside={<span className="mono sec-formula">same confidence engine · same gap raster · same Scout Card JSON</span>}
        />

        {!cards ? (
          <LoadingPanel label="Loading Cloud9 & Cloud9 GC cards…" />
        ) : (
          <div className="self-grid">
            {self.teams.map((team) => {
              const teamCards = cards[team.slug] ?? {};
              const list = team.maps
                .map((m) => ({ map: m.map, card: teamCards[m.map] }))
                .filter((x): x is { map: string; card: ScoutCard } => Boolean(x.card));
              const defense = list.reduce((a, x) => a + x.card.scope.defense_rounds, 0);
              const habits = list.reduce(
                (a, x) => a + x.card.top_setups.filter((s) => s.confidence.verdict === 'real_habit').length,
                0,
              );
              return (
                <section key={team.slug} className="self-col" aria-label={`${team.name} Self-Scout Mirror`}>
                  <div className="self-col-head">
                    <div>
                      <div className="self-col-k mono">SELF-SCOUT · {list.length} MAPS</div>
                      <h2 className="self-col-name">{team.name}</h2>
                      <div className="self-col-meta mono">
                        {defense} defence rounds · {habits} real {habits === 1 ? 'habit' : 'habits'} on top setups
                      </div>
                    </div>
                    <a className="btn btn--ghost btn--sm" href={paths.playbook(team.slug, list[0]?.map ?? 'ascent')}>
                      Open playbook →
                    </a>
                  </div>
                  <div className="self-rows">
                    {list.map(({ map, card }) => (
                      <SelfMapRow key={map} card={card} geo={geo} index={index} slug={team.slug} />
                    ))}
                  </div>
                </section>
              );
            })}
          </div>
        )}

        <p className="coverage-note">
          Self-Scout cards are flagged <span className="tag tag--blue">MIRROR</span> in the same pack as the opponent cards —
          nothing is recomputed for Cloud9 or Cloud9 GC; the identical playbook, confidence and counter-strat engine reads
          our own defensive rounds.
        </p>
      </div>
    </div>
  );
}
