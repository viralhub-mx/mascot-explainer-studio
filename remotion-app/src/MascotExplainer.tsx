// Mascot Explainer — schema v2 renderer.
// Renders ONLY from active_episode/scene.json (built by scripts/compose_scene.py from episode.json + voice word timings).
// No hard-coded frame marks: every card / item / VS / counter starts at a time that came from the voice.
// Every font size / colour / zone comes from design_tokens.json (run_qa.py rejects literal fontSize numbers here).
import React from 'react';
import { AbsoluteFill, Audio, Img, Sequence, cancelRender, continueRender, delayRender, getInputProps, interpolate, spring as rSpring, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import sceneRaw from './active_episode/scene.json';
import lipsyncRaw from './active_episode/lipsync.json';
import beatsRaw from './active_episode/beats.json';
import mascotMeta from './mascot_meta.json';
import TOK from './design_tokens.json';
import { VungHienThi } from './khuon/HienThi';
import { KhungMoi } from './khuon/Khuon';
import { BuaVaoThe } from './khuon/BuaVaoThe';
import { theKhuon } from './khuon/tacDong';
import { boCucCua, soDo } from './khuon/kit';
import { EnterAnim, OwlPose, RhubarbCue, Scene, SceneBeat, SceneCard, SceneImage, Tone } from './types';

// Chạy nhiều tập cùng lúc (Sếp duyệt 20/12/2026): mỗi lệnh render nhận dữ liệu CỦA TẬP ĐÓ qua --props
// (scripts/active.py: scene, lipsync, beats, voiceSrc). Không có props (Studio, tsc) -> file mẫu trong active_episode/.
const INPUT = (() => {
  try {
    return (getInputProps() || {}) as Record<string, any>;
  } catch {
    return {} as Record<string, any>;
  }
})();
export const SCENE = (INPUT.scene ?? sceneRaw) as unknown as Scene;
/** khuôn mới: episode.json "khuon": "v5". Không khai = khuôn cũ, dựng y như trước. */
const KHUON_MOI = (SCENE as any).khuon === 'v5';
const VOICE_SRC: string = INPUT.voiceSrc || 'active_episode/voice.mp3';

// ---------- font: the REAL Be Vietnam Pro files (public/fonts, OFL), loaded before any frame is rendered ----------
// No silent fallback: if a weight fails to load or the browser does not report the family as ready, the render is
// cancelled (build fails) — run_qa G2c also checks the files and their Vietnamese glyph coverage.
export const FONT_FAMILY = 'Be Vietnam Pro';
const FONT_WEIGHTS: Array<[string, string]> = [['400', 'Regular'], ['600', 'SemiBold'], ['700', 'Bold'], ['800', 'ExtraBold'], ['900', 'Black']];
if (typeof document !== 'undefined' && !(window as any).__vhFontsLoading) {
  (window as any).__vhFontsLoading = true;
  const handle = delayRender('Loading Be Vietnam Pro');
  Promise.all(
    FONT_WEIGHTS.map(([weight, file]) =>
      new FontFace(FONT_FAMILY, `url(${staticFile(`fonts/BeVietnamPro-${file}.ttf`)}) format('truetype')`, { weight }).load().then((f) => {
        (document.fonts as any).add(f);
      }),
    ),
  )
    .then(() => document.fonts.ready)
    .then(() => {
      for (const [weight] of FONT_WEIGHTS) {
        if (!document.fonts.check(`${weight} 40px "${FONT_FAMILY}"`, 'Tiếng Việt đủ dấu ạ ỹ ữ ậ')) {
          throw new Error(`font ${FONT_FAMILY} ${weight} not available after load`);
        }
      }
      continueRender(handle);
    })
    .catch((e) => cancelRender(e));
}
const MOUTH_CUES = (((INPUT.lipsync ?? lipsyncRaw) as any).mouthCues || []) as Array<{ start: number; end: number; value: RhubarbCue }>;
const DOWNBEATS = (((INPUT.beats ?? beatsRaw) as any).downbeats_frame || []) as number[];

const F = TOK.font;
const C = TOK.color;
// v4.2 (Sếp 19/12/2026: không muốn hộp trắng trơn): màu hộp thẻ sáng theo chủ đề trong design_tokens.cardThemes.
// Chọn bằng design_tokens.cardTheme, hoặc --props '{"cardTheme":"b"}' khi render (ảnh so sánh Card-Gallery).
// Chỉ đổi NỀN hộp sáng; ô ảnh giữ nền riêng (ImageSlot), thẻ tối giữ C.dark, chữ giữ C.ink / C.inkSub.
type CardTheme = { bg: string; solid?: string; band?: number };
export const CARD_THEME_NAME: string = INPUT.cardTheme || (TOK as any).cardTheme || 'white';
const THEME: CardTheme = ((TOK as any).cardThemes || {})[CARD_THEME_NAME] || { bg: C.card };
const CARD_BG = THEME.bg;
const CARD_SOLID = THEME.solid || C.card;
const Z = TOK.zone;
/** vùng thẻ của một câu: khuôn cũ = design_tokens.zone; khuôn mới = theo bố cục B / C / A */
const zoneOf = (beat: SceneBeat) => {
  if (!KHUON_MOI) return { top: Z.top, left: Z.left, right: Z.right, height: Z.height };
  const r = soDo(boCucCua(beat)).the;
  return { top: r.y, left: r.x, right: 1080 - r.x - r.w, height: r.h };
};
const COUNT_SEC = Math.max(0, Math.min(0.3, TOK.timing.countUpSec));
const COUNT_FROM = Math.max(0.8, (TOK.timing as any).countFromFrac ?? 0.85);
// v3.9 r2 (Sếp soát 18/12/2026): the odometer roll showed WRONG numbers mid-way ("2¹%", "8 305", "80%") -> removed.
// A value is drawn at its FINAL digits from its first frame and only scales 0.6x -> 1x (+ ting); G15 OCRs every
// frame of the first second of every number and blocks any number that is not the declared value.
const NUM_POP_SEC = Math.max(0, Math.min(0.6, (TOK.timing as any).numPopSec ?? 0));
const MOTION_KIT = NUM_POP_SEC > 0;
const KB_SEC = (TOK.timing as any).kenBurnsSec ?? 7; // Ken Burns: slow zoom + pan over this many seconds
const RED = '#D9412E';
const clamp01 = (x: number) => Math.max(0, Math.min(1, x));
const hash = (s: string) => {
  let a = 7;
  for (let i = 0; i < s.length; i++) a = (a * 31 + s.charCodeAt(i)) >>> 0;
  return a;
};
const easeOut = (k: number) => 1 - Math.pow(1 - clamp01(k), 3);
/** v3.9 r2 (Sếp: "rung, giật không cần nhiều"): every entrance is CALM by default — 0 -> 1 eased in 0.45 s, no
 *  overshoot, no bounce. The springy versions (rSpring) are used only on a card with "emphasis": true (1-2 per video). */
const CALM_SEC = 0.45;
const spring = (o: { frame: number; fps: number; config?: any }) => easeOut(o.frame / (CALM_SEC * o.fps));

const TONE: Record<Tone, string> = { accent: C.accent, blue: C.blue, green: C.green, dark: C.dark, light: CARD_SOLID };
const POSE_FILE_MAP: Record<OwlPose, string> = {
  curious: 'mascot_1_curious',
  shocked: 'mascot_2_shocked',
  pointing: 'mascot_3_pointing',
  magnifier: 'mascot_4_magnifier',
  eureka: 'mascot_5_eureka',
  sign: 'mascot_6_sign',
  // v3.8 (upstream repo): registered, but G5 blocks an episode that uses a pose whose beak pair fails QC
  warning: 'mascot_7_warning',
  gavel: 'mascot_8_gavel',
  book: 'mascot_9_book',
  thumbsup: 'mascot_10_thumbsup',
  sad: 'mascot_11_sad',
  celebrate: 'mascot_12_celebrate',
};

const cardStyle: React.CSSProperties = {
  background: CARD_BG,
  borderRadius: 28,
  // theme "c": a thin colour strip along the top edge (inset shadow: no layout change), colour = --band of the card
  boxShadow: `${THEME.band ? `inset 0 ${THEME.band}px 0 var(--band, ${C.accent}), ` : ''}0 14px 36px rgba(31, 31, 31, 0.09), 0 2px 6px rgba(31, 31, 31, 0.04)`,
  border: '1.5px solid rgba(31, 31, 31, 0.07)',
};

// ---------- helpers ----------
type Ctx = { frame: number; fps: number; sec: number; debugSlot?: string };

const appear = (ctx: Ctx, t: number, damping = 13, stiffness = 200): React.CSSProperties => {
  const f = ctx.frame - Math.round(t * ctx.fps);
  if (f < 0) return { opacity: 0, visibility: 'hidden' };
  const p = spring({ frame: f, fps: ctx.fps, config: { damping, stiffness } });
  // v3.8: NO opacity ramp — a card is fully opaque from its first frame (round 4 showed an empty frame then a
  // ~30 % ghost frame at every scene change). Entrances move/scale only; G12 checks the frames.
  return {
    opacity: 1,
    transform: `translateY(${interpolate(p, [0, 1], [26, 0])}px) scale(${interpolate(p, [0, 1], [0.92, 1])})`,
  };
};

/** "21%" -> {prefix:'', num:21, suffix:'%'}; "3.000đ" -> 3000 + 'đ'; "7,5%" -> 7.5 (1 decimal) */
const parseValue = (v: string) => {
  const m = v.match(/^(.*?)(\d[\d.,]*)(.*)$/);
  if (!m) return null;
  const raw = m[2];
  const grouped = /^\d{1,3}(\.\d{3})+$/.test(raw);
  const decPart = raw.includes(',') ? raw.split(',')[1] : '';
  const num = Number((grouped ? raw.replace(/\./g, '') : raw).replace(',', '.'));
  return { prefix: m[1], num, suffix: m[3], decimals: decPart.length, grouped };
};
const formatNum = (n: number, decimals: number, grouped: boolean) => {
  const s = n.toFixed(decimals);
  const [i, d] = s.split('.');
  const ii = grouped ? i.replace(/\B(?=(\d{3})+(?!\d))/g, '.') : i;
  return d ? `${ii},${d}` : ii;
};
/** Only big money counts up ("200 triệu", "12.600đ"): short (<= 0.3 s) and from >= 80% of the true value.
 *  Small integers (<= 20), percentages, multipliers (x3) and ranks (#4) never count: the final value pops in. */
// v3 vòng 3: a 1 s frame grab still caught "19.997đ" mid-count, so NOTHING counts any more (countUpSec 0):
// every value pops in at its final value. Set timing.countUpSec > 0 to re-enable counting for big money.
const countsUp = (pv: NonNullable<ReturnType<typeof parseValue>>) =>
  COUNT_SEC > 0 && pv.num > 20 && !/^\s*%/.test(pv.suffix) && !/[x×#]\s*$/i.test(pv.prefix) && !/^\s*[x×]/i.test(pv.suffix);
const CountValue: React.FC<{ value: string; t: number; ctx: Ctx }> = ({ value, t, ctx }) => {
  const pv = parseValue(value);
  const f = ctx.frame - Math.round(t * ctx.fps);
  const bounce = f >= 0 ? spring({ frame: f, fps: ctx.fps, config: { damping: 8, stiffness: 260 } }) : 0;
  const pop: React.CSSProperties = { display: 'inline-block', whiteSpace: 'nowrap', transform: `scale(${interpolate(bounce, [0, 1], [1.35, 1])})` };
  if (MOTION_KIT) {
    const p = f >= 0 ? spring({ frame: f, fps: ctx.fps, config: { damping: 11, stiffness: 210 } }) : 0;
    return <span style={{ display: 'inline-block', whiteSpace: 'nowrap', transform: `scale(${interpolate(p, [0, 1], [0.6, 1])})` }}>{value}</span>;
  }
  if (!pv || !countsUp(pv)) return <span style={pop}>{value}</span>;
  const k = interpolate(ctx.sec, [t, t + COUNT_SEC], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const eased = COUNT_FROM + (1 - COUNT_FROM) * (1 - Math.pow(1 - k, 3));
  // whole value in ONE block: prefix + number + suffix share the same size and baseline
  return (
    <span style={{ whiteSpace: 'nowrap' }}>
      {pv.prefix}
      {k >= 1 ? formatNum(pv.num, pv.decimals, pv.grouped) : formatNum(pv.num * eased, pv.decimals, pv.grouped)}
      {pv.suffix}
    </span>
  );
};

/** v3.9 hand-drawn red ellipse around a value ("khoanh đỏ"), drawn in 0.45 s from t */
const CircleMark: React.FC<{ t: number; ctx: Ctx; inset?: string }> = ({ t, ctx, inset = '-16% -9%' }) => {
  const k = easeOut((ctx.sec - t) / 0.45);
  if (ctx.sec < t) return null;
  return (
    <div style={{ position: 'absolute', inset, pointerEvents: 'none', zIndex: 5 }}>
    <svg viewBox="0 0 200 100" preserveAspectRatio="none" style={{ width: '100%', height: '100%', overflow: 'visible', display: 'block' }}>
      <path d="M 18 58 C 10 20, 70 6, 112 8 C 168 10, 196 34, 190 58 C 184 86, 120 96, 80 92 C 34 88, 4 72, 22 40" fill="none" stroke={RED} strokeWidth={5.5} strokeLinecap="round" pathLength={100} strokeDasharray={100} strokeDashoffset={100 * (1 - k)} vectorEffect="non-scaling-stroke" />
    </svg>
    </div>
  );
};

/** v4 big red X drawn over a whole card (a group being negated: "không phải"), two strokes in 0.4 s */
const CrossMark: React.FC<{ t: number; ctx: Ctx }> = ({ t, ctx }) => {
  if (ctx.sec < t) return null;
  const k1 = easeOut((ctx.sec - t) / 0.2);
  const k2 = easeOut((ctx.sec - t - 0.18) / 0.2);
  return (
    <div style={{ position: 'absolute', inset: 0, pointerEvents: 'none', zIndex: 25, background: `rgba(245,241,232,${0.35 * k1})`, borderRadius: 28 }}>
      {/* pixel-space lines (no viewBox stretch, no non-scaling-stroke): pathLength dashes stay ONE solid stroke
          (Neon K5 v4: the X looked broken into 6 dashes) */}
      <svg width="100%" height="100%" style={{ display: 'block', overflow: 'visible' }}>
        <line x1="14%" y1="12%" x2="86%" y2="88%" stroke={RED} strokeWidth={14} strokeLinecap="round" pathLength={100} strokeDasharray="100 100" strokeDashoffset={100 * (1 - k1)} />
        {ctx.sec >= t + 0.18 && <line x1="86%" y1="12%" x2="14%" y2="88%" stroke={RED} strokeWidth={14} strokeLinecap="round" pathLength={100} strokeDasharray="100 100" strokeDashoffset={100 * (1 - k2)} />}
      </svg>
    </div>
  );
};

/** v4 Vietnam flag (drawn, not an emoji: an emoji flag can render as the letters "VN") */
const FlagVN: React.FC<{ size: number }> = ({ size }) => (
  <svg width={size} height={size * 0.68} viewBox="0 0 30 20" style={{ display: 'block', borderRadius: 4 }}>
    <rect width="30" height="20" fill="#DA251D" />
    <polygon points="15,4 16.18,7.64 20,7.64 16.91,9.88 18.09,13.52 15,11.28 11.91,13.52 13.09,9.88 10,7.64 13.82,7.64" fill="#FFFF00" />
  </svg>
);

/** v3.9 stamp ("tem đóng dấu"): slams from 2.4x to 1x, slightly rotated, at the card's top-right corner */
const Stamp: React.FC<{ s: any; ctx: Ctx; emph?: boolean }> = ({ s, ctx, emph }) => {
  const f = ctx.frame - Math.round(s.t * ctx.fps);
  if (f < 0) return null;
  // calm: settles from 1.15x, no turn; emphasis: slams from 2.4x (+ screen shake from compose)
  const p = emph ? rSpring({ frame: f, fps: ctx.fps, config: { damping: 12, stiffness: 260 } }) : 0.73 + 0.27 * spring({ frame: f, fps: ctx.fps });
  const col = s.tone === 'green' ? C.green : RED;
  return (
    <div style={{ position: 'absolute', top: -18, right: -10, zIndex: 20, transform: `rotate(${-10 + (emph ? (1 - p) * -8 : 0)}deg) scale(${interpolate(p, [0, 1], [2.4, 1])})`, transformOrigin: 'center' }}>
      <div style={{ border: `5px solid ${col}`, color: col, background: 'rgba(255,255,255,0.92)', borderRadius: 12, padding: '6px 18px', fontSize: F.label, fontWeight: 900, letterSpacing: 1.5, whiteSpace: 'nowrap', boxShadow: '0 6px 14px rgba(0,0,0,0.12)' }}>
        {s.text}
      </div>
    </div>
  );
};

/** v3.9 headline, word by word (0.07 s apart): every word is ON SCREEN and full size-ish from the card's first frame
 *  (r2: hidden / 0.6x words read as "GẦN … GẤP" and garbage in a frame grab) — each word only does a small hop. */
const WordPop: React.FC<{ text: string; t: number; ctx: Ctx; step?: number }> = ({ text, t, ctx, step = 0.07 }) => (
  <>
    {String(text)
      .split(' ')
      .map((w, i) => {
        const f = ctx.frame - Math.round((t + i * step) * ctx.fps);
        const p = f >= 0 ? spring({ frame: f, fps: ctx.fps, config: { damping: 10, stiffness: 260 } }) : 0;
        return (
          <span key={i} style={{ display: 'inline-block', transform: `translateY(${(1 - p) * 10}px)`, marginRight: '0.26em' }}>
            {w}
          </span>
        );
      })}
  </>
);

/** v4.2 (G18): a row built one by one is centred on the items ALREADY shown — an item not yet on takes no
 *  space, and grows in (flex 0 -> 1 in 0.4 s) on its word, so the others slide aside smoothly. */
const growIn = (ctx: Ctx, t: number, sec = 0.4): number => (ctx.sec < t ? 0 : easeOut((ctx.sec - t) / sec));

/** v4.2: big numbers shrink to fit their card (strike/bigstat >= 12 chars ran off the card) */
const fitFont = (base: number, text: string, widthPx = 860, em = 0.6) => Math.min(base, Math.floor(widthPx / (em * Math.max(1, String(text).length))));

/** steps connector: drawn from the declared operation, never hard-coded */
const OP_GLYPH: Record<string, string> = { '+': '+', '−': '−', '-': '−', '×': '×', x: '×', '÷': '÷', '=': '=', '→': '→' };

const Pill: React.FC<{ text: string; tone?: Tone; outline?: boolean; style?: React.CSSProperties }> = ({ text, tone = 'accent', outline, style }) => (
  <span
    style={{
      display: 'inline-block',
      padding: '9px 20px',
      borderRadius: 999,
      background: outline ? CARD_SOLID : TONE[tone],
      color: outline ? C.ink : tone === 'light' ? C.ink : '#FFFFFF',
      border: outline ? `2.5px solid ${C.ink}` : 'none',
      fontSize: F.pill,
      fontWeight: 800,
      letterSpacing: 0.2,
      lineHeight: 1.2,
      whiteSpace: 'nowrap',
      ...style,
    }}
  >
    {text}
  </span>
);

/** Image slot: fills its box; cover when the picture matches the slot aspect, else contain on the picture's own edge tone. */
const ImageSlot: React.FC<{ img: SceneImage; slotId: string; ctx: Ctx; badge?: string; radius?: number; style?: React.CSSProperties; t?: number; badgeShift?: number; kbBoost?: number }> = ({
  img,
  slotId,
  ctx,
  badge,
  radius = 16,
  style,
  t = 0,
  badgeShift = 0,
  kbBoost = 1,
}) => {
  const debug = ctx.debugSlot === slotId;
  // v3.9 Ken Burns: every still photo zooms 1.04 -> 1.14 and pans a little (direction seeded by the slot id),
  // only for `cover` pictures (a `contain` picture keeps its whole frame on screen)
  const h = hash(slotId);
  const kb = clamp01((ctx.sec - t) / KB_SEC);
  const kbOn = img.fitResolved === 'cover' && !debug;
  const kbScale = kbOn ? 1.04 + 0.1 * kb : 1;
  const kbX = kbOn ? (kbBoost > 1 ? 1 : h % 2 ? 1 : -1) * 2.2 * kbBoost * kb : 0;
  const kbY = kbOn ? ((h >> 1) % 2 ? 1 : -1) * 1.4 * kb : 0;
  return (
    <div style={{ position: 'relative', flex: 1, minHeight: 0, borderRadius: radius, overflow: 'hidden', background: debug ? '#FF00FF' : img.bg, ...style }}>
      {!debug && (
        <Img
          src={staticFile(img.src)}
          style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: img.fitResolved, objectPosition: 'center', transform: `translate(${kbX}%, ${kbY}%) scale(${kbScale})` }}
        />
      )}
      {badge && !debug && (
        <div style={{ position: 'absolute', bottom: 14, left: 14, right: 14, transform: `translateX(${badgeShift}px)` }}>
          <Pill text={badge} tone="accent" />
        </div>
      )}
    </div>
  );
};

// ---------- cards ----------
const HeaderCardView: React.FC<{ c: SceneCard; ctx: Ctx }> = ({ c, ctx }) => (
  <div style={{ ...cardStyle, padding: '24px 30px', height: '100%', boxSizing: 'border-box', display: 'flex', flexDirection: 'column', justifyContent: 'center' }}>
    <div style={{ display: 'flex', alignItems: 'center', gap: 18 }}>
      {c.num && <div style={{ fontSize: F.num, fontWeight: 900, color: C.accent, lineHeight: 1, letterSpacing: -2 }}>{c.num}</div>}
      {c.icon && (
        <div style={{ width: 72, height: 72, borderRadius: 18, background: '#FAF7F2', border: `2.5px solid ${C.ink}`, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: F.icon, flexShrink: 0 }}>
          {c.icon}
        </div>
      )}
      <div style={{ flex: 1 }}>
        <div style={{ fontSize: F.title, fontWeight: 900, color: C.ink, lineHeight: 1.15, marginBottom: c.pill ? 10 : 0 }}>{c.title}</div>
        {c.pill && <Pill text={c.pill} tone={c.pillTone || 'accent'} style={appear(ctx, c.t + 0.15, 11, 230)} />}
      </div>
    </div>
    {c.subtitle && <div style={{ marginTop: 12, fontSize: F.body, fontWeight: 600, color: C.inkSub, lineHeight: 1.3 }}>{c.subtitle}</div>}
  </div>
);

const StatCardView: React.FC<{ c: SceneCard; ctx: Ctx }> = ({ c, ctx }) => {
  const dark = c.tone === 'dark';
  const fg = dark ? '#FFFFFF' : C.ink;
  return (
    <div style={{ ...cardStyle, background: dark ? C.dark : CARD_BG, padding: '22px 26px', height: '100%', boxSizing: 'border-box', display: 'flex', flexDirection: 'column', gap: 14 }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 22 }}>
        <div style={{ position: 'relative', fontSize: F.stat, fontWeight: 900, color: C.accent, lineHeight: 1, letterSpacing: -3 }}>
          <CountValue value={c.value} t={c.t} ctx={ctx} />
          {c.circle && <CircleMark t={(c.circle as any).t} ctx={ctx} />}
        </div>
        <div style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: 10 }}>
          {c.title && <div style={{ fontSize: F.heading, fontWeight: 900, color: fg, lineHeight: 1.1 }}>{c.title}</div>}
          {c.label && <div style={{ fontSize: F.label, fontWeight: 800, color: dark ? '#D4D4D8' : C.inkSub, lineHeight: 1.2 }}>{c.label}</div>}
          {c.pills && (
            <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
              {(c.pills as string[]).map((p, i) => (
                <Pill key={i} text={p} tone={i === 0 ? 'accent' : 'light'} outline={i > 0} />
              ))}
            </div>
          )}
        </div>
      </div>
      {c.image && <ImageSlot img={c.image as SceneImage} slotId={c.key} ctx={ctx} badge={c.badge} t={c.t} />}
    </div>
  );
};

