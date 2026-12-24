// Schema v2 — every visual is tied to the voice.
// episode.json (what the author writes)  --scripts/compose_scene.py-->  scene.json (what Remotion renders).
// See docs/QUY_TRINH_CHUAN.md §4 for the authoring guide.

export type OwlPose =
  | 'curious'
  | 'shocked'
  | 'pointing'
  | 'magnifier'
  | 'eureka'
  | 'sign'
  // v3.8 from the upstream repo (only usable once their beak pairs pass G5)
  | 'warning'
  | 'gavel'
  | 'book'
  | 'thumbsup'
  | 'sad'
  | 'celebrate';
/** scene entrance, transform only (v3.8) */
export type EnterAnim = 'pop_up' | 'slide_left' | 'slide_right' | 'zoom_slam' | 'flip_card' | 'drop_in' | 'morph' | 'reveal' | 'match_wipe';
export type RhubarbCue = 'A' | 'B' | 'C' | 'D' | 'E' | 'F' | 'G' | 'H' | 'X';
export type Tone = 'accent' | 'blue' | 'green' | 'dark' | 'light';

/** Anchor: a word fragment of the CURRENT phrase, written as spoken ("ba nghìn"). The element appears
 *  when that fragment is spoken. No anchor -> appears at the start of the phrase.
 *  "+1:combo" = the word "combo" in the NEXT phrase (+2: two phrases ahead) — for a card that opens in one
 *  sentence and completes in the next. NOT allowed on split sides: both sides of a comparison appear in the
 *  sentence that talks about them. The FIRST card of a new stack ("cards") always appears at the sentence start. */
export type Anchor = string | undefined;

export interface ImageSpec {
  src?: string; // path under remotion-app/public (derived from "pixabay" / "webSrc" when missing)
  /** v3.9: REAL photo — stock search words (English works best); scripts/pixabay_media.py tries the library, then
   *  Pixabay + Pexels, then "webSrc" / Wikimedia Commons, crops to `aspect`, writes credits.json. AI drawing last. */
  pixabay?: string;
  pixabayAlt?: string[]; // fallback queries
  /** 20/12/2026: real picture from the web (official site, real logo, real UI screenshot); licence is mandatory */
  webSrc?: { url: string; page?: string; author?: string; license: string; license_url?: string };
  wikimedia?: string | false; // Commons search words (default: the "pixabay" words); false = skip Commons
  subject?: string; // the ONE main object the picture must show (AI look)
  fallbackSrc?: string; // approved AI picture used before drawing a new one
  focus?: 'center' | 'top' | 'bottom' | 'left' | 'right'; // where the crop keeps the photo
  aspect: string; // declared slot aspect "W:H" (checked against the rendered slot)
  fit?: 'auto' | 'cover' | 'contain';
  meaning?: string; // what the image must show (for AI drawing + AI image check)
  forbid?: string[]; // what must NOT appear (e.g. "rising chart")
  draw?: string; // scene description for the image generator
}

interface CardBase {
  key?: string; // same key in a later phrase = same card, no re-entry animation
  at?: Anchor;
  /** v3.9: stamp slammed on the card's top-right corner at its anchor (default: after the card's last element) */
  stamp?: { text: string; at?: Anchor; tone?: 'red' | 'green' };
  /** v3.9 r2: the ONE or TWO strongest moments of the video (main shock number): springy entrance, stamp slam,
   *  VS wobble, screen shake. Everything else moves calmly (no bounce/shake). compose warns above 2. */
  emphasis?: boolean;
  /** r3 (image card): 2-layer parallax — photo and label drift in opposite directions */
  parallax?: boolean;
  /** v3.9 (stat / bigstat): red ellipse drawn round the value at its anchor */
  circle?: { at?: Anchor };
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
  /** op = how this item joins the previous one ('+','−','×','÷','=','→'); the connector drawn on screen comes
   *  ONLY from op. With numeric 'value' on every item compose_scene.py evaluates the chain and rejects a wrong '='. */
  items: Array<{ op?: '+' | '−' | '×' | '÷' | '=' | '→'; value?: string | number; display?: string; label: string; tone?: Tone; at?: Anchor }>;
}
/** old number crossed out, new number replaces it (at newAt) */
export interface StrikeCard extends CardBase {
  type: 'strike';
  /** r3: number morph (old whole number lifts away, new whole number rises in) instead of the strike line */
  morph?: boolean;
  label?: string;
  old: string;
  new: string;
  sub?: string;
  newAt?: Anchor;
}
/** horizontal bars; length = value / max value exactly (compose computes 'frac'); display must equal value */
export interface BarsCard extends CardBase {
  type: 'bars';
  title?: string;
  items: Array<{ label: string; value: number | string; display?: string; tone?: Tone; at?: Anchor }>;
}
export interface BeforeAfterSide {
  tag?: string; // default TRƯỚC / SAU
  label?: string;
  value?: string;
  image?: ImageSpec;
}
/** before -> arrow -> after; after lands at afterAt */
export interface BeforeAfterCard extends CardBase {
  type: 'beforeafter';
  title?: string;
  before: BeforeAfterSide;
  after: BeforeAfterSide;
  afterAt?: Anchor;
}
export interface SplitSide {
  title?: string;
  value?: string; // counter in one block, e.g. "9.000đ"
  image?: ImageSpec;
  logo?: string;
  lines?: string[]; // big text lines (F.title) for a side without a picture, e.g. ["6% phí giao dịch", "+ 3.000đ mỗi đơn"]
  pill?: string;
  desc?: string;
  /** v3.8 (upstream split_compare): icon tile (emoji/1–2 chars) instead of a stock photo for an abstract idea */
  icon?: string;
  iconLabel?: string;
  tone?: Tone;
  at?: Anchor;
}
export interface SplitCard extends CardBase {
  type: 'split';
  left: SplitSide;
  right: SplitSide;
  vs?: boolean; // VS badge — appears only when BOTH sides are on screen
  divider?: string; // text of the badge instead of "VS" (e.g. "SO VỚI")
}
/** v3.8 (upstream bar_threshold): vertical bars vs a dashed red threshold line; abstract numbers without a stock photo */
export interface BarThresholdCard extends CardBase {
  type: 'bar_threshold';
  title?: string;
  threshold: number | string; // same unit as the bar values
  thresholdLabel: string; // e.g. "NGƯỠNG 1 TỶ"
  max?: number | string; // top of the chart (default: 1.15 × the largest of bars/threshold)
  items: Array<{ label: string; value: number | string; display?: string; tone?: Tone; at?: Anchor }>;
  note?: string;
  noteAt?: Anchor;
}
/** v3.8 (upstream calcCard): a small spreadsheet; rows appear at their anchors, the result at resultAt */
export interface CalcCard extends CardBase {
  type: 'calc';
  title?: string;
  items: Array<{ label: string; value: string; highlight?: boolean; at?: Anchor }>;
  resultLabel: string;
  resultValue: string;
  resultAt?: Anchor;
}
/** KHÔNG cho Opus chọn (spec B2 mục 3): chữ to trên nền trơn, không hình — dry_check D8 cảnh báo. Giữ cho tập cũ. */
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

