// Khuôn the_ke: số đo và mảnh dùng chung. Vùng, cột nút, cỡ chữ lấy từ config/bang_so.json, mục "the_ke".
import React from 'react';
import { Img, staticFile } from 'remotion';
import BS from '../../../config/bang_so.json';
import { A, abs, bo, card, cl, CS, eio, eo, Ico, INK, lerp, mid, P, SH, SUB, T, Tone, WH } from '../khuon6/nen';
import { ngang } from '../khuon/kit';

export const S = BS.the_ke, VU = S.vung, CH = S.chu, PD = S.phu_de, NUT = S.cot_nut;
/** mép phải của chữ nằm dưới y của cột nút */
export const PHAI = NUT.x, RONG_DUOI = NUT.x - VU.x;
export type Ca = { kieu: string; t: number; het: number; [k: string]: any };
export type KP = { s: number; c: Ca };

/** vật đập vào: to rồi đứng khựng đúng khung `luc` */
export const dap = (s: number, luc: number, tu = 1.7): CS => {
  const k = P(s, luc - 0.13, 0.13), f = s - luc;
  return { opacity: cl(k * 3), transform: `scale(${(k < 1 ? lerp(tu, 1, k * k) : 1 + 0.05 * Math.exp(-f / 0.07) * Math.sin(f * 42)).toFixed(4)})` };
};
/** cả cảnh rung theo cú đập */
export const rung = (s: number, luc: number, px = 12) => { const f = s - luc; return f >= 0 && f < 0.3 ? px * Math.exp(-f / 0.07) * Math.cos(f * 70) : 0; };
/** vật trượt vào, vọt nhẹ rồi dừng */
export const vaoTu = (s: number, luc: number, dx = 0, dy = 90): CS => { const k = bo(P(s, luc - 0.06, 0.34), 1.6); return { opacity: cl((s - luc + 0.06) / 0.08), transform: `translate(${((1 - k) * dx).toFixed(1)}px,${((1 - k) * dy).toFixed(1)}px)` }; };
/** phồng lên một nhịp lúc `luc` */
export const nhip = (s: number, luc: number, a = 0.08) => { const k = (s - luc) / 0.36; return k > 0 && k < 1 ? 1 + a * Math.sin(Math.PI * k) : 1; };
/** cỡ chữ to nhất vừa một dòng, không dưới sàn */
export const vua = (goc: number, chu: string, rong: number) => Math.max(CH.san, Math.min(goc, Math.floor(rong / Math.max(0.6, ngang(chu)))));

export const The: React.FC<{ x: number; y: number; w: number; h: number; t?: Tone; b?: number; style?: CS; children?: React.ReactNode }> = ({ x, y, w, h, t = 'N', b = 5, style, children }) => (
  <div style={{ ...abs(x, y, w, h), ...card(t, b), borderRadius: 40, ...style }}>{children}</div>
);
export const Chu: React.FC<{ co: number; mau?: string; style?: CS; children: React.ReactNode }> = ({ co, mau = INK, style, children }) => (
  <div style={{ fontSize: co, fontWeight: 900, lineHeight: 1.16, letterSpacing: -0.5, color: mau, textWrap: 'balance' as any, ...style }}>{children}</div>
);
export const Anh: React.FC<{ src: string; k: number; z?: [number, number]; pos?: string; style?: CS }> = ({ src, k, z = [1.03, 1.14], pos, style }) => (
  <div style={{ position: 'absolute', overflow: 'hidden', background: '#E9DFD0', ...style }}><Img src={staticFile(src)} style={{ width: '100%', height: '100%', objectFit: 'cover', objectPosition: pos || 'center', transform: `scale(${lerp(z[0], z[1], cl(k)).toFixed(4)})` }} /></div>
);
export const LogoVuong: React.FC<{ src: string; s: number; style?: CS }> = ({ src, s, style }) => <Img src={staticFile(src)} style={{ width: s, height: s, objectFit: 'contain', flex: 'none', ...style }} />;
export const Vong: React.FC<{ so: React.ReactNode; s?: number; t?: Tone; mo?: boolean }> = ({ so, s = 120, t = 'A', mo }) => (
  <div style={{ width: s, height: s, flex: 'none', borderRadius: 999, background: mo ? WH : T[t].c, border: `6px solid ${T[t].c}`, boxSizing: 'border-box', color: mo ? T[t].dk : T[t].on, fontSize: s * 0.56, fontWeight: 900, ...mid }}>{so}</div>
);
/** khối màu nhạt phủ từ mép trên màn hình xuống: phần trên không còn là mảng trống, chữ vẫn nằm dưới vùng che */
export const NenTren: React.FC<{ t: Tone; day: number }> = ({ t, day }) => (
  <div style={{ ...abs(0, 0, 1080, day), background: `linear-gradient(180deg, ${T[t].mid} 0%, ${T[t].tint} 100%)`, borderRadius: '0 0 72px 72px' }} />
);
/** băng chữ màu, một dòng */
export const Bang: React.FC<{ x: number; y: number; w: number; h: number; t: Tone; chu: string; co: number; hinh?: string; style?: CS }> = ({ x, y, w, h, t, chu, co, hinh, style }) => (
  <div style={{ ...abs(x, y, w, h), background: T[t].c, borderRadius: 36, boxShadow: SH, ...mid, gap: 26, ...style }}>
    {hinh && <Ico k={hinh} s={co * 1.15} col={T[t].on} />}
    <Chu co={vua(co, chu, w - 70 - (hinh ? co * 1.15 + 26 : 0))} mau={T[t].on} style={{ whiteSpace: 'nowrap' }}>{chu}</Chu>
  </div>
);
export { A, abs, bo, card, cl, eio, eo, Ico, INK, lerp, mid, P, SH, SUB, T, WH };
export type { CS, Tone };