const BigStatView: React.FC<{ c: SceneCard; ctx: Ctx }> = ({ c, ctx }) => {
  const f = ctx.frame - Math.round(c.t * ctx.fps);
  const punch = f >= 0 ? (c.emphasis ? rSpring({ frame: f, fps: ctx.fps, config: { damping: 9, stiffness: 160 } }) : 0.75 + 0.25 * spring({ frame: f, fps: ctx.fps })) : 0;
  return (
    <div
      style={{
        ...cardStyle,
        background: CARD_BG,
        border: `5px solid ${C.accent}`,
        padding: '22px 28px',
        height: '100%',
        boxSizing: 'border-box',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        textAlign: 'center',
        gap: 8,
      }}
    >
      {c.label && <div style={{ fontSize: F.heading, fontWeight: 900, color: C.ink, letterSpacing: 0.5 }}><WordPop text={c.label} t={c.t} ctx={ctx} /></div>}
      {/* v4.2: lineHeight 1.18 + padding keep the dot under "ệ" ("triệu") off the line below; long values shrink */}
      <div style={{ position: 'relative', fontSize: fitFont(F.bigstat, String(c.value)), fontWeight: 900, color: C.accent, lineHeight: 1.18, paddingBottom: 6, letterSpacing: -5, whiteSpace: 'nowrap', transform: `scale(${interpolate(punch, [0, 1], [1.25, 1])})` }}>
        <CountValue value={c.value} t={c.t} ctx={ctx} />
        {c.circle && <CircleMark t={(c.circle as any).t} ctx={ctx} />}
      </div>
      {c.sub && <div style={{ fontSize: F.body, fontWeight: 700, color: C.inkSub, lineHeight: 1.3 }}>{c.sub}</div>}
    </div>
  );
};

/** r3 parallax (2 layers): the photo drifts one way (Ken Burns), its label layer drifts the other way, slower */
const parallaxX = (ctx: Ctx, c: SceneCard) => (c.parallax ? -18 * clamp01((ctx.sec - c.t) / KB_SEC) : 0);
const ImageCardView: React.FC<{ c: SceneCard; ctx: Ctx }> = ({ c, ctx }) => (
  <div style={{ ...cardStyle, background: C.dark, padding: 12, borderRadius: 24, height: '100%', boxSizing: 'border-box', display: 'flex', flexDirection: 'column' }}>
    <ImageSlot img={c.image as SceneImage} slotId={c.key} ctx={ctx} badge={c.badge} t={c.t} badgeShift={parallaxX(ctx, c)} kbBoost={c.parallax ? 1.6 : 1} />
  </div>
);

