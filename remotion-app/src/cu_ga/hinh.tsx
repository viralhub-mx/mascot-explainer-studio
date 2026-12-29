// Khuôn cu_ga: mảnh vẽ dùng chung (docs/KHUON_CU_GA.md). Mọi mốc giây, cỡ chữ, đường dẫn ảnh do scripts/khuon_cu_ga.py tính sẵn.
import React from 'react';
import { Img, staticFile } from 'remotion';
import { A, abs, BG, bo, cl, CS, eio, eo, IN, INK, lerp, mid, P, ring } from '../khuon6/nen';

export type Hinh = { src: string; w: number; h: number; fx?: number; fy?: number; fig?: number; ext?: string; mo?: boolean };
export type Tu = { w: string; start: number; end: number };
export type Cap = { text: string; hl: string[]; start: number; end: number; words: Tu[]; co?: number; tachHl?: boolean };
export type Lop = { k: string; tu: number; den: number; [x: string]: any };
export type Canh = { id: string; kieu: string; t: number; het: number; m: Record<string, any>; lop: Lop[]; [x: string]: any };
export type KCG = { caps: Cap[]; dur: number; canh: Canh[]; hinh: Record<string, Hinh>; bua: any; glue: string[]; clip?: [number, number] };
export const V = (IN.k6 || { caps: [], dur: 10, canh: [], hinh: {}, bua: {}, glue: [] }) as KCG;
export const SO_KHUNG = Math.max(30, Math.round((V.clip ? V.clip[1] - V.clip[0] : V.dur) * 30));
const CUES = ((IN.lipsync || {}).mouthCues || []) as { start: number; end: number; value: string }[];
export const moMo = (s: number) => { const c = CUES.find((x) => s >= x.start && s < x.end); return !!c && ['C', 'D', 'E', 'F', 'H'].includes(c.value); };

export const K = '#30221A', DAM = '#3E5F2B', KEM = '#FFFDF6', DO = '#93330F', XANH = '#2F5478', SAN = 1376;
export const MAU: Record<string, string> = { cam: A, xanh_la: DAM, xanh: XANH, do: DO, den: INK, trang: '#FFFFFF' };
export const sin = Math.sin, PI = Math.PI;
export const nhay = (s: number, t: number, d: number) => Math.max(0, sin(PI * P(s, t, d)));
export const rung = (s: number, t: number, m = 1) => (s >= t && s < t + 0.36 ? m * Math.exp(-(s - t) / 0.09) * Math.cos((s - t) * 88) : 0);
export const rd = (i: number, k: number) => { const v = sin(i * 127.1 + k * 311.7) * 43758.5453; return v - Math.floor(v); };
export const pic = (n: string) => V.hinh[n];