/** v3.9 motion graphics ----------------------------------------------------------------------------- */
export interface FlowNode { label?: string; logo?: string; icon?: string; at?: Anchor }
/** money / data flows A -> B: coins fly along a dashed arc in a loop; amount pill pops at amountAt */
export interface FlowCard extends CardBase {
  type: 'flow';
  title?: string;
  from: FlowNode;
  to: FlowNode;
  amount?: string;
  amountAt?: Anchor;
  coins?: number; // default 3
  coinSymbol?: string; // default "$"
  note?: string;
  noteAt?: Anchor;
  tone?: 'dark' | 'light';
}
/** real brand logos (remotion-app/public/logos, scripts/fetch_logo.py brand ...) fly in one by one */
export interface LogosCard extends CardBase {
  type: 'logos';
  title?: string;
  items: Array<{ logo?: string; icon?: string; name?: string; at?: Anchor }>;
  tone?: 'dark' | 'light';
}
/** paper invoice; rows print in order, a "mark" row gets a red ellipse */
export interface InvoiceCard extends CardBase {
  type: 'invoice';
  title?: string;
  seller?: string;
  items: Array<{ label: string; value: string; mark?: boolean; at?: Anchor; markAt?: Anchor }>;
  total?: { label: string; value: string };
  totalAt?: Anchor;
}
/** icon tiles that pop with a bounce */
export interface IconsCard extends CardBase {
  type: 'icons';
  title?: string;
  items: Array<{ icon: string; label: string; tone?: Tone; at?: Anchor }>;
}

/** r3 kinetic typography: big lines landing on their spoken words.
 *  KHÔNG cho Opus chọn (spec B2 mục 3): chỉ có chữ, không hình — dry_check D8 cảnh báo. Giữ cho tập cũ. */
export interface KineticCard extends CardBase {
  type: 'kinetic';
  items: Array<{ text: string; at?: Anchor; tone?: 'accent'; size?: 'small' }>;
  tone?: 'dark' | 'light';
}
/** r3 progress bar filling from the card's time to endAt (fraction "frac" of the bar, default full) */
export interface ProgressCard extends CardBase {
  type: 'progress';
  title?: string;
  label?: string;
  endLabel?: string;
  endAt?: Anchor;
  frac?: number;
}

export type CardSpec =
  | HeaderCard | StatCard | BigStatCard | ImageCard | StepsCard | SplitCard
  | QuestionCard | BoxesCard | PillsCard | VsCard | CtaCard | StrikeCard | BarsCard | BeforeAfterCard | BarThresholdCard | CalcCard
  | FlowCard | LogosCard | InvoiceCard | IconsCard | KineticCard | ProgressCard;

export interface PhraseSpec {
  text: string;
  /** v3.9 r2: scene entrance for a new scene (default rotation is calm: slide_left, slide_right, pop_up, drop_in);
   *  r3 layered: 'morph' (grows out of a point of the old scene, "morphFrom": [x, y] 0-1 of the card zone), 'reveal', 'match_wipe' */
  enter?: EnterAnim;
  morphFrom?: [number, number];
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
  bgmBatDau?: number;
  signTextLines?: [string, string];
  /** every number allowed on screen (G9). Numbers in cards/captions not in this list fail the build. */
  validNumbers?: Array<string | number>;
  /** internal sample (not published): script-review gate only warns */
  internalSample?: boolean;
  segments: SegmentConfig[];
}

// ---------------- scene.json (generated, do not edit) ----------------
export interface SceneImage extends ImageSpec {
  src: string;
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
  /** follow strip text, measured to fit one line (compose_scene.py) */
  followText?: string;
  newT?: number;
  afterT?: number;
  resultT?: number;
  noteT?: number;
  thresholdFrac?: number;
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
  /** set on the first beat of a new scene (compose_scene.py) */
  enter?: { anim: EnterAnim; t: number; from?: [number, number] };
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