/** v4.3: while only 1–2 steps are shown the boxes are ~200 px tall with one small line — the text
 *  grows with fewer shown steps (1 step: circle beside a large label), so the box never looks empty */
const StepsView: React.FC<{ c: SceneCard; ctx: Ctx }> = ({ c, ctx }) => {
  const shown = (c.items as any[]).filter((st) => growIn(ctx, st.t) > 0).length;
  const one = shown <= 1;
  const labelSize = one ? Math.round(F.title * 1.25) : shown === 2 ? F.title : F.label;
  return (
  <div style={{ height: '100%', display: 'flex', flexDirection: 'column', gap: 12, justifyContent: 'center' }}>
    {c.title && <div style={{ fontSize: F.heading, fontWeight: 900, color: C.ink, paddingLeft: 6 }}>{c.title}</div>}
    <div style={{ display: 'flex', alignItems: 'stretch', justifyContent: 'center', gap: 10, flex: 1 }}>
      {(c.items as any[]).map((st, i) => {
        const lit = ctx.sec >= st.t;
        const col = TONE[(st.tone as Tone) || 'accent'];
        const pop = lit ? spring({ frame: ctx.frame - Math.round(st.t * ctx.fps), fps: ctx.fps, config: { damping: 11, stiffness: 220 } }) : 0;
        const g = growIn(ctx, st.t);
        if (g <= 0) return null; // v4.2: no ghost step waiting on the right — the row stays centred on the shown steps
        return (
          <div
            key={i}
            style={{
              ...cardStyle,
              flex: g,
              minWidth: 0,
              overflow: 'hidden',
              textAlign: 'center',
              border: `3px solid ${lit ? col : 'rgba(31,31,31,0.14)'}`,
              opacity: lit ? 1 : 0.35,
              transform: `scale(${lit ? interpolate(pop, [0, 1], [0.9, 1]) : 0.96})`,
              display: 'flex',
              flexDirection: one ? 'row' : 'column',
              justifyContent: 'center',
              alignItems: 'center',
              gap: one ? 22 : 10,
              padding: one ? '16px 28px' : '16px 8px',
            }}
          >
            <div style={{ width: one ? 72 : 54, height: one ? 72 : 54, flex: '0 0 auto', borderRadius: 99, background: col, color: '#FFF', fontSize: one ? F.title : F.heading, fontWeight: 900, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              {i === 0 ? i + 1 : OP_GLYPH[st.op] ?? st.op}
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', alignItems: one ? 'flex-start' : 'center', gap: 8, textAlign: one ? 'left' : 'center', minWidth: 0 }}>
              {st.value !== undefined && <div style={{ fontSize: labelSize, fontWeight: 900, color: C.accent, lineHeight: 1, whiteSpace: 'nowrap' }}>{st.display ?? st.value}</div>}
              <div style={{ fontSize: labelSize, fontWeight: 900, color: C.ink, lineHeight: 1.15 }}>{st.label}</div>
            </div>
          </div>
        );
      })}
    </div>
  </div>
  );
};

const SplitView: React.FC<{ c: SceneCard; ctx: Ctx }> = ({ c, ctx }) => {
  const side = (s: any, which: 'left' | 'mid' | 'right') => {
    const dark = (s.tone || (which === 'left' ? 'dark' : 'light')) === 'dark';
    return (
      <div
        style={{
          ...(dark ? {} : cardStyle),
          flex: 1,
          minWidth: 0,
          background: dark ? C.dark : CARD_BG,
          color: dark ? '#FFF' : C.ink,
          borderRadius: 26,
          padding: 20,
          border: dark ? 'none' : `3px solid ${C.green}`,
          display: 'flex',
          flexDirection: 'column',
          gap: s.image ? 12 : 22,
          // a side without a picture centres its content: no white block under a short text
          justifyContent: s.image ? 'flex-start' : 'center',
          alignItems: s.image ? 'stretch' : 'center',
          textAlign: s.image ? 'left' : 'center',
          boxSizing: 'border-box',
          ...appear(ctx, s.t, 13, 190),
        }}
      >
        {s.title && <div style={{ fontSize: F.heading, fontWeight: 900, lineHeight: 1.1 }}>{s.title}</div>}
        {s.value && (
          <div style={{ fontSize: F.stat * 0.75, fontWeight: 900, color: C.accent, lineHeight: 1, letterSpacing: -2 }}>
            <CountValue value={s.value} t={s.t} ctx={ctx} />
          </div>
        )}
        {s.logo && (
          // v3.8 (upstream): a logo on a dark side sits in a white rounded box so a dark logo never disappears
          <div style={{ alignSelf: s.image ? 'flex-start' : 'center', transform: `translateY(${Math.sin(ctx.sec * 2.4 + (which === 'left' ? 0 : 1.6)) * 4}px)`, ...(dark ? { background: '#FFFFFF', borderRadius: 14, padding: 8 } : {}) }}>
            <Img src={staticFile(s.logo)} style={{ height: s.image ? 56 : 110, width: 'auto', maxWidth: '100%', objectFit: 'contain', display: 'block' }} />
          </div>
        )}
        {s.icon && (
          // v3.8 (upstream split_compare): icon tile instead of a stock photo for an abstract idea
          <div style={{ alignSelf: 'stretch', borderRadius: 18, background: dark ? 'rgba(255,255,255,0.06)' : '#F3F6EF', border: `2px solid ${dark ? 'rgba(255,255,255,0.12)' : C.green}`, padding: '22px 12px', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 12 }}>
            <div style={{ width: 96, height: 96, borderRadius: 24, background: dark ? C.accent : C.green, color: '#FFF', fontSize: F.icon * 1.2, fontWeight: 900, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>{s.icon}</div>
            {s.iconLabel && <div style={{ fontSize: F.label, fontWeight: 800, color: dark ? '#E4E4E7' : C.green, textAlign: 'center' }}>{s.iconLabel}</div>}
          </div>
        )}
        {(s.lines as string[] | undefined)?.map((ln, k) => (
          <div key={k} style={{ fontSize: F.title, fontWeight: 900, lineHeight: 1.15, color: k === 0 ? C.accent : dark ? '#FFF' : C.ink }}>
            {ln}
          </div>
        ))}
        {s.image && <ImageSlot img={s.image as SceneImage} slotId={`${c.key}.${which}`} ctx={ctx} radius={14} t={s.t} />}
        {s.pill && (
          <div>
            <Pill text={s.pill} tone={dark ? 'accent' : 'green'} />
          </div>
        )}
        {s.desc && <div style={{ fontSize: F.body, color: dark ? '#E4E4E7' : C.inkSub, fontWeight: 700, lineHeight: 1.25 }}>{s.desc}</div>}
      </div>
    );
  };
  // v4: a 3rd picture ("mid") of a group; a side with a later word grows into the row on its word
  const grow = (s: any, el: React.ReactNode, k: string) => {
    if (!s || ctx.sec < s.t) return null;
    const g = easeOut((ctx.sec - s.t) / 0.4);
    return g >= 1 ? el : <div key={k} style={{ display: 'flex', flex: g, minWidth: 0 }}>{el}</div>;
  };
  const row = (
    <div style={{ display: 'flex', gap: 16, position: 'relative', flex: 1, minHeight: 0 }}>
      {side(c.left, 'left')}
      {c.mid && grow(c.mid, side(c.mid, 'mid'), 'mid')}
      {c.vsT !== undefined && <VsBadge ctx={ctx} t={c.vsT} text={c.divider} emph={!!c.emphasis} style={{ position: 'absolute', left: '50%', top: '42%', marginLeft: -42, marginTop: -42 }} />}
      {c.mid ? grow(c.right, side(c.right, 'right'), 'right') : side(c.right, 'right')}
    </div>
  );
  // v4: a split WITHOUT compare is a group of pictures side by side under one label ("NHIỀU NGƯỜI TƯỞNG…")
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 12, height: '100%' }}>
      {c.label && <div style={{ fontSize: F.heading, fontWeight: 900, color: C.ink, textAlign: 'center' }}>{c.label}</div>}
      {row}
    </div>
  );
};

const VsBadge: React.FC<{ ctx: Ctx; t: number; text?: string; style?: React.CSSProperties; emph?: boolean }> = ({ ctx, t, text, style, emph }) => {
  const f = ctx.frame - Math.round(t * ctx.fps);
  if (f < 0) return null; // VS never shows before both sides are on screen (time computed in compose_scene.py)
  const p = emph ? rSpring({ frame: f, fps: ctx.fps, config: { damping: 8, stiffness: 240 } }) : 0.7 + 0.3 * spring({ frame: f, fps: ctx.fps });
  const w = emph ? 1 : 0; // wobble + pulse only on an emphasis card
  return (
    <div
      style={{
        width: 84,
        height: 84,
        borderRadius: 99,
        background: C.card,
        border: `4px solid ${C.dark}`,
        color: C.dark,
        fontSize: String(text || 'VS').length > 2 ? F.vs * 0.62 : F.vs,
        fontWeight: 900,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        zIndex: 10,
        boxShadow: '0 8px 18px rgba(0,0,0,0.16)',
        // v3.9: after landing the badge shakes (decaying wobble), then keeps a slow pulse
        transform: `scale(${interpolate(p, [0, 1], [2.2, 1]) + w * 0.04 * Math.sin(f * 0.25)}) rotate(${w * (interpolate(p, [0, 1], [-25, 0]) + 9 * Math.sin(f * 1.1) * Math.exp(-f / 10))}deg)`,
        opacity: 1,
        ...style,
      }}
    >
      {text || 'VS'}
    </div>
  );
};

/** strike: the old number is crossed out, then the new number replaces it (at newT) */
/** v3.9 r3 number morph: the OLD value (whole) lifts and shrinks to nothing while the NEW value (whole) rises into its
 *  place — two complete, declared numbers at every frame, never a digit in between (G15). */
const NumberMorph: React.FC<{ c: SceneCard; ctx: Ctx }> = ({ c, ctx }) => {
  const k = easeOut((ctx.sec - (c.newT! - 0.15)) / 0.5);
  return (
    <div style={{ ...cardStyle, border: `5px solid ${C.accent}`, padding: '22px 28px', height: '100%', boxSizing: 'border-box', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 10, textAlign: 'center' }}>
      {c.label && <div style={{ fontSize: F.heading, fontWeight: 900, color: C.ink }}>{c.label}</div>}
      <div style={{ position: 'relative', width: '100%', height: fitFont(F.bigstat * 0.8, String(c.new).length > String(c.old).length ? String(c.new) : String(c.old)) * 1.35 }}>
        {k < 1 && (
          <div style={{ position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: fitFont(F.bigstat * 0.8, String(c.old)), fontWeight: 900, color: C.ink, letterSpacing: -4, whiteSpace: 'nowrap', transform: `translateY(${-90 * k}px) scale(${1 - k})` }}>
            {c.old}
          </div>
        )}
        {k > 0 && (
          <div style={{ position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: fitFont(F.bigstat * 0.8, String(c.new)), fontWeight: 900, color: C.accent, letterSpacing: -4, whiteSpace: 'nowrap', transform: `translateY(${90 * (1 - k)}px) scale(${0.35 + 0.65 * k})` }}>
            {c.new}
          </div>
        )}
      </div>
      {c.sub && <div style={{ fontSize: F.body, fontWeight: 700, color: C.inkSub, lineHeight: 1.3, ...appear(ctx, c.newT! + 0.15) }}>{c.sub}</div>}
    </div>
  );
};

const StrikeView: React.FC<{ c: SceneCard; ctx: Ctx }> = ({ c, ctx }) => {
  if (c.morph) return <NumberMorph c={c} ctx={ctx} />;
  const line = interpolate(ctx.sec, [c.newT! - 0.35, c.newT! - 0.05], [0, 100], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const isNew = ctx.sec >= c.newT!;
  return (
    <div style={{ ...cardStyle, border: `5px solid ${C.accent}`, padding: '22px 28px', height: '100%', boxSizing: 'border-box', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 10, textAlign: 'center' }}>
      {c.label && <div style={{ fontSize: F.heading, fontWeight: 900, color: C.ink }}>{c.label}</div>}
      <div style={{ position: 'relative', fontSize: fitFont(F.stat, String(c.old)), fontWeight: 900, color: isNew ? C.inkSub : C.ink, lineHeight: 1.15, opacity: isNew ? 0.55 : 1, whiteSpace: 'nowrap' }}>
        {c.old}
        {/* v4.2: nothing drawn before the strike starts (was a 16 px stub left of the old number) */}
        {line > 0 && <div style={{ position: 'absolute', left: -8, top: '52%', height: 10, width: `calc(${line}% + ${0.16 * line}px)`, background: C.accent, borderRadius: 6, transform: 'rotate(-4deg)' }} />}
      </div>
      <div style={{ fontSize: fitFont(F.bigstat * 0.8, String(c.new)), fontWeight: 900, color: C.accent, lineHeight: 1.18, letterSpacing: -4, whiteSpace: 'nowrap', ...appear(ctx, c.newT!, 9, 240) }}>
        <CountValue value={String(c.new)} t={c.newT!} ctx={ctx} />
      </div>
      {c.sub && <div style={{ fontSize: F.body, fontWeight: 700, color: C.inkSub, lineHeight: 1.3, ...appear(ctx, c.newT! + 0.15) }}>{c.sub}</div>}
    </div>
  );
};

/** bars: lengths are the exact ratio value / max (frac computed in compose_scene.py) */
const BarsView: React.FC<{ c: SceneCard; ctx: Ctx }> = ({ c, ctx }) => (
  <div style={{ ...cardStyle, padding: '24px 28px', height: '100%', boxSizing: 'border-box', display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 22 }}>
    {c.title && <div style={{ fontSize: F.heading, fontWeight: 900, color: C.ink }}>{c.title}</div>}
    {(c.items as any[]).map((b, i) => {
      const col = TONE[(b.tone as Tone) || (i === 0 ? 'dark' : 'accent')];
      const f = ctx.frame - Math.round(b.t * ctx.fps);
      const grow = f >= 0 ? spring({ frame: f, fps: ctx.fps, config: { damping: 16, stiffness: 140 } }) : 0;
      return (
        <div key={i} style={{ display: 'flex', flexDirection: 'column', gap: 8, ...appear(ctx, b.t, 13, 200) }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', gap: 12 }}>
            <span style={{ fontSize: F.label, fontWeight: 800, color: C.inkSub }}>{b.label}</span>
            <span style={{ fontSize: F.num * 0.75, fontWeight: 900, color: col, whiteSpace: 'nowrap' }}>{b.display ?? b.value}</span>
          </div>
          <div style={{ height: 46, borderRadius: 12, background: 'rgba(31,31,31,0.06)', overflow: 'hidden' }}>
            <div style={{ height: '100%', width: `${100 * b.frac * Math.min(1, grow)}%`, background: col, borderRadius: 12 }} />
          </div>
        </div>
      );
    })}
  </div>
);

/** v3.8 bar_threshold (upstream): vertical bars against a dashed red threshold line; heights = value / maxValue
 *  (compose_scene.py computes frac and checks display == value); a bar above the threshold is outlined red */
const BarThresholdView: React.FC<{ c: SceneCard; ctx: Ctx }> = ({ c, ctx }) => {
  const RED = '#EF4444';
  const th = Number(c.thresholdFrac);
  return (
    <div style={{ ...cardStyle, background: C.dark, color: '#FFF', padding: '24px 28px', height: '100%', boxSizing: 'border-box', display: 'flex', flexDirection: 'column', gap: 14 }}>
      {c.title && <div style={{ fontSize: F.label, fontWeight: 800, color: C.accent, letterSpacing: 0.8 }}>{c.title}</div>}
      <div style={{ position: 'relative', flex: 1, minHeight: 200, display: 'flex', alignItems: 'flex-end', justifyContent: 'space-around', gap: 20, paddingBottom: 44 }}>
        <div style={{ position: 'absolute', left: 0, right: 0, bottom: `calc(44px + (100% - 44px - 40px) * ${th})`, borderTop: `3px dashed ${RED}`, zIndex: 4, ...appear(ctx, c.t, 10, 220) }}>
          <span style={{ position: 'absolute', left: 0, top: -36, background: RED, color: '#FFF', fontSize: F.label * 0.8, fontWeight: 900, padding: '4px 12px', borderRadius: 999, whiteSpace: 'nowrap' }}>{c.thresholdLabel}</span>
        </div>
        {(c.items as any[]).map((b, i) => {
          const f = ctx.frame - Math.round(b.t * ctx.fps);
          const p = f >= 0 ? spring({ frame: f, fps: ctx.fps, config: { damping: 13, stiffness: 150 } }) : 0;
          const over = Number(b.frac) > th;
          const col = TONE[(b.tone as Tone) || (over ? 'accent' : 'blue')];
          return (
            <div key={i} style={{ flex: 1, height: '100%', display: 'flex', flexDirection: 'column', justifyContent: 'flex-end', alignItems: 'center', position: 'relative', zIndex: 2 }}>
              <div style={{ fontSize: F.num * 0.7, fontWeight: 900, color: over ? '#FCA5A5' : '#FFF', marginBottom: 8, whiteSpace: 'nowrap', opacity: interpolate(p, [0.4, 1], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }) }}>{b.display ?? b.value}</div>
              <div style={{ width: '100%', maxWidth: 150, height: `calc((100% - 40px) * ${Number(b.frac) * Math.min(1, p)})`, minHeight: 6, background: col, borderRadius: '14px 14px 4px 4px', border: over ? '3px solid #FCA5A5' : 'none', boxSizing: 'border-box' }} />
              <div style={{ position: 'absolute', bottom: -38, fontSize: F.label * 0.85, fontWeight: 800, color: '#D4D4D8', textAlign: 'center', whiteSpace: 'nowrap' }}>{b.label}</div>
            </div>
          );
        })}
      </div>
      {c.note && <div style={{ background: 'rgba(239,68,68,0.16)', border: `1.5px solid ${RED}`, borderRadius: 14, padding: '10px 16px', textAlign: 'center', fontSize: F.label, fontWeight: 900, color: '#FCA5A5', ...appear(ctx, c.noteT ?? c.t, 12, 200) }}>{c.note}</div>}
    </div>
  );
};

/** v3.8 calc (upstream calcCard): a small spreadsheet — rows appear at their anchors, the result lands at resultT */
const CalcView: React.FC<{ c: SceneCard; ctx: Ctx }> = ({ c, ctx }) => {
  const shown = ctx.sec >= c.resultT!;
  return (
    // v4 (Sếp): a light sheet like the rest of the video; only the result cell is a coloured strip
    <div style={{ ...cardStyle, position: 'relative', background: CARD_BG, color: C.ink, padding: '24px 28px', height: '100%', boxSizing: 'border-box', display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 12 }}>
      {c.title && <div style={{ fontSize: F.label, fontWeight: 800, color: C.accent, letterSpacing: 1 }}>{c.title}</div>}
      {(c.items as any[]).map((r, i) => (
        <div key={i} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 16, fontSize: F.body, fontWeight: 700, color: C.inkSub, borderBottom: '2px dashed rgba(31,31,31,0.15)', paddingBottom: 10, ...appear(ctx, r.t, 12, 210) }}>
          <span>{r.label}</span>
          <span style={{ fontWeight: 900, color: r.highlight ? C.accent : C.ink, whiteSpace: 'nowrap' }}>{r.value}</span>
        </div>
      ))}
      <div style={{ marginTop: 6, background: shown ? C.green : 'rgba(31,31,31,0.06)', borderRadius: 16, padding: '14px 20px', display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 16 }}>
        <span style={{ fontSize: F.label, fontWeight: 800, color: shown ? '#FFF' : C.ink }}>{c.resultLabel}</span>
        <span style={{ fontSize: F.num * 0.8, fontWeight: 900, color: '#FFF', whiteSpace: 'nowrap', ...(shown ? appear(ctx, c.resultT!, 9, 240) : {}) }}>
          {shown ? (c.morphIn ? String(c.resultValue) : <CountValue value={String(c.resultValue)} t={c.resultT!} ctx={ctx} />) : c.morphIn ? '' : '? ? ?'}
        </span>
      </div>
      {c.circle && (
        <div style={{ position: 'absolute', left: 0, right: 0, bottom: 24, height: 84, pointerEvents: 'none' }}>
          <CircleMark t={(c.circle as any).t} ctx={ctx} inset="-8% 2% -8% 52%" />
        </div>
      )}
      {c.morphIn && ctx.sec >= c.morphIn.t && !shown && (() => {
        // v4 morph: the amount pill of the previous flow (same object, same place: top centre of the card zone) flies
        // WHOLE into the result cell, shrinking from the pill size to the cell size; the cell takes it at resultT
        const e = easeOut((ctx.sec - c.morphIn.t) / (c.resultT! - c.morphIn.t));
        return (
          <div style={{ position: 'absolute', left: `${50 + 22 * e * e * e}%`, top: `${2 + e * 76}%`, transform: `translate(-50%, 0) scale(${1 - 0.1 * e})`, transformOrigin: 'center', background: C.accent, color: '#FFF', fontSize: F.title, fontWeight: 900, padding: '8px 26px', borderRadius: 999, whiteSpace: 'nowrap', boxShadow: '0 6px 14px rgba(0,0,0,0.25)', zIndex: 8 }}>
            {c.morphIn.text}
          </div>
        );
      })()}
    </div>
  );
};

