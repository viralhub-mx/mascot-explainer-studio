// Khuôn the_ke: số đo và mảnh dùng chung. Vùng, cột nút, cỡ chữ lấy từ config/bang_so.json, mục "the_ke".
import React from 'react';
import { getInputProps, Img, staticFile } from 'remotion';
import BS from '../../../config/bang_so.json';
import * as G from '../khuon6/nen';
import { abs, bo, cl, CS, eio, eo, Ico, lerp, mid, P, SH, SUB, Tone } from '../khuon6/nen';
import { ngang } from '../khuon/kit';
import { paperBackground } from '../MascotExplainer';

export const IN = (getInputProps() || {}) as any;
export type Khuc = { start: number; end: number; het: number; tu?: number; words: { w: string; start: number; hl: boolean }[] };
/** dữ liệu do scripts/khuon_the_ke.py ghép; giọng ở IN.voiceSrc, tiếng động do ffmpeg trộn sau */
export const D = { canh: [], phu: [], dur: 1, mau: {}, ...(IN.k6 || {}) } as { canh: Ca[]; phu: Khuc[]; dur: number; kenh?: { ma: string; ten: string; nhan?: { chu: string; nen: string; mau_chu: string; bieu_tuong: string; nen_bieu_tuong: string } }; mau: { nen?: string; ke?: string; vet?: string; nen_tren?: [string, string]; tong?: Partial<Record<Tone, { c: string; tint: string; mid: string; dk: string; on: string }>> } };

/* màu: bộ của kênh (config/kenh.json, mục bo_nhan_dien); kênh không khai thì màu gốc của repo */
const M = D.mau || {};
export const T = { ...G.T, ...(M.tong || {}) } as typeof G.T;
export const A = T.A.c, INK = G.INK, WH = G.WH;
/** chữ màu của tông m trên nền sáng: bộ màu kênh có tông sáng (vàng, trung tính) thì dùng màu đậm cho đủ tương phản */
export const dam = (m: Tone) => (M.tong && (m === 'Y' || m === 'N') ? T[m].dk : T[m].c);
/** viền thẻ: tông trùng màu nền của kênh thì lấy màu đậm, không thì thẻ chìm vào nền */
export const vien = (m: Tone) => (M.nen && T[m].c.toLowerCase() === M.nen.toLowerCase() ? T[m].dk : T[m].c);
const ma16 = (x: string, a: number) => `rgba(${[1, 3, 5].map((i) => parseInt(x.slice(i, i + 2), 16)).join(',')},${a})`;
export const XANH = M.tong ? T.G.mid : '#B4CB9E'; // đáy thanh mức
export const VET = M.vet || ma16(A, 0.26);
export const MAU_NEN = M.nen || G.BG;
/** nền giấy có lưới mờ */
export const nenGiay = (): CS => (M.nen ? { backgroundColor: M.nen, ...(M.ke ? { backgroundImage: `linear-gradient(to right, ${M.ke} 1.5px, transparent 1.5px), linear-gradient(to bottom, ${M.ke} 1.5px, transparent 1.5px)`, backgroundSize: '44px 44px' } : {}) } : { backgroundColor: G.BG, ...paperBackground(0) });
export const card = (t: Tone, b = 5): CS => ({ background: `linear-gradient(170deg, #FFFCF6 0%, ${T[t].tint} 100%)`, borderRadius: 30, border: `${b}px solid ${vien(t)}`, boxShadow: SH, boxSizing: 'border-box' });

