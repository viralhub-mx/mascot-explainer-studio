import React, { useMemo } from 'react';
import {
  AbsoluteFill,
  Audio,
  Img,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import episodeRaw from './active_episode/episode.json';
import timingsRaw from './active_episode/timings.json';
import lipsyncRaw from './active_episode/lipsync.json';
import beatsRaw from './active_episode/beats.json';
import mascotMeta from './mascot_meta.json';
import { EpisodeConfig, OwlPose, RhubarbCue } from './types';

// Rendered mascot sprite height (sprites are ~1100px tall, downscaled for a crisp result)
const MASCOT_H = 525;

const BG = '#F5F1E8';
const INK = '#1F1F1F';
const INK_SUB = '#5A5854';
const ACCENT = '#CC6B49';
const BLUE = '#5E89B4';
const GREEN = '#6D8C54';
const CARD = '#FFFFFF';
const FONT = '"Be Vietnam Pro", "Segoe UI", system-ui, sans-serif';

const EP = episodeRaw as unknown as EpisodeConfig;
const TIMINGS = timingsRaw as {
  totalDuration: number;
  segments: Array<{
    id: string;
    pose: OwlPose;
    start: number;
    end: number;
    captions: Array<{ text: string; hl: string[]; pose?: OwlPose; start: number; end: number }>;
  }>;
};
const MOUTH_CUES = ((lipsyncRaw as any).mouthCues || []) as Array<{ start: number; end: number; value: RhubarbCue }>;
const DOWNBEATS = ((beatsRaw as any).downbeats_frame || []) as number[];

const POSE_FILE_MAP: Record<OwlPose, string> = {
  curious: 'mascot_1_curious',
  shocked: 'mascot_2_shocked',
  pointing: 'mascot_3_pointing',
  magnifier: 'mascot_4_magnifier',
  eureka: 'mascot_5_eureka',
  sign: 'mascot_6_sign',
};

const COLOR_MAP: Record<string, string> = {
  accent: ACCENT,
  blue: BLUE,
  green: GREEN,
  dark: '#18181B',
};

const cardStyle: React.CSSProperties = {
  background: CARD,
  borderRadius: 28,
  boxShadow: '0 14px 36px rgba(31, 31, 31, 0.09), 0 2px 6px rgba(31, 31, 31, 0.04)',
  border: '1.5px solid rgba(31, 31, 31, 0.07)',
};

const usePop = (frame: number, fps: number, delayFrames: number, damping = 13, stiffness = 200) => {
  const f = Math.max(0, frame - delayFrames);
  const p = spring({ frame: f, fps, config: { damping, stiffness } });
  const visible = frame >= delayFrames;
  return {
    opacity: visible ? interpolate(p, [0, 0.4, 1], [0, 1, 1]) : 0,
    transform: `translateY(${interpolate(p, [0, 1], [26, 0])}px) scale(${interpolate(p, [0, 1], [0.92, 1])})`,
  };
};

const Pill: React.FC<{
  text: string;
  bg?: string;
  color?: string;
  outline?: boolean;
  size?: number;
  style?: React.CSSProperties;
}> = ({ text, bg = ACCENT, color = '#FFFFFF', outline = false, size = 20, style }) => (
  <span
    style={{
      display: 'inline-block',
      padding: '8px 18px',
      borderRadius: 999,
      background: outline ? '#FFFFFF' : bg,
      color: outline ? INK : color,
      border: outline ? '2px solid #262626' : 'none',
      fontSize: size,
      fontWeight: 800,
      letterSpacing: 0.3,
      lineHeight: 1.2,
      whiteSpace: 'nowrap',
      ...style,
    }}
  >
    {text}
  </span>
);

const NumberHeaderCard: React.FC<{
  num: string;
  icon: string;
  title: string;
  pillText: string;
  pillBg: string;
  subtitle: string;
  frame: number;
  fps: number;
}> = ({ num, icon, title, pillText, pillBg, subtitle, frame, fps }) => {
  const headerPop = usePop(frame, fps, 0, 14, 190);
  const pillPop = usePop(frame, fps, 6, 11, 230);
  return (
    <div style={{ ...cardStyle, padding: '24px 30px', width: '100%', ...headerPop }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 18 }}>
        <div style={{ fontSize: 64, fontWeight: 900, color: ACCENT, lineHeight: 1, letterSpacing: -2 }}>{num}</div>
        <div
          style={{
            width: 64,
            height: 64,
            borderRadius: 18,
            background: '#FAF7F2',
            border: '2.5px solid #262626',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            fontSize: 32,
            flexShrink: 0,
          }}
        >
          {icon}
        </div>
        <div style={{ flex: 1 }}>
          <div style={{ fontSize: 34, fontWeight: 900, color: INK, lineHeight: 1.15, marginBottom: 8 }}>{title}</div>
          <Pill text={pillText} bg={pillBg} size={18} style={pillPop} />
        </div>
      </div>
      <div style={{ marginTop: 12, fontSize: 24, fontWeight: 600, color: INK_SUB, lineHeight: 1.35 }}>{subtitle}</div>
    </div>
  );
};