/** before -> after with an arrow; the after side lands at afterT */
const BeforeAfterView: React.FC<{ c: SceneCard; ctx: Ctx }> = ({ c, ctx }) => {
  const box = (s: any, after: boolean, t: number) => (
    <div style={{ ...cardStyle, flex: 1, minWidth: 0, padding: 20, display: 'flex', flexDirection: 'column', gap: 10, alignItems: 'center', justifyContent: 'center', textAlign: 'center', boxSizing: 'border-box', border: `4px solid ${after ? C.green : 'rgba(31,31,31,0.25)'}`, ...appear(ctx, t, 12, 200) }}>
      <span style={{ fontSize: F.label, fontWeight: 900, color: after ? C.green : C.inkSub, letterSpacing: 0.5 }}>{s.tag ?? (after ? 'SAU' : 'TRƯỚC')}</span>
      {s.image && <ImageSlot img={s.image as SceneImage} slotId={`${c.key}.${after ? 'after' : 'before'}`} ctx={ctx} radius={14} style={{ width: '100%' }} t={t} />}
      {s.value && <div style={{ fontSize: Math.min(F.num, Math.round(380 / (0.62 * String(s.value).length))), fontWeight: 900, color: after ? C.accent : C.ink, lineHeight: 1, whiteSpace: 'nowrap' }}><CountValue value={String(s.value)} t={t} ctx={ctx} /></div>}
      {s.label && <div style={{ fontSize: F.body, fontWeight: 800, color: C.ink, lineHeight: 1.2 }}>{s.label}</div>}
    </div>
  );
  return (
    <div style={{ height: '100%', display: 'flex', flexDirection: 'column', gap: 12 }}>
      {c.title && <div style={{ fontSize: F.heading, fontWeight: 900, color: C.ink, paddingLeft: 6 }}>{c.title}</div>}
      <div style={{ flex: 1, display: 'flex', alignItems: 'stretch', gap: 10, minHeight: 0 }}>
        {box(c.before, false, c.t)}
        <div style={{ alignSelf: 'center', fontSize: F.stat * 0.7, fontWeight: 900, color: C.accent, ...appear(ctx, c.afterT! - 0.1, 10, 240) }}>→</div>
        {box(c.after, true, c.afterT!)}
      </div>
    </div>
  );
};

const QuestionView: React.FC<{ c: SceneCard; ctx?: Ctx }> = ({ c, ctx }) => (
  <div style={{ background: C.dark, borderRadius: 28, padding: '26px 30px', height: '100%', boxSizing: 'border-box', display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 12 }}>
    {c.eyebrow && <div style={{ fontSize: F.label, fontWeight: 800, color: C.accent, letterSpacing: 1 }}>{c.eyebrow}</div>}
    <div style={{ fontSize: F.title, fontWeight: 900, color: '#FFFFFF', lineHeight: 1.2 }}>{ctx ? <WordPop text={c.text} t={c.t} ctx={ctx} /> : c.text}</div>
  </div>
);

const BoxesView: React.FC<{ c: SceneCard; ctx: Ctx }> = ({ c, ctx }) => (
  <div style={{ display: 'flex', gap: 14, height: '100%', justifyContent: 'center' }}>
    {(c.items as any[]).map((b, i) => {
      const col = TONE[(b.tone as Tone) || (i === 0 ? 'accent' : 'green')];
      const g = growIn(ctx, b.t);
      if (g <= 0) return null; // v4.2: centred on the boxes shown (2 of 3 boxes sat on the left)
      return (
        <div key={i} style={{ ...cardStyle, flex: g, minWidth: 0, overflow: 'hidden', padding: '20px 22px', border: `3px solid ${col}`, display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 8, ...appear(ctx, b.t, 12, 210) }}>
          <div style={{ fontSize: F.label, fontWeight: 800, color: col, letterSpacing: 0.5 }}>{b.label}</div>
          <div style={{ fontSize: F.heading, fontWeight: 900, color: C.ink, lineHeight: 1.15 }}>{b.title}</div>
        </div>
      );
    })}
  </div>
);

const PillsView: React.FC<{ c: SceneCard; ctx: Ctx }> = ({ c, ctx }) => (
  <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', justifyContent: 'center', alignItems: 'center', height: '100%' }}>
    {(c.items as any[]).map((p, i) => {
      // v4.2 (G18: 1 of 2 pills sat on the left): a pill not yet said takes no space; it opens in 0.3 s
      const g = growIn(ctx, p.t, 0.3);
      if (g <= 0) return null;
      return (
        <span key={i} style={{ display: 'inline-block', maxWidth: g >= 1 ? undefined : `${g * 900}px`, overflow: g >= 1 ? undefined : 'hidden', whiteSpace: 'nowrap' }}>
          <Pill text={p.text} tone={(p.tone as Tone) || 'accent'} outline={p.tone === 'light'} style={appear(ctx, p.t, 11, 230)} />
        </span>
      );
    })}
  </div>
);