/** ảnh nguyên con: x = giữa, chan = chỗ bàn chân, H = cao; nảy nhẹ lúc đổi dáng (t), thở nhẹ khi đứng */
export const Con: React.FC<{ n: string; H: number; x: number; chan: number; s: number; t?: number; dx?: number; dy?: number; r?: number; clip?: string; lat?: boolean; tho?: number; mo?: boolean }> = ({ n, H, x, chan, s, t = -9, dx = 0, dy = 0, r = 0, clip, lat, tho = 1, mo }) => {
  const h = V.hinh[n], k = H / (h.fig || h.h), w = h.w * k, q = t < 0 ? 0 : 0.08 * ring(s - t, 0.09, 30), th = 0.008 * tho * sin(s * 5 + x), fx = (h.fx ?? h.w / 2) * k, fy = (h.fy ?? h.h) * k;
  const src = h.ext ? `${h.src}_${mo && h.mo ? 'open' : 'closed'}${h.ext}` : h.src;
  return <div style={{ position: 'absolute', left: x - fx + dx, top: chan - fy + dy, width: w, height: h.h * k, transformOrigin: `${fx}px ${fy}px`, transform: `rotate(${r.toFixed(2)}deg) scale(${((lat ? -1 : 1) * (1 + q * 0.8 - th * 0.5)).toFixed(4)},${(1 - q + th).toFixed(4)})`, clipPath: clip }}><Img src={staticFile(src)} style={{ width: '100%', height: '100%' }} /></div>;
};
export const Do: React.FC<{ n: string; x: number; y: number; w: number; r?: number; lat?: boolean; st?: CS }> = ({ n, x, y, w, r = 0, lat, st }) => {
  const z = V.hinh[n], h = (w * z.h) / z.w;
  return <Img src={staticFile(z.src)} style={{ position: 'absolute', left: x - w / 2, top: y - h / 2, width: w, height: h, transform: `rotate(${r.toFixed(1)}deg) scaleX(${lat ? -1 : 1})`, ...st }} />;
};
export const Bong: React.FC<{ x: number; y: number; w: number }> = ({ x, y, w }) => <div style={{ ...abs(x - w / 2, y - 14, w, 32), borderRadius: '50%', background: 'rgba(110,70,40,0.26)' }} />;
/** máy quay: phóng quanh điểm (fx, fy) */
export const May: React.FC<{ z?: number; fx?: number; fy?: number; dx?: number; dy?: number; children: React.ReactNode }> = ({ z = 1, fx = 540, fy = 1100, dx = 0, dy = 0, children }) => <div style={{ position: 'absolute', inset: 0, transformOrigin: `${fx}px ${fy}px`, transform: `translate(${dx.toFixed(1)}px,${dy.toFixed(1)}px) scale(${z.toFixed(4)})` }}>{children}</div>;
export const San: React.FC<{ y: number; c?: string }> = ({ y, c = '#EAD7BD' }) => <div style={{ ...abs(-600, y, 2280, 1574 - y), background: `linear-gradient(${c} 0, ${c} 30%, rgba(234,215,189,0) 88%)`, borderTop: '5px solid #CDB08A', boxSizing: 'border-box' }} />;
export const Quang: React.FC<{ x: number; y: number; r: number; c?: string }> = ({ x, y, r, c = '#F6CFB4' }) => <div style={{ ...abs(x - r, y - r, 2 * r, 2 * r), borderRadius: '50%', background: c }} />;
export const Tia: React.FC<{ s: number; c?: string; y?: number; n?: number; w?: number; day?: number }> = ({ s, c = 'rgba(255,240,214,0.55)', y = 850, n = 14, w = 80, day = 1400 }) => <div style={{ ...abs(0, 0, 1080, day), overflow: 'hidden' }}>{[...Array(n)].map((_, i) => <div key={i} style={{ ...abs(540, y, 1400, w), transformOrigin: '0 50%', transform: `rotate(${(i * (360 / n) + s * 6).toFixed(2)}deg)`, background: c, clipPath: 'polygon(0 50%,100% 0,100% 100%)' }} />)}</div>;
export const ViDu: React.FC<{ y?: number }> = ({ y = 280 }) => <div style={{ ...abs(0, y, 1080, 60), ...mid }}><div style={{ background: '#2B1F18', color: '#FFF', borderRadius: 16, padding: '3px 24px 7px', fontSize: 36, fontWeight: 900, letterSpacing: 2 }}>VÍ DỤ</div></div>;

/* ------------------------------------------------------------------ chữ */
export const So: React.FC<{ s: number; t: number; y: number; co: number; mau: string; x?: number; w?: number; children: string }> = ({ s, t, y, co, mau, x = 540, w = 1080, children }) => <div style={{ ...abs(x - w / 2, y, w, co * 1.2), ...mid, whiteSpace: 'nowrap', fontSize: co, fontWeight: 900, letterSpacing: -2, color: mau, WebkitTextStroke: `16px ${BG}`, paintOrder: 'stroke fill' as any, transform: `scale(${lerp(1.08, 1, bo(P(s, t, 0.3), 2)).toFixed(3)})` } as CS}>{children}</div>;
export const The: React.FC<{ s: number; t: number; x: number; y: number; co: number; mau: string; r?: number; children: string }> = ({ s, t, x, y, co, mau, r = 0, children }) => <div style={{ ...abs(x - 500, y, 1000, co * 1.6), ...mid }}><div style={{ background: mau, color: '#FFF', borderRadius: 20, padding: `2px ${co * 0.55}px ${co * 0.14}px`, fontSize: co, fontWeight: 900, whiteSpace: 'nowrap', transform: `rotate(${r}deg) scale(${lerp(0.4, 1, bo(P(s, t, 0.3), 1.6)).toFixed(3)})` }}>{children}</div></div>;
/** bảng kem viền nâu, nhiều dòng; treo = có hai dây ở trên */
export const Bang: React.FC<{ s: number; t: number; x: number; y: number; w: number; h: number; co: number; mau: string; nen?: string; r?: number; treo?: boolean; dong: string[] }> = ({ s, t, x, y, w, h, co, mau, nen = KEM, r = 0, treo, dong }) => <div style={{ ...abs(x - w / 2, y, w, h), transform: `rotate(${r}deg) scale(${lerp(0.7, 1, bo(P(s, t, 0.24), 1.4)).toFixed(3)})` }}>
  {treo && [0.13, 0.87].map((q) => <div key={q} style={{ ...abs(w * q - 7, -1184, 14, 1200), background: K }} />)}
  <div style={{ position: 'absolute', inset: 0, background: nen, border: `9px solid ${K}`, borderRadius: 32, boxSizing: 'border-box', boxShadow: '0 12px 0 rgba(90,50,24,0.24)', ...mid, flexDirection: 'column', color: mau, fontSize: co, fontWeight: 900, lineHeight: 1.18, whiteSpace: 'nowrap', letterSpacing: -1, paddingBottom: co * 0.08 }}>{dong.map((d, i) => <span key={i}>{d}</span>)}</div>
