// Schema v2 — every visual is tied to the voice.
// episode.json (what the author writes)  --scripts/compose_scene.py-->  scene.json (what Remotion renders).
// See docs/QUY_TRINH_CHUAN.md §4 for the authoring guide.

export type OwlPose = 'curious' | 'shocked' | 'pointing' | 'magnifier' | 'eureka' | 'sign';
export type RhubarbCue = 'A' | 'B' | 'C' | 'D' | 'E' | 'F' | 'G' | 'H' | 'X';
export type Tone = 'accent' | 'blue' | 'green' | 'dark' | 'light';

/** Anchor: a word fragment of the CURRENT phrase, written as spoken ("ba nghìn"). The element appears
 *  when that fragment is spoken. No anchor -> appears at the start of the phrase.
 *  "+1:combo" = the word "combo" in the NEXT phrase (+2: two phrases ahead) — for a card that opens in one
 *  sentence and completes in the next. */
export type Anchor = string | undefined;

export interface ImageSpec {
  src: string; // path under remotion-app/public
  aspect: string; // declared slot aspect "W:H" (checked against the rendered slot)
  fit?: 'auto' | 'cover' | 'contain';
  meaning?: string; // what the image must show (for AI drawing + AI image check)
  forbid?: string[]; // what must NOT appear (e.g. "rising chart")
  draw?: string; // scene description for the image generator
}

interface CardBase {
  key?: string; // same key in a later phrase = same card, no re-entry animation
  at?: Anchor;
  grow?: number; // share of free height (default: image-bearing cards 1, others 0)
}

export interface HeaderCard extends CardBase {
  type: 'header';
  num?: string;
  icon?: string;
  title: string;
  pill?: string;
  pillTone?: Tone;
  subtitle?: string;
}
export interface StatCard extends CardBase {
  type: 'stat';
  title?: string;
  value: string; // "21%", "3.000đ", "7,5%", "200 triệu" — numeric part counts up, prefix/suffix kept in one block
  label?: string;
  pills?: string[];
  tone?: Tone;
  image?: ImageSpec;
  badge?: string;
}
export interface BigStatCard extends CardBase {
  type: 'bigstat';
  value: string;
  label?: string;
  sub?: string;
  tone?: Tone;
}
export interface ImageCard extends CardBase {
  type: 'image';
  image: ImageSpec;
  badge?: string;
}
export interface StepsCard extends CardBase {
  type: 'steps';
  title?: string;
  items: Array<{ symbol: string; label: string; tone?: Tone; at?: Anchor }>;
}
export interface SplitSide {
  title?: string;
  value?: string; // counter in one block, e.g. "9.000đ"
  image?: ImageSpec;
  logo?: string;
  pill?: string;
  desc?: string;
  tone?: Tone;
  at?: Anchor;
}
export interface SplitCard extends CardBase {
  type: 'split';
  left: SplitSide;
  right: SplitSide;
  vs?: boolean; // VS badge — appears only when BOTH sides are on screen
}
export interface QuestionCard extends CardBase {
  type: 'question';
  eyebrow?: string;
  text: string;
}
export interface BoxesCard extends CardBase {
  type: 'boxes';
  items: Array<{ label: string; title: string; tone?: Tone; at?: Anchor }>;
}
export interface PillsCard extends CardBase {
  type: 'pills';
  items: Array<{ text: string; tone?: Tone; at?: Anchor }>;
}
export interface VsCard extends CardBase {
  type: 'vs'; // VS badge between the previous and the next card; appears when both are on screen
}
export interface CtaCard extends CardBase {
  type: 'cta';
  commentSample: string;
  promptPill?: string;
  question: string;
  heartTarget?: number;
  heartNote?: string;
  follow?: boolean;
  typeAt?: Anchor; // start typing
  heartAt?: Anchor; // heart counter starts
  followAt?: Anchor;
}

export type CardSpec =
  | HeaderCard | StatCard | BigStatCard | ImageCard | StepsCard | SplitCard
  | QuestionCard | BoxesCard | PillsCard | VsCard | CtaCard;

export interface PhraseSpec {
  text: string;
  hl?: string[];
  pose?: OwlPose;
  pauseAfter?: number;
  cards?: CardSpec[]; // REPLACE the card stack from this phrase on
  addCards?: CardSpec[]; // APPEND to the current stack
}

export interface SegmentConfig {
  id: string;
  pose: OwlPose;
  pause?: number;
  boost_db?: number;
  phrases: PhraseSpec[];
}

export interface EpisodeConfig {
  schema: 2;
  id: string;
  channelName: string;
  channelHandle: string;
  channelTagline: string;
  voice?: string;
  voiceTempo?: number;
  bgmFile?: string;
  signTextLines?: [string, string];
  segments: SegmentConfig[];
}

// ---------------- scene.json (generated, do not edit) ----------------
export interface SceneImage extends ImageSpec {
  w: number;
  h: number;
  fitResolved: 'cover' | 'contain';
  bg: string; // edge colour of the picture, used behind `contain`
}
export type SceneCard = CardSpec & {
  key: string;
  t: number; // appear time (s)
  grow: number;
  vsT?: number;
  typeT?: number;
  sendT?: number;
  heartT?: number;
  followT?: number;
  // resolved per-item times are written back into items[].t / left.t / right.t
  [k: string]: any;
};
export interface SceneWord {
  w: string;
  start: number;
  end: number;
}
export interface SceneBeat {
  id: string;
  segment: string;
  start: number;
  end: number;
  caption: { text: string; hl: string[]; pose: OwlPose; start: number; end: number; words: SceneWord[] };
  cards: SceneCard[];
}
export interface Scene {
  schema: 2;
  id: string;
  fps: number;
  durationSec: number;
  frames: number;
  channelName: string;
  channelTagline: string;
  signTextLines: [string, string];
  beats: SceneBeat[];
  sfx: Array<{ t: number; file: string; vol: number }>;
  shakes: number[];
  probes: Array<{ key: string; beat: string; t: number; slot: string; src: string; aspect: string; sentence: string; meaning?: string; forbid?: string[] }>;
}