const CtaView: React.FC<{ c: SceneCard; ctx: Ctx }> = ({ c, ctx }) => {
  const { sec, frame } = ctx;
  const full = String(c.commentSample);
  const typed = Math.round(interpolate(sec, [c.typeT!, c.sendT! - 0.35], [0, full.length], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }));
  const cursorOn = Math.floor(frame / 10) % 2 === 0;
  const sendScale = interpolate(sec, [c.sendT!, c.sendT! + 0.12, c.sendT! + 0.25], [1, 0.86, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  // 20/12/2026: a like count must never be invented: no default count. A number shows
  // only when the scene file gives a real heartTarget (> 0, checked by G9 against validNumbers); otherwise the heart beats alone
  const hearts = Number(c.heartTarget) > 0 ? Number(c.heartTarget) : null;
  const beat = sec >= c.heartT! ? 1 + Math.abs(Math.sin((sec - c.heartT!) * 10.5)) * 0.22 : 1;
  return (
    <div style={{ height: '100%', display: 'flex', flexDirection: 'column', gap: 16, alignItems: 'stretch', justifyContent: 'space-between' }}>
      <div style={{ ...cardStyle, padding: '22px 24px', display: 'flex', alignItems: 'center', gap: 16 }}>
        <div style={{ width: 76, height: 76, borderRadius: 99, background: C.accent, color: '#FFF', fontSize: F.label, fontWeight: 900, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          BẠN
        </div>
        <div style={{ flex: 1, height: 80, borderRadius: 16, border: `2.5px solid ${C.ink}`, background: '#FAF7F2', display: 'flex', alignItems: 'center', paddingLeft: 24, fontSize: F.heading, fontWeight: 900, color: C.ink }}>
          <span>{full.slice(0, typed)}</span>
          {cursorOn && <span style={{ color: C.accent, fontWeight: 400, marginLeft: 4 }}>|</span>}
        </div>
        <div style={{ padding: '20px 28px', borderRadius: 16, background: C.accent, color: '#FFF', fontSize: F.label, fontWeight: 900, transform: `scale(${sendScale})` }}>GỬI</div>
      </div>
      {c.promptPill && (
        <div style={{ textAlign: 'center' }}>
          <Pill text={c.promptPill} outline style={appear(ctx, c.t + 0.2, 11, 220)} />
        </div>
      )}
      <div style={{ ...cardStyle, flex: 1, padding: '26px 30px', textAlign: 'center', display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 16 }}>
        <div style={{ fontSize: F.title, fontWeight: 900, color: C.ink, lineHeight: 1.25 }}>{c.question}</div>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 18, ...appear(ctx, c.heartT!, 12, 220) }}>
          <span style={{ fontSize: F.stat * 0.6, color: C.accent, display: 'inline-block', transform: `scale(${beat})` }}>♥</span>
          {hearts !== null && (
            <span style={{ fontSize: F.stat * 0.6, fontWeight: 900, color: C.accent, minWidth: 190, textAlign: 'left' }}>{hearts.toLocaleString('vi-VN')}</span>
          )}
        </div>
        {c.heartNote && <div style={{ fontSize: F.body, fontWeight: 700, color: C.inkSub, lineHeight: 1.3, ...appear(ctx, c.heartT! + 0.2) }}>{c.heartNote}</div>}
      </div>
      {c.follow !== false && (
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 14, padding: '16px 26px', borderRadius: 999, background: '#FFF', border: `3px solid ${C.accent}`, ...appear(ctx, c.followT!, 12, 220) }}>
          <span style={{ fontSize: F.label, fontWeight: 900, color: C.accent, whiteSpace: 'nowrap' }}>+ FOLLOW</span>
          {/* one line: compose_scene.py measures the text with the real font and drops the tagline if it would not fit */}
          <span style={{ fontSize: F.label, fontWeight: 800, color: C.ink, whiteSpace: 'nowrap' }}>{c.followText ?? SCENE.channelName}</span>
        </div>
      )}
    </div>
  );
};

// ---------- v3.9 explainer motion graphics ----------
/** a node of a flow / a logo tile: logo (svg/png in public) on a white rounded tile, or an emoji/icon tile */
// v4.2: tileScale pops the tile only; the label keeps its full size (it fades in) — a scaled label read 7.5 px on a
// phone for a few frames (G2b: card enter 0.92 x node pop 0.8)
const Node: React.FC<{ n: any; size: number; dark?: boolean; tileScale?: number; labelOpacity?: number }> = ({ n, size, dark, tileScale = 1, labelOpacity = 1 }) => (
  <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 10 }}>
    <div style={{ transform: `scale(${tileScale})`, width: size, height: size, borderRadius: size * 0.24, background: '#FFFFFF', border: `3px solid ${dark ? 'rgba(255,255,255,0.2)' : 'rgba(31,31,31,0.12)'}`, boxShadow: '0 8px 20px rgba(0,0,0,0.12)', display: 'flex', alignItems: 'center', justifyContent: 'center', overflow: 'hidden', boxSizing: 'border-box', padding: n.logo ? size * 0.16 : 0 }}>
      {n.logo ? <Img src={staticFile(n.logo)} style={{ width: '100%', height: '100%', objectFit: 'contain' }} /> : <span style={{ fontSize: F.icon * (size / 110), lineHeight: 1 }}>{n.icon}</span>}
    </div>
    {n.label && <div style={{ opacity: labelOpacity, fontSize: F.label, fontWeight: 900, color: dark ? '#FFFFFF' : C.ink, textAlign: 'center', lineHeight: 1.15, maxWidth: size * 1.9 }}>{n.label}</div>}
  </div>
);