</div>;
export const Hoi: React.FC<{ s: number; t: number; x: number; y: number; co: number; mau: string; children: string }> = ({ s, t, x, y, co, mau, children }) => <div style={{ ...abs(x - 80, y - co * 0.6, 160, co * 1.2), ...mid, fontSize: co, fontWeight: 900, color: mau, WebkitTextStroke: `12px ${KEM}`, paintOrder: 'stroke fill' as any, transform: `rotate(${(8 * sin(s * 6 + x)).toFixed(1)}deg) scale(${bo(P(s, t, 0.25), 2).toFixed(3)})` } as CS}>{children}</div>;
/** phép trừ: từng dòng trượt vào từ trái, dòng "còn" hiện sau cùng */
export const Tru: React.FC<{ s: number; y: number; co: number; dong: { t: number; so: string; ten: string }[]; con?: { t: number; so: string; ten: string } }> = ({ s, y, co, dong, con }) => {
  const cao = co * 1.36, rong = co * 4.7, am = (x: string) => /^[−-]/.test(x);
  const hang = (d: { t: number; so: string; ten: string }, i: number, c: string, z = 1) => <div key={i} style={{ ...abs(lerp(-1100, 0, eo(P(s, d.t, 0.16))), 24 + i * cao, 924, cao), display: 'flex', alignItems: 'center', gap: 26, fontWeight: 900, whiteSpace: 'nowrap', fontSize: co }}><span style={{ width: rong, textAlign: 'right', color: c, fontSize: co * z }}>{d.so}</span><span style={{ color: INK, fontSize: co * 0.84 }}>{d.ten}</span></div>;
  return <div style={{ ...abs(60, y, 960, 48 + (dong.length + (con ? 1.25 : 0)) * cao), background: KEM, border: `9px solid ${K}`, borderRadius: 32, boxSizing: 'border-box', overflow: 'hidden', boxShadow: '0 12px 0 rgba(90,50,24,0.24)' }}>
    {dong.map((d, i) => s >= d.t && hang(d, i, am(d.so) ? DO : i === 0 && dong.some((q) => am(q.so)) ? DAM : INK))}
    {con && s >= con.t && <><div style={{ ...abs(40, 24 + dong.length * cao + 2, 862, 7), background: K, borderRadius: 4 }} /><div style={{ position: 'absolute', left: 0, top: cao * 0.18 }}>{hang(con, dong.length, A, 1.06)}</div></>}
  </div>;
};

