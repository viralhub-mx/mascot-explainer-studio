// KHUÔN the_ke: thẻ thông tin tràn vùng an toàn của Reels, không có nhân vật nào. Số đo ở config/bang_so.json, mục "the_ke"; mốc giây do scripts/khuon_the_ke.py tính.
import React from 'react';
import { AbsoluteFill, Audio, getInputProps, Sequence, staticFile, useCurrentFrame } from 'remotion';
import BS from '../../../config/bang_so.json';
import TOK from '../design_tokens.json';
import { FONT_FAMILY, paperBackground } from '../MascotExplainer';
import { A, abs, bo, Ca, cl, eo, INK, P, PD, S } from './chung';
import { KIEU } from './canh';

const IN = (getInputProps() || {}) as any;
type Khuc = { start: number; end: number; het: number; tu?: number; words: { w: string; start: number; hl: boolean }[] };
export const D = (IN.the_ke || { canh: [], phu: [], dur: 1, voice: '', tieng: [] }) as { canh: Ca[]; phu: Khuc[]; dur: number; voice: string; tieng: { f: string; t: number; vol: number }[] };
/** hướng đẩy cảnh xoay vòng: hai lần liền không cùng hướng */
const HUONG: [number, number][] = [[-1, 0], [0, -1], [1, 0], [0, -1]];

const San: React.FC<{ s: number }> = ({ s }) => {
  let i = 0; D.canh.forEach((c, j) => { if (s >= c.t - 1e-6) i = j; });
  const c = D.canh[i], tr = D.canh[i - 1];
  if (!c) return null;
  const k = i ? eo(P(s, c.t, S.chuyen_giay)) : 1, [hx, hy] = HUONG[i % HUONG.length], X = KIEU[c.kieu], Tr = tr && KIEU[tr.kieu];
  // cảnh cũ bị đẩy ra cùng lúc cảnh mới vào: không mờ chồng, không có khung trống. Cắt ở mép dưới vùng thẻ nên phụ đề và đáy luôn sạch
  const o = (a: number): React.CSSProperties => ({ transform: `translate(${(hx * a * 1100).toFixed(1)}px,${(hy * a * 1330).toFixed(1)}px)` });
  return (
    <div style={{ ...abs(0, 0, 1080, PD.y - 6), overflow: 'hidden' }}>
      {k < 1 && Tr && <AbsoluteFill style={o(k)}><Tr s={s} c={tr} /></AbsoluteFill>}
      <AbsoluteFill style={k < 1 ? o(k - 1) : undefined}><X s={s} c={c} /></AbsoluteFill>
    </div>
  );
};
const PhuDe: React.FC<{ s: number }> = ({ s }) => {
  const c = D.phu.find((x) => s >= (x.tu ?? x.start - 0.06) && s < x.het);
  if (!c) return null;
  const k = c.tu === 0 ? 1 : bo(P(s, c.start - 0.06, 0.2), 1.4);
  return (
    <div style={{ ...abs(PD.x, PD.y, PD.w, PD.h), display: 'flex', alignItems: 'center' }}>
      <div style={{ width: 12, alignSelf: 'stretch', margin: '24px 0', background: A, borderRadius: 9, flex: 'none', position: 'absolute', left: -30 }} />
      <div style={{ fontSize: PD.co, fontWeight: 900, lineHeight: 1.24, letterSpacing: -0.6, color: INK, textWrap: 'balance' as any, transform: `translateY(${((1 - k) * 26).toFixed(1)}px)`, opacity: cl(k * 2) }}>
        {c.words.map((w, i) => { const m = w.hl ? eo(P(s, w.start, 0.2)) : 0; return <React.Fragment key={i}><span style={{ whiteSpace: 'nowrap', color: w.hl ? A : INK, backgroundImage: 'linear-gradient(rgba(204,107,73,0.26),rgba(204,107,73,0.26))', backgroundRepeat: 'no-repeat', backgroundPosition: '0 88%', backgroundSize: `${(m * 100).toFixed(1)}% 32%` }}>{w.w}</span>{i < c.words.length - 1 ? ' ' : ''}</React.Fragment>; })}
      </div>
    </div>
  );
};
export const TheKe: React.FC = () => {
  const s = useCurrentFrame() / 30, K = BS.khung;
  return (
    <AbsoluteFill style={{ backgroundColor: TOK.color.bg, ...paperBackground(0), fontFamily: FONT_FAMILY, color: INK }}>
      <San s={s} />
      <PhuDe s={s} />
      {D.voice && <Audio src={staticFile(D.voice)} />}
      {D.tieng.map((x, i) => <Sequence key={i} from={Math.round(x.t * 30)} durationInFrames={60}><Audio src={staticFile(x.f)} volume={x.vol} /></Sequence>)}
      {IN.luoi && <><div style={{ ...abs(0, 0, 1080, K.dau_khong_chu_den_y), background: 'rgba(255,0,0,0.18)' }} /><div style={{ ...abs(0, K.day_sach_tu_y, 1080, 1920 - K.day_sach_tu_y), background: 'rgba(255,0,0,0.18)' }} /><div style={{ ...abs(S.cot_nut.x, S.cot_nut.y, 1080 - S.cot_nut.x, K.day_sach_tu_y - S.cot_nut.y), background: 'rgba(0,0,255,0.18)' }} /></>}
    </AbsoluteFill>
  );
};