/** flow: money moves A -> B — coins fly along an arc in a loop, the amount pill pops on the arrow (amountT) */
const FlowView: React.FC<{ c: SceneCard; ctx: Ctx }> = ({ c, ctx }) => {
  const dark = c.tone !== 'light';
  const W = 984;
  const nodeSize = 190; // r3: bigger nodes, the flow fills its card (was 150 in a 300 px strip)
  const x0 = 170;
  const x1 = W - 170;
  const yA = 150;
  const lift = 100;
  const arrow = clamp01((ctx.sec - c.t - 0.1) / 0.7) < 1 ? easeOut((ctx.sec - c.t - 0.1) / 0.7) : 1;
  const coins = Number(c.coins ?? 3);
  const period = 1.5;
  const coinEls = [];
  for (let j = 0; j < coins; j++) {
    const tj = ctx.sec - (c.coinT ?? c.t + 0.5) - j * (period / coins);
    if (tj < 0) continue;
    const u = (tj % period) / period;
    const e = u < 0.5 ? 2 * u * u : 1 - Math.pow(-2 * u + 2, 2) / 2;
    const x = x0 + (x1 - x0) * e;
    const y = yA - 4 * lift * e * (1 - e);
    const sc = 0.85 + 0.35 * Math.sin(Math.PI * e);
    coinEls.push(
      <div key={j} style={{ position: 'absolute', left: x - 30, top: y - 30, width: 60, height: 60, borderRadius: 99, background: 'radial-gradient(circle at 35% 30%, #FFE9A6, #E9B43A 60%, #B9851E)', border: '3px solid #9C6E12', color: '#7A520A', fontSize: F.title, fontWeight: 900, display: 'flex', alignItems: 'center', justifyContent: 'center', transform: `scale(${sc})` /* v4: no spin — a turning 'đ' reads as '40'/'10' to G15 OCR */, boxShadow: '0 6px 12px rgba(0,0,0,0.25)', zIndex: 4 }}>
        {c.coinSymbol ?? '$'}
      </div>,
    );
  }
  const pop = (t: number) => {
    const f = ctx.frame - Math.round(t * ctx.fps);
    return f < 0 ? { visibility: 'hidden' as const } : {};
  };
  const nodePop = (t: number) => {
    const f = ctx.frame - Math.round(t * ctx.fps);
    if (f < 0) return {};
    return { tileScale: interpolate(spring({ frame: f, fps: ctx.fps, config: { damping: 9, stiffness: 240 } }), [0, 1], [0.4, 1]), labelOpacity: Math.min(1, f / 4) };
  };
  return (
    <div style={{ ...cardStyle, background: dark ? C.dark : CARD_BG, padding: '22px 0', height: '100%', boxSizing: 'border-box', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 10, overflow: 'hidden' }}>
      {c.title && <div style={{ fontSize: F.heading, fontWeight: 900, color: dark ? C.accent : C.ink, textAlign: 'center', padding: '0 24px' }}><WordPop text={c.title} t={c.t} ctx={ctx} /></div>}
      <div style={{ position: 'relative', width: W, height: 380 }}>
        <svg width={W} height={380} style={{ position: 'absolute', inset: 0 }}>
          {arrow < 1 ? (
            // r3 path draw: the arrow is DRAWN from A to B (pathLength 1, dash grows), then becomes a running dashed line
            <path d={`M ${x0 + 70} ${yA - 30} Q ${W / 2} ${yA - 2 * lift - 20} ${x1 - 70} ${yA - 30}`} fill="none" stroke={C.accent} strokeWidth={6} strokeLinecap="round" pathLength={1} strokeDasharray={`${arrow} 1`} />
          ) : (
            <path d={`M ${x0 + 70} ${yA - 30} Q ${W / 2} ${yA - 2 * lift - 20} ${x1 - 70} ${yA - 30}`} fill="none" stroke={C.accent} strokeWidth={6} strokeDasharray="14 12" strokeDashoffset={-ctx.sec * 40} />
          )}
          {arrow >= 0.98 && <polygon points={`${x1 - 62},${yA - 46} ${x1 - 40},${yA - 24} ${x1 - 72},${yA - 18}`} fill={C.accent} />}
        </svg>
        <div style={{ position: 'absolute', left: x0 - nodeSize / 2, top: yA - nodeSize / 2 + 40, ...pop(c.from.t ?? c.t) }}>
          <Node n={c.from} size={nodeSize} dark={dark} {...nodePop(c.from.t ?? c.t)} />
        </div>
        {/* r3 (khung gần trống khi thẻ vào): until its word, the target is a dashed placeholder ring, so the card
            enters with both ends of the flow already laid out */}
        {ctx.sec < (c.to.t ?? c.t) && (
          <div style={{ position: 'absolute', left: x1 - nodeSize / 2, top: yA - nodeSize / 2 + 40, width: nodeSize, height: nodeSize, boxSizing: 'border-box', borderRadius: nodeSize * 0.24, border: `5px dashed ${dark ? 'rgba(255,255,255,0.35)' : 'rgba(31,31,31,0.25)'}` }} />
        )}
        <div style={{ position: 'absolute', left: x1 - nodeSize / 2, top: yA - nodeSize / 2 + 40, ...pop(c.to.t ?? c.t) }}>
          <Node n={c.to} size={nodeSize} dark={dark} {...nodePop(c.to.t ?? c.t)} />
        </div>
        {coinEls}
        {c.tax && (() => {
          // v4 (thu thuế): the tax node sits between A and B; from taxT a smaller coin leaves B and turns back to it
          const tx = W / 2;
          const ty = yA + 120;
          const ts = 120;
          const els: React.ReactNode[] = [];
          for (let j = 0; j < 2; j++) {
            const tj = ctx.sec - c.tax.t - j * 0.75;
            if (tj < 0) continue;
            const u = (tj % 1.5) / 0.9;
            if (u > 1) continue;
            const e = easeOut(u);
            const x = x1 + (tx - x1) * e;
            const y = yA - 10 + (ty - 30 - (yA - 10)) * e + Math.sin(Math.PI * e) * 40;
            els.push(<div key={`tx${j}`} style={{ position: 'absolute', left: x - 22, top: y - 22, width: 44, height: 44, borderRadius: 99, background: 'radial-gradient(circle at 35% 30%, #FFE9A6, #E9B43A 60%, #B9851E)', border: '3px solid #9C6E12', color: '#7A520A', fontSize: F.label, fontWeight: 900, display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 5, boxShadow: '0 4px 8px rgba(0,0,0,0.22)' }}>{c.coinSymbol ?? '$'}</div>);
          }
          return (
            <>
              <div style={{ position: 'absolute', left: tx - ts / 2, top: ty - ts / 2 + 10, width: ts, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 6, ...pop(c.tax.t - 0.05) }}>
                <div style={{ width: ts, height: ts * 0.8, borderRadius: 20, background: '#FFF', border: `3px solid ${C.accent}`, boxShadow: '0 6px 14px rgba(0,0,0,0.12)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                  <FlagVN size={ts * 0.7} />
                </div>
                <div style={{ fontSize: F.label, fontWeight: 900, color: C.accent, whiteSpace: 'nowrap' }}>{c.tax.label}</div>
              </div>
              {els}
            </>
          );
        })()}
        {/* v4: the amount sits UNDER the arc, between the two nodes — coins fly above it, never touching the number (G15) */}
        {c.amount && (
          <div style={{ position: 'absolute', left: 0, right: 0, top: yA + 30, display: 'flex', justifyContent: 'center', zIndex: 6, ...pop(c.amountT ?? c.t) }}>
            <div style={{ background: C.accent, color: '#FFFFFF', fontSize: F.title, fontWeight: 900, padding: '8px 26px', borderRadius: 999, whiteSpace: 'nowrap', boxShadow: '0 6px 14px rgba(0,0,0,0.25)' }}>{c.amount}</div>
          </div>
        )}
      </div>
      {c.note && <div style={{ fontSize: F.body, fontWeight: 800, color: dark ? '#E4E4E7' : C.inkSub, textAlign: 'center', padding: '0 28px', lineHeight: 1.25, ...appear(ctx, c.noteT ?? c.t + 0.6) }}>{c.note}</div>}
    </div>
  );
};

/** logos: real brand logos fly in one by one (spring from below with a small turn), then float gently */
const LogosView: React.FC<{ c: SceneCard; ctx: Ctx }> = ({ c, ctx }) => {
  const dark = c.tone === 'dark';
  const items = c.items as any[];
  const size = items.length <= 2 ? 190 : items.length === 3 ? 170 : 140;
  return (
    <div style={{ ...cardStyle, background: dark ? C.dark : CARD_BG, padding: '22px 20px', height: '100%', boxSizing: 'border-box', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 20 }}>
      {/* title drawn at once: a card that opens a scene must be opaque from its first frame (G12) */}
      {c.title && <div style={{ fontSize: F.heading, fontWeight: 900, color: dark ? C.accent : C.ink, textAlign: 'center' }}>{c.title}</div>}
      <div style={{ display: 'flex', gap: 26, justifyContent: 'center', alignItems: 'flex-start', flexWrap: 'wrap' }}>
        {items.map((it, i) => {
          const f = ctx.frame - Math.round(it.t * ctx.fps);
          const p = f >= 0 ? spring({ frame: f, fps: ctx.fps, config: { damping: 11, stiffness: 190 } }) : 0;
          return (
            f < 0 ? null /* v4 (Sếp): no waiting slot — the row is centred on the logos already shown, the next one slides in */ : (
            <div key={i} style={{ position: 'relative', transform: `translateY(${(1 - p) * 60 + Math.sin(ctx.sec * 2.2 + i * 1.3) * 5}px) rotate(0deg)` }}>
              <Node n={{ logo: it.logo, icon: it.icon, label: it.name }} size={size} dark={dark} tileScale={interpolate(p, [0, 1], [0.8, 1])} labelOpacity={Math.min(1, f / 4)} />
              {it.check && (
                // v4 (xác nhận): a green tick lands on the logo with its name — "Đã đăng ký"
                <div style={{ position: 'absolute', top: -14, right: -14, width: 62, height: 62, borderRadius: 99, background: C.green, color: '#FFF', fontSize: 38, fontWeight: 900, display: 'flex', alignItems: 'center', justifyContent: 'center', border: '4px solid #FFF', boxShadow: '0 4px 10px rgba(0,0,0,0.2)', transform: `scale(${interpolate(spring({ frame: Math.max(0, f - 4), fps: ctx.fps }), [0, 1], [0, 1])})` }}>✓</div>
              )}
              {it.check && typeof it.check === 'string' && (
                <div style={{ marginTop: 6, textAlign: 'center', fontSize: F.label * 0.85, fontWeight: 900, color: C.green, opacity: clamp01((f - 4) / 6) }}>{it.check}</div>
              )}
            </div>
            )
          );
        })}
      </div>
    </div>
  );
};

/** invoice: a paper receipt; rows print one by one, a row with "mark" gets a red ellipse drawn round it */
const InvoiceView: React.FC<{ c: SceneCard; ctx: Ctx }> = ({ c, ctx }) => (
  // v4: the receipt is as tall as its rows, centred in the zone (no tall white sheet with empty lines)
  <div style={{ height: '100%', display: 'flex', justifyContent: 'center', alignItems: 'center' }}>
    <div style={{ ...cardStyle, width: '86%', borderRadius: '18px 18px 4px 4px', padding: '26px 34px 34px', boxSizing: 'border-box', display: 'flex', flexDirection: 'column', gap: 14, background: '#FFFEFB', position: 'relative', transform: `rotate(${-1.2 + Math.sin(ctx.sec * 0.9) * 0.4}deg)` }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', borderBottom: `3px dashed rgba(31,31,31,0.25)`, paddingBottom: 12 }}>
        <span style={{ fontSize: F.heading, fontWeight: 900, color: C.ink }}>{c.title ?? 'HOÁ ĐƠN'}</span>
        {c.seller && <span style={{ fontSize: F.label, fontWeight: 800, color: C.inkSub }}>{c.seller}</span>}
      </div>
      {(c.items as any[]).map((r, i) => {
        const shown = ctx.sec >= r.t;
        const k = easeOut((ctx.sec - r.t) / 0.3); // r2: whole row slides in (a left-to-right reveal showed "20.00")
        return (
          <div key={i} style={{ position: 'relative', display: 'flex', justifyContent: 'space-between', gap: 16, fontSize: F.body, fontWeight: r.hlT !== undefined ? 900 : 700, color: C.ink, visibility: shown ? 'visible' : 'hidden', transform: `translateX(${(1 - k) * -40}px)` }}>
            {/* v4 (Sếp: hiệu ứng hợp nghĩa): the row talked about gets a marker highlight swept under it (left -> right),
                never a red line through it; a circle goes round the VALUE only, on its own word */}
            {r.hlT !== undefined && ctx.sec >= r.hlT && (
              <div style={{ position: 'absolute', left: -12, top: '8%', bottom: '4%', width: `calc(${easeOut((ctx.sec - r.hlT) / 0.35) * 100}% + 24px)`, background: 'rgba(255, 213, 79, 0.55)', borderRadius: 8, zIndex: 0 }} />
            )}
            <span style={{ position: 'relative', zIndex: 1 }}>{r.label}</span>
            <span style={{ position: 'relative', zIndex: 1, whiteSpace: 'nowrap', color: r.hlT !== undefined && ctx.sec >= r.hlT ? C.accent : C.ink }}>
              {r.value}
              {r.circleT !== undefined && <CircleMark t={r.circleT} ctx={ctx} inset="-34% -14%" />}
            </span>
          </div>
        );
      })}
      {c.total && (
        <div style={{ display: 'flex', justifyContent: 'space-between', borderTop: `3px solid ${C.ink}`, paddingTop: 12, fontSize: F.heading, fontWeight: 900, color: C.ink, ...appear(ctx, c.totalT ?? c.t + 0.8) }}>
          <span>{c.total.label}</span>
          <span style={{ color: C.accent, whiteSpace: 'nowrap' }}>{c.total.value}</span>
        </div>
      )}
      <div style={{ position: 'absolute', left: 0, right: 0, bottom: -14, height: 16, background: 'linear-gradient(-45deg, transparent 8px, #FFFEFB 0) 0 0 / 16px 16px repeat-x, linear-gradient(45deg, transparent 8px, #FFFEFB 0) 0 0 / 16px 16px repeat-x' }} />
    </div>
  </div>
);

/** icons: emoji/icon tiles pop in with a bounce, then bob gently (staggered) */
const IconsView: React.FC<{ c: SceneCard; ctx: Ctx }> = ({ c, ctx }) => (
  <div style={{ ...cardStyle, padding: '22px 18px', height: '100%', boxSizing: 'border-box', display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 16 }}>
    {c.title && <div style={{ fontSize: F.heading, fontWeight: 900, color: C.ink, textAlign: 'center' }}><WordPop text={c.title} t={c.t} ctx={ctx} /></div>}
    <div style={{ display: 'flex', justifyContent: 'space-around', alignItems: 'flex-start', gap: 12 }}>
      {(c.items as any[]).map((it, i) => {
        const f = ctx.frame - Math.round(it.t * ctx.fps);
        const p = f >= 0 ? spring({ frame: f, fps: ctx.fps, config: { damping: 7, stiffness: 230 } }) : 0;
        const col = TONE[(it.tone as Tone) || (['accent', 'green', 'blue'] as Tone[])[i % 3]];
        return (
          f < 0 ? null /* v4: no waiting slot, centred on the icons shown */ : (
          <div key={i} style={{ flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 12, transform: `translateY(${Math.sin(ctx.sec * 3 + i) * 4}px)` }}>
            {/* v4.2: only the tile pops (was the whole item from scale 0 -> label 7.5 px on a phone, G2b) */}
            <div style={{ transform: `scale(${p})`, width: 120, height: 120, borderRadius: 30, background: col, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: F.icon * 1.5, boxShadow: '0 8px 18px rgba(0,0,0,0.15)' }}>{it.icon}</div>
            <div style={{ opacity: Math.min(1, f / 4), fontSize: F.label, fontWeight: 900, color: C.ink, textAlign: 'center', lineHeight: 1.15 }}>{it.label}</div>
          </div>
          )
        );
      })}
    </div>
  </div>
);

/** r3 kinetic typography: big lines land one by one on their spoken words (rise 28 px + 0.94 -> 1, eased, no bounce);
 *  the accent line gets a marker stroke drawn under it. Every line is whole on screen from its first frame. */
const KineticView: React.FC<{ c: SceneCard; ctx: Ctx }> = ({ c, ctx }) => (
  <div style={{ background: c.tone === 'light' ? CARD_BG : C.dark, borderRadius: 28, padding: '26px 34px', height: '100%', boxSizing: 'border-box', display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 8 }}>
    {(c.items as any[]).map((ln, i) => {
      const f = ctx.frame - Math.round(ln.t * ctx.fps);
      const k = f >= 0 ? easeOut(f / (0.4 * ctx.fps)) : 0;
      const big = ln.size !== 'small';
      const col = ln.tone === 'accent' ? C.accent : c.tone === 'light' ? C.ink : '#FFFFFF';
      return (
        <div key={i} style={{ visibility: f >= 0 ? 'visible' : 'hidden', transform: `translateY(${(1 - k) * 28}px) scale(${0.94 + 0.06 * k})`, transformOrigin: 'left center', fontSize: big ? F.num : F.title, fontWeight: 900, color: col, lineHeight: 1.12, letterSpacing: big ? -1 : 0 }}>
          <span style={{ backgroundImage: ln.tone === 'accent' ? 'linear-gradient(rgba(204,107,73,0.30), rgba(204,107,73,0.30))' : undefined, backgroundRepeat: 'no-repeat', backgroundPosition: '0 90%', backgroundSize: `${easeOut((ctx.sec - ln.t - 0.25) / 0.4) * 100}% 30%` }}>{ln.text}</span>
        </div>
      );
    })}
  </div>
);

/** r3 progress bar: fills from t to endT (a deadline / a share of something). No moving digits (G15): the label is static. */
const ProgressView: React.FC<{ c: SceneCard; ctx: Ctx }> = ({ c, ctx }) => {
  const k = clamp01((ctx.sec - c.t) / Math.max(0.3, (c.endT ?? c.t + 2) - c.t));
  const frac = Number(c.frac ?? 1);
  return (
    <div style={{ ...cardStyle, padding: '24px 30px', height: '100%', boxSizing: 'border-box', display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 14 }}>
      {c.title && <div style={{ fontSize: F.heading, fontWeight: 900, color: C.ink }}>{c.title}</div>}
      <div style={{ height: 46, borderRadius: 999, background: 'rgba(31,31,31,0.08)', overflow: 'hidden' }}>
        <div style={{ height: '100%', width: `${100 * frac * k}%`, background: `linear-gradient(90deg, ${C.accent}, #E08A63)`, borderRadius: 999 }} />
      </div>
      {c.label && <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: F.label, fontWeight: 800, color: C.inkSub }}><span>{c.label}</span>{c.endLabel && <span style={{ color: C.accent }}>{c.endLabel}</span>}</div>}
    </div>
  );
};

const CardView: React.FC<{ c: SceneCard; ctx: Ctx }> = ({ c, ctx }) => {
  switch (c.type) {
    case 'header':
      return <HeaderCardView c={c} ctx={ctx} />;
    case 'stat':
      return <StatCardView c={c} ctx={ctx} />;
    case 'bigstat':
      return <BigStatView c={c} ctx={ctx} />;
    case 'image':
      return <ImageCardView c={c} ctx={ctx} />;
    case 'steps':
      return <StepsView c={c} ctx={ctx} />;
    case 'split':
      return <SplitView c={c} ctx={ctx} />;
    case 'question':
      return <QuestionView c={c} ctx={ctx} />;
    case 'boxes':
      return <BoxesView c={c} ctx={ctx} />;
    case 'pills':
      return <PillsView c={c} ctx={ctx} />;
    case 'cta':
      return <CtaView c={c} ctx={ctx} />;
    case 'strike':
      return <StrikeView c={c} ctx={ctx} />;
    case 'bars':
      return <BarsView c={c} ctx={ctx} />;
    case 'beforeafter':
      return <BeforeAfterView c={c} ctx={ctx} />;
    case 'bar_threshold':
      return <BarThresholdView c={c} ctx={ctx} />;
    case 'calc':
      return <CalcView c={c} ctx={ctx} />;
    case 'flow':
      return <FlowView c={c} ctx={ctx} />;
    case 'logos':
      return <LogosView c={c} ctx={ctx} />;
    case 'invoice':
      return <InvoiceView c={c} ctx={ctx} />;
    case 'icons':
      return <IconsView c={c} ctx={ctx} />;
    case 'kinetic':
      return <KineticView c={c} ctx={ctx} />;
    case 'progress':
      return <ProgressView c={c} ctx={ctx} />;
    default:
      return null;
  }
};

/** Card zone 285 -> 1045 px. Stack always fills the zone: image-bearing cards take the free height
 *  (flex-grow); a stack without images spreads the free height over all cards. Layout is fixed for the
 *  whole beat (cards that have not appeared yet keep their place, hidden) so nothing jumps. */
/** Scene entrance (v3.8, from the upstream repo's useStageTransition): 6 kinds rotate per scene, seeded by the
 *  episode id, never the same twice in a row (picked in compose_scene.py -> beat.enter). TRANSFORM ONLY — opacity
 *  stays 1, so there is never a see-through frame where an old and a new scene overlap. */
const TRANS_SEC = 0.55;
const LAYERED: EnterAnim[] = ['morph', 'reveal', 'match_wipe'];
/** r3 layered scene change (self-written, same model as @remotion/transitions: both scenes drawn while it runs):
 *  morph      = the new scene grows out of a point of the old one (a logo / a picture: "from": [x, y] of the zone,
 *               shared-element feel) while the old scene zooms into that point
 *  reveal     = soft circular mask from the centre over the old scene
 *  match_wipe = an accent-colour band sweeps across; the new scene is behind it (match-cut on colour)
 *  The old scene stays painted under the mask, so no frame shows an empty zone (G12). */
const SceneSwap: React.FC<{ beat: SceneBeat; prev: SceneBeat; ctx: Ctx }> = ({ beat, prev, ctx }) => {
  const e = beat.enter as any;
  const k = easeOut((ctx.sec - e.t) / TRANS_SEC);
  const [fx, fy] = (e.from as [number, number]) || [0.5, 0.5];
  const frozen: Ctx = { ...ctx, frame: Math.round(e.t * ctx.fps) - 1, sec: e.t - 1 / ctx.fps };
  const zone: React.CSSProperties = { position: 'absolute', inset: 0 };
  const Q = zoneOf(beat);
  let oldStyle: React.CSSProperties = {};
  let newStyle: React.CSSProperties = {};
  let band: React.ReactNode = null;
  if (e.anim === 'morph') {
    oldStyle = { transform: `scale(${1 + 0.35 * k})`, transformOrigin: `${fx * 100}% ${fy * 100}%` };
    newStyle = { clipPath: `circle(${6 + 140 * k}% at ${fx * 100}% ${fy * 100}%)`, transform: `scale(${0.9 + 0.1 * k})`, transformOrigin: `${fx * 100}% ${fy * 100}%` };
  } else if (e.anim === 'reveal') {
    newStyle = { clipPath: `circle(${8 + 140 * k}% at 50% 50%)` };
  } else {
    const x = -30 + 160 * k; // band left edge in % of the zone width
    newStyle = { clipPath: `inset(0 ${Math.max(0, 100 - x)}% 0 0)` };
    oldStyle = { clipPath: `inset(0 0 0 ${Math.max(0, x + 30)}%)` };
    band = <div style={{ position: 'absolute', top: Q.top - 10, height: Q.height + 20, left: Q.left + ((1080 - Q.left - Q.right) * x) / 100, width: (1080 - Q.left - Q.right) * 0.3, background: C.accent, borderRadius: 24, zIndex: 30 }} />;
  }
  // r3 (Neon K5): the zoomed old scene must not spill past the card zone (cut words at the screen edge)
  const zoneClip = `inset(${Q.top - 12}px ${Q.right - 12}px ${1920 - Q.top - Q.height - 12}px ${Q.left - 12}px round 28px)`;
  return (
    <div style={{ ...zone, clipPath: zoneClip }}>
      <div style={{ ...zone, ...oldStyle }}>
        <CardStack beat={prev} ctx={frozen} noEnter />
      </div>
      <div style={{ ...zone, ...newStyle }}>
        <CardStack beat={beat} ctx={ctx} noEnter />
      </div>
      {band}
    </div>
  );
};

const stageTransform = (ctx: Ctx, enter?: { anim: EnterAnim; t: number }): string | undefined => {
  if (!enter) return undefined;
  if (LAYERED.includes(enter.anim)) return undefined;
  const f = ctx.frame - Math.round(enter.t * ctx.fps);
  if (f < 0) return undefined;
  const p = enter.anim === 'zoom_slam' ? rSpring({ frame: f, fps: ctx.fps, config: { damping: 11, stiffness: 250 } }) : spring({ frame: f, fps: ctx.fps });
  if (p > 0.999) return undefined;
  const k = (a: number, b: number) => interpolate(p, [0, 1], [a, b]);
  switch (enter.anim) {
    case 'slide_left':
      return `translateX(${k(90, 0)}px)`;
    case 'slide_right':
      return `translateX(${k(-90, 0)}px)`;
    case 'zoom_slam':
      return `scale(${k(1.1, 1)})`;
    case 'flip_card':
      return `perspective(1200px) rotateX(${k(16, 0)}deg) scale(${k(0.96, 1)})`;
    case 'drop_in':
      return `translateY(${k(-60, 0)}px)`;
    default:
      return `translateY(${k(34, 0)}px) scale(${k(0.95, 1)})`;
  }
};

/** v3.9: a photo frame slides in from the side (direction seeded by the key), opaque from its first frame (G12) */
const slideIn = (ctx: Ctx, t: number, key: string): React.CSSProperties => {
  const f = ctx.frame - Math.round(t * ctx.fps);
  if (f < 0) return { opacity: 0, visibility: 'hidden' };
  const p = spring({ frame: f, fps: ctx.fps, config: { damping: 15, stiffness: 170 } });
  return { opacity: 1, transform: `translateX(${interpolate(p, [0, 1], [hash(key) % 2 ? 150 : -150, 0])}px) rotate(${interpolate(p, [0, 1], [hash(key) % 2 ? 2.5 : -2.5, 0])}deg)` };
};

/** theme "c" strip colour per card: its tone (accent / blue / green), a split = green, else accent */
const bandVar = (c: SceneCard): React.CSSProperties => {
  const t = (c as any).tone as Tone | undefined;
  const col = t === 'blue' || t === 'green' || t === 'accent' ? TONE[t] : c.type === 'split' ? C.green : C.accent;
  return { ['--band' as any]: col } as React.CSSProperties;
};

const CardStack: React.FC<{ beat: SceneBeat; ctx: Ctx; noEnter?: boolean }> = ({ beat, ctx, noEnter }) => {
  // v4.2 (G18 "đặt cao chờ pill"): a pills row never takes the free height (it is one row of pills); the
  // numbered header stays at the top and every other card is centred vertically in the space under it, so a card that
  // keeps room for a later pill / label sits in the middle instead of high with an empty band below
  const grows = (c: SceneCard) => c.type !== 'vs' && c.type !== 'pills' && c.grow > 0;
  const anyGrow = beat.cards.some(grows);
  const head = beat.cards[0]?.type === 'header' ? beat.cards[0] : null;
  const rest = head ? beat.cards.slice(1) : beat.cards;
  const one = (c: SceneCard) => {
    if (c.type === 'vs') {
      return (
        <div key={c.key} style={{ height: 0, margin: `${-Z.gap / 2}px 0`, position: 'relative', zIndex: 10, display: 'flex', justifyContent: 'center' }}>
          <VsBadge ctx={ctx} t={c.t} style={{ position: 'absolute', top: -42 }} emph={!!c.emphasis} />
        </div>
      );
    }
    const flex = c.type === 'pills' ? '0 0 auto' : anyGrow ? (grows(c) ? `${c.grow} 1 0px` : '0 0 auto') : c === head ? '0 0 auto' : '1 1 auto';
    const isContainer = ['steps', 'split', 'boxes', 'pills'].includes(c.type);
    return (
      <div key={c.key} data-card={c.key} style={{ flex, minHeight: 0, display: 'flex', flexDirection: 'column', position: 'relative', ...bandVar(c), ...(isContainer ? {} : c.type === 'image' ? slideIn(ctx, c.t, c.key) : appear(ctx, c.t, 14, 190)) }}>
        <div style={{ flex: 1, minHeight: 0 }}>
          <CardView c={c} ctx={ctx} />
        </div>
        {c.stamp && <Stamp s={c.stamp} ctx={ctx} emph={!!c.emphasis} />}
        {c.cross && <CrossMark t={c.cross.t} ctx={ctx} />}
      </div>
    );
  };
  if (KHUON_MOI && theKhuon(beat)) {
    return (
      <div style={{ position: 'absolute', inset: 0, transform: noEnter ? undefined : stageTransform(ctx, beat.enter) }}>
        <VungHienThi beat={beat} ctx={ctx} />
      </div>
    );
  }
  return (
    <div style={{ position: 'absolute', ...zoneOf(beat), display: 'flex', flexDirection: 'column', gap: Z.gap, transform: noEnter ? undefined : stageTransform(ctx, beat.enter) }}>
      {head && one(head)}
      <div style={{ flex: 1, minHeight: 0, display: 'flex', flexDirection: 'column', gap: Z.gap, justifyContent: 'center' }}>{rest.map(one)}</div>
    </div>
  );
};

/** v3.9 caption: every word bounces when it is SPOKEN (voice word times), highlighted words get a marker stroke
 *  drawn under them from left to right. All words are on screen from the sentence start (nothing to read is hidden). */
/** v4.2: token i and i+1 form a compound that must stay on one line ("công ty", "trực tiếp" …, design_tokens.captionNoBreak) */
const NO_BREAK: string[] = (((TOK as any).captionNoBreak || {}).list || []).map((x: string) => x.toLowerCase());
const glueAfter = (toks: string[]): boolean[] => {
  const clean = (w: string) => w.toLowerCase().replace(/[.,!?:;"“”()…]/g, '');
  const out = toks.map(() => false);
  for (const ph of NO_BREAK) {
    const pw = ph.split(' ');
    for (let i = 0; i + pw.length <= toks.length; i++) {
      if (pw.every((w, k) => clean(toks[i + k]) === w && (k === pw.length - 1 || !/[.,!?:;]$/.test(toks[i + k])))) {
        for (let k = 0; k < pw.length - 1; k++) out[i + k] = true;
      }
    }
  }
  return out;
};
export const noBreakText = (text: string) => {
  const toks = text.split(' ');
  const g = glueAfter(toks);
  return toks.map((w, i) => w + (i < toks.length - 1 ? (g[i] ? '\u00A0' : ' ') : '')).join('');
};

const AnimatedCaption: React.FC<{ cap: SceneBeat['caption']; ctx: Ctx }> = ({ cap, ctx }) => {
  const toks = cap.text.split(' ');
  const glue = glueAfter(toks);
  const lower = cap.text.toLowerCase();
  const spans: Array<[number, number]> = [];
  for (const h of cap.hl || []) {
    const hh = h.toLowerCase();
    let i = lower.indexOf(hh);
    while (h && i >= 0) {
      spans.push([i, i + hh.length]);
      i = lower.indexOf(hh, i + hh.length);
    }
  }
  const words = cap.words || [];
  let pos = 0;
  const spansOut: React.ReactNode[] = toks.map((tk, i) => {
        const a = pos;
        pos += tk.length + 1;
        const hl = spans.some(([s, e]) => a < e && a + tk.length > s);
        const w = words.length === toks.length ? words[i] : words[Math.min(words.length - 1, Math.floor((i * words.length) / toks.length))];
        const ts = w ? w.start : cap.start;
        const f = ctx.frame - Math.round(ts * ctx.fps);
        const bounce = 0; // r2: no word bounce (calm); the spoken word is marked by the marker stroke only
        void f;
        const mk = hl ? easeOut((ctx.sec - ts) / 0.3) : 0;
        return (
          <React.Fragment key={i}>
            <span style={{ display: 'inline-block', marginRight: i < toks.length - 1 ? '0.27em' : 0, color: hl ? C.accent : C.ink, transform: `translateY(${-bounce * 40}px) scale(${1 + bounce})`, backgroundImage: hl ? 'linear-gradient(rgba(204,107,73,0.26), rgba(204,107,73,0.26))' : undefined, backgroundRepeat: 'no-repeat', backgroundPosition: '0 88%', backgroundSize: `${mk * 100}% 34%`, borderRadius: 6 }}>
              {tk}
            </span>
          </React.Fragment>
        );
      });
  // glued words go into one nowrap group: the line can only break between groups
  const groups: React.ReactNode[] = [];
  let cur: React.ReactNode[] = [];
  spansOut.forEach((el, i) => {
    cur.push(el);
    if (!glue[i]) {
      groups.push(cur.length > 1 ? <span key={`g${i}`} style={{ whiteSpace: 'nowrap', display: 'inline-block' }}>{cur}</span> : cur[0]);
      cur = [];
    }
  });
  return <>{groups}</>;
};

const renderHighlightedCaption = (text: string, highlights: string[]) => {
  text = noBreakText(text);
  if (!highlights || highlights.length === 0) return text;
  const escaped = highlights.map((h) => h.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'));
  const regex = new RegExp(`(${escaped.join('|')})`, 'gi');
  return text.split(regex).map((part, i) =>
    highlights.some((h) => h.toLowerCase() === part.toLowerCase()) ? (
      <span key={i} style={{ color: C.accent }}>
        {part}
      </span>
    ) : (
      <span key={i}>{part}</span>
    ),
  );
};

export const beatAt = (sec: number): SceneBeat => {
  const b = SCENE.beats.find((x) => sec >= x.start && sec < x.end);
  return b || (sec < SCENE.beats[0].start ? SCENE.beats[0] : SCENE.beats[SCENE.beats.length - 1]);
};

/** v4.2 (Sếp 19/12/2026): the ruled paper drifts slowly and continuously (diagonal, design_tokens.bgMotion px/s), with a very
 *  soft light "breathing" on a long period. Only the paper moves: cards, owl and captions stay as before. A 44 px grid
 *  shifted by a continuous offset is seamless (no visible loop point). run_qa G1 rebuilds its paper reference with the
 *  same offset. */
// --props='{"bgMotion":{...}}' overrides the tokens (size/look trials only)
const BGM = { dx: 0, dy: 0, glowPeriodSec: 0, glowAlpha: 0, intPx: false, stepHz: 0, ...((TOK as any).bgMotion || {}), ...(INPUT.bgMotion || {}) };
const GRID = 'linear-gradient(to right, rgba(160, 148, 132, 0.16) 1.5px, transparent 1.5px), linear-gradient(to bottom, rgba(160, 148, 132, 0.16) 1.5px, transparent 1.5px)';
export const paperBackground = (sec: number): React.CSSProperties => {
  // intPx: whole-pixel steps — the encoder predicts a whole-pixel shift for free; sub-pixel anti-aliasing redraws
  // every grid line each frame and costs bits
  const q = (v: number) => (BGM.intPx ? Math.floor(v) : v);
  // stepHz: x and y move together in whole-pixel steps stepHz times a second (fewer changed frames)
  const n = BGM.stepHz ? Math.floor(sec * BGM.stepHz) : 0;
  const ox = (BGM.stepHz ? n * Math.round(BGM.dx / BGM.stepHz) : q(BGM.dx * sec)) % 44;
  const oy = (BGM.stepHz ? n * Math.round(BGM.dy / BGM.stepHz) : q(BGM.dy * sec)) % 44;
  const a = BGM.glowPeriodSec > 0 ? BGM.glowAlpha * (0.5 - 0.5 * Math.cos((2 * Math.PI * sec) / BGM.glowPeriodSec)) : 0;
  return {
    backgroundImage: `radial-gradient(ellipse 70% 45% at 50% 38%, rgba(255, 252, 245, ${a.toFixed(4)}), rgba(255, 252, 245, 0) 100%), ${GRID}`,
    backgroundSize: '100% 100%, 44px 44px, 44px 44px',
    backgroundRepeat: 'no-repeat, repeat, repeat',
    backgroundPosition: `0 0, ${ox.toFixed(3)}px ${oy.toFixed(3)}px, ${ox.toFixed(3)}px ${oy.toFixed(3)}px`,
  };
};

export const MascotExplainer: React.FC<{ frameOverride?: number; debugSlot?: string; silent?: boolean; anCu?: boolean }> = ({ frameOverride, debugSlot, silent, anCu }) => {
  const realFrame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const frame = frameOverride ?? realFrame;
  const sec = frame / fps;
  const ctx: Ctx = { frame, fps, sec, debugSlot };
  const beat = beatAt(sec);
  const cap = beat.caption;

  const capLocal = Math.max(0, Math.round((sec - cap.start) * fps));
  const capOpacity = sec < cap.start - 0.15 ? 0 : 1; // v3.8: no fade frames
  const capY = interpolate(capLocal, [0, 5], [10, 0], { extrapolateRight: 'clamp' });

  const activePose = (cap.pose || 'pointing') as OwlPose;
  const cue: RhubarbCue = MOUTH_CUES.find((c) => sec >= c.start && sec < c.end)?.value || 'X';
  const isMouthOpen = ['C', 'D', 'E', 'F', 'H'].includes(cue);
  const isSpeaking = cue !== 'X' && cue !== 'A';
  const talkTilt = isSpeaking ? Math.sin(frame * 0.42) * 1.8 : 0;
  const talkSquashY = isSpeaking ? 1 + Math.sin(frame * 0.65) * 0.014 : 1;
  const talkSquashX = isSpeaking ? 1 - Math.sin(frame * 0.65) * 0.01 : 1;
  const nearestBeatDist = DOWNBEATS.reduce((m, b) => Math.min(m, Math.abs(frame - b)), 999);
  const beatBump = interpolate(nearestBeatDist, [0, 5], [0.028, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  // pose change pops the owl (pose comes from the sentence, so it is voice-timed too)
  const prevBeat = SCENE.beats[SCENE.beats.indexOf(beat) - 1];
  const poseChanged = !prevBeat || prevBeat.caption.pose !== activePose;
  const owlPop = poseChanged ? spring({ frame: Math.max(0, Math.round((sec - beat.start) * fps)), fps, config: { damping: 12, stiffness: 185 } }) : 1;
  const owlBob = Math.sin(sec * 3.8) * 5;
  const owlScale = interpolate(owlPop, [0, 1], [0.88, 1.0]) + beatBump;

  let shakeX = 0;
  let shakeY = 0;
  for (const s of SCENE.shakes) {
    const lf = frame - Math.round(s * fps);
    if (lf >= 0 && lf < 8) {
      const decay = 1 - lf / 8;
      shakeX = Math.sin(lf * 2.7) * 7 * decay;
      shakeY = Math.cos(lf * 3.1) * 5 * decay;
    }
  }
  // búa mở màn của khuôn v5: thẻ của câu 1 đã đứng sẵn từ giây 0 (như lúc vừa bắt đầu đọc), khoảng này chỉ có búa chuyển động
  const dau: number = (SCENE as any).buaDau?.cau_1 ?? 0;
  const ctxThe: Ctx = sec < dau ? { ...ctx, sec: dau, frame: Math.round(dau * fps) } : ctx;
  const signLines = SCENE.signTextLines || ['Đến lượt', 'bạn!'];
  const M = TOK.mascot;
  const S = TOK.subtitle;
  const cards = beat.enter && LAYERED.includes(beat.enter.anim) && prevBeat && sec >= beat.enter.t && sec < beat.enter.t + TRANS_SEC ? (
        <SceneSwap beat={beat} prev={prevBeat} ctx={ctx} />
      ) : (
        <CardStack beat={beat} ctx={ctxThe} />
      );

  return (
    <AbsoluteFill
      style={{
        backgroundColor: C.bg,
        ...paperBackground(sec),
        fontFamily: F.family,
        color: C.ink,
        overflow: 'hidden',
        // v3.8: balanced line breaks for EVERY text block (inherited) — no single word alone on the last line
        textWrap: 'balance',
        transform: KHUON_MOI ? undefined : `translate(${shakeX}px, ${shakeY}px)`, // khuôn mới: chỉ nội dung rung, nền đứng yên (không lộ mép)
      }}
    >
      {!silent && <Audio src={staticFile(VOICE_SRC)} volume={1.0} />}
      {!silent &&
        SCENE.sfx.map((cue, i) => (
          <Sequence key={i} from={Math.max(0, Math.round(cue.t * fps))} durationInFrames={60}>
            <Audio src={staticFile(cue.file)} volume={cue.vol} />
          </Sequence>
        ))}

      {KHUON_MOI ? (
        <KhungMoi buaDau={(SCENE as any).buaDau} rung={[shakeX, shakeY]} anCu={anCu} sec={sec} beat={beat} beats={SCENE.beats} moMo={isMouthOpen} the={<BuaVaoThe sec={sec} beat={beat} beats={SCENE.beats} the={cards} veThe={(b) => <CardStack beat={b} ctx={ctx} noEnter />} />} phuDe={MOTION_KIT ? <AnimatedCaption cap={cap} ctx={ctx} /> : renderHighlightedCaption(cap.text, cap.hl)} />
      ) : (
        <>
      {cards}

      <div style={{ position: 'absolute', top: S.top, left: S.left, right: S.right, height: S.height, display: 'flex', alignItems: 'center', justifyContent: 'center', textAlign: 'center', opacity: capOpacity, transform: `translateY(${capY}px)` }}>
        <div style={{ fontSize: F.caption, fontWeight: 900, color: C.ink, lineHeight: 1.25, letterSpacing: -0.3 }}>{MOTION_KIT ? <AnimatedCaption cap={cap} ctx={ctx} /> : renderHighlightedCaption(cap.text, cap.hl)}</div>
      </div>

      <div style={{ position: 'absolute', top: M.top, left: 0, right: 0, height: M.height, display: 'flex', alignItems: 'center', justifyContent: 'center', pointerEvents: 'none' }}>
        <div style={{ position: 'relative', display: 'inline-flex', alignItems: 'center', justifyContent: 'center', transform: `translateY(${owlBob}px) rotate(${talkTilt}deg) scale(${owlScale * talkSquashX}, ${owlScale * talkSquashY})`, transformOrigin: 'bottom center' }}>
          <Img src={staticFile(`mascot/${POSE_FILE_MAP[activePose]}_${isMouthOpen ? 'open' : 'closed'}.png`)} style={{ height: M.spriteH, width: 'auto', objectFit: 'contain', filter: 'drop-shadow(0 12px 22px rgba(31, 31, 31, 0.10))' }} />
          {activePose === 'sign' &&
            (() => {
              const sp = (mascotMeta as any).sprites?.['6_sign'];
              const bd = (mascotMeta as any).signBoard || { x: 0.24, y: 0.61, w: 0.53, h: 0.21 };
              const spriteW = sp ? (M.spriteH * sp.w) / sp.h : M.spriteH * 0.765;
              return (
                <div style={{ position: 'absolute', top: bd.y * M.spriteH, left: bd.x * spriteW, width: bd.w * spriteW, height: bd.h * M.spriteH, display: 'flex', alignItems: 'center', justifyContent: 'center', textAlign: 'center', fontSize: F.label + 2, fontWeight: 900, color: C.ink, lineHeight: 1.15 }}>
                  <div>
                    {signLines[0]}
                    <br />
                    {signLines[1]}
                  </div>
                </div>
              );
            })()}
        </div>
      </div>
        </>
      )}
    </AbsoluteFill>
  );
};

/** Slot-Probe: frame 2i = the real frame at probe i, frame 2i+1 = same frame with that image slot painted magenta.
 *  scripts/image_check.py renders this, finds the slot rect and crops the real frame -> AI image check. */
export const SlotProbe: React.FC = () => {
  const f = useCurrentFrame();
  const p = SCENE.probes[Math.floor(f / 2)];
  if (!p) return <AbsoluteFill style={{ background: '#000' }} />;
  return <MascotExplainer frameOverride={Math.round(p.t * SCENE.fps)} debugSlot={f % 2 === 1 ? p.slot : undefined} silent anCu />;
};

/** khung ở các giây khai trong --props "giay" (xem nhanh chuyển động, scripts/xem_khung.py) */
const GIAY: number[] = INPUT.giay || [0];
export const SO_KHUNG_GIAY = GIAY.length;
export const KhungGiay: React.FC = () => <MascotExplainer frameOverride={Math.round(GIAY[Math.min(useCurrentFrame(), GIAY.length - 1)] * SCENE.fps)} silent />;

/** Review stills: frame i = the middle of sentence i, silent. */
export const ReviewStills: React.FC = () => {
  const f = useCurrentFrame();
  const b = SCENE.beats[Math.min(f, SCENE.beats.length - 1)];
  const mid = (b.caption.start + b.caption.end) / 2;
  return <MascotExplainer frameOverride={Math.round(mid * SCENE.fps)} silent />;
};

/** v4.2 dry_check: 3 frames per sentence — frame 3i = 0.65 s after the sentence starts (entrance settled), 3i+1 = middle,
 *  3i+2 = 0.12 s before it ends (everything of the sentence on screen). Silent. */
export const reviewFrameTime = (f: number): number => {
  const b = SCENE.beats[Math.min(Math.floor(f / 3), SCENE.beats.length - 1)];
  const mid = (b.caption.start + b.caption.end) / 2;
  const k = f % 3;
  return k === 0 ? Math.min(mid, b.start + 0.65) : k === 1 ? mid : Math.max(mid, b.end - 0.12);
};
export const ReviewFrames3: React.FC = () => {
  const f = useCurrentFrame();
  return <MascotExplainer frameOverride={Math.round(reviewFrameTime(f) * SCENE.fps)} silent />;
};

/** Card-Gallery (v4.2, so sánh màu hộp): 4 thẻ mẫu (bigstat "+1 triệu", steps, boxes, split) ở trạng thái đã hiện đủ,
 *  trên nền giấy của video. Chọn chủ đề: --props '{"cardTheme":"a"}'. Không đọc scene của tập. */
export const CardGallery: React.FC = () => {
  const ctx: Ctx = { frame: 3000, fps: 30, sec: 100 };
  const cards: any[] = [
    { key: 'g_big', type: 'bigstat', label: 'THUẾ CỘNG THÊM', value: '+1 triệu', sub: 'trên hóa đơn quảng cáo 10 triệu', t: 0, grow: 1 },
    { key: 'g_steps', type: 'steps', title: 'Cách tính nhanh', t: 0, grow: 1, items: [
      { label: 'Tiền quảng cáo', value: '10 triệu', t: 0 }, { op: '×', label: 'Thuế GTGT', value: '10%', t: 0 }, { op: '=', label: 'Thuế cộng thêm', value: '1 triệu', t: 0, tone: 'green' }] },
    { key: 'g_boxes', type: 'boxes', t: 0, grow: 1, items: [
      { label: 'ĐIỀU KIỆN 1', title: 'Có mã số thuế', t: 0 }, { label: 'ĐIỀU KIỆN 2', title: 'Tự kê khai, nộp thay', t: 0 }] },
    { key: 'g_split', type: 'split', t: 0, grow: 1, vsT: 0,
      left: { title: 'Shop tự nộp', lines: ['10%'], desc: 'khi hãng chưa đăng ký', t: 0 },
      right: { title: 'Hãng nộp thay', lines: ['0đ'], desc: 'hãng đã đăng ký ở Việt Nam', t: 0 } },
  ];
  const H = [400, 330, 250, 430];
  let y = 150;
  return (
    <AbsoluteFill style={{ backgroundColor: C.bg, ...paperBackground(0), fontFamily: F.family, color: C.ink, textWrap: 'balance' as any }}>
      <div style={{ position: 'absolute', top: 40, left: 0, right: 0, textAlign: 'center', fontSize: F.title, fontWeight: 900 }}>Màu hộp — phương án {CARD_THEME_NAME}</div>
      {cards.map((c, i) => {
        const top = y;
        y += H[i] + 40;
        return (
          <div key={c.key} style={{ position: 'absolute', top, left: Z.left, right: Z.right, height: H[i], display: 'flex', flexDirection: 'column', ...bandVar(c) }}>
            <div style={{ flex: 1, minHeight: 0 }}>
              <CardView c={c} ctx={ctx} />
            </div>
          </div>
        );
      })}
    </AbsoluteFill>
  );
};
