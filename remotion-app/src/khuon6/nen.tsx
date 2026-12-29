// Khuôn v6 (Sếp duyệt 22/12/2026): màu có nghĩa, toán, mảnh dùng chung. Mọi mốc giây do scripts/khuon6.py tính sẵn.
import React from 'react';
import { getInputProps, Img, staticFile } from 'remotion';
import TOK from '../design_tokens.json';
import { ngang } from '../khuon/kit';
import BS from '../../../config/bang_so.json';

export type Word = { w: string; start: number; end: number };
export type Cap = { text: string; hl: string[]; start: number; end: number; words: Word[] };
export type CS = React.CSSProperties;
export const IN = (getInputProps() || {}) as any;
export type Muc = { so?: string; ten: string; hinh: string; mau: Tone; cham?: number | 'het'; co?: number };
export type Canh = { id: string; kieu: string; t: number; het: number; huong: 'L' | 'R' | 'U'; muc?: Muc; mucMoi?: boolean; m: any; [k: string]: any };
export type Tro = { ten: string; luc: number; x?: number; y?: number; [k: string]: any };
export const V = (IN.k6 || { caps: [], dur: 10, canh: [], dang: [], tro: [], cu: {}, glue: [] }) as { caps: Cap[]; dur: number; canh: Canh[]; tro: Tro[]; dang: { t: number; p: string; x: number; flip?: boolean }[]; cu: Record<string, any>; bua?: any; nenLoop: number; het: number; glue: string[]; clip?: [number, number] };
/** tập mới (canh.json "ne_chu": 4): thanh trình duyệt để trống, bóng cú to không lan xuống 18 % đáy */
export const AN_TOAN = !!(V as any).anToan;
export const GOC = !!IN.boCucGoc; // true = đúng bố cục gốc trước khi nâng (chỉ để so máy)
/** bố cục to và hạ thấp, mặc định của tập mới: canh.json "bo_cuc": "lon"; không khai = bố cục cũ (số ở config/bang_so.json, mục bo_cuc_lon) */
export const LON = !GOC && (V as any).boCuc === 'lon' ? BS.bo_cuc_lon : undefined;
export const SO_KHUNG = Math.max(30, Math.round((V.clip ? V.clip[1] - V.clip[0] : V.dur) * 30));
export const CUES = ((IN.lipsync || {}).mouthCues || []) as { start: number; end: number; value: string }[];
/* màu có nghĩa: A đất = tiền mất, cảnh báo, số mục · B xanh dương = thông tin, ví · G xanh lá = kiểm tra, còn lại · Y vàng = tiền, ví dụ */
export const INK = TOK.color.ink, SUB = TOK.color.inkSub, BG = TOK.color.bg, A = TOK.color.accent, WH = '#FFFDF9';
export type Tone = 'A' | 'B' | 'G' | 'Y' | 'N';
export const T: Record<Tone, { c: string; tint: string; mid: string; dk: string; on: string }> = {
  A: { c: A, tint: '#FBEDE6', mid: '#F0CDBE', dk: '#8F3F22', on: '#FFF' },
  B: { c: '#4F7BA6', tint: '#E9F0F6', mid: '#C5D7E6', dk: '#2F5478', on: '#FFF' },
  G: { c: '#5F7F48', tint: '#EDF3E6', mid: '#CBDBBB', dk: '#3F5A2C', on: '#FFF' },
  Y: { c: '#E3AC45', tint: '#FCF3DD', mid: '#F4DCA2', dk: '#7A5410', on: '#1F1F1F' },
  N: { c: '#D8CDBB', tint: '#FFF9F0', mid: '#EFE6D6', dk: '#1F1F1F', on: '#1F1F1F' },
};
export const SH = '0 2px 4px rgba(60,40,20,0.08), 0 14px 32px rgba(70,45,20,0.15)';
export const card = (t: Tone, b = 5): CS => ({ background: `linear-gradient(170deg, #FFFCF6 0%, ${T[t].tint} 100%)`, borderRadius: 30, border: `${b}px solid ${T[t].c}`, boxShadow: SH, boxSizing: 'border-box' });
export const F = { cap: 48, h1: 92, h2: 56, h3: 46, body: 40, label: 34 };