const renderHighlightedCaption = (text: string, highlights: string[]) => {
  if (!highlights || highlights.length === 0) return text;
  const escaped = highlights.map((h) => h.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'));
  const regex = new RegExp(`(${escaped.join('|')})`, 'gi');
  return text.split(regex).map((part, i) => {
    const isHit = highlights.some((h) => h.toLowerCase() === part.toLowerCase());
    return isHit ? (
      <span key={i} style={{ color: ACCENT }}>
        {part}
      </span>
    ) : (
      <span key={i}>{part}</span>
    );
  });
};

export const MascotExplainer: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const sec = frame / fps;

  // Auto-generate studio SFX cues from segment timings & types
  const sfxCues = useMemo(() => {
    const cues: Array<{ sec: number; file: string; vol: number }> = [];
    TIMINGS.segments.forEach((seg, idx) => {
      const cfg = EP.segments[idx];
      if (!cfg) return;
      const t = seg.start;
      if (cfg.type === 'vs_first') {
        cues.push({ sec: t, file: 'sfx/move-spring.wav', vol: 0.36 });
        cues.push({ sec: t + 0.7, file: 'sfx/appear-poof.wav', vol: 0.28 });
        cues.push({ sec: t + 1.2, file: 'sfx/move-zoom-in.wav', vol: 0.32 });
      } else if (cfg.type === 'vs_second') {
        cues.push({ sec: t, file: 'sfx/boom-hit-soft.wav', vol: 0.42 });
        cues.push({ sec: t + 0.25, file: 'sfx/move-spring.wav', vol: 0.36 });
        cues.push({ sec: t + 1.4, file: 'sfx/appear-flip-quick.wav', vol: 0.3 });
      } else if (cfg.type === 'twist') {
        cues.push({ sec: t, file: 'sfx/move-spring.wav', vol: 0.34 });
        cues.push({ sec: t + 0.45, file: 'sfx/appear-poof.wav', vol: 0.28 });
        cues.push({ sec: t + 1.0, file: 'sfx/sfx_ding.wav', vol: 0.35 });
      } else if (cfg.type === 'four_step_flow') {
        cues.push({ sec: t, file: 'sfx/move-spring.wav', vol: 0.35 });
        cues.push({ sec: t + 1.2, file: 'sfx/click-button-soft.wav', vol: 0.32 });
        cues.push({ sec: t + 2.1, file: 'sfx/click-button-soft.wav', vol: 0.32 });
        cues.push({ sec: t + 3.0, file: 'sfx/click-button-soft.wav', vol: 0.32 });
        cues.push({ sec: t + 3.8, file: 'sfx/sfx_money.wav', vol: 0.35 });
      } else if (cfg.type === 'cta_comment') {
        cues.push({ sec: t, file: 'sfx/move-spring.wav', vol: 0.34 });
        cues.push({ sec: t + 0.55, file: 'sfx/data-tick.wav', vol: 0.32 });
        cues.push({ sec: t + 0.9, file: 'sfx/data-tick.wav', vol: 0.32 });
        cues.push({ sec: t + 1.25, file: 'sfx/data-tick.wav', vol: 0.32 });
        cues.push({ sec: t + 1.6, file: 'sfx/data-tick.wav', vol: 0.32 });
        cues.push({ sec: t + 2.35, file: 'sfx/click-button-firm.wav', vol: 0.42 });
        cues.push({ sec: t + 4.2, file: 'sfx/sfx_ding.wav', vol: 0.38 });
      } else if (cfg.type === 'split_compare') {
        cues.push({ sec: t, file: 'sfx/boom-hit-soft.wav', vol: 0.38 });
        cues.push({ sec: t + 2.8, file: 'sfx/move-bounce.wav', vol: 0.34 });
        cues.push({ sec: t + 4.0, file: 'sfx/sfx_ding.wav', vol: 0.36 });
      } else {
        cues.push({ sec: t, file: 'sfx/move-spring.wav', vol: 0.35 });
        cues.push({ sec: t + 1.3, file: 'sfx/move-bounce.wav', vol: 0.32 });
      }
    });
    return cues;
  }, []);

  let activeIdx = TIMINGS.segments.findIndex((s) => sec >= s.start && sec < s.end);
  if (activeIdx === -1) activeIdx = sec < TIMINGS.segments[0].start ? 0 : TIMINGS.segments.length - 1;
  const activeTimeSeg = TIMINGS.segments[activeIdx];
  const activeCfg = EP.segments[activeIdx];
  const segLocalFrame = Math.max(0, Math.round((sec - activeTimeSeg.start) * fps));

  const activeCaption =
    activeTimeSeg.captions.find((c) => sec >= c.start - 0.04 && sec <= c.end + 0.3) ||
    activeTimeSeg.captions[activeTimeSeg.captions.length - 1];
  const capLocalFrame = activeCaption ? Math.max(0, Math.round((sec - activeCaption.start) * fps)) : 10;
  const capOpacity = interpolate(capLocalFrame, [0, 4], [0, 1], { extrapolateRight: 'clamp' });
  const capY = interpolate(capLocalFrame, [0, 5], [10, 0], { extrapolateRight: 'clamp' });

  // Context-matched mascot pose (phrase-level override supported!)
  const activePose: OwlPose = (activeCaption?.pose || activeCfg.pose || 'pointing') as OwlPose;

  // True Rhubarb Lip Sync syllable flap: open on vowels (C,D,E,F,H), closed on consonants/silence (X,A,B,G)
  const activeMouthCue: RhubarbCue = MOUTH_CUES.find((c) => sec >= c.start && sec < c.end)?.value || 'X';
  const isMouthOpen = ['C', 'D', 'E', 'F', 'H'].includes(activeMouthCue);
  const isSpeaking = activeMouthCue !== 'X' && activeMouthCue !== 'A';

  const talkTilt = isSpeaking ? Math.sin(frame * 0.42) * 1.8 : 0;
  const talkSquashY = isSpeaking ? 1 + Math.sin(frame * 0.65) * 0.014 : 1;
  const talkSquashX = isSpeaking ? 1 - Math.sin(frame * 0.65) * 0.01 : 1;

  const nearestBeatDist = DOWNBEATS.reduce((min, b) => Math.min(min, Math.abs(frame - b)), 999);
  const beatBump = interpolate(nearestBeatDist, [0, 5], [0.028, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });

  const owlPop = spring({ frame: segLocalFrame, fps, config: { damping: 12, stiffness: 185 } });
  const owlBob = Math.sin((frame / fps) * 3.8) * 5;
  const owlScale = interpolate(owlPop, [0, 1], [0.88, 1.0]) + beatBump;

  // Micro camera shake on VS Slam & Split Compare shock
  let shakeX = 0;
  let shakeY = 0;
  if ((activeCfg.type === 'vs_second' || activeCfg.type === 'split_compare') && segLocalFrame < 8) {
    const decay = 1 - segLocalFrame / 8;
    shakeX = Math.sin(segLocalFrame * 2.7) * 7 * decay;
    shakeY = Math.cos(segLocalFrame * 3.1) * 5 * decay;
  }

  const v = activeCfg.visual || {};
  const prevVs = EP.segments.find((s) => s.type === 'vs_first')?.visual || {};
  const signLines = EP.signTextLines || ['Đến lượt', 'bạn!'];

  return (
    <AbsoluteFill
      style={{
        backgroundColor: BG,
        backgroundImage:
          'linear-gradient(to right, rgba(160, 148, 132, 0.16) 1.5px, transparent 1.5px), linear-gradient(to bottom, rgba(160, 148, 132, 0.16) 1.5px, transparent 1.5px)',
        backgroundSize: '44px 44px',
        fontFamily: FONT,
        color: INK,
        overflow: 'hidden',
        transform: `translate(${shakeX}px, ${shakeY}px)`,
      }}
    >
      {/* Voice + Auto-Scheduled SFX (Steady 20% Warm BGM is mixed cleanly in build_episode.py!) */}
      <Audio src={staticFile('active_episode/voice.mp3')} volume={1.0} />
      {sfxCues.map((cue, i) => (
        <Sequence key={i} from={Math.max(0, Math.round(cue.sec * fps))} durationInFrames={60}>
          <Audio src={staticFile(cue.file)} volume={cue.vol} />
        </Sequence>
      ))}

      {/* ================= TIER 1: TOP-DOWN STACKING STAGE (EXACT REELS RATIO: 285px -> 1045px) ================= */}
      <div
        style={{
          position: 'absolute',
          top: 285,
          left: 48,
          right: 48,
          height: 760,
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'flex-start',
          alignItems: 'center',
        }}
      >
        {/* ARCHETYPE 1 & 2: VS COMPARISON OPENING */}
        {(activeCfg.type === 'vs_first' || activeCfg.type === 'vs_second') && (() => {
          const c1 = activeCfg.type === 'vs_first' ? v : prevVs;
          const targetNum = Number(c1.statTarget || 200);
          const countVal =
            activeCfg.type === 'vs_first'
              ? Math.round(interpolate(segLocalFrame, [4, 34], [0, targetNum], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }))
              : targetNum;
          return (
            <div style={{ width: '100%', display: 'flex', flexDirection: 'column', gap: 22, position: 'relative' }}>
              <div
                style={{
                  ...cardStyle,
                  padding: '28px 32px',
                  display: 'flex',
                  alignItems: 'center',
                  gap: 22,
                  ...(activeCfg.type === 'vs_first' ? usePop(segLocalFrame, fps, 0, 13, 190) : {}),
                }}
              >
                <div style={{ width: 98, height: 98, borderRadius: 24, overflow: 'hidden', border: '2.5px solid #262626', flexShrink: 0 }}>
                  <Img src={staticFile(c1.image)} style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
                </div>
                <div style={{ flex: 1 }}>
                  <div style={{ fontSize: 34, fontWeight: 900, color: INK, marginBottom: 10 }}>{c1.title}</div>
                  <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
                    <Pill text={c1.pill1} bg={BLUE} size={18} />
                    {c1.pill2 && <Pill text={c1.pill2} outline size={18} />}
                  </div>
                </div>
                <div style={{ textAlign: 'right', flexShrink: 0 }}>
                  <div style={{ fontSize: 70, fontWeight: 900, color: BLUE, lineHeight: 0.95 }}>{countVal}</div>
                  <div style={{ fontSize: 22, fontWeight: 800, color: INK_SUB, marginTop: 4 }}>{c1.statLabel}</div>
                </div>
              </div>

              {activeCfg.type === 'vs_first' && (
                <div style={{ ...cardStyle, padding: 16, background: '#1C1C1F', borderRadius: 26, ...usePop(segLocalFrame, fps, 28, 14, 170) }}>
                  <div style={{ position: 'relative', height: 390, borderRadius: 18, overflow: 'hidden' }}>
                    <Img
                      src={staticFile(c1.image)}
                      style={{
                        width: '100%',
                        height: '100%',
                        objectFit: 'cover',
                        transform: `scale(${interpolate(segLocalFrame, [28, 125], [1.0, 1.07], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' })})`,
                      }}
                    />
                    <div style={{ position: 'absolute', top: 18, left: 18 }}>
                      <Pill text={c1.photoBadge} bg={BLUE} size={20} />
                    </div>
                  </div>
                </div>
              )}

              {activeCfg.type === 'vs_second' && (
                <>
                  <div
                    style={{
                      position: 'absolute',
                      left: '50%',
                      top: 154,
                      transform: `translate(-50%, -50%) scale(${interpolate(
                        spring({ frame: segLocalFrame, fps, config: { damping: 9, stiffness: 260 } }),
                        [0, 1],
                        [2.3, 1.0]
                      )})`,
                      width: 84,
                      height: 84,
                      borderRadius: 999,
                      background: '#18181B',
                      color: '#FFF',
                      fontSize: 34,
                      fontWeight: 900,
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      border: '5px solid #F5F1E8',
                      zIndex: 10,
                    }}
                  >
                    VS
                  </div>
                  <div style={{ ...cardStyle, padding: '28px 32px', display: 'flex', alignItems: 'center', gap: 22, ...usePop(segLocalFrame, fps, 6, 12, 200) }}>
                    <div style={{ width: 98, height: 98, borderRadius: 24, overflow: 'hidden', border: '2.5px solid #262626', flexShrink: 0 }}>
                      <Img src={staticFile(v.image)} style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
                    </div>
                    <div style={{ flex: 1 }}>
                      <div style={{ fontSize: 34, fontWeight: 900, color: ACCENT, marginBottom: 10 }}>{v.title}</div>
                      <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
                        <Pill text={v.pill1} bg={ACCENT} size={18} />
                        {v.pill2 && <Pill text={v.pill2} bg="#E08B6D" size={18} />}
                      </div>
                    </div>
                    <div style={{ textAlign: 'right', flexShrink: 0 }}>
                      <div style={{ fontSize: 70, fontWeight: 900, color: ACCENT, lineHeight: 0.95 }}>{v.statText}</div>
                      <div style={{ fontSize: 22, fontWeight: 800, color: INK_SUB, marginTop: 4 }}>{v.statLabel}</div>
                    </div>
                  </div>
                  <div style={{ ...cardStyle, padding: 14, background: '#1C1C1F', borderRadius: 24, ...usePop(segLocalFrame, fps, 36, 14, 180) }}>
                    <div style={{ position: 'relative', height: 300, borderRadius: 16, overflow: 'hidden', background: '#E5DDD0', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                      <Img src={staticFile(v.image)} style={{ width: '100%', height: '100%', objectFit: 'contain' }} />
                      <div style={{ position: 'absolute', top: 12, left: 12 }}>
                        <Pill text={v.photoBadge} bg={ACCENT} size={17} />
                      </div>
                    </div>
                  </div>
                </>
              )}
            </div>
          );
        })()}

        {/* ARCHETYPE 3: TWIST & OVERVIEW */}
        {activeCfg.type === 'twist' && (
          <div style={{ width: '100%', display: 'flex', flexDirection: 'column', gap: 20 }}>
            <div style={{ ...cardStyle, padding: '30px 32px', ...usePop(segLocalFrame, fps, 0, 13, 190) }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 20, marginBottom: 20 }}>
                <div style={{ width: 82, height: 82, borderRadius: 999, background: '#FAF5EC', border: '3px solid #262626', overflow: 'hidden', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                  <Img src={staticFile('mascot/mascot_5_eureka_open.png')} style={{ width: 70, height: 70, objectFit: 'contain' }} />
                </div>
                <div>
                  <div style={{ fontSize: 36, fontWeight: 900, color: ACCENT }}>{EP.channelName}</div>
                  <div style={{ fontSize: 22, fontWeight: 600, color: INK_SUB }}>{EP.channelHandle} · {EP.channelTagline}</div>
                </div>
              </div>
              <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap' }}>
                {(v.pills || []).map((p: string, i: number) => (
                  <Pill key={i} text={p} outline size={21} style={usePop(segLocalFrame, fps, 6 + i * 5, 11, 220)} />
                ))}
              </div>
            </div>
            <div style={{ background: '#18181B', color: '#FFF', borderRadius: 24, padding: '26px 32px', ...usePop(segLocalFrame, fps, 12, 13, 190) }}>
              <div style={{ fontSize: 19, fontWeight: 800, color: '#F59E0B', letterSpacing: 1 }}>{v.questionEyebrow}</div>
              <div style={{ fontSize: 33, fontWeight: 900, marginTop: 8, lineHeight: 1.25 }}>{v.questionText}</div>
            </div>
            <div style={{ display: 'flex', gap: 16 }}>
              <div style={{ ...cardStyle, flex: 1, padding: '24px', border: '2.5px solid #262626', ...usePop(segLocalFrame, fps, 24, 13, 200) }}>
                <div style={{ fontSize: 19, fontWeight: 800, color: INK_SUB }}>{v.leftBoxLabel}</div>
                <div style={{ fontSize: 30, fontWeight: 900, color: INK, marginTop: 6, lineHeight: 1.2 }}>{v.leftBoxTitle}</div>
              </div>
              <div style={{ flex: 1.15, background: '#18181B', color: '#FFF', borderRadius: 28, padding: '24px', ...usePop(segLocalFrame, fps, 26, 12, 220) }}>
                <div style={{ fontSize: 19, fontWeight: 800, color: ACCENT }}>{v.rightBoxLabel}</div>
                <div style={{ display: 'flex', gap: 8, marginTop: 12 }}>
                  {(v.badges || ['01', '02', '03', '04']).map((n: string, i: number) => (
                    <div key={n} style={{ width: 48, height: 48, borderRadius: 14, background: ACCENT, color: '#FFF', fontSize: 22, fontWeight: 900, display: 'flex', alignItems: 'center', justifyContent: 'center', ...usePop(segLocalFrame, fps, 30 + i * 4, 10, 240) }}>
                      {n}
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        )}

        {/* ARCHETYPE 4: DUAL PLATFORM COMPARISON */}
        {activeCfg.type === 'dual_platform' && (
          <div style={{ width: '100%', display: 'flex', flexDirection: 'column', gap: 18 }}>
            <NumberHeaderCard num={v.num} icon={v.icon} title={v.title} pillText={v.pill} pillBg={COLOR_MAP[v.pillColor] || ACCENT} subtitle={v.subtitle} frame={segLocalFrame} fps={fps} />
            <div style={{ ...cardStyle, background: '#1A1A1D', padding: 18, borderRadius: 26, color: '#FFF', ...usePop(segLocalFrame, fps, 26, 13, 185) }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 14, paddingLeft: 6 }}>
                <span style={{ width: 12, height: 12, borderRadius: 99, background: '#FF5F56' }} />
                <span style={{ width: 12, height: 12, borderRadius: 99, background: '#FFBD2E' }} />
                <span style={{ width: 12, height: 12, borderRadius: 99, background: '#27C93F' }} />
                <span style={{ fontSize: 18, fontWeight: 700, color: '#A1A1AA', marginLeft: 10 }}>{v.windowTitle}</span>
              </div>
              <div style={{ display: 'flex', gap: 14 }}>
                <div style={{ flex: 1, background: '#FFF', borderRadius: 18, padding: 20, color: INK, border: '3px solid #EE4D2D', ...usePop(segLocalFrame, fps, 32, 12, 200) }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 12 }}>
                    <Img src={staticFile(v.leftLogo)} style={{ height: 42, width: 'auto', objectFit: 'contain' }} />
                    {v.leftName && <div style={{ fontSize: 28, fontWeight: 900, color: '#EE4D2D' }}>{v.leftName}</div>}
                  </div>
                  <div style={{ fontSize: 22, fontWeight: 700, color: INK, lineHeight: 1.35 }}>{v.leftDesc}</div>
                </div>
                <div style={{ flex: 1, background: '#27272A', borderRadius: 18, padding: 20, color: '#FFF', border: '3px solid #25F4EE', ...usePop(segLocalFrame, fps, 85, 12, 200) }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 12 }}>
                    <Img src={staticFile(v.rightLogo)} style={{ height: 42, width: 'auto', objectFit: 'contain' }} />
                    {v.rightName && <div style={{ fontSize: 28, fontWeight: 900, color: '#FFF' }}>{v.rightName}</div>}
                  </div>
                  <div style={{ fontSize: 22, fontWeight: 700, color: '#E4E4E7', lineHeight: 1.35 }}>{v.rightDesc}</div>
                </div>
              </div>
            </div>
            {v.bottomImage && (
              <div style={{ ...cardStyle, background: '#1A1A1D', padding: 12, borderRadius: 24, ...usePop(segLocalFrame, fps, 100, 14, 180) }}>
                <div style={{ position: 'relative', height: 215, borderRadius: 16, overflow: 'hidden' }}>
                  <Img src={staticFile(v.bottomImage)} style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
                  <div style={{ position: 'absolute', bottom: 14, left: 14 }}>
                    <Pill text={v.bottomBadge} bg={ACCENT} size={18} />
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {/* ARCHETYPE 5: 4-STEP BALANCED FLOW */}
        {activeCfg.type === 'four_step_flow' && (
          <div style={{ width: '100%', display: 'flex', flexDirection: 'column', gap: 18 }}>
            <NumberHeaderCard num={v.num} icon={v.icon} title={v.title} pillText={v.pill} pillBg={COLOR_MAP[v.pillColor] || GREEN} subtitle={v.subtitle} frame={segLocalFrame} fps={fps} />
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 10 }}>
              {(v.steps || []).map((st: any, i: number) => {
                const delay = 30 + i * 26;
                const isLit = segLocalFrame >= delay;
                const col = COLOR_MAP[st.color] || ACCENT;
                return (
                  <div key={i} style={{ ...cardStyle, flex: 1, padding: '18px 10px', textAlign: 'center', border: `3px solid ${isLit ? col : 'rgba(31,31,31,0.14)'}`, opacity: isLit ? 1 : 0.34 }}>
                    <div style={{ width: 44, height: 44, borderRadius: 99, background: col, color: '#FFF', fontSize: 24, fontWeight: 900, margin: '0 auto 8px', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                      {st.symbol}
                    </div>
                    <div style={{ fontSize: 20, fontWeight: 900, color: INK }}>{st.label}</div>
                  </div>
                );
              })}
            </div>
            <div style={{ ...cardStyle, background: '#1A1A1D', padding: 14, borderRadius: 24, ...usePop(segLocalFrame, fps, 45, 14, 180) }}>
              <div style={{ position: 'relative', height: 315, borderRadius: 16, overflow: 'hidden' }}>
                <Img src={staticFile(v.image)} style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
                <div style={{ position: 'absolute', bottom: 14, left: 14 }}>
                  <Pill text={v.photoBadge} bg={ACCENT} size={18} />
                </div>
              </div>
            </div>
          </div>
        )}

        {/* ARCHETYPE 6: LISTING / INTERFACE MOCKUP */}
        {activeCfg.type === 'listing_mockup' && (
          <div style={{ width: '100%', display: 'flex', flexDirection: 'column', gap: 18 }}>
            <NumberHeaderCard num={v.num} icon={v.icon} title={v.title} pillText={v.pill} pillBg={COLOR_MAP[v.pillColor] || BLUE} subtitle={v.subtitle} frame={segLocalFrame} fps={fps} />
            <div style={{ ...cardStyle, background: '#1A1A1D', padding: 18, borderRadius: 26, ...usePop(segLocalFrame, fps, 28, 13, 185) }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 14, paddingLeft: 6 }}>
                <span style={{ width: 12, height: 12, borderRadius: 99, background: '#FF5F56' }} />
                <span style={{ width: 12, height: 12, borderRadius: 99, background: '#FFBD2E' }} />
                <span style={{ width: 12, height: 12, borderRadius: 99, background: '#27C93F' }} />
                <span style={{ fontSize: 18, fontWeight: 700, color: '#A1A1AA', marginLeft: 10 }}>{v.windowTitle}</span>
              </div>
              <div style={{ display: 'flex', gap: 18, background: '#FFF', borderRadius: 18, padding: 18 }}>
                <div style={{ width: 310, height: 300, borderRadius: 16, overflow: 'hidden', flexShrink: 0 }}>
                  <Img src={staticFile(v.image)} style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
                </div>
                <div style={{ flex: 1, display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
                  <div>
                    <Pill text={v.badge} bg={GREEN} size={18} />
                    <div style={{ fontSize: 27, fontWeight: 900, color: INK, marginTop: 14, lineHeight: 1.3 }}>{v.headline}</div>
                    <div style={{ marginTop: 14, background: '#F4F4F5', borderRadius: 12, padding: '10px 14px', fontSize: 19, fontWeight: 700, color: INK_SUB }}>
                      {v.searchBar}
                    </div>
                  </div>
                  <div style={{ background: '#FAF5EC', border: `2.5px solid ${ACCENT}`, borderRadius: 14, padding: '12px 16px', fontSize: 21, fontWeight: 900, color: ACCENT }}>
                    {v.ctaTag}
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* ARCHETYPE 7: DARK VS LIGHT SPLIT COMPARE */}
        {activeCfg.type === 'split_compare' && (
          <div style={{ width: '100%', display: 'flex', flexDirection: 'column', gap: 18 }}>
            <NumberHeaderCard num={v.num} icon={v.icon} title={v.title} pillText={v.pill} pillBg={COLOR_MAP[v.pillColor] || ACCENT} subtitle={v.subtitle} frame={segLocalFrame} fps={fps} />
            <div style={{ display: 'flex', gap: 16, position: 'relative' }}>
              <div style={{ flex: 1, background: '#18181B', color: '#FFF', borderRadius: 26, padding: 22, ...usePop(segLocalFrame, fps, 60, 13, 190) }}>
                <div style={{ fontSize: 30, fontWeight: 900, marginBottom: 14 }}>{v.leftTitle}</div>
                <div style={{ height: 215, borderRadius: 14, overflow: 'hidden', marginBottom: 14 }}>
                  <Img src={staticFile(v.leftImage)} style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
                </div>
                <Pill text={v.leftPill} bg={ACCENT} size={18} />
                <div style={{ fontSize: 21, color: '#D4D4D8', marginTop: 10, fontWeight: 600 }}>{v.leftDesc}</div>
              </div>
              <div style={{ position: 'absolute', left: '50%', top: '46%', transform: 'translate(-50%, -50%)', width: 68, height: 68, borderRadius: 99, background: '#FFF', border: '4px solid #18181B', color: '#18181B', fontSize: 24, fontWeight: 900, display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 5 }}>
                VS
              </div>
              <div style={{ ...cardStyle, flex: 1, padding: 22, border: `3px solid ${GREEN}`, ...usePop(segLocalFrame, fps, 95, 12, 210) }}>
                <div style={{ fontSize: 30, fontWeight: 900, color: INK, marginBottom: 14 }}>{v.rightTitle}</div>
                <div style={{ height: 215, borderRadius: 14, overflow: 'hidden', marginBottom: 14 }}>
                  <Img src={staticFile(v.rightImage)} style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
                </div>
                <Pill text={v.rightPill} bg={GREEN} size={18} />
                <div style={{ fontSize: 21, color: INK_SUB, marginTop: 10, fontWeight: 700 }}>{v.rightDesc}</div>
              </div>
            </div>
          </div>
        )}

        {/* ARCHETYPE 8: CTA COMMENT BOX + TYPING + HEART ROCKET + FOLLOW */}
        {activeCfg.type === 'cta_comment' && (() => {
          const fullText = String(v.commentSample || '1 · 2 · 3 · 4');
          const typedLen = Math.round(interpolate(segLocalFrame, [16, 56], [0, fullText.length], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }));
          const cursorOn = Math.floor(frame / 10) % 2 === 0;
          const sendScale = segLocalFrame >= 68 && segLocalFrame <= 76 ? interpolate(segLocalFrame, [68, 72, 76], [1, 0.86, 1]) : 1;
          const heartCount = Math.round(interpolate(segLocalFrame, [120, 155], [0, Number(v.heartTarget || 1500)], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }));
          const heartBeat = segLocalFrame >= 120 ? 1 + Math.abs(Math.sin((segLocalFrame - 120) * 0.35)) * 0.22 : 1;
          return (
            <div style={{ width: '100%', display: 'flex', flexDirection: 'column', gap: 22, alignItems: 'center' }}>
              <div style={{ ...cardStyle, width: '100%', padding: '24px 28px', display: 'flex', alignItems: 'center', gap: 16, ...usePop(segLocalFrame, fps, 0, 13, 190) }}>
                <div style={{ width: 68, height: 68, borderRadius: 99, background: ACCENT, color: '#FFF', fontSize: 22, fontWeight: 900, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                  BẠN
                </div>
                <div style={{ flex: 1, height: 72, borderRadius: 16, border: '2.5px solid #262626', background: '#FAF7F2', display: 'flex', alignItems: 'center', paddingLeft: 24, fontSize: 34, fontWeight: 900, color: INK, letterSpacing: 3 }}>
                  <span>{fullText.slice(0, typedLen)}</span>
                  {cursorOn && <span style={{ color: ACCENT, fontWeight: 400, marginLeft: 4 }}>|</span>}
                </div>
                <div style={{ padding: '18px 30px', borderRadius: 16, background: ACCENT, color: '#FFF', fontSize: 26, fontWeight: 900, transform: `scale(${sendScale})` }}>
                  GỬI
                </div>
              </div>
              <Pill text={v.promptPill} outline size={23} style={usePop(segLocalFrame, fps, 14, 11, 220)} />
              <div style={{ ...cardStyle, width: '100%', padding: '32px 36px', textAlign: 'center', ...usePop(segLocalFrame, fps, 24, 13, 190) }}>
                <div style={{ fontSize: 34, fontWeight: 900, color: INK, lineHeight: 1.3, marginBottom: 18 }}>{v.cardQuestion}</div>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 18 }}>
                  <span style={{ fontSize: 50, color: ACCENT, display: 'inline-block', transform: `scale(${heartBeat})` }}>♥</span>
                  <span style={{ fontSize: 52, fontWeight: 900, color: ACCENT, minWidth: 155, textAlign: 'left' }}>{heartCount.toLocaleString('vi-VN')}</span>
                  <span style={{ fontSize: 25, fontWeight: 700, color: INK_SUB, textAlign: 'left' }}>{v.heartNote}</span>
                </div>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 14, padding: '14px 28px', borderRadius: 999, background: '#FFF', border: `2.5px solid ${ACCENT}`, ...usePop(segLocalFrame, fps, 145, 12, 220) }}>
                <span style={{ fontSize: 25, fontWeight: 900, color: ACCENT }}>+ FOLLOW</span>
                <span style={{ fontSize: 22, fontWeight: 800, color: INK }}>{EP.channelName} · {EP.channelTagline}</span>
              </div>
            </div>
          );
        })()}
      </div>

      {/* ================= TIER 2: MIDDLE SUBTITLE (1065px, NO BOX) ================= */}
      <div style={{ position: 'absolute', top: 1065, left: 54, right: 54, height: 145, display: 'flex', alignItems: 'center', justifyContent: 'center', textAlign: 'center', opacity: capOpacity, transform: `translateY(${capY}px)` }}>
        <div style={{ fontSize: 44, fontWeight: 900, color: INK, lineHeight: 1.3, letterSpacing: -0.3 }}>
          {activeCaption ? renderHighlightedCaption(activeCaption.text, activeCaption.hl) : ''}
        </div>
      </div>

      {/* ================= TIER 3: BOTTOM HAND-DRAWN MASCOT + RHUBARB SYLLABLE LIP SYNC ================= */}
      <div style={{ position: 'absolute', top: 1230, left: 0, right: 0, height: 550, display: 'flex', alignItems: 'center', justifyContent: 'center', pointerEvents: 'none' }}>
        <div style={{ position: 'relative', display: 'inline-flex', alignItems: 'center', justifyContent: 'center', transform: `translateY(${owlBob}px) rotate(${talkTilt}deg) scale(${owlScale * talkSquashX}, ${owlScale * talkSquashY})`, transformOrigin: 'center bottom' }}>
          <Img
            src={staticFile(`mascot/${POSE_FILE_MAP[activePose]}_${isMouthOpen ? 'open' : 'closed'}.png`)}
            style={{ height: MASCOT_H, width: 'auto', objectFit: 'contain', filter: 'drop-shadow(0 12px 22px rgba(31, 31, 31, 0.10))' }}
          />
          {activePose === 'sign' && (() => {
            // Board box measured by scripts/prepare_mascot.py (fractions of the sign sprite) -> mascot_meta.json
            const sp = (mascotMeta as any).sprites?.['6_sign'];
            const bd = (mascotMeta as any).signBoard || { x: 0.24, y: 0.61, w: 0.53, h: 0.21 };
            const spriteW = sp ? (MASCOT_H * sp.w) / sp.h : MASCOT_H * 0.765;
            return (
              <div style={{ position: 'absolute', top: bd.y * MASCOT_H, left: bd.x * spriteW, width: bd.w * spriteW, height: bd.h * MASCOT_H, display: 'flex', alignItems: 'center', justifyContent: 'center', textAlign: 'center', fontSize: 30, fontWeight: 900, color: ACCENT, lineHeight: 1.15 }}>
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
    </AbsoluteFill>
  );
};