/* ------------------------------------------------------------------ hiệu ứng */
export const LongBay: React.FC<{ s: number; t: number; x: number; y: number; n: number; san: number; w?: number }> = ({ s, t, x, y, n, san, w = 74 }) => { const d = s - t; return <>{[...Array(n)].map((_, i) => { const a = rd(i, 1) * 2 * PI, v = 170 + 330 * rd(i, 2), e = 1 - Math.exp(-d / 0.22), px = x + Math.cos(a) * v * e + 40 * sin(d * 4 + i) * e, py = y + Math.sin(a) * v * 0.9 * e - 60 * e + 150 * d * d * (0.6 + rd(i, 3)) + 90 * d, nam = py > san; return <Img key={i} src={staticFile(V.hinh['do:long'].src)} style={{ position: 'absolute', left: px - w / 2, top: Math.min(py, san - 20 * rd(i, 4)) - w / 2, width: w * (0.75 + 0.5 * rd(i, 5)), transform: `rotate(${(i * 67 + (nam ? 0 : 60 * sin(d * 5 + i * 2))).toFixed(0)}deg)` }} />; })}</>; };
export const ToBay: React.FC<{ s: number; t: number; x: number; y: number; n: number; san: number; to: string; w?: number }> = ({ s, t, x, y, n, san, to, w = 190 }) => { const d = s - t; return <>{[...Array(n)].map((_, i) => { const vx = (rd(i, 1) - 0.5) * 900, vy = -(700 + 700 * rd(i, 2)), g = 2300, het = (-vy + Math.sqrt(vy * vy + 2 * g * (san - y))) / g, e = Math.min(d, het), px = Math.max(-40, Math.min(930, x + vx * e)); return <Img key={i} src={staticFile(V.hinh[to].src)} style={{ position: 'absolute', left: px - w / 2, top: y + vy * e + 0.5 * g * e * e, width: w, transform: `rotate(${((rd(i, 3) - 0.5) * 700 * e).toFixed(0)}deg) scaleY(${(d < het ? 0.55 + 0.45 * Math.abs(Math.cos(e * 9 + i)) : 0.5).toFixed(2)})` }} />; })}</>; };
/** chồng tiền: n cọc xếp chồng từ dưới lên, cọc sau rơi xuống cọc trước */
export const Tien: React.FC<{ s: number; t: number; x: number; chan: number; n: number; w: number }> = ({ s, t, x, chan, n, w }) => { const z = V.hinh['do:coc'], h = (w * z.h) / z.w; return <>{[...Array(n)].map((_, i) => { const t1 = t + i * 0.07, u = P(s, t1 - 0.2, 0.2); return <Img key={i} src={staticFile(z.src)} style={{ position: 'absolute', left: x - w / 2 + (i % 2 ? 5 : -4), top: chan - h - i * w * 0.23 - (t < 0 ? 0 : 900 * (1 - u * u) + 20 * nhay(s, t1, 0.16)), width: w, height: h, opacity: t < 0 || s >= t1 - 0.2 ? 1 : 0 }} />; })}</>; };
/** tay mặc áo xanh thò vào từ mép khung; (x, y) = chỗ hai ngón kẹp; cam = đang kẹp nhúm lông */
export const Tay: React.FC<{ x: number; y: number; w?: number; r?: number; phai?: boolean; cam?: boolean }> = ({ x, y, w = 270, r = 0, phai, cam }) => { const z = V.hinh['do:tay'], h = (w * z.h) / z.w; return <div style={{ position: 'absolute', left: x, top: y, transform: `scaleX(${phai ? -1 : 1}) rotate(${(-78 + r).toFixed(2)}deg)` }}>{cam && <Img src={staticFile(V.hinh['do:nam_long'].src)} style={{ position: 'absolute', left: -160, top: -30, width: 320 }} />}<div style={{ ...abs(-w / 2 + w * 0.236, -h - 1200, w * 0.6, 1212), background: 'rgb(40,46,112)', borderLeft: `7px solid ${K}`, borderRight: `7px solid ${K}`, boxSizing: 'border-box' }} /><Img src={staticFile(z.src)} style={{ position: 'absolute', left: -w / 2, top: -h * 0.93, width: w, height: h }} /></div>; };
export const Mui: React.FC<{ s: number; x: number; y: number; w: number; r?: number; ngang?: boolean }> = ({ s, x, y, w, r = 0, ngang }) => <svg viewBox="0 0 100 110" style={{ ...abs(x - w / 2 + (ngang ? Math.sign(r) * 26 * Math.abs(sin(s * 6)) : 0), y - w * 0.55 + (ngang ? 0 : 34 * Math.abs(sin(s * 6))), w, w * 1.1), overflow: 'visible', transform: `rotate(${r}deg)` }}>{[[K, 30], [A, 17]].map(([c, d]) => <path key={c} d="M50 10 V90 M16 58 L50 94 L84 58" fill="none" stroke={c as string} strokeWidth={d as number} strokeLinecap="round" strokeLinejoin="round" />)}</svg>;
export const Tim: React.FC<{ s: number; t: number; x: number; y: number; n: number }> = ({ s, t, x, y, n }) => <>{[...Array(n)].map((_, i) => { const u = ((s - t) * 0.8 + i / n) % 1; return <svg key={i} viewBox="0 0 100 92" style={{ ...abs(x + 90 * sin(i * 2.4 + u * 3) - 30, y - 330 * u, 62, 57), opacity: Math.min(1, 3 * (1 - u)) }}><path d="M50 88 C-20 40 14 -8 50 22 C86 -8 120 40 50 88Z" fill="#E8503A" stroke={K} strokeWidth={8} /></svg>; })}</>;
export const PhaoGiay: React.FC<{ s: number; t: number; n: number }> = ({ s, t, n }) => { const d = s - t; return <>{[...Array(n)].map((_, i) => <div key={i} style={{ ...abs(1080 * rd(i, 1) + 26 * sin(d * 5 + i), 260 - 500 * rd(i, 2) + ((d * (330 + 220 * rd(i, 3))) % 1500), 20, 30), background: ['#E8503A', '#F0B63B', '#4F7BA6', '#5F7F48'][i % 4], border: `3px solid ${K}`, boxSizing: 'border-box', transform: `rotate(${(d * 300 * (rd(i, 4) - 0.5) + i * 40).toFixed(0)}deg) scaleY(${(0.35 + 0.65 * Math.abs(Math.cos(d * 7 + i))).toFixed(2)})` }} />)}</>; };
/** đèn treo, chùm sáng rọi xuống; bật từ mốc t */
export const Den: React.FC<{ s: number; t: number; x: number; y: number; w: number; dai: number; rong: number }> = ({ s, t, x, y, w, dai, rong }) => { const z = V.hinh['do:den'], h = (w * z.h) / z.w, on = P(s, t, 0.12); return <div style={abs(x, y)}>
  <div style={{ ...abs(-rong, h * 0.86, rong * 2, dai), opacity: on, background: 'linear-gradient(rgba(255,232,150,0.85), rgba(255,236,170,0.28) 85%, rgba(255,236,170,0))', clipPath: `polygon(${50 - (w * 15) / rong}% 0, ${50 + (w * 15) / rong}% 0, 100% 100%, 0 100%)` }} />
  <div style={{ ...abs(-7, -900, 14, 906), background: K }} /><Img src={staticFile(z.src)} style={{ position: 'absolute', left: -w / 2, top: 0, width: w, height: h, filter: on > 0.5 ? undefined : 'brightness(0.55) saturate(0.3)' }} /></div>; };