/* ------------------------------------------------------------------ toán */
export const cl = (x: number) => Math.max(0, Math.min(1, x));
export const lerp = (a: number, b: number, k: number) => a + (b - a) * k;
export const eo = (k: number) => 1 - Math.pow(1 - cl(k), 3);
export const eio = (k: number) => { const x = cl(k); return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
export const bo = (k: number, s = 1.2) => { const x = cl(k) - 1; return 1 + (s + 1) * x * x * x + s * x * x; };
export const P = (s: number, t: number, d = 0.5) => cl((s - t) / d);
export const ring = (d: number, tau = 0.1, w = 26) => (d >= 0 && d < 1 ? Math.exp(-d / tau) * Math.cos(d * w) : 0);
/** cảnh khai "nghiem": true (chuyện buồn, cảnh báo nghiêm túc): không nảy, đi chậm hơn và dừng hẳn. Cảnh khác giữ nguyên như cũ */
const NGHIEM = V.canh.filter((c) => c.nghiem), CHAM = BS.luc.cham;
export const laNghiem = (t: number) => NGHIEM.some((c) => t >= c.t - 0.001 && t < c.het);
/** vào vọt nhẹ (bo) bắt đầu ở giây t, dài d */
export const boT = (s: number, t: number, d: number, vot: number) => (laNghiem(t) ? eo(P(s, t, d * CHAM)) : bo(P(s, t, d), vot));
export const abs = (x: number, y: number, w?: number, h?: number): CS => ({ position: 'absolute', left: x, top: y, width: w, height: h });
export const mid: CS = { display: 'flex', alignItems: 'center', justifyContent: 'center' };
export const rise = (s: number, t: number, dy = 34, dx = 0): CS => {
  if (s < t) return { opacity: 0, transform: `translate(${dx}px,${dy}px)` };
  const k = boT(s, t, 0.5, 1.2);
  return { opacity: cl((s - t) / 0.14), transform: `translate(${((1 - k) * dx).toFixed(2)}px,${((1 - k) * dy).toFixed(2)}px) scale(${(0.94 + 0.06 * k).toFixed(4)})` };
};
export const pulse = (s: number, t: number, a = 0.06, d = 0.45) => { const k = (s - t) / d; return k > 0 && k < 1 && !laNghiem(t) ? 1 + a * Math.sin(Math.PI * k) : 1; };

/* ------------------------------------------------------------------ nhịp giữ hình khỏi đứng yên trong 10 giây đầu (canh.json: "nhip_dau": true).
   Lúc nào cần nhịp do scripts/khuon6.py tính (k6.nhip); không có thì hai hàm dưới trả về 1, hình y như cũ */
type Nhip = { t: number; may: boolean };
const NHIP: Nhip[] = (V as any).nhip || [], ND = BS.nhip_dau;
/** nhịp lẻ phóng vào, nhịp chẵn lùi ra, mỗi nhịp đi một mạch trong ND.dai_giay */
const mucNhip = (s: number, may: boolean) => NHIP.filter((x) => x.may === may).reduce((a, x, i) => a + (i % 2 ? -1 : 1) * eio(P(s, x.t, ND.dai_giay)), 0);
/** hệ số phóng thêm cho ẢNH: chữ và số trên thẻ đứng nguyên */
export const nhipAnh = (s: number) => 1 + (ND.anh - 1) * mucNhip(s, false);
/** hệ số phóng cả khối thẻ, chỉ dùng ở thẻ không có ảnh */
export const nhipMay = (s: number) => 1 + (ND.may - 1) * mucNhip(s, true);

/* ------------------------------------------------------------------ mảnh dùng chung */
export const Photo: React.FC<{ n: string; s: number; t0: number; t1: number; style: CS; pos?: string; z?: [number, number]; r?: number; pan?: [number, number]; fl?: string; bd?: string }> = ({ n, s, t0, t1, style, pos, z = [1.04, 1.13], r = 30, pan = [-12, -8], fl, bd }) => {
  const k = cl((s - t0) / Math.max(0.5, t1 - t0));
  return (
    <div style={{ position: 'absolute', overflow: 'hidden', borderRadius: r, border: bd || `6px solid ${WH}`, boxSizing: 'border-box', boxShadow: '0 14px 32px rgba(70,45,20,0.2)', background: '#E9DFD0', ...style }}>
      <Img src={staticFile(n)} style={{ width: '100%', height: '100%', objectFit: 'cover', filter: fl, objectPosition: pos || 'center', transform: `translate(${pan[0] * k}px,${pan[1] * k}px) scale(${lerp(z[0], z[1], k) * nhipAnh(s)})` }} />
    </div>
  );
};
export const Pill: React.FC<{ children: React.ReactNode; t?: Tone; solid?: boolean; size?: number; style?: CS }> = ({ children, t = 'A', solid, size = F.label, style }) => (
  <div style={{ display: 'inline-flex', alignItems: 'center', gap: 12, background: solid ? T[t].c : WH, color: solid ? T[t].on : INK, border: `4px solid ${T[t].c}`, borderRadius: 999, padding: '9px 28px', fontSize: size, fontWeight: 900, whiteSpace: 'nowrap', boxShadow: '0 8px 20px rgba(70,45,20,0.16)', ...style }}>{children}</div>
);
export const Logo: React.FC<{ src: string; w: number; h: number; style?: CS }> = ({ src, w, h, style }) => (
  <div style={{ width: w, height: h, background: '#FFF', borderRadius: 24, border: '3px solid rgba(31,31,31,0.08)', boxShadow: '0 10px 24px rgba(31,31,31,0.13)', boxSizing: 'border-box', padding: `${h * 0.15}px ${w * 0.08}px`, ...mid, ...style }}>
    <Img src={staticFile(src)} style={{ width: '100%', height: '100%', objectFit: 'contain' }} />
  </div>
);
export const Coin: React.FC<{ s?: number; style?: CS; ky?: string }> = ({ s = 60, style, ky = '$' }) => (
  <div style={{ position: 'absolute', width: s, height: s, borderRadius: 999, background: 'radial-gradient(circle at 35% 30%, #FBE3A6 0%, #E3AC45 60%, #B07C1E 100%)', border: '3px solid #FFF6DF', boxSizing: 'border-box', color: '#6B4708', fontWeight: 900, fontSize: s * 0.54, boxShadow: '0 6px 12px rgba(120,80,20,0.32)', ...mid, ...style }}>{ky}</div>
);
export const Ico: React.FC<{ k: string; s?: number; col?: string }> = ({ k, s = 60, col = A }) => {
  const st = { fill: 'none', stroke: col, strokeWidth: 3.2, strokeLinecap: 'round' as const, strokeLinejoin: 'round' as const };
  const b: Record<string, React.ReactNode> = {
    store: <><path d="M7 20v21h34V20" {...st} /><path d="M5 20 9 7h30l4 13a5 5 0 0 1-9.5 0 5 5 0 0 1-9.5 0 5 5 0 0 1-9.5 0A5 5 0 0 1 5 20z" {...st} /><path d="M19 41V29h10v12" {...st} /></>,
    out: <><rect x="5" y="14" width="28" height="22" rx="4" {...st} /><path d="M5 21h28M38 14v22M31 29l7 7 7-7" {...st} /></>,
    swap: <path d="M9 17h29l-7-7M39 31H10l7 7" {...st} />,
    bank: <><path d="M6 18 24 7l18 11z" {...st} /><path d="M10 22v14M19 22v14M29 22v14M38 22v14M6 40h36" {...st} /></>,
    wallet: <><rect x="6" y="12" width="36" height="26" rx="5" {...st} /><path d="M6 19h30M31 26h11v8H31a4 4 0 0 1 0-8z" {...st} /></>,
    box: <><path d="M6 15 24 6l18 9v19l-18 9-18-9z" {...st} /><path d="M6 15l18 9 18-9M24 24v19" {...st} /></>,
    truck: <><path d="M4 12h24v22H4zM28 19h9l7 8v7H28z" {...st} /><circle cx="13" cy="36" r="4" fill="#FFF" stroke={col} strokeWidth={3} /><circle cx="35" cy="36" r="4" fill="#FFF" stroke={col} strokeWidth={3} /></>,
    ad: <><path d="M7 20v9h7l17 9V11L14 20z" {...st} /><path d="M36 19a7 7 0 0 1 0 11M14 29l3 11h6l-3-9" {...st} /></>,
    lock: <><rect x="9" y="21" width="30" height="21" rx="5" {...st} /><path d="M15 21v-6a9 9 0 0 1 18 0v6M24 29v6" {...st} /></>,
    eye: <><path d="M4 24s7-12 20-12 20 12 20 12-7 12-20 12S4 24 4 24z" {...st} /><circle cx="24" cy="24" r="6" {...st} /></>,
    link: <path d="M20 28l8-8M17 22l-5 5a7 7 0 0 0 10 10l5-5M31 26l5-5a7 7 0 0 0-10-10l-5 5" {...st} />,
    chat: <path d="M6 10h36v24H22l-9 8v-8H6z" {...st} />,
    check: <path d="M10 25l9 9 19-20" {...st} strokeWidth={6} />,
    doc: <><path d="M11 5h19l8 8v30H11z" {...st} /><path d="M29 5v9h9M17 22h15M17 29h15M17 36h9" {...st} /></>,
    user: <><circle cx="24" cy="16" r="9" {...st} /><path d="M7 42c1-10 8-15 17-15s16 5 17 15" {...st} /></>,
    office: <><path d="M9 43V8h20v35M29 19h10v24M4 43h40" {...st} /><path d="M15 15h3M22 15h2M15 23h3M22 23h2M15 31h3M22 31h2" {...st} /></>,
    globe: <><circle cx="24" cy="24" r="18" {...st} /><path d="M6 24h36M24 6c6 6 7 12 7 18s-1 12-7 18c-6-6-7-12-7-18s1-12 7-18z" {...st} /></>,
    clock: <><circle cx="24" cy="24" r="18" {...st} /><path d="M24 13v11l8 6" {...st} /></>,
    card: <><rect x="5" y="11" width="38" height="27" rx="5" {...st} /><path d="M5 20h38M11 30h9" {...st} /></>,
    laptop: <><rect x="9" y="10" width="30" height="21" rx="3" {...st} /><path d="M4 38h40" {...st} /></>,
    pct: <><circle cx="14" cy="14" r="6" {...st} /><circle cx="34" cy="34" r="6" {...st} /><path d="M37 9 11 39" {...st} /></>,
    warn: <><path d="M24 6 44 41H4z" {...st} /><path d="M24 18v11M24 35v1" {...st} /></>,
    cal: <><rect x="6" y="10" width="36" height="32" rx="5" {...st} /><path d="M6 19h36M15 5v9M33 5v9" {...st} /></>,
    scale: <><path d="M24 6v34M14 41h20M8 13h32M8 13 3 26h10zM40 13l-5 13h10z" {...st} strokeWidth={2.4} /><path d="M3 26a5 4 0 0 0 10 0zM35 26a5 4 0 0 0 10 0z" {...st} strokeWidth={2.4} /></>,
  };
  return <svg width={s} height={s} viewBox="0 0 48 48" style={{ flex: 'none' }}>{b[k]}</svg>;
};
export const HL: React.FC<{ s: number; t: number; tone?: Tone; children: React.ReactNode }> = ({ s, t, tone = 'A', children }) => (
  <span style={{ backgroundImage: `linear-gradient(transparent 58%, ${T[tone].mid} 58%, ${T[tone].mid} 94%, transparent 94%)`, backgroundRepeat: 'no-repeat', backgroundSize: `${(eo(P(s, t, 0.4)) * 100).toFixed(1)}% 100%`, padding: '0 6px' }}>{children}</span>
);

/** cỡ chữ vừa 1 dòng trong w (không dưới sàn) */
export const vuaCo = (base: number, text: string, w: number, san = 32) => Math.max(san, Math.min(base, Math.floor(w / Math.max(0.6, ngang(text)))));
/** cỡ chữ do scripts/khuon6.py (khop_chu) đo bằng phông thật: chỉ có khi dòng chữ tràn khung, không có thì giữ cỡ gốc */
export const coChu = (c: any, k: string, goc: number, i?: number): number => (i === undefined ? c.co?.[k] : c.co?.[k]?.[i]) ?? goc;
/** "Hụt ở *3 chỗ*" -> phần trong * * đổi màu nhấn */
export const Nhan: React.FC<{ s: string; c?: string }> = ({ s, c = A }) => <>{s.split('*').map((x, i) => (i % 2 ? <span key={i} style={{ color: c }}>{x}</span> : <React.Fragment key={i}>{x}</React.Fragment>))}</>;
export const LogoHinh: React.FC<{ o: any; w: number; h: number; t: Tone }> = ({ o, w, h, t }) => (o.logo ? <Logo src={o.logo} w={w} h={h} /> : <div style={{ width: h, height: h, borderRadius: h * 0.27, background: T[t].c, ...mid }}><Ico k={o.hinh} s={h * 0.76} col={T[t].on} /></div>);
/* ================================================================== PHẦN TỬ HIỆN THEO LỜI: ô mới nở ra, ô cũ dạt sang */
export type Kind = 'no' | 'nay' | 'so' | 'lat';
/** kiểu vào theo loại: no = ô nở, nay = logo nảy nhẹ, so = số lăn lên (cảnh nghiêm túc đi chậm nên lăn quãng ngắn, không chạm nhãn dưới), lat = lật */
export const vao = (s: number, t: number, k: Kind): CS => {
  const d = s - t; if (d < 0) return { opacity: 0 };
  if (k === 'nay') return { opacity: cl(d / 0.08), transform: `scale(${lerp(0.5, 1, boT(s, t, 0.42, 2.6)).toFixed(4)})` };
  if (k === 'so') return { opacity: cl(d / 0.06), transform: `translateY(${((laNghiem(t) ? 34 : 90) * (1 - boT(s, t, 0.36, 1.6))).toFixed(1)}px)` };
  if (k === 'lat') return { opacity: cl(d / 0.06), transform: `perspective(900px) rotateX(${(-88 * (1 - boT(s, t, 0.4, 1.5))).toFixed(1)}deg)` };
  return { opacity: cl(d / 0.1), transform: `scale(${lerp(0.72, 1, boT(s, t, 0.4, 1.3)).toFixed(4)})` };
};
/** 1 dòng trong cột: chiều cao nở từ 0 nên các dòng cũ tự dạt lên */
export const Gr: React.FC<{ s: number; t: number; h: number; k?: Kind; children: React.ReactNode }> = ({ s, t, h, k = 'no', children }) => s < t ? null : (
  <div style={{ height: h * eo(P(s, t, 0.34)), flex: 'none', width: '100%', ...mid, overflow: k === 'so' ? 'hidden' : 'visible' }}><div style={{ flex: 'none', width: '100%', height: h, ...mid, ...vao(s, t, k) }}>{children}</div></div>
);
/** hàng ngang: ô i nở từ bề rộng 0 ở ts[i], các ô trước dạt sang trái */
export const hang = (s: number, ts: number[], x0: number, w: number, gap: number) => {
  const q = ts.map((t, i) => (i === 0 ? (s >= t ? 1 : 0) : eio(P(s, t - 0.04, 0.42)))), sum = q.reduce((a, b) => a + b, 0) || 1, free = w - gap * q.slice(1).reduce((a, b) => a + b, 0);
  let x = x0; return q.map((z, i) => { const ww = (free * z) / sum, r = { x, w: ww, q: z }; x += ww + gap * (i + 1 < q.length ? q[i + 1] : 0); return r; });
};
export const pct = (s: number, t: number, d: number) => ((((s - t) % d) + d) % d) / d;
export const Spark: React.FC<{ s: number; t: number; x: number; y: number; dirs: number[]; c?: string }> = ({ s, t, x, y, dirs, c = A }) => { const k = s - t; return k >= 0 && k < 0.22 ? <svg style={{ ...abs(0, 0, 1080, 1920), zIndex: 62 }}>{dirs.map((d) => { const r = (d * Math.PI) / 180, r0 = 26 + k * 330, r1 = r0 + 38 * (1 - k * 4.4); return <line key={d} x1={x + r0 * Math.cos(r)} y1={y + r0 * Math.sin(r)} x2={x + r1 * Math.cos(r)} y2={y + r1 * Math.sin(r)} stroke={c} strokeWidth={9} strokeLinecap="round" />; })}</svg> : null; };

