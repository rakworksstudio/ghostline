// Readable VALORANT ability + agent names for the slugs that appear in the packs.
// (Playbook setup labels come from pipeline/playbook.py ABILITY_LABEL; attacker
// clear-spot abilities are mapped here.)

export const AGENT_NAME: Record<string, string> = {
  astra: 'Astra',
  breach: 'Breach',
  brimstone: 'Brimstone',
  chamber: 'Chamber',
  cypher: 'Cypher',
  deadlock: 'Deadlock',
  fade: 'Fade',
  gekko: 'Gekko',
  harbor: 'Harbor',
  iso: 'Iso',
  jett: 'Jett',
  'kay/o': 'KAY/O',
  killjoy: 'Killjoy',
  neon: 'Neon',
  omen: 'Omen',
  phoenix: 'Phoenix',
  raze: 'Raze',
  reyna: 'Reyna',
  sage: 'Sage',
  skye: 'Skye',
  sova: 'Sova',
  tejo: 'Tejo',
  viper: 'Viper',
  vyse: 'Vyse',
  waylay: 'Waylay',
  yoru: 'Yoru',
  unknown: 'Unknown',
};

export const ABILITY_NAME: Record<string, string> = {
  // setup utility
  trapwire: 'Cypher trip',
  'cyber-cage': 'Cypher cage',
  spycam: 'Cypher cam',
  alarmbot: 'Killjoy bot',
  nanoswarm: 'Killjoy swarm',
  turret: 'Killjoy turret',
  'arc-rose': 'Vyse rose',
  shear: 'Vyse shear',
  razorvine: 'Vyse vine',
  trademark: 'Chamber trap',
  'sonic-sensor': 'Deadlock sensor',
  gravnet: 'Deadlock net',
  'barrier-mesh': 'Deadlock wall',
  'barrier-orb': 'Sage wall',
  'recon-bolt': 'Sova recon',
  'owl-drone': 'Sova drone',
  haunt: 'Fade haunt',
  cove: 'Harbor cove',
  'high-tide': 'Harbor wall',
  'toxic-screen': 'Viper wall',
  'dark-cover': 'Omen smoke',
  // attacker / clear utility
  'poison-cloud': 'Viper toxic screen',
  prowler: 'Fade prowler',
  seize: 'Fade seize',
  'guided-salvo': 'Tejo guided salvo',
  'stealth-drone': 'Tejo stealth drone',
  'special-delivery': 'Tejo special delivery',
  'fault-line': 'Breach fault line',
  'zero-point': 'KAY/O zero point',
  'frag-ment': 'KAY/O frag/ment',
  'flash-drive': 'KAY/O flash drive',
  'guiding-light': 'Skye guiding light',
  trailblazer: 'Skye trailblazer',
  flashpoint: 'Breach flashpoint',
  aftershock: 'Breach aftershock',
  'shock-bolt': 'Sova shock bolt',
  stars: 'Astra stars',
  'nova-pulse': 'Astra nova pulse',
  'gravity-well': 'Astra gravity well',
  'blindside': 'Yoru blindside',
  curveball: 'Phoenix curveball',
  blaze: 'Phoenix blaze',
  'hot-hands': 'Phoenix hot hands',
  cloudburst: 'Jett cloudburst',
  'slow-orb': 'Sage slow orb',
  'blast-pack': 'Raze blast pack',
  'boom-bot': 'Raze boom bot',
  'paint-shells': 'Raze paint shells',
  'relay-bolt': 'Neon relay bolt',
  'snake-bite': 'Viper snake bite',
  'sky-smoke': 'Brimstone sky smoke',
  incendiary: 'Brimstone incendiary',
  'stim-beacon': 'Brimstone stim beacon',
  dizzy: 'Gekko dizzy',
  cascade: 'Harbor cascade',
  'storm-surge': 'Harbor storm surge',
  paranoia: 'Omen paranoia',
  'double-tap': 'Iso double tap',
  headhunter: 'Chamber headhunter',
  // macro / round-level
  plant: 'Spike plant',
};

export function agentName(slug: string): string {
  return AGENT_NAME[slug] ?? slug.replace(/(^|[-/])([a-z])/g, (_, a: string, b: string) => a + b.toUpperCase());
}

export function abilityName(slug: string, labels?: Record<string, string>): string {
  return labels?.[slug] ?? ABILITY_NAME[slug] ?? slug.replace(/-/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase());
}

export const PURPOSE_META: Record<string, { label: string; tone: string }> = {
  info: { label: 'Reveal / bait', tone: 'info' },
  destroy: { label: 'Destroy util', tone: 'destroy' },
  vision: { label: 'Block vision', tone: 'vision' },
  flash: { label: 'Flash angles', tone: 'flash' },
  space: { label: 'Take space', tone: 'space' },
  entry: { label: 'Entry', tone: 'entry' },
};

export const ROLE_ORDER = ['controller', 'initiator', 'sentinel', 'duelist'] as const;