export const S = BS.the_ke, VU = S.vung, CH = S.chu, PD = S.phu_de, NUT = S.cot_nut;
/** nhãn tên kênh phía trên thẻ (chỉ kênh có khai): mép dưới của nó, kể cả viền. 0 = không có nhãn */
export const NHAN = D.kenh?.nhan, NHAN_DAY = NHAN ? S.nhan_kenh.y + S.nhan_kenh.h + S.nhan_kenh.vien : 0;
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
export const Anh: React.FC<{ src: string; k: number; z?: [number, number]; pos?: string; goc?: string; style?: CS }> = ({ src, k, z = [1.03, 1.14], pos, goc, style }) => (
  <div style={{ position: 'absolute', overflow: 'hidden', background: '#E9DFD0', ...style }}><Img src={staticFile(src)} style={{ width: '100%', height: '100%', objectFit: 'cover', objectPosition: pos || 'center', transform: `scale(${lerp(z[0], z[1], cl(k)).toFixed(4)})`, transformOrigin: goc }} /></div>
);
export const LogoVuong: React.FC<{ src: string; s: number; style?: CS }> = ({ src, s, style }) => <Img src={staticFile(src)} style={{ width: s, height: s, objectFit: 'contain', flex: 'none', ...style }} />;
export const Vong: React.FC<{ so: React.ReactNode; s?: number; t?: Tone; mo?: boolean }> = ({ so, s = 120, t = 'A', mo }) => (
  <div style={{ width: s, height: s, flex: 'none', borderRadius: 999, background: mo ? WH : T[t].c, border: `6px solid ${vien(t)}`, boxSizing: 'border-box', color: mo ? T[t].dk : T[t].on, fontSize: s * 0.56, fontWeight: 900, ...mid }}>{so}</div>
);
/** nen_anh: dải ảnh thật phía trên thẻ, thẻ đè lên mép dưới của dải. Khối màu phủ từ mép trên màn hình xuống: phần trên không còn là mảng trống, chữ vẫn nằm dưới vùng che */
/** kênh có dải nền trên sẫm: nét vẽ thẳng lên dải đó phải dùng màu sáng */
export const NEN_SAM = !!M.nen_tren;
const DOI_DAI = NHAN ? VU.y + 80 - (S.nhan_kenh.y - S.nhan_kenh.vien) : 0;
export const NenTren: React.FC<{ t: Tone; day: number; s: number; c: Ca }> = ({ t, day, s, c }) => (
  <>
    <div style={{ ...abs(0, 0, 1080, day), background: M.nen_tren ? `linear-gradient(180deg, ${M.nen_tren[0]} 0%, ${M.nen_tren[1]} 100%)` : `linear-gradient(180deg, ${T[t].mid} 0%, ${T[t].tint} 100%)`, borderRadius: '0 0 72px 72px' }} />
    {/* có nhãn tên kênh: nhãn đứng ngang giữa dải, nên dời tâm ảnh lên khoảng trống phía trên nhãn */}
    {c.nen_anh && <Anh src={c.nen_anh} k={(s - c.t) / (c.het - c.t)} pos={c.pos} style={{ left: 0, top: -DOI_DAI, width: 1080, height: VU.y + 80 + DOI_DAI, borderRadius: '0 0 56px 56px' }} />}
  </>
);
/** băng chữ màu, một dòng */
export const Bang: React.FC<{ x: number; y: number; w: number; h: number; t: Tone; chu: string; co: number; hinh?: string; style?: CS }> = ({ x, y, w, h, t, chu, co, hinh, style }) => (
  <div style={{ ...abs(x, y, w, h), background: T[t].c, ...(vien(t) === T[t].c ? {} : { border: `6px solid ${vien(t)}`, boxSizing: 'border-box' }), borderRadius: 36, boxShadow: SH, ...mid, gap: 26, ...style }}>
    {hinh && <Ico k={hinh} s={co * 1.15} col={T[t].on} />}
    <Chu co={vua(co, chu, w - 70 - (hinh ? co * 1.15 + 26 : 0))} mau={T[t].on} style={{ whiteSpace: 'nowrap' }}>{chu}</Chu>
  </div>
);
export { abs, bo, cl, eio, eo, Ico, lerp, mid, P, SH, SUB };
export type { CS, Tone };
