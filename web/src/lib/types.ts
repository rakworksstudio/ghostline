// Data contracts for the GHOSTLINE aggregate packs (web/public/packs/*.json).
// Every number rendered in the UI comes from these files — no invented stats.

export type Verdict = 'real_habit' | 'likely_habit' | 'mixed' | 'noise' | 'patch_drift' | 'no_data';

export interface PoolStats {
  series_processed: number;
  games: number;
  rounds: number;
  rounds_with_plant: number;
  rounds_with_setup_casts: number;
  setup_casts: number;
  setup_casts_by_kind: Record<string, number>;
  setup_casts_by_precision: Record<string, number>;
  setup_cast_time_s: { median: number; p90: number; max: number };
  validation: { series_checked: number; issues_total: number };
}

export interface MapMeta {
  display_name: string;
  uv: {
    formula: string;
    x_multiplier: number;
    y_multiplier: number;
    x_scalar_to_add: number;
    y_scalar_to_add: number;
  };
  sites: Record<string, { uv: [number, number] }>;
  spawns: Record<string, { uv: [number, number] }>;
}

export interface TopSetupSummary {
  name: string;
  label: string;
  n: number;
  frequency: number;
  series_spread: number;
  verdict: Verdict;
  wilson95: [number, number];
}

export interface MapSummary {
  href: string;
  map: string;
  map_display: string;
  defense_rounds: number;
  rounds_with_setup: number;
  series_n: number;
  top_setup: TopSetupSummary | null;
  recommended_site: string | null;
  recommended_reason: string | null;
  self_scout: boolean;
  headline: string;
}

export interface TeamIndex {
  id: string;
  name: string;
  slug: string;
  self_scout: boolean;
  maps: Record<string, MapSummary>;
}

export interface PackIndex {
  generated_at: string;
  project: string;
  source: string;
  pool: PoolStats;
  maps: Record<string, MapMeta>;
  teams: TeamIndex[];
  counts: { teams: number; cards: number; self_scout_cards: number; teams_with_self_scout: number };
  method: {
    playbook: Record<string, unknown>;
    counter: Record<string, unknown>;
  };
}

export interface GeometryMap {
  display_name: string;
  footprint: number[][][];
  sites: Record<string, [number, number]>;
  spawns: Record<string, [number, number]>;
  counts: { setup_casts?: number; attack_casts?: number; plants?: number; round_start?: number };
}

export interface GeometryPack {
  generated_at: string;
  grid_n: number;
  method: { source: string; footprint: string; notice: string };
  maps: Record<string, GeometryMap>;
}

export interface SplitHalf {
  status: string;
  n_first: number;
  n_second: number;
  share_first: number;
  share_second: number;
  ratio: number;
  reproduced: boolean;
}

export interface Concentration {
  distinct_series: number;
  distinct_games: number;
  top_series_id: string;
  top_series_hits: number;
  top_series_share: number;
  top_game_share: number;
  max_single_series_share: number;
  leave_top_series_out_share: number;
  warning: boolean;
}

export interface PrecisionInfo {
  high_n: number;
  low_n: number;
  unknown_n: number;
  low_share: number;
  weighted_share: number;
  effective_n: number;
  weighted_wilson95: [number, number];
  warning: boolean;
}

export interface PatchRow {
  patch: string;
  n: number;
  hits: number;
  share: number;
}

export interface PatchInfo {
  /** One row per patch in the card window — the pipeline emits objects, not bare ids. */
  patches: PatchRow[];
  drift: boolean | null;
  z: number | null;
  p_value: number | null;
  share_early: number | null;
  share_late: number | null;
  n_early: number;
  n_late: number;
  latest_patch: string | null;
  latest_share: number | null;
}

export interface Confidence {
  n: number;
  hits: number;
  share: number;
  wilson95: [number, number];
  ci_half_width: number;
  effective_n: number;
  precision_weighted_share: number;
  split_half: SplitHalf;
  concentration: Concentration;
  precision: PrecisionInfo;
  patch: PatchInfo;
  flags: string[];
  verdict: Verdict;
  is_habit: boolean;
  answer: string;
}

export interface SetupItem {
  ability: string;
  kind: string;
  label: string;
  role: string;
  share: number;
  n_rounds: number;
  n_casts: number;
  u: number;
  v: number;
  x: number;
  y: number;
  mean_t_s: number;
  spread_cm: number;
}

export interface RoundRef {
  series_id: string;
  game_id: string;
  game_number: number;
  round: number;
  date: string;
  event: string;
  patch: string;
  precision: string;
  defender_won: boolean;
  plant_site: string | null;
  similarity?: number | null;
}

