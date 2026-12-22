// Khuôn mới "v5" (Sếp duyệt 22/12/2026): số đo, màu có nghĩa và toán dùng chung.
// Mọi con số bố cục / màu lấy từ config/bang_so.json (bảng số duy nhất), cỡ chữ từ design_tokens.json.
import React from 'react';
import BS from '../../../config/bang_so.json';
import TOK from '../design_tokens.json';

export type CS = React.CSSProperties;
export type BoCuc = 'A' | 'B' | 'C';
export type Nghia = 'canh_bao' | 'thong_tin' | 'da_kiem' | 'vi_du' | 'thuong';
export type Rect = { x: number; y: number; w: number; h: number };
export const SO = BS;
export const DAY = BS.khung.day_sach_tu_y;
export const INK = TOK.color.ink;
export const SUB = TOK.color.inkSub;
export const WH = '#FFFDF9';
export const FS = TOK.font;

type Mau = { c: string; nen: string; vua: string; dam: string; chu: string };
const M = BS.mau as any;
/** 4 màu có nghĩa; "thuong" = kem trung tính (không mang nghĩa) */
export const MAU: Record<Nghia, Mau> = {
  canh_bao: M.canh_bao,
  thong_tin: M.thong_tin,
  da_kiem: M.da_kiem,
  vi_du: M.vi_du,
  thuong: { c: '#D8CDBB', nen: '#FFF9F0', vua: '#EFE6D6', dam: '#1F1F1F', chu: '#1F1F1F' },
};
export const KEM = '#FFFDF9';
export const BONG = '0 2px 4px rgba(60,40,20,0.08), 0 14px 32px rgba(70,45,20,0.15)';

export const cl = (x: number) => Math.max(0, Math.min(1, x));
export const lerp = (a: number, b: number, k: number) => a + (b - a) * k;
export const eo = (k: number) => 1 - Math.pow(1 - cl(k), 3);
export const eio = (k: number) => {
  const x = cl(k);
  return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
};
export const bo = (k: number, s = 1.2) => {
  const x = cl(k) - 1;
  return 1 + (s + 1) * x * x * x + s * x * x;
};
export const P = (s: number, t: number, d = 0.5) => cl((s - t) / d);
/** rung tắt dần sau một cú chạm */
export const ring = (d: number, tau = 0.1, w = 26) => (d >= 0 && d < 1 ? Math.exp(-d / tau) * Math.cos(d * w) : 0);
export const abs = (r: Rect): CS => ({ position: 'absolute', left: r.x, top: r.y, width: r.w, height: r.h });
export const mid: CS = { display: 'flex', alignItems: 'center', justifyContent: 'center' };
/** bề ngang ước lượng của chữ đậm 900, tính theo cỡ chữ (chữ hoa rộng hơn chữ thường) */
export const ngang = (text: string) => [...text].reduce((n, ch) => n + (ch === ' ' ? 0.28 : /[ijlI.,!:;'|]/.test(ch) ? 0.36 : /[MWmw%≈@]/.test(ch) ? 0.92 : ch !== ch.toLowerCase() ? 0.745 : 0.62), 0);
/** chữ dài thì nhỏ lại cho vừa 1 dòng, không dưới sàn */
export const vua = (base: number, text: string, w: number, san: number = TOK.min.body) => Math.max(san, Math.min(base, Math.floor(w / Math.max(0.6, ngang(text)))));

export const BS_CU = (BS as any).cu as { bua: { go_vao: 'mat' | 'canh'; bo_dang: 'cu' | 'moi' } };
export const boCucCua = (beat: any): BoCuc => (beat?.boCuc as BoCuc) || (BS.bo_cuc.mac_dinh as BoCuc);
export const soDo = (b: BoCuc) => (BS.bo_cuc as any)[b] as {
  the: Rect;
  phu_de: Rect & { can: 'left' | 'center'; co: number };
  cu: { cx: number; chan: number; cao: number };
};