export const Ban: React.FC<{ x: number; y: number; w: number; j?: number; r?: number }> = ({ x, y, w, j = 0, r = 0 }) => <div style={{ position: 'absolute', inset: 0, transformOrigin: `${x}px 1372px`, transform: `translateY(${j.toFixed(1)}px) rotate(${r.toFixed(2)}deg)` }}>
  {[x - w / 2 + 43, x + w / 2 - 91].map((q) => <div key={q} style={{ ...abs(q, y + 60, 48, 1311 - y), background: '#A5673B', border: `7px solid ${K}`, borderRadius: 10, boxSizing: 'border-box' }} />)}
  <div style={{ ...abs(x - w / 2, y, w, 84), background: 'linear-gradient(#D69555,#BD7A41)', border: `8px solid ${K}`, borderRadius: 22, boxSizing: 'border-box' }} /></div>;
/** vị trí theo mốc: [[giây, x, y], …], giữa hai mốc trượt êm */
export const cho = (di: [number, number, number][] | undefined, s: number, x: number, y: number): [number, number] => {
  if (!di || !di.length) return [x, y];
  let a: [number, number] = [x, y];
  di.forEach(([t, u, v], i) => { const t0 = i ? di[i - 1][0] : t - 0.34, k = eio(cl((s - t0) / Math.max(0.05, t - t0))); if (s >= t0) a = [lerp(i ? di[i - 1][1] : x, u, k), lerp(i ? di[i - 1][2] : y, v, k)]; });
  return a;
};