export interface TopSetup {
  name: string;
  label: string;
  n: number;
  frequency: number;
  round_share: number;
  series_spread: number;
  site: string | null;
  confidence: Confidence;
  items: SetupItem[];
  medoid: RoundRef;
  evidence_rounds: RoundRef[];
}

export interface OtherSetup {
  name: string;
  label: string;
  n: number;
  frequency: number;
  series_spread: number;
  site: string | null;
  verdict: Verdict;
  wilson95: [number, number];
  flags: string[];
}

export interface SiteExposure {
  site: string;
  rounds: number;
  attack_rounds: number;
  attacker_wins: number;
  attacker_win_rate: number;
  wilson95: [number, number];
  utility_rounds: number;
  utility_cover_share: number;
  utility_items: number;
  exposure_score: number;
  tier: 'thin' | 'balanced' | 'stacked';
  confidence: Confidence | null;
}

export interface GapLane {
  rank: number;
  u: number;
  v: number;
  x: number;
  y: number;
  site: string;
  label: string;
  gap: number;
  coverage: number;
  traffic: number;
  rounds_through: number;
}

export interface GapMap {
  grid_n: number;
  coverage: number[];
  traffic: number[];
  gap: number[];
  gap_lanes: GapLane[];
  max_gap: number;
  method: { coverage: string; traffic: string; gap: string; ordering: string };
}

export interface ClearSpot {
  kind: string;
  against_setup: string;
  against_setup_label: string;
  ability: string;
  character: string;
  purpose: string;
  clears: string;
  u: number;
  v: number;
  x: number;
  y: number;
  n_casts: number;
  n_rounds: number;
  attacker_wins: number;
  attacker_win_rate: number;
  mean_t_s: number;
  spread_cm: number;
  evidence_rounds: { series_id: string; game_id: string; round: number }[];
}

export interface Claim {
  kind: string;
  claim: string;
  n: number;
  k: number | null;
  share: number | null;
  wilson95: [number, number] | null;
  verdict: Verdict | null;
  flags: string[];
  answer: string;
}

export interface ScoutCard {
  card_version: number;
  team: { id: string; name: string };
  map: string;
  map_display: string;
  self_scout: boolean;
  mirror: string;
  generated_at: string;
  scope: {
    defense_rounds: number;
    rounds_with_setup: number;
    series_n: number;
    events: string[];
    patches: string[];
    date_range: [string, string];
    precision_mix: Record<string, number>;
  };
  headline: string;
  top_setups: TopSetup[];
  other_setups: OtherSetup[];
  unclustered: { n: number; share_of_setup_rounds: number };
  site_exposure: SiteExposure[];
  recommended_site: string | null;
  recommended_reason: string | null;
  gap_map: GapMap;
  clear_spots: ClearSpot[];
  claims: Claim[];
  confidence_method: {
    wilson: string;
    split_half: string;
    concentration: string;
    precision_weights: Record<string, number>;
    patch_drift: string;
  };
}

export interface SelfScoutIndex {
  generated_at: string;
  description: string;
  teams: { id: string; name: string; slug: string; maps: { map: string; href: string; headline: string }[] }[];
}

// ------------------------------------------------------------------ ghost pack
// Compact demo excerpt — see pipeline/ghost_samples.py for the schema.
export type StandingRow = [side: 'd' | 'a', agent: string, player: string, u: number, v: number];
export type CastRow = [
  t: number,
  agent: string,
  player: string,
  ability: string,
  kind: 'placed' | 'thrown',
  u: number,
  v: number,
  aim_u: number,
  aim_v: number,
  precision: string,
  quality: string,
];
export type PlantRow = [u: number, v: number, site: string | null];

export interface GhostRoundExcerpt {
  series_id: string;
  game_id: string;
  game_number: number;
  round: number;
  date: string | null;
  event: string | null;
  patch: string | null;
  precision: string | null;
  defender_won: boolean | null;
  plant_site: string | null;
  medoid: boolean;
  similarity: number | null;
  standing: StandingRow[];
  casts: CastRow[];
  plant: PlantRow | null;
}

export interface GhostSetup {
  name: string;
  label: string;
  evidence_n: number;
  sampled_n: number;
  rounds: GhostRoundExcerpt[];
}

export interface GhostPack {
  v: number;
  notice: string;
  columns: Record<string, string>;
  team: string;
  team_slug: string;
  team_id: string;
  map: string;
  map_display: string;
  window_s: number;
  max_rounds_per_setup: number;
  ability_labels: Record<string, string>;
  setups: GhostSetup[];
}
