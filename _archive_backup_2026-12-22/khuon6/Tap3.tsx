// tnt06 v6 (Sếp 22/12/2026): vệt bút dạ như tập 1-2, phần tử nở ra từng cái theo lời, sơ đồ dòng tiền lớn, bàn gỗ thấp, cú chớp mắt.
// Mỗi khung đúng 1 PNG cú nguyên con (mascot_new + mascot_v6). Sinh từ V5.tsx bằng _make/py/v6/tao_v6.py + cảnh mới.
import React from 'react';
import { AbsoluteFill, Audio, Img, getInputProps, staticFile, useCurrentFrame } from 'remotion';
import TOK from '../design_tokens.json';
import META from '../../public/mascot_v6/meta.json';
import { paperBackground } from '../MascotExplainer';

type Word = { w: string; start: number; end: number };
type Cap = { text: string; hl: string[]; start: number; end: number; words: Word[] };
type CS = React.CSSProperties;
const IN = (getInputProps() || {}) as any;
const V = (IN.v6 || { caps: [], dur: 10 }) as { caps: Cap[]; dur: number; clip?: [number, number] };
const GOC = !!IN.boCucGoc; // true = đúng bố cục v6 của tập 3 (chỉ để so máy)
export const V6_FRAMES = Math.max(30, Math.round((V.clip ? V.clip[1] - V.clip[0] : V.dur) * 30));
const CUES = ((IN.lipsync || {}).mouthCues || []) as { start: number; end: number; value: string }[];

/* màu có nghĩa: A đất = tiền mất, cảnh báo, số mục · B xanh dương = thông tin, ví · G xanh lá = kiểm tra, còn lại · Y vàng = tiền, ví dụ */
const INK = TOK.color.ink, SUB = TOK.color.inkSub, BG = TOK.color.bg, A = TOK.color.accent, WH = '#FFFDF9';
type Tone = 'A' | 'B' | 'G' | 'Y' | 'N';
const T: Record<Tone, { c: string; tint: string; mid: string; dk: string; on: string }> = {
  A: { c: A, tint: '#FBEDE6', mid: '#F0CDBE', dk: '#8F3F22', on: '#FFF' },
  B: { c: '#4F7BA6', tint: '#E9F0F6', mid: '#C5D7E6', dk: '#2F5478', on: '#FFF' },
  G: { c: '#5F7F48', tint: '#EDF3E6', mid: '#CBDBBB', dk: '#3F5A2C', on: '#FFF' },
  Y: { c: '#E3AC45', tint: '#FCF3DD', mid: '#F4DCA2', dk: '#7A5410', on: '#1F1F1F' },
  N: { c: '#D8CDBB', tint: '#FFF9F0', mid: '#EFE6D6', dk: '#1F1F1F', on: '#1F1F1F' },
};
const SH = '0 2px 4px rgba(60,40,20,0.08), 0 14px 32px rgba(70,45,20,0.15)';
const card = (t: Tone, b = 5): CS => ({ background: `linear-gradient(170deg, #FFFCF6 0%, ${T[t].tint} 100%)`, borderRadius: 30, border: `${b}px solid ${T[t].c}`, boxShadow: SH, boxSizing: 'border-box' });
const EP = 'episodes/tnt06_amazon_10k/';
const F = { cap: 48, h1: 92, h2: 56, h3: 46, body: 40, label: 34 };

/* ------------------------------------------------------------------ toán */
const cl = (x: number) => Math.max(0, Math.min(1, x));
const lerp = (a: number, b: number, k: number) => a + (b - a) * k;
const eo = (k: number) => 1 - Math.pow(1 - cl(k), 3);
const eio = (k: number) => { const x = cl(k); return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
const bo = (k: number, s = 1.2) => { const x = cl(k) - 1; return 1 + (s + 1) * x * x * x + s * x * x; };
const P = (s: number, t: number, d = 0.5) => cl((s - t) / d);
const ring = (d: number, tau = 0.1, w = 26) => (d >= 0 && d < 1 ? Math.exp(-d / tau) * Math.cos(d * w) : 0);
const norm = (x: string) => x.toLowerCase().replace(/[,.?!:;]/g, '');
const W = (i: number, phrase: string): number => {
  const ws = V.caps[i - 1]?.words || [], p = phrase.toLowerCase().split(' ');
  for (let a = 0; a + p.length <= ws.length; a++) if (p.every((x, j) => norm(ws[a + j].w) === x)) return ws[a].start;
  throw new Error(`V6: không thấy "${phrase}" trong câu ${i}`);
};
const S = (i: number) => V.caps[i - 1].start;
const EN = (i: number) => V.caps[i - 1].end;
const abs = (x: number, y: number, w?: number, h?: number): CS => ({ position: 'absolute', left: x, top: y, width: w, height: h });
const mid: CS = { display: 'flex', alignItems: 'center', justifyContent: 'center' };
const rise = (s: number, t: number, dy = 34, dx = 0): CS => {
  if (s < t) return { opacity: 0, transform: `translate(${dx}px,${dy}px)` };
  const k = bo(P(s, t, 0.5));
  return { opacity: cl((s - t) / 0.14), transform: `translate(${((1 - k) * dx).toFixed(2)}px,${((1 - k) * dy).toFixed(2)}px) scale(${(0.94 + 0.06 * k).toFixed(4)})` };
};
const pulse = (s: number, t: number, a = 0.06, d = 0.45) => { const k = (s - t) / d; return k > 0 && k < 1 ? 1 + a * Math.sin(Math.PI * k) : 1; };

/* ------------------------------------------------------------------ mốc */
const LEAD = 0.26, TR = 0.44;
const M = (() => {
  if (!V.caps.length) return null as any;
  const G = [W(18, 'phí sàn'), W(18, 'phí rút'), W(18, 'tỷ giá')];
  return {
    go: 1.3, grab: 1.72, rip: W(1, 'hụt'), three: W(2, 'ba') - 0.04, pop: [W(2, 'phí sàn'), W(2, 'phí rút'), W(2, 'tỷ giá')],
    knock: W(5, 'tám') - 0.5, ad: W(6, 'quảng') - 0.1, day: W(7, 'trả'), coin: W(8, 'giữ'), push: [W(9, 'payoneer') - 0.04, W(10, 'ngân') - 0.04],
    press: W(12, 'bấm'), flip: W(14, 'vẫn'), gap: W(15, 'lệch'), focus: W(16, 'hai'), pull: W(17, 'so'), leg: [W(9, 'người') - 0.04, W(10, 'rút') - 0.02], node: [W(9, 'dùng') - 0.04, W(10, 'ngân') - 0.04], block: W(18, 'phí sàn'), G, up: S(18) - 0.34, hit: 48.8, out: S(19) - 0.3,
    send: W(20, 'cứ') + 0.02, loop0: EN(20) + 0.27, end: V.dur,
  };
})();
type Scn = { id: string; t: number; sec?: number; dir: 'L' | 'U' };
const SC: Scn[] = !M ? [] : [
  { id: 'hook', t: -1, dir: 'L' }, { id: 's2', t: M.three, dir: 'U' },
  { id: 's3', t: S(3) - LEAD - 0.1, sec: 1, dir: 'L' }, { id: 's45', t: S(4) - LEAD, dir: 'U' }, { id: 's6', t: S(6) - LEAD, dir: 'L' }, { id: 's7', t: S(7) - LEAD, sec: 6, dir: 'U' }, { id: 's8', t: S(8) - LEAD, dir: 'L' },
  { id: 's9', t: S(9) - LEAD - 0.1, sec: 2, dir: 'L' }, { id: 's12', t: S(12) - LEAD, dir: 'U' },
  { id: 's13', t: S(13) - LEAD - 0.1, sec: 3, dir: 'L' }, { id: 's15', t: S(15) - LEAD, dir: 'U' }, { id: 's17', t: S(17) - LEAD, dir: 'L' },
  { id: 's18', t: M.up - 0.02, sec: 4, dir: 'L' }, { id: 's19', t: M.out, sec: 5, dir: 'L' }, { id: 'loop', t: M.loop0, dir: 'L' },
];
const sceneT = (id: string) => SC.find((x) => x.id === id)!.t;

/* ================================================================== CÚ */
type Pose = keyof typeof META;
/* bố cục: khối đề mục + thẻ thu K lần quanh trục giữa rồi kéo lên; cú, bàn búa đứng trọn trên vạch DAY (18 % đáy để trống) */
const K = GOC ? 1 : 0.9, Y0 = 285, Y1 = GOC ? 285 : 269, DAY = GOC ? 1920 : 1574;
const mapSt = <Q extends { cx: number; foot: number; H: number }>(q: Q): Q => ({ ...q, cx: 540 + (q.cx - 540) * K, foot: Y1 + (q.foot - Y0) * K, H: q.H * K });
const GY = GOC ? 1836 : 1556, GH = GOC ? 565 : 446; // đường chân và chiều cao (chóp mũ tới chân) khi đứng ở dưới
type OS = { cx: number; foot: number; H: number; rot: number; sy: number; flip?: boolean };
/* điểm chạm của từng dáng, đo trên PNG: ngang và cao so với tâm bàn chân, theo tỉ lệ chiều cao cú */
const TIP = { keo_xe: [0.349, 0.45], go_bang: [0.457, 0.484], hat_the: [0.441, 0.622], bua_go: [0.492, 0.281], dat_de: [0.33, 0.318], voi_xu: [0.525, 0.478], bung: [0.424, 0.478], choc: [0.426, 0.333], nga_lung: [0.417, 0.448] } as const;
/** đặt đúng điểm chạm của dáng p vào (tx,ty) khi cú nghiêng rot độ */
const place = (p: keyof typeof TIP, tx: number, ty: number, H: number, rot = 0, flip = false) => {
  const r = (rot * Math.PI) / 180, vx = (flip ? -1 : 1) * TIP[p][0] * H, vy = -TIP[p][1] * H;
  return { cx: tx - (vx * Math.cos(r) - vy * Math.sin(r)), foot: ty - (vx * Math.sin(r) + vy * Math.cos(r)), H, rot, flip };
};
const rotAbout = (x: number, y: number, px: number, py: number, deg: number) => { const r = (deg * Math.PI) / 180, dx = x - px, dy = y - py; return [px + dx * Math.cos(r) - dy * Math.sin(r), py + dx * Math.sin(r) + dy * Math.cos(r)] as [number, number]; };

/* vật mà cú chạm: vị trí tính 1 chỗ, cảnh và cú cùng đọc */
const TEAR = { px: 214, py: 1045, gx: 684, gy: 822 }; // chốt xé (trái dưới) và chỗ hai nắm tay giữ mép
const taut = (s: number) => P(s, M.grab, M.rip - M.grab);
/** kéo căng dần rồi rách hẳn đúng chữ "hụt" */
const tearAng = (s: number) => (s < M.grab ? 0 : 2.3 * Math.pow(taut(s), 1.15) + 0.12 * taut(s) * Math.sin(s * 38) * (s < M.rip ? 1 : 0) + 2.2 * Math.pow(P(s, M.rip - 0.02, 0.12), 1.2));
const tearDx = (s: number) => 20 * P(s, M.rip - 0.02, 0.12);
const BOARD_X = 424, KNOCK_Y = 790;
const coinX = (s: number) => lerp(596, 880, eio(P(s, M.coin, 0.42)));
const COINY = 660;
const BTN = { x: 470, y: 760, w: 532, h: 108 };
const gapX = (s: number) => lerp(984, 780, eo(P(s, M.gap, 0.36))); // mép phải thanh "Ví"
const pullX = (s: number) => lerp(118, 48, eio(P(s, M.pull, 0.34)));
const SEND = { x: 838, y: 700, w: 166, h: 92 };
const CARD14 = { x: 262, y: 470, w: 770, h: 290 };
const flipA = (s: number) => eio(P(s, M.flip + 0.06, 0.6));

/* 7 trò trên khung, mỗi trò một dáng, một vật phản ứng, một lối lên khác nhau; trò thứ 8 là cú gõ búa sau bàn.
   arc = bay vòng ngoài phụ đề · pop = thụt xuống rồi ló từ mép ảnh · climb = chạy ra mép rồi trèo lên · edgeR/edgeL = chạy khỏi khung, thò vào từ cạnh · top = trượt từ trên xuống */
type Mode = 'arc' | 'pop' | 'climb' | 'edgeR' | 'edgeL' | 'top';
type Ev = { n: string; t0: number; t: number; end: number; fall: number; m: Mode; out?: Mode; bend?: number; z?: number; p?: (s: number) => Pose; at: (s: number) => Omit<OS, 'sy'> };
const SNAP = !M ? 0 : M.coin + 0.38, FLICK = !M ? 0 : W(10, 'vào') + 0.1, PRESS = !M ? 0 : M.press + 0.08, LEAN = !M ? 0 : W(16, 'hụt') + 0.1;
const EV: Ev[] = !M ? [] : [
  { n: 'xé giấy', m: 'arc', bend: 330, t0: M.go, t: M.grab, end: M.rip + 0.05, fall: 0.34, at: (s) => { const [x, y] = rotAbout(TEAR.gx, TEAR.gy, TEAR.px, TEAR.py, tearAng(s)); return place('keo_xe', x + tearDx(s), y, 432, 5.5 * taut(s) + 5 * P(s, M.rip - 0.02, 0.07), true); } },
  { n: 'gõ bảng', m: 'pop', t0: M.knock - 0.62, t: M.knock, end: M.knock + 0.34, fall: 0.46, at: (s) => { const d = s - M.knock, back = d < 0 ? -5 * (1 - Math.pow(cl(1 + d / 0.1), 2)) : 0; const b = place('go_bang', BOARD_X + 4, KNOCK_Y, 455, 2.5); return d < 0 ? { ...b, rot: b.rot + back } : { ...b, ...place('go_bang', BOARD_X + 4 - 16 * eo((d - 0.12) / 0.14), KNOCK_Y, 455, 2.5 - 2.5 * eo((d - 0.12) / 0.14)) }; } },
  { n: 'thò tay lấy xu', m: 'climb', out: 'edgeR', t0: SNAP - 0.8, t: SNAP - 0.14, end: SNAP + 0.42, fall: 0.5, p: (s) => (s < SNAP + 0.02 ? 'voi_xu' : 'rut_tay'), at: (s) => { const u = eio(P(s, SNAP - 0.14, 0.14)), b = place('voi_xu', 812 - 26 * u, 806, 330, -4 * u, true), j = s - SNAP - 0.02; return j < 0 ? b : { ...b, cx: b.cx + 34 * eo(j / 0.1), rot: 5 * Math.exp(-j / 0.12) * Math.cos(j * 40) }; } },
  { n: 'búng xu', m: 'edgeR', t0: FLICK - 0.52, t: FLICK - 0.06, end: FLICK + 0.36, fall: 0.44, p: () => 'bung', at: (s) => { const u = P(s, FLICK - 0.06, 0.08), b = place('bung', 896 - 14 * Math.sin(Math.PI * u), 572, 330, 5 - 9 * eo(u), true); return b; } },
  { n: 'chọc nút', m: 'edgeL', t0: PRESS - 0.6, t: PRESS - 0.04, end: PRESS + 0.3, fall: 0.44, p: () => 'choc', at: (s) => { const u = Math.sin(Math.PI * P(s, PRESS - 0.04, 0.2)); return place('choc', 196 + 16 * u, 972 + 6 * u, 285, 3 * u); } },
  { n: 'hất thẻ', m: 'arc', bend: -400, t0: M.flip - 0.46, t: M.flip, end: M.flip + 0.36, fall: 0.38, at: (s) => { const u = eo((s - M.flip) / 0.2); return place('hat_the', 330 + 8 * u, CARD14.y + CARD14.h + 4 - 60 * u, 430, 3 - 8 * u); } },
  { n: 'dựa vào số', m: 'top', out: 'edgeR', z: 75, t0: LEAN - 0.66, t: LEAN, end: LEAN + 0.92, fall: 0.46, p: () => 'nga_lung', at: (s) => { const u = eo(P(s, LEAN, 0.16)); const b = place('nga_lung', 866 - 6 * u, 642, 330, 0, true); return { ...b, foot: 790, rot: -2.5 * u + 0.5 * Math.sin((s - LEAN) * 3) }; } },
];
/* dáng ở dưới: mỗi câu 1 dáng, cắt thẳng ở ranh giới câu; chỗ đứng chỉ đổi khi sang mục mới */
type Gd = { t: number; p: Pose; x: number; flip?: boolean };
const GD: Gd[] = !M ? [] : [
  { t: -9, p: 'nguoc_nhin', x: 640 }, { t: M.go - 0.02, p: 'keo_xe', x: 640, flip: true }, { t: S(2) - 0.02, p: 'dem_ba_vui', x: 540 },
  { t: S(3) - 0.14, p: 'lao', x: 430 }, { t: S(4) - 0.08, p: 'may_tinh_vui', x: 430 }, { t: S(5) - 0.08, p: 'go_bang', x: 430 }, { t: S(6) - 0.08, p: 'om_vi', x: 430 }, { t: S(7) - 0.08, p: 'dong_ho', x: 430 }, { t: S(8) - 0.08, p: 'warning_vui', x: 430 },
  { t: S(9) - 0.14, p: 'moi_vao', x: 500 }, { t: S(10) - 0.08, p: 'book', x: 500 }, { t: S(11) - 0.08, p: 'om_vi', x: 500 }, { t: S(12) - 0.08, p: 'thumbsup', x: 500 },
  { t: S(13) - 0.14, p: 'nheo_mat', x: 430 }, { t: S(14) - 0.08, p: 'hat_the', x: 430 }, { t: S(15) - 0.08, p: 'dem_ba_vui', x: 430 }, { t: S(16) - 0.08, p: 'may_tinh_vui', x: 430 }, { t: S(17) - 0.08, p: 'lao', x: 430 },
  { t: M.out + 0.1, p: 'moi_vao', x: 430 }, { t: S(20) - 0.08, p: 'celebrate', x: 430 }, { t: M.loop0 + 0.2, p: 'nguoc_nhin', x: 640 },
];
/* chớp mắt: đổi sang PNG nguyên con cùng dáng, mắt nhắm, 3 khung; 1-2 lần mỗi câu, nhịp không đều, không sát lúc đổi dáng */
const NHAY: Record<string, string> = Object.fromEntries(['nguoc_nhin', 'dem_ba_vui', 'may_tinh_vui', 'go_bang', 'om_vi', 'dong_ho', 'warning_vui', 'moi_vao', 'book', 'dat_de'].map((p) => [p, `mascot_v6/${p.endsWith('_vui') || !(META as any)[p].src.startsWith('mascot/') ? p : (META as any)[p].src.split('/')[1]}_nhay`]));
const BLINK: number[] = GD.flatMap((g, i) => { const e = i + 1 < GD.length ? GD[i + 1].t : 99, a = Math.max(0, g.t) + 0.62 + ((i * 0.37) % 0.55); return NHAY[g.p] ? [a, a + 1.55 + ((i * 0.29) % 0.4)].filter((x) => x < e - 0.3) : []; });
const blinkAt = (s: number) => BLINK.some((b) => s >= b - 0.001 && s < b + 0.099);
const gdAt = (s: number) => { let j = 0; GD.forEach((g, i) => { if (s >= g.t) j = i; }); return j; };
/** thở <= 0,7 %, nghiêng chậm <= 1,8 độ; chu kỳ chia hết độ dài video để khung cuối khớp khung đầu */
const breath = (s: number) => 1 + 0.006 * Math.sin((2 * Math.PI * s * 15) / M.end);
const lean = (s: number) => 1.8 * Math.sin((2 * Math.PI * s * 7) / M.end);
const settle = (s: number) => { const d = s - GD[gdAt(s)].t; return d >= 0 && d < 0.2 && s > 0.3 ? -0.014 * Math.exp(-d / 0.06) : 0; };
const stand = (s: number): OS => { const g = GD[gdAt(s)]; return { cx: g.x, foot: GY, H: GH, rot: lean(s), sy: breath(s) + settle(s), flip: g.flip }; };
type OW = { st: OS; pose: Pose; clip?: number; z?: number };
const owlState = (s: number): OW => {
  const g = GD[gdAt(s)], base = stand(s);
  for (const e of EV) {
    if (s < e.t0 || s >= e.end + e.fall) continue;
    const pUp = e.p ? e.p(Math.max(e.t, Math.min(s, e.end - 0.01))) : g.p, clip = e.m === 'pop' ? Y1 + (1039 - Y0) * K : undefined, at = (x: number) => mapSt(e.at(x)), z = e.z;
    if (s >= e.t && s < e.end) return { pose: pUp, st: { ...at(s), sy: 1 }, clip, z };
    const inn = s < e.t, m = inn ? e.m : e.out || e.m, u = inn ? (s - e.t0) / (e.t - e.t0) : 1 - (s - e.end) / e.fall; // u: 0 = dưới đất, 1 = chỗ làm trò
    const a = at(inn ? e.t : e.end - 0.001), b = stand(inn ? e.t0 : e.end + e.fall), fl = a.flip;
    if (m === 'arc') { const k = eio(inn ? u * 1.07 : u), dir = fl ? -1 : 1; return { pose: g.p, st: { cx: lerp(b.cx, a.cx, k) + (e.bend || 0) * Math.sin(Math.PI * k), foot: lerp(GY, a.foot, k), H: lerp(GH, a.H, k), rot: lerp(b.rot, a.rot, k) + dir * 4 * Math.sin(Math.PI * k), sy: 1 + 0.02 * Math.sin(Math.PI * k), flip: g.flip } }; }
    if (m === 'climb') { // chạy sát đất ra mép phải rồi trèo lên 2 nhịp; về thì tuột xuống một mạch
      if (u < 0.4) { const k = eio(u / 0.4); return { pose: g.p, st: { ...b, cx: lerp(b.cx, 1090, k), H: lerp(GH, a.H * 1.25, k), rot: 7 * Math.sin(Math.PI * k), sy: 1 } }; }
      const v = (u - 0.4) / 0.6, k = inn ? (v < 0.5 ? 0.5 * eio(2 * v) : 0.5 + 0.5 * eio(2 * v - 1)) : 1 - Math.pow(1 - v, 2);
      return { pose: inn ? 'voi_xu' : pUp, st: { cx: lerp(1090, a.cx, eio((v - 0.62) / 0.38)), foot: lerp(GY, a.foot, k), H: lerp(a.H * 1.25, a.H, k), rot: lerp(0, a.rot, k) + (inn ? 5 * Math.sin(2 * Math.PI * v) : 0), sy: 1, flip: true } };
    }
    if (u < 0.44) { const k = Math.pow(u / 0.44, inn ? 1.7 : 1.5); // rời khung ở dưới (thụt xuống, hoặc chạy ra cạnh)
      if (m === 'pop') return { pose: g.p, st: { ...b, foot: GY + 680 * k } };
      return { pose: g.p, st: { ...b, cx: lerp(b.cx, m === 'edgeL' ? -330 : 1420, k), rot: (m === 'edgeL' ? -7 : 7) * Math.sin(Math.PI * Math.min(1, k * 1.4)) } }; }
    const v = (u - 0.44) / 0.56, k = inn ? eo(v) : 1 - Math.pow(1 - v, 2);
    if (m === 'pop') return { pose: pUp, clip, z, st: { ...a, foot: a.foot + 560 * (1 - k), sy: 1 } };
    if (m === 'top') return { pose: pUp, z, st: { ...a, foot: lerp(-40, a.foot, inn ? Math.pow(v, 1.6) : k), rot: a.rot + 4 * (1 - v), sy: 1 } };
    return { pose: pUp, z, st: { ...a, cx: lerp(m === 'edgeL' ? -230 : 1310, a.cx, k), rot: a.rot + (m === 'edgeL' ? 8 : -8) * (1 - k), sy: 1 } };
  }
  return { pose: g.p, st: base };
};
/* ---- bàn gỗ thấp ngang ngực: đặt đế gỗ, lấy búa, giơ cao, gõ 1 nhát; cú đứng nguyên chỗ cũ */
/* bàn búa: 'chan' = bàn thấp có chân, đứng trọn trên vạch đáy · 'lien' = khối gỗ dày liền đáy như v6, mọi thứ có diễn vẫn nằm trên vạch */
const LIEN = !GOC && IN.banBua === 'lien';
const JH = LIEN ? 505 : GH, JY = LIEN ? 1621 : GY; // cú sau bàn: chiều cao, chân (bàn liền đáy che chân nên cú to hơn, gần cỡ v6)
const FR = 1 / 30, JX = 430, HIT = { x: JX + 0.492 * JH, y: JY - 0.281 * JH };
const DESK = HIT.y + 6, BK = JH / 565, BW = 250 * BK, BH = 66 * BK; // mép sau mặt bàn, bề ngang và bề cao đế gỗ
const judge = (s: number): { st: OS; pose: Pose } => {
  const d = s - M.hit, g = LIEN ? eio((s - S(18) + 0.06) / 0.4) * (1 - eio((s - M.out - 0.02) / 0.08)) : 1, b = { cx: JX, foot: lerp(GY, JY, g), H: lerp(GH, JH, g) };
  const o = (pose: Pose, rot: number, sy = 1, dy = 0) => ({ pose, st: { ...b, foot: b.foot + dy, rot, sy } });
  const t = M.block, r0 = t + 0.24, r1 = W(18, 'phí rút'), r2 = W(18, 'tới') + 0.02, r3 = M.G[2];
  if (s < r0) return o('dat_de', -4 * eio(P(s, t - 0.34, 0.18)) + 9 * eio(P(s, t - 0.13, 0.13)), breath(s), 8 * eio(P(s, t - 0.13, 0.13)));
  if (s < r1 - 0.02) return o('bua_ha', 2.5 * Math.sin(Math.PI * P(s, r0, r1 - r0)), 1); // cúi tay xuống sau bàn lấy búa
  if (s < r2) return o('bua_nghi', 0.6 * Math.sin(s * 1.6), breath(s) - 0.014 * Math.exp(-(s - r1 + 0.02) / 0.06));
  const w = eio((s - r2) / 0.8);
  if (s < r3) return o('bua_giua', -0.6 - 1.2 * w);
  if (d < -3.5 * FR) return o('bua_cao', -1 - 2.4 * w);
  if (d < -2.5 * FR) return o('bua_giua', 0);
  if (d < -1.5 * FR) return o('bua_xuong', 1.5);
  if (d < -0.5 * FR) return o('bua_xuong', 5);
  if (d < 2.6 * FR) return { pose: 'bua_go', st: { ...place('bua_go', HIT.x, HIT.y + 11 * (LIEN ? BK : 1), JH, 1.4), sy: 1 } }; // dừng cứng 3 khung
  const q = d - 2.6 * FR, up = 8 * Math.sin(Math.PI * cl(q / 0.2)) * (q < 0.2 ? 1 : 0);
  return { pose: 'bua_go', st: { ...place('bua_go', HIT.x, HIT.y + 11 * (LIEN ? BK : 1) - up, JH, lerp(1.4, 0, eo(q / 0.25))), sy: 1 } };
};
const mouthOpen = (s: number) => { const c = CUES.find((x) => s >= x.start && s < x.end); return !!c && ['C', 'D', 'E', 'F', 'H'].includes(c.value); };
const NOBEAK = ['bua_xuong', 'bua_ha', 'bua_go'];
const Owl: React.FC<{ st: OS; pose: Pose; open: boolean; dx?: number; nhay?: boolean }> = ({ st, pose, open, dx = 0, nhay }) => {
  const z = META[pose], k = st.H / z.fig;
  return (
    <div style={{ position: 'absolute', left: st.cx - z.fx * k + dx, top: st.foot - z.fy * k, width: z.w * k, height: z.h * k, transformOrigin: `${(z.fx * k).toFixed(2)}px ${(z.fy * k).toFixed(2)}px`, transform: `rotate(${st.rot.toFixed(3)}deg) scale(${st.flip ? -1 : 1},${st.sy.toFixed(5)})`, filter: 'drop-shadow(0 12px 20px rgba(31,31,31,0.14))', zIndex: 40 }}>
      <Img src={staticFile(`${nhay && NHAY[pose] ? NHAY[pose] : z.src}_${open && !NOBEAK.includes(pose) ? 'open' : 'closed'}.png`)} style={{ width: '100%', height: '100%' }} />
    </div>
  );
};
const Shadow: React.FC<{ st: OS; dx?: number }> = ({ st, dx = 0 }) => { const h = cl((GY - st.foot) / 700); return <div style={{ ...abs(st.cx + dx - 170, GY - 34, 340, 40), borderRadius: '50%', background: 'rgba(70,45,20,0.20)', filter: 'blur(9px)', transform: `scale(${(1 - 0.55 * h).toFixed(3)})`, opacity: 1 - 0.75 * h }} />; };

/* ------------------------------------------------------------------ mảnh dùng chung */
const Photo: React.FC<{ n: string; s: number; t0: number; t1: number; style: CS; pos?: string; z?: [number, number]; r?: number; pan?: [number, number]; fl?: string; bd?: string }> = ({ n, s, t0, t1, style, pos, z = [1.04, 1.13], r = 30, pan = [-12, -8], fl, bd }) => {
  const k = cl((s - t0) / Math.max(0.5, t1 - t0));
  return (
    <div style={{ position: 'absolute', overflow: 'hidden', borderRadius: r, border: bd || `6px solid ${WH}`, boxSizing: 'border-box', boxShadow: '0 14px 32px rgba(70,45,20,0.2)', background: '#E9DFD0', ...style }}>
      <Img src={staticFile(`${EP}${n}.jpg`)} style={{ width: '100%', height: '100%', objectFit: 'cover', filter: fl, objectPosition: pos || 'center', transform: `translate(${pan[0] * k}px,${pan[1] * k}px) scale(${lerp(z[0], z[1], k)})` }} />
    </div>
  );
};
const Pill: React.FC<{ children: React.ReactNode; t?: Tone; solid?: boolean; size?: number; style?: CS }> = ({ children, t = 'A', solid, size = F.label, style }) => (
  <div style={{ display: 'inline-flex', alignItems: 'center', gap: 12, background: solid ? T[t].c : WH, color: solid ? T[t].on : INK, border: `4px solid ${T[t].c}`, borderRadius: 999, padding: '9px 28px', fontSize: size, fontWeight: 900, whiteSpace: 'nowrap', boxShadow: '0 8px 20px rgba(70,45,20,0.16)', ...style }}>{children}</div>
);
const Logo: React.FC<{ src: string; w: number; h: number; style?: CS }> = ({ src, w, h, style }) => (
  <div style={{ width: w, height: h, background: '#FFF', borderRadius: 24, border: '3px solid rgba(31,31,31,0.08)', boxShadow: '0 10px 24px rgba(31,31,31,0.13)', boxSizing: 'border-box', padding: `${h * 0.15}px ${w * 0.08}px`, ...mid, ...style }}>
    <Img src={staticFile(`logos/${src}`)} style={{ width: '100%', height: '100%', objectFit: 'contain' }} />
  </div>
);
const Coin: React.FC<{ s?: number; style?: CS }> = ({ s = 60, style }) => (
  <div style={{ position: 'absolute', width: s, height: s, borderRadius: 999, background: 'radial-gradient(circle at 35% 30%, #FBE3A6 0%, #E3AC45 60%, #B07C1E 100%)', border: '3px solid #FFF6DF', boxSizing: 'border-box', color: '#6B4708', fontWeight: 900, fontSize: s * 0.54, boxShadow: '0 6px 12px rgba(120,80,20,0.32)', ...mid, ...style }}>$</div>
);
const Ico: React.FC<{ k: string; s?: number; col?: string }> = ({ k, s = 60, col = A }) => {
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
    scale: <><path d="M24 6v34M14 41h20M8 13h32M8 13 3 26h10zM40 13l-5 13h10z" {...st} strokeWidth={2.4} /><path d="M3 26a5 4 0 0 0 10 0zM35 26a5 4 0 0 0 10 0z" {...st} strokeWidth={2.4} /></>,
  };
  return <svg width={s} height={s} viewBox="0 0 48 48" style={{ flex: 'none' }}>{b[k]}</svg>;
};
const HL: React.FC<{ s: number; t: number; tone?: Tone; children: React.ReactNode }> = ({ s, t, tone = 'A', children }) => (
  <span style={{ backgroundImage: `linear-gradient(transparent 58%, ${T[tone].mid} 58%, ${T[tone].mid} 94%, transparent 94%)`, backgroundRepeat: 'no-repeat', backgroundSize: `${(eo(P(s, t, 0.4)) * 100).toFixed(1)}% 100%`, padding: '0 6px' }}>{children}</span>
);

/* ================================================================== THANH MỤC + FX-04 biến hình */
type Pt = [number, number];
const POLY: Record<string, Pt[]> = {
  store: [[5, 20], [10, 7], [38, 7], [43, 20], [40, 25], [40, 42], [30, 42], [30, 30], [18, 30], [18, 42], [8, 42], [8, 25]],
  wallet: [[5, 14], [9, 9], [36, 9], [40, 14], [43, 18], [43, 23], [33, 23], [30, 27], [33, 31], [43, 31], [43, 39], [39, 42], [9, 42], [5, 38]],
  swap: [[3, 24], [15, 11], [15, 19], [33, 19], [33, 11], [45, 24], [33, 37], [33, 29], [15, 29], [15, 37]],
  check: [[5, 25], [12, 18], [20, 27], [37, 8], [44, 15], [20, 41]],
  cal: [[6, 12], [13, 12], [13, 6], [18, 6], [18, 12], [30, 12], [30, 6], [35, 6], [35, 12], [42, 12], [42, 42], [6, 42]],
  chat: [[5, 12], [9, 8], [39, 8], [43, 12], [43, 30], [39, 34], [24, 34], [14, 43], [14, 34], [9, 34], [5, 30]],
};
const NP = 120;
const samp = (p: Pt[]): Pt[] => { const L = p.map((a, i) => { const b = p[(i + 1) % p.length]; return Math.hypot(b[0] - a[0], b[1] - a[1]); }), tot = L.reduce((a, b) => a + b, 0); return Array.from({ length: NP }, (_, n) => { let d = (n / NP) * tot, i = 0; while (d > L[i]) { d -= L[i]; i++; } const a = p[i], b = p[(i + 1) % p.length], k = d / L[i]; return [lerp(a[0], b[0], k), lerp(a[1], b[1], k)]; }); };
const SP: Record<string, Pt[]> = Object.fromEntries(Object.entries(POLY).map(([k, v]) => [k, samp(v)]));
const SECT: Record<number, { n: string; title: string; ico: string; t: Tone }> = { 1: { n: '01', title: 'Phí sàn', ico: 'store', t: 'A' }, 2: { n: '02', title: 'Phí rút', ico: 'wallet', t: 'B' }, 3: { n: '03', title: 'Tỷ giá', ico: 'swap', t: 'Y' }, 4: { n: '', title: 'Nhớ 3 chỗ hụt', ico: 'check', t: 'G' }, 5: { n: '', title: 'Nên chọn ví nào?', ico: 'chat', t: 'B' }, 6: { n: '', title: 'Khi nào tiền về?', ico: 'cal', t: 'B' } };
const mixHex = (a: string, b: string, k: number) => { const h = (x: string) => [1, 3, 5].map((i) => parseInt(x.slice(i, i + 2), 16)); const p = h(a), q = h(b); return `rgb(${p.map((v, i) => Math.round(lerp(v, q[i], k))).join(',')})`; };
const Header: React.FC<{ s: number }> = ({ s }) => {
  const L = SC.filter((x) => x.sec); let i = 0; L.forEach((x, j) => { if (s >= x.t + 0.04) i = j; });
  const cur = SECT[L[i].sec!], prev = SECT[L[Math.max(0, i - 1)].sec!];
  const t = L[i].t + 0.04, k = i ? eio((s - t) / 0.42) : 1, q = i ? eio((s - t) / 0.42) : 1;
  const a = SP[prev.ico], b = SP[cur.ico], pts = a.map((p, j) => `${lerp(p[0], b[j][0], k).toFixed(2)},${lerp(p[1], b[j][1], k).toFixed(2)}`).join(' ');
  const col = mixHex(T[prev.t].c, T[cur.t].c, k), tint = mixHex(T[prev.t].tint, T[cur.t].tint, k);
  const row = (x: typeof cur, dy: number, live: boolean) => (
    <div style={{ position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', transform: `translateY(${dy.toFixed(1)}px)` }}>
      <div style={{ width: x.n ? 148 : 34, flex: 'none', textAlign: 'center', fontSize: 86, fontWeight: 900, color: A, letterSpacing: -2, lineHeight: 1 }}>{x.n}</div>
      <div style={{ width: 128, flex: 'none' }} />
      <div style={{ fontSize: F.h2, fontWeight: 900, color: INK, whiteSpace: 'nowrap' }}><HL s={live ? s : 999} t={t + 0.45} tone={x.t}>{x.title}</HL></div>
    </div>
  );
  const icoX = lerp(prev.n ? 148 : 34, cur.n ? 148 : 34, k);
  const n = L[i].sec!;
  return (
    <div style={{ ...abs(48, 285, 984, 136), background: `linear-gradient(170deg,#FFFCF6,${tint})`, borderRadius: 30, border: `5px solid ${col}`, boxShadow: SH, boxSizing: 'border-box', overflow: 'hidden' }}>
      {k < 1 && row(prev, -140 * q, false)}{row(cur, k < 1 ? 140 * (1 - q) : 0, true)}
      <div style={{ ...abs(icoX, 14, 100, 100), borderRadius: 26, background: '#FFF', boxShadow: '0 6px 14px rgba(70,45,20,0.12)', ...mid, transform: `scale(${(1 + 0.12 * Math.sin(Math.PI * k)).toFixed(3)})` }}><svg width={78} height={78} viewBox="0 0 48 48"><polygon points={pts} fill={col} stroke={col} strokeWidth={2.5} strokeLinejoin="round" /></svg></div>
      <div style={{ position: 'absolute', right: 34, top: 0, bottom: 0, display: 'flex', alignItems: 'center', gap: 12 }}>
        {n < 6 && [1, 2, 3].map((j) => <div key={j} style={{ width: j === n ? 54 : 24, height: 24, borderRadius: 20, background: n >= 4 || j <= n ? T[SECT[j].t].c : '#E6DDCD' }} />)}
      </div>
    </div>
  );
};

/* ================================================================== MỞ ĐẦU: FX-01 xé giấy */
const TX: Pt[] = (() => { const c: Pt[] = [[214, 1045], [300, 968], [420, 902], [560, 838], [720, 786], [880, 744], [1040, 712]]; const o: Pt[] = []; for (let i = 0; i < c.length - 1; i++) for (let j = 0; j < 9; j++) { const u = j / 9, z = i * 9 + j; const wob = (Math.sin(z * 2.4) * 9 + Math.sin(z * 5.1) * 6) * (z ? 1 : 0); o.push([lerp(c[i][0], c[i + 1][0], u) + wob * 0.35, lerp(c[i][1], c[i + 1][1], u) + wob]); } o.push([1040, 712]); return o; })();
const line = (p: Pt[]) => p.map(([x, y]) => `${x.toFixed(1)}px ${y.toFixed(1)}px`).join(',');
const Sheet: React.FC<{ ph: number; s: number }> = ({ ph, s }) => (
  <div style={{ ...abs(48, 285, 984, 760), background: WH, borderRadius: 26, overflow: 'hidden' }}>
    <div style={{ ...abs(0, 0, 984, 380), background: `linear-gradient(170deg,#FFFCF6,${T.Y.tint})` }} />
    <div style={{ ...abs(0, 26, 984, 124), ...mid, gap: 26 }}><div style={{ fontSize: 76, fontWeight: 900, color: INK }}>Bán</div><div style={{ transform: `scale(${pulse(s, W(1, 'amazon'), 0.1)})` }}><Logo src="amazon_wordmark.svg" w={390} h={122} /></div><Pill solid t="Y" size={38}>VÍ DỤ</Pill></div>
    <div style={{ ...abs(38, 154, 920, 200), display: 'flex', gap: 22, transformOrigin: '30% 50%', transform: `scale(${pulse(s, W(1, 'mười'), 0.05)})` }}>
      <div style={{ fontSize: 180, fontWeight: 900, color: INK, letterSpacing: -7, lineHeight: 1 }}>10.000</div>
      <div style={{ fontSize: 100, fontWeight: 900, color: T.G.c, lineHeight: 1.1 }}>USD</div>
    </div>
    <div style={{ ...abs(0, 372, 984, 388), overflow: 'hidden', borderTop: `8px solid ${T.Y.c}` }}><Img src={staticFile(`${EP}v3_do100_quat.jpg`)} style={{ position: 'absolute', left: -60, top: -170, width: 1120, filter: 'brightness(1.14) contrast(0.9)', transform: `translate(${(-26 * ph).toFixed(2)}px,${(-8 * ph).toFixed(2)}px) scale(${(1.05 + 0.02 * ph).toFixed(4)})` }} /></div>
  </div>
);
const Hook: React.FC<{ s: number; ending?: boolean }> = ({ s, ending }) => {
  const ph = ending ? s - M.end : s, tv = ending ? -9 : s;
  const sway = 0.7 * Math.sin((ph + 0.35) * 2.6) * (1 - P(tv, M.grab - 0.3, 0.3));
  const tug = ending ? 0 : ring(s - M.grab, 0.07, 30) * 0.5 + 0.7 * taut(s) * (s < M.rip ? 1 : 0) + ring(s - M.rip, 0.1, 26) * 0.9;
  const ang = ending ? 0 : tearAng(s), off = M.rip + 0.12;
  const fall = tv > off ? tv - off : 0;
  const torn = tv >= M.grab, gone = tv >= M.rip - 0.02;
  const reach = gone ? lerp(0.86, 1, P(tv, M.rip - 0.02, 0.08)) : 0.52 * eo(P(tv, M.grab, 0.2)) + 0.34 * Math.pow(P(tv, M.grab + 0.16, M.rip - M.grab - 0.2), 1.4); // vết rách nứt dần từ mép phải, tới chữ hụt thì đứt hẳn
  const tipX = lerp(1040, 214, reach);
  const edge = TX.slice(Math.floor((1 - reach) * (TX.length - 1)));
  const [dx, dy] = [(ending ? 0 : tearDx(s)) + 60 * fall, 4200 * fall * fall + 520 * fall];
  return (
    <div style={{ position: 'absolute', inset: 0, transformOrigin: '540px 285px', transform: `rotate(${(sway + tug).toFixed(3)}deg)` }}>
      {torn && !gone && <Sheet ph={ph} s={tv} />}
      {torn && <div style={{ ...abs(48, 285, 984, 760), clipPath: gone ? undefined : `inset(0 0 0 ${(tipX - 48).toFixed(1)}px)`, background: `linear-gradient(160deg,${T.A.c},#B4573A)`, borderRadius: 26, boxShadow: SH }}>
        {gone && <div style={{ position: 'absolute', right: 44, bottom: 24, textAlign: 'right', color: '#FFF', fontWeight: 900, lineHeight: 1.02 }}>
          <div style={{ fontSize: 88 }}>Về tay</div><div style={{ fontSize: 150, letterSpacing: -4, transformOrigin: '100% 100%', transform: `scale(${lerp(0.8, 1, bo(P(s, M.rip + 0.06, 0.4)))})` }}>hụt?</div>
        </div>}
      </div>}
      <div style={{ position: 'absolute', inset: 0, filter: 'drop-shadow(0 16px 26px rgba(70,45,20,0.24))' }}>
        <div style={{ position: 'absolute', inset: 0, clipPath: torn ? `polygon(0px 0px,1080px 0px,1080px 700px,${line([...TX].reverse())},0px 1060px)` : undefined }}><Sheet ph={ph} s={tv} /></div>
      </div>
      {torn && <svg style={{ ...abs(0, 0, 1080, 1920) }}><polyline points={edge.map((p) => p.join(',')).join(' ')} fill="none" stroke="#FFFFFF" strokeWidth={13} strokeLinejoin="round" /></svg>}
      {torn && dy < 1500 && <div style={{ position: 'absolute', inset: 0, transformOrigin: `${TEAR.px}px ${TEAR.py}px`, transform: `translate(${dx.toFixed(1)}px,${dy.toFixed(1)}px) rotate(${(ang + 16 * fall).toFixed(2)}deg)`, opacity: GOC ? 1 : 1 - cl((dy - 330) / 330), filter: gone ? 'drop-shadow(0 18px 22px rgba(70,45,20,0.32))' : undefined, zIndex: 30 }}>
        <div style={{ position: 'absolute', inset: 0, clipPath: `polygon(${line(TX)},1080px 1060px)` }}><Sheet ph={ph} s={tv} /></div>
        <svg style={{ ...abs(0, 0, 1080, 1920) }}><polyline points={edge.map((p) => p.join(',')).join(' ')} fill="none" stroke="#FFFFFF" strokeWidth={15} strokeLinejoin="round" /></svg>
      </div>}
      {torn && [...Array(9)].map((_, i) => { const d = s - M.rip - 0.02, a = -2.6 + i * 0.27; return d > 0 && d < 0.6 ? <div key={i} style={{ ...abs(620 + i * 42 + Math.cos(a) * 260 * d, 850 - i * 14 + Math.sin(a) * 300 * d + 900 * d * d, 16, 12), background: i % 2 ? '#FFF' : T.Y.mid, transform: `rotate(${i * 50 + d * 600}deg)`, opacity: 1 - d / 0.6 }} /> : null; })}
    </div>
  );
};
/* ================================================================== PHẦN TỬ HIỆN THEO LỜI: ô mới nở ra, ô cũ dạt sang */
type Kind = 'no' | 'nay' | 'so' | 'lat';
/** kiểu vào theo loại: no = ô nở, nay = logo nảy nhẹ, so = số lăn lên, lat = lật */
const vao = (s: number, t: number, k: Kind): CS => {
  const d = s - t; if (d < 0) return { opacity: 0 };
  if (k === 'nay') return { opacity: cl(d / 0.08), transform: `scale(${lerp(0.5, 1, bo(P(s, t, 0.42), 2.6)).toFixed(4)})` };
  if (k === 'so') return { opacity: cl(d / 0.06), transform: `translateY(${(90 * (1 - bo(P(s, t, 0.36), 1.6))).toFixed(1)}px)` };
  if (k === 'lat') return { opacity: cl(d / 0.06), transform: `perspective(900px) rotateX(${(-88 * (1 - bo(P(s, t, 0.4), 1.5))).toFixed(1)}deg)` };
  return { opacity: cl(d / 0.1), transform: `scale(${lerp(0.72, 1, bo(P(s, t, 0.4), 1.3)).toFixed(4)})` };
};
/** 1 dòng trong cột: chiều cao nở từ 0 nên các dòng cũ tự dạt lên */
const Gr: React.FC<{ s: number; t: number; h: number; k?: Kind; children: React.ReactNode }> = ({ s, t, h, k = 'no', children }) => s < t ? null : (
  <div style={{ height: h * eo(P(s, t, 0.34)), flex: 'none', width: '100%', ...mid, overflow: k === 'so' ? 'hidden' : 'visible' }}><div style={{ flex: 'none', width: '100%', height: h, ...mid, ...vao(s, t, k) }}>{children}</div></div>
);
/** hàng ngang: ô i nở từ bề rộng 0 ở ts[i], các ô trước dạt sang trái */
const hang = (s: number, ts: number[], x0: number, w: number, gap: number) => {
  const q = ts.map((t, i) => (i === 0 ? (s >= t ? 1 : 0) : eio(P(s, t - 0.04, 0.42)))), sum = q.reduce((a, b) => a + b, 0) || 1, free = w - gap * q.slice(1).reduce((a, b) => a + b, 0);
  let x = x0; return q.map((z, i) => { const ww = (free * z) / sum, r = { x, w: ww, q: z }; x += ww + gap * (i + 1 < q.length ? q[i + 1] : 0); return r; });
};
const pct = (s: number, t: number, d: number) => ((((s - t) % d) + d) % d) / d;
/* 3 chỗ hụt: thẻ tiền có 6 đồng; mỗi từ khoá 1 đồng rơi vào ô vừa nở. Dùng ở câu 2 và nhắc lại ở câu 18 */
const THREE: [string, string, Tone][] = [['store', 'Phí sàn', 'A'], ['wallet', 'Phí rút', 'B'], ['swap', 'Tỷ giá', 'Y']];
const Three: React.FC<{ s: number; t0: number; ts: number[]; y0: number; y1: number; title: React.ReactNode; tt: number }> = ({ s, t0, ts, y0, y1, title, tt }) => {
  const H = y1 - y0, k = eio(P(s, ts[0] - 0.12, 0.44)), bh = lerp(H, 190, k), R = hang(s, ts.map((t) => t - 0.06), 48, 984, 18), cy = y0 + bh + 20, ch = Math.max(0, y1 - cy);
  const cs = lerp(130, 84, k), cx = (i: number) => lerp(150 + i * 156, 546 + i * 86, Math.sqrt(k)), yb = lerp(y0 + H * 0.66, y0 + 95, k);
  return (
    <>
      <div style={{ ...abs(48, y0, 984, bh), ...card('Y', 6), transform: `scale(${lerp(0.9, 1, bo(P(s, t0 + 0.06, 0.4), 1.2)).toFixed(4)})` }} />
      <div style={{ ...abs(lerp(48, 62, k), y0, lerp(984, 440, k), lerp(H * 0.62, 190, k)), ...mid }}>{s >= tt && <div style={vao(s, tt, 'no')}><div style={{ transform: `scale(${lerp(1, 0.6, k).toFixed(4)})` }}>{title}</div></div>}</div>
      {R.map((r, i) => r.q > 0.01 && (
        <div key={i} style={{ ...abs(r.x, cy, r.w, ch), ...card(THREE[i][2], 6), overflow: 'hidden', opacity: cl(r.q * 5) }}>
          <div style={{ position: 'absolute', left: '50%', top: '50%', width: 300, marginLeft: -156, height: 330, marginTop: -171, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 26, transform: `scale(${lerp(0.7, 1, bo(P(s, ts[i], 0.42), 1.8)).toFixed(4)})` }}>
            <div style={{ width: 186, height: 186, borderRadius: 50, background: T[THREE[i][2]].c, ...mid, boxShadow: '0 10px 20px rgba(70,45,20,0.18)', transform: `scale(${pulse(s, ts[i] + 0.42, 0.1, 0.3)})` }}><Ico k={THREE[i][0]} s={132} col={THREE[i][2] === 'Y' ? INK : '#FFF'} /></div>
            <div style={{ fontSize: 60, fontWeight: 900, color: INK, whiteSpace: 'nowrap' }}>{THREE[i][1]}</div>
          </div>
        </div>
      ))}
      {[0, 1, 2, 3, 4, 5].map((i) => {
        const j = 5 - i, go = j < 3 ? P(s, ts[j] + 0.04, 0.42) : 0, a = vao(s, t0 + 0.14 + i * 0.04, 'nay');
        const r = R[Math.min(j, 2)], tx = r ? r.x + r.w / 2 : 0, x = lerp(cx(i), tx, eio(go)), y = lerp(yb, cy + ch * 0.36, go * go);
        return (
          <React.Fragment key={i}>
            {go > 0 && <div style={{ ...abs(cx(i) - cs / 2, yb - cs / 2, cs, cs), borderRadius: 99, border: `5px dashed ${A}`, boxSizing: 'border-box', background: T.A.tint }} />}
            {go < 1 && <div style={{ ...abs(x - cs / 2, y - cs / 2, cs, cs), zIndex: 6, opacity: go > 0.8 ? 1 - (go - 0.8) / 0.2 : a.opacity, transform: a.transform }}><Coin s={cs} style={{ transform: `rotate(${(go * 200).toFixed(0)}deg)` }} /></div>}
          </React.Fragment>
        );
      })}
    </>
  );
};
/* ================================================================== CÂU 2 */
const S2: React.FC<{ s: number }> = ({ s }) => <Three s={s} t0={M.three} ts={M.pop} y0={285} y1={1045} tt={M.three + 0.1} title={<Pill size={84} t="A">Hụt ở <span style={{ color: A }}>3 chỗ</span></Pill>} />;

/* ================================================================== 01 PHÍ SÀN */
const S3: React.FC<{ s: number }> = ({ s }) => {
  const t0 = sceneT('s3'), tA = W(3, 'amazon'), k = eio(P(s, tA - 0.1, 0.46)), tB = tA + 0.22, h = eio(P(s, tB, 0.4)), cut = eio(P(s, W(3, 'trừ') + 0.06, 0.36)), go = eio(P(s, W(3, 'trả') - 0.05, 0.4));
  const ph = lerp(600, 312, h);
  return (
    <>
      <div style={{ position: 'absolute', inset: 0, transformOrigin: '540px 745px', transform: `scale(${lerp(0.88, 1, bo(P(s, t0 + 0.04, 0.42), 1.2)).toFixed(4)})` }}><Photo n="v6_kien_nhan" s={s} t0={t0} t1={S(4)} style={abs(48, 445, lerp(984, 484, k), ph)} pos="50% 40%" z={[1.02, 1.08]} /></div>
      <div style={{ ...abs(78, 474), transformOrigin: '0 0', ...vao(s, W(3, 'phí'), 'no') }}><Pill solid size={50}>Phí sàn</Pill></div>
      {s >= tA - 0.1 && <div style={{ ...abs(lerp(1032, 548, k), 445, lerp(0, 484, k), ph), ...card('N'), overflow: 'hidden' }}><div style={{ position: 'absolute', left: '50%', marginLeft: -205, top: 0, bottom: 0, width: 400, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 22 }}>
        <div style={vao(s, tA, 'nay')}><Logo src="amazon_wordmark.svg" w={390} h={150} /></div><div style={{ fontSize: 46, fontWeight: 900, color: INK, whiteSpace: 'nowrap', ...vao(s, tA + 0.14, 'no') }}>nhận tiền khách</div></div></div>}
      {s >= tB && <div style={{ ...abs(48, 1045 - 268 * h, 984, 268), ...card('Y'), opacity: cl(h * 4), overflow: 'hidden' }}>
        <div style={{ ...abs(34, 18), fontSize: 46, fontWeight: 900, color: INK }}>Tiền bán hàng</div>
        <div style={{ ...abs(30, 92, 700, 144), borderRadius: 22, background: go > 0.02 ? mixHex(T.Y.c, T.G.c, go) : T.Y.c, ...mid, fontSize: 54, fontWeight: 900, color: '#FFF' }}><span style={{ position: 'absolute', opacity: 1 - cl(go * 2), color: INK }}>Khách đã trả</span><span style={{ opacity: cl(go * 2 - 1) }}>Phần trả cho bạn</span></div>
        <div style={{ ...abs(730 + 22 * cut, 92 - 14 * cut, 204, 144), borderRadius: 22, background: mixHex(T.Y.c, A, cut), ...mid, fontSize: 54, fontWeight: 900, color: '#FFF', transform: `rotate(${4 * cut}deg)` }}><span style={{ opacity: cut }}>− Phí</span></div>
      </div>}
    </>
  );
};
/* ---- FX-03 bảng lật */
const TW = 98, TH = 178;
const Flap: React.FC<{ a: string; b: string; p: number }> = ({ a, b, p }) => {
  const face = (ch: string, c: string) => <div style={{ width: TW, height: TH, ...mid, fontSize: 138, fontWeight: 900, lineHeight: 1, color: c }}>{ch}</div>;
  const half = (ch: string, c: string, top: boolean, st: CS = {}) => <div style={{ position: 'absolute', left: 0, top: top ? 0 : TH / 2, width: TW, height: TH / 2, overflow: 'hidden', background: '#4C4C54', backfaceVisibility: 'hidden', ...st }}><div style={{ marginTop: top ? 0 : -TH / 2 }}>{face(ch, c)}</div></div>;
  const u = cl(p * 2), v = cl(p * 2 - 1), ca = '#F6CF7C', cb = '#BFE0A4';
  return (
    <div style={{ position: 'relative', width: TW, height: TH, borderRadius: 16, overflow: 'hidden', background: '#4C4C54', perspective: 700 }}>
      {p >= 1 || p <= 0 ? face(p >= 1 ? b : a, p >= 1 ? cb : ca) : (<>
        {half(b, cb, true)}{half(a, ca, false)}
        {u < 1 && half(a, ca, true, { transformOrigin: '50% 100%', transform: `rotateX(${-90 * u * u}deg)` })}
        {v > 0 && half(b, cb, false, { transformOrigin: '50% 0%', transform: `rotateX(${90 * Math.pow(1 - v, 1.4)}deg)` })}
      </>)}
      <div style={{ position: 'absolute', left: 0, right: 0, top: TH / 2 - 2, height: 4, background: '#141416' }} />
    </div>
  );
};
const REEL = [['1', ' '], ['0', '8'], ['0', '5'], ['0', '0'], ['0', '0']];
const S45: React.FC<{ s: number }> = ({ s }) => {
  const t0 = sceneT('s45'), tA = W(4, 'amazon'), t15 = W(4, 'mười'), t5 = S(5) - 0.14;
  const a = eio(P(s, tA - 0.1, 0.45)), b = eio(P(s, t5, 0.55)), ks = s - M.knock, hit = ring(ks, 0.13, 26);
  const pw = lerp(lerp(984, 484, a), 352, b), bx = lerp(lerp(1062, 552, a), BOARD_X, b), bw = 1032 - lerp(552, BOARD_X, b);
  return (
    <>
      <Photo fl="brightness(1.55) contrast(0.78)" n="v3_gia_dung" s={s} t0={t0} t1={S(6)} style={abs(48, 445, pw, 600)} pos="62% 50%" />
      <div style={{ ...abs(78, 474), opacity: 1 - cl(b * 3) }}><div style={rise(s, W(4, 'đồ'))}><Pill solid t="B" size={46}>Đồ gia dụng</Pill></div></div>
      {s >= tA - 0.1 && (
        <div style={{ ...abs(bx, 445, bw, 600), ...card(b > 0.22 ? (ks > 0.3 ? 'G' : 'Y') : 'A', 6), overflow: 'hidden', transformOrigin: '0% 60%', transform: `translateX(${(hit * 13).toFixed(2)}px) rotate(${(hit * 1).toFixed(3)}deg)` }}>
          {b < 0.25 && <div style={{ ...abs(0, 0, 468, 588), opacity: 1 - cl(b * 4.5), display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center' }}>
            <Gr s={s} t={tA} h={138} k="nay"><Logo src="amazon_wordmark.svg" w={350} h={120} /></Gr>
            <Gr s={s} t={W(4, 'thu')} h={78}><div style={{ fontSize: 60, fontWeight: 900, color: INK }}>thu</div></Gr>
            <Gr s={s} t={t15} h={204} k="so"><div style={{ fontSize: 196, fontWeight: 900, color: A, lineHeight: 1, letterSpacing: -6 }}>15%</div></Gr>
            <Gr s={s} t={W(4, 'phần') - 0.06} h={72}><div style={{ fontSize: 50, fontWeight: 900, color: INK }}>trên giá bán</div></Gr>
            <Gr s={s} t={W(4, 'trăm')} h={54}><div style={{ fontSize: 33, fontWeight: 800, color: SUB }}>Nguồn: sell.amazon.com</div></Gr>
          </div>}
          {b > 0.2 && <div style={{ ...abs(0, lerp(58, 0, eo(P(s, M.knock + 0.02, 0.25))), bw - 12, 588), opacity: cl((b - 0.2) * 5) }}>
            <div style={{ position: 'absolute', left: 0, right: 0, top: 34, ...mid, gap: 18 }}><Pill solid t="Y" size={36}>VÍ DỤ</Pill><span style={{ fontSize: 54, fontWeight: 900, color: ks > 0.2 ? T.G.dk : INK }}>{ks > 0.2 ? 'Còn lại' : 'Bán được'}</span></div>
            <div style={{ position: 'absolute', left: 0, right: 0, top: 138, display: 'flex', justifyContent: 'center', gap: 7 }}>
              {REEL.map((r, i) => <React.Fragment key={i}>{i === 2 && <div style={{ width: 20, height: TH, position: 'relative' }}><div style={{ ...abs(0, 138, 20, 20), borderRadius: 7, background: INK }} /></div>}<Flap a={r[0]} b={r[1]} p={cl((ks - 0.03 - i * 0.08) / 0.24)} /></React.Fragment>)}
            </div>
            <div style={{ position: 'absolute', left: 0, right: 0, top: 336, textAlign: 'center', fontSize: 68, fontWeight: 900, color: INK, lineHeight: 1 }}>USD</div>
            {ks >= 0.1 && <div style={{ position: 'absolute', left: 0, right: 0, top: 448, ...mid, ...rise(s, M.knock + 0.1, -26) }}><Pill t="A" size={44}><span style={{ color: A }}>− 1.500 USD</span> phí 15%</Pill></div>}
          </div>}
        </div>
      )}
      <Spark s={s} t={M.knock} x={BOARD_X + 4} y={KNOCK_Y} dirs={[120, 150, 210, 240]} />
    </>
  );
};
const Spark: React.FC<{ s: number; t: number; x: number; y: number; dirs: number[]; c?: string }> = ({ s, t, x, y, dirs, c = A }) => { const k = s - t; return k >= 0 && k < 0.22 ? <svg style={{ ...abs(0, 0, 1080, 1920), zIndex: 62 }}>{dirs.map((d) => { const r = (d * Math.PI) / 180, r0 = 26 + k * 330, r1 = r0 + 38 * (1 - k * 4.4); return <line key={d} x1={x + r0 * Math.cos(r)} y1={y + r0 * Math.sin(r)} x2={x + r1 * Math.cos(r)} y2={y + r1 * Math.sin(r)} stroke={c} strokeWidth={9} strokeLinecap="round" />; })}</svg> : null; };

/* ---- #21 máy in hoá đơn: máy in 2 dòng, cú giật ra dòng cuối */
const L6: [string, string, Tone][] = [['box', 'Tiền hàng', 'B'], ['truck', 'Ship', 'Y'], ['ad', 'Quảng cáo', 'A']];
const S6: React.FC<{ s: number }> = ({ s }) => {
  const step = (t: number, h: number) => { const k = cl((s - t) / 0.36); return h * (Math.floor(k * 6) + eo((k * 6) % 1)) / 6; };
  const tA = W(6, 'tiền hàng') - 0.1, tB = W(6, 'ship') - 0.12, tC = M.ad;
  const yTop = 950 - step(S(6) - 0.14, 88) - step(tA, 128) - step(tB, 128) - step(tC, 144);
  const act = [S(6) - 0.14, tA, tB, tC].some((t) => s > t && s < t + 0.36), jit = act ? Math.sin(s * 170) * 1.6 : 0;
  const wav = ring(s - tC - 0.36, 0.14, 18) * 0.5;
  return (
    <>
      <Photo n="v3_kho" s={s} t0={sceneT('s6')} t1={S(7)} style={abs(48, 445, 984, 600)} pos="60% 50%" pan={[-16, 0]} />
      <div style={{ ...abs(424, 441, 592, 506), overflow: 'hidden' }}>
        <div style={{ ...abs(28, yTop - 441, 552, 520), background: WH, boxShadow: '0 10px 26px rgba(70,45,20,0.18)', transformOrigin: '50% 100%', transform: `rotate(${wav.toFixed(2)}deg)`, clipPath: `polygon(0 100%,100% 100%,${Array.from({ length: 27 }, (_, i) => `${(100 - (i * 100) / 26).toFixed(2)}% ${i % 2 ? '0%' : '3%'}`).join(',')})` }}>
          <div style={{ ...abs(0, 22, 552, 74), ...mid, fontSize: 48, fontWeight: 900, color: A }}>CHƯA TRỪ</div>
          {L6.map(([ic, tx, t], i) => (
            <div key={tx} style={{ ...abs(22, 100 + i * 128, 508, 118), borderRadius: 22, background: T[t].tint, border: `3px solid ${T[t].mid}`, boxSizing: 'border-box', display: 'flex', alignItems: 'center', gap: 26, paddingLeft: 26 }}>
              <div style={{ width: 88, height: 88, borderRadius: 24, background: T[t].c, ...mid }}><Ico k={ic} s={62} col={T[t].on} /></div><span style={{ fontSize: 58, fontWeight: 900, color: INK, whiteSpace: 'nowrap' }}>{tx}</span>
            </div>
          ))}
        </div>
      </div>
      <div style={{ ...abs(416, 940 + jit, 600, 92), borderRadius: 26, background: 'linear-gradient(180deg,#FFFDF9,#E4DACA)', border: '5px solid #B9AB94', boxSizing: 'border-box', boxShadow: '0 14px 28px rgba(40,30,20,0.32)' }}>
        <div style={{ ...abs(16, 5, 562, 12), borderRadius: 8, background: '#5B4F40' }} />
        <div style={{ ...abs(0, 18, 590, 62), ...mid, fontSize: 44, fontWeight: 900, color: INK }}>Còn phải trả</div>
        <div style={{ position: 'absolute', right: 30, top: 38, width: 20, height: 20, borderRadius: 20, background: act ? T.G.c : '#B9AB94' }} />
      </div>
    </>
  );
};

/* ---- lịch hai tuần, phóng to kín khung; đồng tiền nằm dưới số 14 */
const S7: React.FC<{ s: number }> = ({ s }) => {
  const t0 = sceneT('s7'), t1 = W(7, 'không'), t2 = W(7, 'hai'), n = cl((s - t1) / (M.day - 0.1 - t1)) * 13, hit = ring(s - M.day, 0.12, 24), kp = eio(P(s, t2 - 0.05, 0.4)), ch = lerp(228, 178, kp);
  return (
    <div style={{ ...abs(48, 459, 984, 586), ...card('B'), transformOrigin: '50% 0%', transform: `rotate(${(hit * 0.15).toFixed(3)}deg) scale(${lerp(0.9, 1, bo(P(s, t0 + 0.05, 0.42), 1.2)).toFixed(4)})` }}>
      <div style={{ ...abs(-5, -5, 984, 108), background: T.B.c, borderRadius: '30px 30px 0 0', display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '8px 40px 0', boxSizing: 'border-box' }}>
        <span style={{ fontSize: 54, fontWeight: 900, color: '#FFF' }}>Lịch Amazon trả tiền</span>
        <div style={{ background: '#FFF', borderRadius: 14, padding: '9px 20px' }}><Img src={staticFile('logos/amazon_wordmark.svg')} style={{ height: 52, display: 'block' }} /></div>
      </div>
      {[120, 320, 640, 840].map((x) => <div key={x} style={{ ...abs(x, -24, 18, 48), borderRadius: 10, background: T.B.dk }} />)}
      {Array.from({ length: 14 }, (_, i) => {
        const last = i === 13, past = !last && n > i + 0.35, pay = last ? bo(P(s, M.day, 0.4), 2.2) : 0, v = vao(s, t0 + 0.14 + i * 0.022, 'no');
        return (
          <div key={i} style={{ ...abs(24 + (i % 7) * 133, 114 + Math.floor(i / 7) * (ch + 8), 127, ch), opacity: v.opacity, transform: `${v.transform || ''} scale(${1 + 0.04 * pay})`, borderRadius: 22, background: last && pay ? T.Y.mid : past ? T.B.mid : WH, border: `4px solid ${last ? T.Y.c : past ? T.B.c : 'rgba(31,31,31,0.12)'}`, boxSizing: 'border-box', zIndex: last ? 3 : 1 }}>
            <div style={{ position: 'absolute', left: 0, right: 0, top: 6, textAlign: 'center', fontSize: 54, fontWeight: 900, lineHeight: 1.1, color: past ? T.B.dk : INK }}>{i + 1}</div>
            {past && <svg style={{ position: 'absolute', left: 21, bottom: 12, width: 78, height: 78 }} viewBox="0 0 48 48"><path d="M10 25l9 9 19-20" fill="none" stroke={T.B.dk} strokeWidth={6} strokeLinecap="round" strokeLinejoin="round" pathLength={1} strokeDasharray="1" strokeDashoffset={1 - cl((n - i - 0.35) * 2)} /></svg>}
            {last && s >= M.day && <Coin s={88} style={{ left: 15, bottom: 9, transform: `scale(${pay})` }} />}
          </div>
        );
      })}
      {s >= t2 - 0.05 && <div style={{ ...abs(0, 484, 974, 92), ...mid }}><div style={vao(s, t2, 'no')}><Pill solid t="Y" size={54}>Thường 2 tuần 1 lần</Pill></div></div>}
    </div>
  );
};
/* ---- Amazon giữ lại: đồng tiền hiện từng đồng, một đồng trượt vào ô khoá; ảnh hàng trả nở ra khi nói tới */
const S8: React.FC<{ s: number }> = ({ s }) => {
  const t0 = sceneT('s8'), tP = W(8, 'phòng') - 0.04, k = eio(P(s, tP, 0.44)), tL = M.coin - 0.3, l = eio(P(s, tL, 0.36)), inn = s - SNAP, lock = eo(P(s, SNAP - 0.02, 0.1));
  const h = lerp(600, 292, k), cs = lerp(lerp(150, 112, l), 100, k), y = 445 + lerp(360, 190, k), sp = lerp(lerp(172, 118, l), 118, k), x = (i: number) => lerp(196, 122, l) + i * sp, lw = 282 * l, lx = lerp(892, 1016, k) - lw, gx = lx + lw / 2, cx = i5(s);
  return (
    <>
      <div style={{ ...abs(48, 445, 984, h), ...card('Y'), overflow: 'hidden', transform: `scale(${lerp(0.9, 1, bo(P(s, t0 + 0.05, 0.42), 1.2)).toFixed(4)})` }} />
      <div style={{ ...abs(76, 445 + lerp(56, 22, k)), display: 'flex', alignItems: 'center', gap: 22, transformOrigin: '0 0' }}><div style={vao(s, t0 + 0.12, 'nay')}><Img src={staticFile('logos/amazon_wordmark.svg')} style={{ height: lerp(lerp(86, 62, l), 56, k), display: 'block' }} /></div><span style={{ fontSize: lerp(lerp(50, 42, l), 42, k), fontWeight: 900, color: INK, whiteSpace: 'nowrap', ...vao(s, t0 + 0.24, 'no') }}>tiền của bạn</span></div>
      {l > 0.01 && <div style={{ ...abs(lx, 461, lw, h - 32), overflow: 'hidden', borderRadius: 28, border: `6px ${lock > 0.5 ? 'solid' : 'dashed'} ${A}`, background: lock > 0.5 ? T.A.mid : T.A.tint, boxSizing: 'border-box', transform: `translateX(${(9 * ring(inn, 0.1, 55)).toFixed(1)}px) scale(${1 + 0.05 * ring(inn, 0.12, 22)})` }}>
        <div style={{ position: 'absolute', left: 22, top: lerp(30, 14, k), fontSize: 50, fontWeight: 900, color: T.A.dk, whiteSpace: 'nowrap' }}>Giữ lại</div>
        <div style={{ position: 'absolute', left: '50%', marginLeft: -50, bottom: lerp(36, 18, k), opacity: lock * (1 - k), transform: `scale(${lerp(1.5, 1, lock)})` }}><Ico k="lock" s={92} col={T.A.dk} /></div>
        <div style={{ position: 'absolute', right: 10, top: 14, opacity: k }}><Ico k="lock" s={58} col={T.A.dk} /></div>
      </div>}
      {[0, 1, 2, 3, 4].map((i) => { const xx = i === 4 ? lerp(x(4), gx, cx) : x(i), v = vao(s, t0 + 0.3 + i * 0.09, 'nay'); return <div key={i} style={{ ...abs(xx - cs / 2, y - cs / 2, cs, cs), zIndex: i === 4 ? 5 : 2, ...v }}><Coin s={cs} style={i === 4 ? { transform: `rotate(${(cx * 300).toFixed(0)}deg)` } : undefined} /></div>; })}
      {k > 0.01 && <Photo n="v3_hang_tra" s={s} t0={tP} t1={S(9)} style={{ ...abs(48, 1045 - 292 * k, 984, 292), opacity: cl(k * 4) }} pos="50% 46%" z={[1.02, 1.1]} />}
      {s >= W(8, 'khách') && <div style={{ ...abs(80, 948), transformOrigin: '0 50%', ...vao(s, W(8, 'khách'), 'no') }}><Pill solid size={52}>Khách trả hàng</Pill></div>}
    </>
  );
};
const i5 = (s: number) => eio(P(s, M.coin, 0.42));

/* ================================================================== 02 PHÍ RÚT: sơ đồ lớn, đồng tiền chạy Amazon -> Payoneer -> ngân hàng Việt */
const LANE = 838;
const S9: React.FC<{ s: number }> = ({ s }) => {
  const t0 = sceneT('s9'), w1 = eio(P(s, M.node[0], 0.44)), w2 = eio(P(s, M.node[1], 0.44)), a1 = eio(P(s, M.leg[0], 0.34)), a2 = eio(P(s, M.leg[1], 0.34)), tG = W(10, 'gắn'), tR = W(11, 'rút'), tH = W(11, 'hụt'), tF = W(11, 'phí');
  const z = eio(P(s, S(11) - 0.02, 0.5)), g1 = lerp(92, 34, z) * a1, g2 = lerp(92, 222, z) * a2, R = (600 - g1 - g2) / (1 + w1 + w2);
  const Y = [445, 445 + R + g1, 445 + R + g1 + R * w1 + g2], Hh = [R, R * w1, R * w2], c = (i: number) => Y[i] + Hh[i] / 2;
  const nd: [Tone, string, string][] = [['Y', 'amazon_wordmark.svg', 'Tiền bán hàng'], ['B', 'payoneer.svg', 'Ví nhận tiền'], ['G', '', 'Ngân hàng Việt']], tn = [t0 + 0.06, M.node[0], M.node[1]];
  const hot = s >= tR, on1 = s >= FLICK, on2 = s >= M.node[1] + 0.3;
  const arrow = (i: number, a: number, y: number, g: number) => a > 0.01 && <div style={{ ...abs(LANE - 75, y, 150, g) }}>
    <div style={{ position: 'absolute', left: 38, right: 38, top: -4, bottom: 20, height: (g - 12) * a, background: i && hot ? A : T.B.c, transform: `scaleX(${i && hot ? 1 + 0.12 * Math.max(0, Math.sin(s * 9)) : 1})` }} />
    <svg style={{ position: 'absolute', left: 0, bottom: -4, width: 150, height: 54, opacity: cl(a * 2) }} viewBox="0 0 150 54"><path d="M8 4h134L75 52z" fill={i && hot ? A : T.B.c} /></svg>
  </div>;
  /* đồng tiền: chặng 1 chạy từ khi gắn ví; chặng 2 chạy từ khi có ngân hàng; tới câu 11 đồng tiền lớn hơn, rơi mất một mẩu giữa chặng rút */
  const run = (i: number, st: number, end: number, per: number, big: number) => { const out: React.ReactNode[] = []; for (let n = 0; n < 12; n++) { const q = st + n * per; if (q > end) break; const u = (s - q) / 0.86; if (u < 0 || u > 1.12) continue; const e = eio(u), y = lerp(c(i), c(i + 1), e); out.push(<div key={`${i}-${n}`} style={{ ...abs(LANE - big / 2, y - big / 2, big, big), zIndex: 8, opacity: cl(u * 10) * cl((1.12 - u) * 9) }}><Coin s={big} style={i && hot && e > 0.5 ? { clipPath: 'polygon(0 0,42% 0,30% 30%,8% 44%,0 72%,18% 100%,100% 100%,100% 0,42% 0,0 0)', clip: 'auto' } : undefined} /></div>);
    if (i && q >= tR - 0.3) { const v = (u - 0.5) / 0.42; if (v > 0 && v < 1) out.push(<div key={`v${n}`} style={{ ...abs(lerp(LANE - 34, 560, v) - 27, Y[1] + Hh[1] + g2 / 2 + 46 * v * v - 40 * Math.sin(Math.PI * v) - 27, 54, 54), zIndex: 9, opacity: cl((1 - v) * 5) }}><Coin s={54} style={{ transform: `rotate(${(-300 * v).toFixed(0)}deg)` }} /></div>); } } return out; };
  const ym = Y[1] + Hh[1];
  return (
    <>
      {arrow(0, a1, 445 + R, g1)}{arrow(1, a2, ym, g2)}
      {nd.map(([t, lg, lb], i) => { if (i && Hh[i] < 4) return null; const h = Hh[i], tall = cl((h - 260) / 320), v = i ? { opacity: cl(P(s, tn[i], 0.1)), transform: 'none' } : { opacity: 1, transform: `scale(${lerp(0.9, 1, bo(P(s, tn[0], 0.42), 1.2)).toFixed(4)})` }, av = Math.max(16, h - lerp(32, 56, cl((h - 140) / 70))), lab = i === 2 ? 0 : cl((h - 188) / 46), q = i === 1 ? eio(P(s, W(9, 'payoneer') - 0.06, 0.34)) : 1, asp = i ? 0.2 : 0.336, ih = Math.max(0, Math.min(150, av - 78 * lab)) * q, iw = Math.min(i ? 560 : 500, ih / asp);
        return (
          <div key={i} style={{ ...abs(48, Y[i], 984, h), ...card(t, 7), overflow: 'hidden', ...v }}>
            <div style={{ position: 'absolute', left: lerp(34, 172, tall), top: '50%', height: 0, width: 630, display: 'flex', alignItems: 'center', gap: 26 }}>
              <div style={{ display: 'flex', flexDirection: i < 2 ? 'column' : 'row', alignItems: i < 2 ? 'flex-start' : 'center', gap: i < 2 ? 0 : 28 }}>
                {lg ? <div style={{ width: iw, height: ih, flex: 'none', overflow: 'hidden', transformOrigin: '0 50%', ...vao(s, i ? W(9, 'payoneer') - 0.04 : tn[0] + 0.04, 'nay') }}><Img src={staticFile(`logos/${lg}`)} style={{ width: iw, height: 'auto', display: 'block', marginTop: i ? -iw * 0.078 : 0 }} /></div> : <div style={{ width: Math.min(118, av), height: Math.min(118, av), ...vao(s, tn[2] + 0.04, 'nay'), borderRadius: 32, background: T.G.c, ...mid, flex: 'none' }}><Ico k="bank" s={Math.min(92, av - 14)} col="#FFF" /></div>}
                {(i === 2 || lab > 0.02) && <div style={{ height: i === 2 ? undefined : 78 * lab, display: 'flex', alignItems: 'flex-end', overflow: 'visible', transformOrigin: '0 50%', fontSize: i === 2 ? 62 : lerp(30, 50, lab), fontWeight: 900, color: T[t].dk, whiteSpace: 'nowrap', ...vao(s, tn[i] + 0.16, 'no') }}>{lb}</div>}
              </div>
            </div>
            <div style={{ ...abs(LANE - 48 - 7 - 62, h / 2 - 7 - 62, 124, 124), borderRadius: 99, border: `6px dashed ${T[t].c}`, background: T[t].tint, boxSizing: 'border-box', opacity: h > 130 || i ? 1 : 1, transform: `scale(${Math.min(1, h / 140).toFixed(3)})`, ...mid }}>{i === 0 && (s < FLICK || s > FLICK + 0.3) && <div style={{ position: 'relative', width: 96, height: 96, transform: `scale(${pulse(s, W(9, 'tiền'), 0.18)})` }}><Coin s={96} /></div>}</div>
          </div>
        ); })}
      {s >= tG && z < 0.9 && <div style={{ ...abs(90, 445 + R + g1 / 2 - 40, 620, 80), opacity: 1 - cl(z * 4), zIndex: 7, display: 'flex' }}><div style={{ transformOrigin: '0 50%', ...vao(s, tG, 'no') }}><Pill solid t="B" size={46}><Ico k="link" s={54} col="#FFF" />Gắn ví</Pill></div></div>}
      {on1 && run(0, FLICK, 28.2, 0.5, 92)}
      {on2 && run(1, M.node[1] + 0.3, 28.35, 0.5, 92)}
      {hot && run(1, tR, 30.4, 0.52, 112)}
      {s >= W(11, 'chỗ') && <div style={{ ...abs(86, ym + 16), transformOrigin: '0 50%', zIndex: 7, ...vao(s, W(11, 'chỗ'), 'no') }}><Pill t="A" size={50}>Chỗ hụt <span style={{ color: A }}>thứ hai</span></Pill></div>}
      {s >= tF && <div style={{ ...abs(86, ym + 112), transformOrigin: '0 50%', zIndex: 7, ...vao(s, tF, 'lat') }}><Pill solid size={62}>− Phí rút</Pill></div>}
      {s >= tH && s < tH + 0.3 && <Spark s={s} t={tH} x={LANE - 60} y={ym + g2 / 2} dirs={[130, 160, 200, 230]} />}
    </>
  );
};
/* ---- phiếu rút: từng dòng hiện theo lời, rồi bấm nút */
const S12: React.FC<{ s: number }> = ({ s }) => {
  const t0 = sceneT('s12'), tN = W(12, 'nhìn'), tX = W(12, 'xem'), tB = W(12, 'khi'), on = eo(P(s, tN, 0.3)), pr = P(s, PRESS - 0.02, 0.05) * (1 - P(s, PRESS + 0.14, 0.12)), ok = s >= PRESS;
  const row: CS = { width: 900, display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '0 34px', borderRadius: 26, boxSizing: 'border-box', fontSize: 52, fontWeight: 900, color: INK, whiteSpace: 'nowrap' };
  return (
    <div style={{ ...abs(48, 445, 984, 600), ...card('B', 6), overflow: 'hidden', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', transform: `scale(${lerp(0.9, 1, bo(P(s, t0 + 0.05, 0.42), 1.2)).toFixed(4)})` }}>
      <Gr s={s} t={t0} h={118} k="nay"><div style={{ width: 900, display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}><Img src={staticFile('logos/payoneer.svg')} style={{ width: 410 }} /><span style={{ fontSize: 58, fontWeight: 900, color: T.B.dk }}>Phiếu rút</span></div></Gr>
      <Gr s={s} t={t0 + 0.22} h={112}><div style={{ ...row, height: 98, background: T.Y.tint, border: `4px solid ${T.Y.c}` }}><span>Ví dụ</span><span style={{ fontSize: 60 }}>8.500 USD</span></div></Gr>
      <Gr s={s} t={W(12, 'phí')} h={118}><div style={{ ...row, height: 104, background: on > 0 ? T.A.mid : WH, border: `${4 + 3 * on}px solid ${on > 0 ? A : T.N.c}` }}><span style={{ fontSize: 58 }}>Phí rút</span><span style={{ color: T.A.dk, display: 'flex', alignItems: 'center', gap: 16, ...vao(s, tN, 'lat') }}><Ico k="eye" s={74} col={T.A.dk} />hiện ở đây</span></div></Gr>
      <Gr s={s} t={tX} h={106}><div style={{ ...mid, gap: 18, fontSize: 54, fontWeight: 900, color: T.G.dk }}><Ico k="check" s={76} col={T.G.c} />Xem trước đã</div></Gr>
      <Gr s={s} t={tB} h={120}><div style={{ width: 900, height: 100, borderRadius: 28, background: ok ? T.G.dk : T.G.c, ...mid, fontSize: 60, fontWeight: 900, color: '#FFF', transform: `translateY(${(8 * pr).toFixed(1)}px) scale(${(1 - 0.03 * pr).toFixed(3)})`, boxShadow: `0 ${lerp(9, 2, pr)}px 0 ${T.G.dk}` }}>Bấm rút</div></Gr>
    </div>
  );
};

/* ================================================================== 03 TỶ GIÁ */
const S13: React.FC<{ s: number }> = ({ s }) => {
  const t0 = sceneT('s13'), tT = W(13, 'tỷ'), tF = S(14) - 0.2, k = eio(P(s, tF, 0.42)), f = flipA(s), lift = Math.sin(f * Math.PI);
  const face: CS = { position: 'absolute', inset: 0, borderRadius: 34, backfaceVisibility: 'hidden', WebkitBackfaceVisibility: 'hidden', boxSizing: 'border-box', overflow: 'hidden', display: 'flex', alignItems: 'center', gap: 30, paddingLeft: 66, boxShadow: '0 20px 40px rgba(70,45,20,0.28)' };
  return (
    <>
      <div style={{ filter: `blur(${(7 * (1 - eo(P(s, W(13, 'khó') + 0.1, 0.8)))).toFixed(2)}px)`, transformOrigin: '540px 745px', transform: `scale(${lerp(0.9, 1, bo(P(s, t0 + 0.05, 0.42), 1.2)).toFixed(4)})` }}><Photo n="v3_do100_can" s={s} t0={t0} t1={EN(14)} style={abs(48, 445, 984, 600)} pos="50% 12%" /></div>
      {s >= tT && <div style={{ ...abs(lerp(48, 372, k), lerp(850, 888, k), lerp(984, 660, k)), ...mid }}><div style={vao(s, tT, 'lat')}><Pill t="Y" size={lerp(72, 62, k)}><Ico k="swap" s={70} col={T.Y.dk} /> 1 USD = <span style={{ color: T.B.c }}>? đồng</span></Pill></div></div>}
      {s >= tF && (
        <div style={{ ...abs(CARD14.x, CARD14.y, CARD14.w, CARD14.h), perspective: 1900, transformOrigin: '60% 50%', ...vao(s, tF, 'no') }}>
          <div style={{ position: 'absolute', inset: 0, transformStyle: 'preserve-3d', transform: `translateY(${(-18 * lift).toFixed(1)}px) scale(${(1 - 0.05 * lift).toFixed(4)}) rotateX(${(180 * f).toFixed(2)}deg)` }}>
            <div style={{ ...face, background: `linear-gradient(170deg,#FFFCF6,${T.B.tint})`, border: `7px solid ${T.B.c}` }}>
              <div style={{ width: 150, height: 150, flex: 'none', borderRadius: 42, background: T.B.c, ...mid }}><Ico k="wallet" s={112} col="#FFF" /></div>
              <div><div style={{ fontSize: 50, fontWeight: 900, color: T.B.dk, lineHeight: 1, marginBottom: 36 }}>Ví ghi</div>{<div style={{ fontSize: 98, fontWeight: 900, color: INK, lineHeight: 1.05, letterSpacing: -4, whiteSpace: 'nowrap', transformOrigin: '0 50%', ...vao(s, W(14, 'miễn') - 0.04, 'so') }}>MIỄN PHÍ</div>}</div>
            </div>
            <div style={{ ...face, transform: 'rotateX(180deg)', background: `linear-gradient(170deg,${T.A.mid},#EDB9A3)`, border: `7px solid ${A}` }}>
              <div style={{ width: 150, height: 150, flex: 'none', borderRadius: 42, background: A, ...mid }}><Ico k="swap" s={112} col="#FFF" /></div>
              <div style={{ fontSize: 88, fontWeight: 900, color: T.A.dk, lineHeight: 1.14, letterSpacing: -2, whiteSpace: 'nowrap' }}>VẪN HỤT<br />Ở TỶ GIÁ</div>
            </div>
          </div>
        </div>
      )}
    </>
  );
};
/* ---- câu 15-16: khoảng lệch vẽ đúng cỡ (300 đ chỉ hơn 1 % thanh), ô phóng to riêng mới thấy rõ; rồi phép tính */
const S15: React.FC<{ s: number }> = ({ s }) => {
  const t0 = sceneT('s15'), tD = W(16, 'đổi'), tH = W(16, 'hụt'), k = eio(P(s, tD - 0.1, 0.42)), f = eio(P(s, M.focus - 0.12, 0.45)), bl = f * 3, tM = W(15, 'mỗi'), t3 = W(15, 'ba'), zz = eio(P(s, M.gap, 0.42)), full = 928, vi = full * (1 - 0.0118 * eo(P(s, M.gap, 0.3))), xs = 76 + vi;
  const e1 = eio(P(s, tH - 0.22, 0.26));
  return (
    <>
      <div style={{ position: 'absolute', inset: 0, filter: bl > 0.05 ? `blur(${bl.toFixed(2)}px)` : undefined, opacity: 1 - 0.1 * f }}>
        <Photo n="v5_tien_viet" s={s} t0={t0} t1={EN(16)} style={{ ...abs(48, 781, lerp(984, 484, zz), 264), transform: `scale(${lerp(0.9, 1, bo(P(s, t0 + 0.05, 0.42), 1.2)).toFixed(4)})` }} pos={`${lerp(0, 62, zz).toFixed(1)}% 66%`} z={[1.3, 1.36]} pan={[0, -6]} />
        {zz > 0.01 && <div style={{ ...abs(1032 - 484 * zz, 781, 484 * zz, 264), ...card('A', 7), overflow: 'hidden', opacity: cl(zz * 5) }}>
          <div style={{ position: 'absolute', right: 0, top: 0, width: 470, height: 250 }}>
            <div style={{ ...abs(0, 26, 470, 84), background: T.G.c }} /><div style={{ ...abs(0, 130, 150, 84), background: T.B.c }} />
            <div style={{ ...abs(150, 130, 320, 84), border: `6px dashed ${A}`, boxSizing: 'border-box', background: T.A.tint, ...mid }}>{s >= t3 && <span style={{ fontSize: 66, fontWeight: 900, color: A, whiteSpace: 'nowrap', ...vao(s, t3, 'so') }}>300 đ</span>}</div>
            <div style={{ ...abs(20, 42), fontSize: 40, fontWeight: 900, color: '#FFF' }}>Phóng to khoảng lệch</div>
          </div>
        </div>}
        {k < 1 && <div style={{ position: 'absolute', inset: 0, transformOrigin: '540px 605px', transform: `scale(${(1 - 0.12 * k).toFixed(4)})`, opacity: 1 - cl(k * 2.2) }}>
          <div style={{ ...abs(48, 445, 984, 320), ...card('N') }} />
          <div style={{ ...abs(76, 462, 928, 72), display: 'flex', alignItems: 'center', gap: 22 }}><div style={vao(s, t0 + 0.26, 'no')}><Pill solid t="Y" size={42} style={{ padding: '7px 24px' }}>VÍ DỤ</Pill></div>{s >= tM && <div style={{ fontSize: 48, fontWeight: 900, color: INK, whiteSpace: 'nowrap', ...vao(s, tM, 'no') }}>đổi mỗi 1 USD</div>}</div>
          {([['G', 'bank', 'Ngân hàng', full, 548], ['B', 'wallet', 'Ví', vi, 654]] as [Tone, string, string, number, number][]).map(([t, ic, lb, w, y], i) => <div key={lb} style={{ ...abs(76, y, w * eo(P(s, t0 + 0.2 + i * 0.14, 0.4)), 94), borderRadius: i ? 0 : 0, background: T[t].c, display: 'flex', alignItems: 'center', gap: 20, paddingLeft: 26, boxSizing: 'border-box', fontSize: 50, fontWeight: 900, color: '#FFF', overflow: 'hidden', whiteSpace: 'nowrap' }}><Ico k={ic} s={68} col="#FFF" />{lb}</div>)}
          {s >= M.gap && <div style={{ ...abs(xs, 654, 76 + full - xs, 94), background: A, transformOrigin: '50% 50%', transform: `scaleY(${1 + 0.16 * Math.max(0, Math.sin((s - M.gap) * 12)) * (1 - P(s, M.gap, 0.8))})` }} />}
        </div>}
        {zz > 0.2 && k < 0.4 && <svg style={{ ...abs(0, 0, 1080, 1920), opacity: 1 - cl(k * 3) }}><path d={`M${xs - 8} 640h28v118h-28z`} fill="none" stroke={A} strokeWidth={5} /><path d={`M${xs - 8} 758L${lerp(990, 552, zz).toFixed(0)} 784M${xs + 20} 758L1028 784`} stroke={A} strokeWidth={5} strokeDasharray="12 9" /></svg>}
        {k > 0 && <div style={{ position: 'absolute', inset: 0, transformOrigin: '540px 605px', transform: `scale(${lerp(0.86, 1, bo(k, 1.2)).toFixed(4)})`, opacity: cl(k * 2.6 - 0.2) }}>
          <div style={{ ...abs(48, 445, 984, 320), ...card('Y') }} />
          <div style={{ ...abs(lerp(48, 66, eio(P(s, tH - 0.3, 0.3))), 462, lerp(984, 770, eio(P(s, tH - 0.3, 0.3))), 92), transform: `translateY(${(95 * (1 - e1)).toFixed(1)}px) scale(${lerp(1.22, 1, e1).toFixed(3)})`, ...mid, fontSize: 60, fontWeight: 900, color: INK, whiteSpace: 'nowrap' }}>
            <span style={{ flex: 'none', ...vao(s, W(16, 'tám') - 0.22, 'so'), background: T.Y.mid, borderRadius: 24, padding: '4px 26px' }}>8.500 USD</span>
            {(() => { const q = eo(P(s, W(16, 'đô') - 0.04, 0.3)); return <span style={{ flex: 'none', display: 'flex', alignItems: 'center', gap: 20, width: 330 * q, overflow: q < 1 ? 'hidden' : 'visible', paddingLeft: 20 * q, boxSizing: 'border-box', whiteSpace: 'nowrap', opacity: cl(q * 3) }}><span style={{ fontSize: 84, lineHeight: 0.8 }}>×</span><span style={{ color: '#FFF', background: A, borderRadius: 24, padding: '4px 26px' }}>300 đ</span></span>; })()}
            {s >= tH - 0.1 && <span style={{ paddingLeft: 14, ...vao(s, tH - 0.1, 'no') }}>=</span>}
          </div>
        </div>}
      </div>
      {s >= tH - 0.02 && <div style={{ ...abs(44, 566, 790, 186), zIndex: 70, transform: `translateX(${(-12 * eo(P(s, LEAN, 0.1)) * (1 - 0.6 * P(s, LEAN + 0.1, 0.25))).toFixed(1)}px) rotate(${(-1.6 * ring(s - LEAN, 0.16, 20)).toFixed(2)}deg)` }}>
        <div style={{ width: '100%', height: '100%', ...vao(s, tH - 0.02, 'no'), background: WH, border: `${lerp(5, 8, f)}px solid ${A}`, borderRadius: 34, boxSizing: 'border-box', ...mid, gap: 18, boxShadow: `0 ${lerp(10, 34, f)}px ${lerp(20, 70, f)}px rgba(90,45,20,${lerp(0.15, 0.36, f)})` }}>
          <Pill solid t="Y" size={32} style={{ boxShadow: 'none', padding: '8px 20px' }}>VÍ DỤ</Pill>
          <span style={{ fontSize: 96, fontWeight: 900, color: A, letterSpacing: -4, whiteSpace: 'nowrap', lineHeight: 1, filter: `blur(${(10 * (1 - eo(P(s, M.focus - 0.05, 0.42)))).toFixed(2)}px)` }}>2.550.000 đ</span>
        </div>
      </div>}
    </>
  );
};
/* ---- so hai thẻ thẳng hàng, kín khung: thẻ ví -> thẻ ngân hàng -> dấu so sánh */
const S17: React.FC<{ s: number }> = ({ s }) => {
  const t0 = sceneT('s17'), tb = W(17, 'với'), tc = W(17, 'ngân') + 0.12, tr = M.pull, R = hang(s, [t0, tb], 48, 984, 20), pT = W(17, 'trước'), top = lerp(0, 104, eio(P(s, pT, 0.36)));
  const it: [Tone, string][] = [['B', 'Tỷ giá ví'], ['G', 'Tỷ giá ngân hàng']];
  return (
    <>
      <div style={{ ...abs(48, 445, 984, 90), ...mid }}><div style={vao(s, pT, 'no')}><Pill t="Y" size={56}>Trước khi rút</Pill></div></div>
      {R.map((r, i) => { if (r.q < 0.01) return null; const [t, lb] = it[i], tt = i ? tb : t0, wide = cl((r.w - 484) / 480); return (
        <div key={i} style={{ ...abs(r.x, 445 + top, r.w, 600 - top), ...card(t, 7), overflow: 'hidden', opacity: cl(r.q * 5), transform: i ? undefined : `scale(${lerp(0.9, 1, bo(P(s, t0 + 0.05, 0.42), 1.2)).toFixed(4)})` }}>
          <div style={{ position: 'absolute', left: '50%', marginLeft: -235, width: 456, top: 0, bottom: 0, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', transform: `scale(${lerp(1, 1.62 - 0.22 * eio(P(s, tr, 0.34)) - 0.24 * eio(P(s, W(17, 'giá') - 0.04, 0.34)), wide).toFixed(4)})` }}>
            <div style={{ height: 148, ...mid, ...vao(s, tt + 0.06, 'nay') }}>{i ? <div style={{ width: 142, height: 142, borderRadius: 38, background: T.G.c, ...mid }}><Ico k="bank" s={108} col="#FFF" /></div> : <Logo src="payoneer.svg" w={416} h={142} />}</div>
            <Gr s={s} t={i ? tt + 0.08 : tr} h={104}><div style={{ fontSize: i ? 48 : 58, fontWeight: 900, color: T[t].dk, whiteSpace: 'nowrap' }}>{lb}</div></Gr>
            <Gr s={s} t={i ? tt + 0.16 : W(17, 'giá')} h={124} k="lat"><div style={{ background: WH, border: `5px solid ${T[t].c}`, borderRadius: 26, padding: '12px 26px', fontSize: 58, fontWeight: 900, color: INK, whiteSpace: 'nowrap' }}>1 USD = <span style={{ color: T[t].c }}>? đ</span></div></Gr>
          </div>
        </div>
      ); })}
      {s >= tc && <div style={{ ...abs(467, 560, 146, 146), zIndex: 5, ...vao(s, tc, 'nay') }}><div style={{ width: 146, height: 146, borderRadius: 90, background: T.Y.c, border: `10px solid ${WH}`, boxSizing: 'border-box', boxShadow: SH, ...mid }}><Ico k="swap" s={92} col={INK} /></div></div>}
    </>
  );
};

/* ================================================================== KẾT: nhắc 3 chỗ hụt, thẻ tự hiện theo lời; cú gõ búa sau bàn thấp ở dưới */
const S18: React.FC<{ s: number }> = ({ s }) => <Three s={s} t0={M.up} ts={M.G} y0={445} y1={1045} tt={M.up + 0.06} title={<div style={{ fontSize: 86, fontWeight: 900, color: INK, whiteSpace: 'nowrap' }}>Tiền bán hàng</div>} />;
/** bàn gỗ thấp: mặt bàn + mặt trước; đế gỗ nằm trên mặt bàn, hiện từ sau bàn rồi được cú đặt xuống */
const BAN = GOC ? 420 : LIEN ? 540 : 150;
const deskY = (s: number) => (1 - eo(P(s, S(18) - 0.06, 0.4))) * BAN + BAN * eio(P(s, M.out - 0.02, 0.34));
const Block: React.FC<{ s: number }> = ({ s }) => {
  const t = M.block, up = eo(P(s, t - 0.34, 0.18)), dn = Math.pow(P(s, t - 0.13, 0.13), 2), y = (lerp(150, -44, up) + 44 * dn) * BK, d = s - M.hit, dip = d >= 0 && d < 0.3 ? 4 * Math.exp(-d / 0.05) : 0;
  if (s < t - 0.34) return null;
  return <div style={{ ...abs(HIT.x - BW / 2, HIT.y + y + dip + deskY(s), BW, BH + 14), zIndex: up < 1 ? 41 : 46 }}>
    <div style={{ ...abs(-10, 26, BW + 20, BH - 12), borderRadius: 26, background: 'rgba(50,25,10,0.35)', filter: 'blur(7px)', opacity: dn }} />
    <div style={{ ...abs(0, 12, BW, BH - 12), borderRadius: '10px 10px 22px 22px', background: 'linear-gradient(180deg,#7A4426 0%,#5A311A 100%)', border: '4px solid #3A2012', boxSizing: 'border-box' }} />
    <div style={{ ...abs(0, 0, BW, 34), borderRadius: '50%', background: 'linear-gradient(180deg,#B0713F,#8F5630)', border: '4px solid #3A2012', boxSizing: 'border-box' }} />
    <div style={{ ...abs(26, 7, BW - 52, 18), borderRadius: '50%', border: '3px solid rgba(58,32,18,0.35)', boxSizing: 'border-box' }} />
  </div>;
};
/** B: như bàn v6, mặt bàn (vân gỗ, gờ) nằm trên vạch đáy; dưới vạch chỉ là gỗ trơn */
const DeskLien: React.FC<{ s: number }> = ({ s }) => {
  const d = s - M.hit, y0 = DESK + 10;
  return (
    <div style={{ ...abs(-12, y0 + deskY(s), 1104, 1960 - y0), zIndex: 45, background: 'linear-gradient(180deg,#A9714A 0%,#94603D 30%,#835233 60%)' }}>
      <div style={{ ...abs(0, 0, 1104, 82), background: 'linear-gradient(180deg,#D3A177 0%,#C08A5E 100%)', borderTop: '5px solid #6F4428', borderBottom: '10px solid #6F4428', boxSizing: 'border-box' }} />
      <svg style={{ ...abs(0, 0, 1104, 82), opacity: 0.2 }}>{[24, 44, 62].map((y, i) => { const a = 5 + i * 3; return <path key={i} d={`M-10 ${y} C 220 ${y - a}, 380 ${y + a}, 560 ${y} S 900 ${y - a}, 1110 ${y + a * 0.5}`} fill="none" stroke="#5B3319" strokeWidth={3} />; })}</svg>
      {d >= 0 && d < 0.45 && [...Array(8)].map((_, i) => { const sd = i < 4 ? -1 : 1, j = i % 4, q = eo(d / 0.45), z = (16 + j * 4) * (0.6 + 0.8 * q); return <div key={i} style={{ ...abs(HIT.x + 12 + sd * (BW / 2 - 8 + (14 + j * 24) * q) - z / 2, 16 - (8 + j * 12) * q - z / 2, z, z), borderRadius: 99, background: '#E9D6BB', opacity: 0.85 * (1 - d / 0.45), filter: 'blur(3px)' }} />; })}
    </div>
  );
};
const DeskGoc: React.FC<{ s: number }> = ({ s }) => {
  const d = s - M.hit;
  return (
    <div style={{ ...abs(0, DESK + 12 + deskY(s), 1080, 420), zIndex: 45 }}>
      <div style={{ ...abs(0, 0, 1080, 420), background: 'linear-gradient(180deg,#A9714A 0%,#94603D 30%,#835233 60%)' }} />
      <div style={{ ...abs(0, 0, 1080, 92), background: 'linear-gradient(180deg,#D3A177 0%,#C08A5E 100%)', borderTop: '5px solid #6F4428', boxSizing: 'border-box' }} />
      <svg style={{ ...abs(0, 0, 1080, 420), opacity: 0.2 }}>{[...Array(6)].map((_, i) => { const y = [26, 50, 74, 140, 178, 214][i], a = 5 + (i % 3) * 4; return <path key={i} d={`M-10 ${y} C 220 ${y - a}, 380 ${y + a}, 560 ${y} S 900 ${y - a}, 1090 ${y + a * 0.5}`} fill="none" stroke="#5B3319" strokeWidth={3} />; })}</svg>
      <div style={{ ...abs(0, 92, 1080, 14), background: '#6F4428' }} />
      {d >= 0 && d < 0.45 && [...Array(8)].map((_, i) => { const sd = i < 4 ? -1 : 1, j = i % 4, q = eo(d / 0.45), z = (16 + j * 4) * (0.6 + 0.8 * q); return <div key={i} style={{ ...abs(HIT.x + sd * (BW / 2 - 8 + (14 + j * 24) * q) - z / 2, 18 - (8 + j * 12) * q - z / 2, z, z), borderRadius: 99, background: '#E9D6BB', opacity: 0.85 * (1 - d / 0.45), filter: 'blur(3px)' }} />; })}
    </div>
  );
};
/** bàn thấp gọn: cùng gỗ, cùng vân với bàn v6, có chân, nằm trọn trên vạch đáy sạch */
const DeskThap: React.FC<{ s: number }> = ({ s }) => {
  const d = s - M.hit, y0 = DESK + 10, X = 60, WD = 960, bot = 1570 - y0, top = 68;
  return (
    <div style={{ ...abs(X, y0 + deskY(s), WD, bot), zIndex: 45 }}>
      {[34, WD - 34 - 92].map((x) => <div key={x} style={{ ...abs(x, top, 92, bot - top), background: 'linear-gradient(180deg,#6F4428,#7E4E30)', borderRadius: '0 0 12px 12px' }} />)}
      <div style={{ ...abs(40, top - 4, WD - 80, bot - top + 4), background: 'linear-gradient(180deg,#8A5836,#9A6440)' }} />
      <div style={{ ...abs(0, 0, WD, top), background: 'linear-gradient(180deg,#D3A177 0%,#C08A5E 100%)', border: '4px solid #6F4428', borderBottomWidth: 11, borderRadius: 18, boxSizing: 'border-box', overflow: 'hidden' }}>
        <svg style={{ ...abs(0, 0, WD, top), opacity: 0.2 }}>{[...Array(3)].map((_, i) => { const y = [14, 30, 46][i], a = 4 + (i % 3) * 3; return <path key={i} d={`M-10 ${y} C 220 ${y - a}, 380 ${y + a}, 560 ${y} S 900 ${y - a}, 1090 ${y + a * 0.5}`} fill="none" stroke="#5B3319" strokeWidth={3} />; })}</svg>
      </div>
      {d >= 0 && d < 0.45 && [...Array(8)].map((_, i) => { const sd = i < 4 ? -1 : 1, j = i % 4, q = eo(d / 0.45), z = (16 + j * 4) * (0.6 + 0.8 * q) * BK; return <div key={i} style={{ ...abs(HIT.x - X + sd * (BW / 2 - 8 + (14 + j * 24) * q) - z / 2, 14 - (8 + j * 12) * q - z / 2, z, z), borderRadius: 99, background: '#E9D6BB', opacity: 0.85 * (1 - d / 0.45), filter: 'blur(3px)' }} />; })}
    </div>
  );
};
const Desk = GOC ? DeskGoc : LIEN ? DeskLien : DeskThap;
/* ---- nhóm hỏi đáp: tên nhóm -> nút tham gia -> link ở bình luận -> câu hỏi -> câu trả lời */
const S19: React.FC<{ s: number }> = ({ s }) => {
  const t0 = sceneT('s19'), tJ = W(19, 'vào'), tL = W(19, 'ở'), tQ = M.send, tR = W(20, 'cao'), j = eio(P(s, tJ, 0.4)), sh = eo(P(s, tL, 0.34)) * 0.3 + eo(P(s, tQ, 0.34)) * 0.3 + eo(P(s, tR, 0.34)) * 0.4, cov = lerp(lerp(330, 300, j), 92, sh), av = lerp(150, 104, Math.max(j, sh));
  return (
    <div style={{ ...abs(48, 445, 984, 600), ...card('B', 6), overflow: 'hidden', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'flex-start', transform: `scale(${lerp(0.9, 1, bo(P(s, t0 + 0.05, 0.42), 1.2)).toFixed(4)})` }}>
      <div style={{ width: '100%', height: cov, flex: 'none', overflow: 'hidden' }}><Img src={staticFile(`${EP}v4_ban_lam_viec.jpg`)} style={{ width: '100%', height: '100%', objectFit: 'cover', objectPosition: '50% 34%', transform: `scale(${1.03 + 0.018 * (s - t0)})` }} /></div>
      <div style={{ flex: 1, width: '100%', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center' }}>
        <div style={{ height: lerp(200, 128, sh), flex: 'none', display: 'flex', alignItems: 'center', gap: 22 }}>
          <div style={{ width: av, height: av, flex: 'none', borderRadius: 90, background: T.Y.mid, border: `5px solid ${WH}`, boxSizing: 'border-box', overflow: 'hidden', ...mid, ...vao(s, t0 + 0.12, 'nay') }}><Img src={staticFile('mascot_new/nguoc_nhin_closed.png')} style={{ height: av * 1.44, marginTop: av * 0.29 }} /></div>
          <div style={{ fontSize: lerp(62, 44, j), fontWeight: 900, color: INK, lineHeight: 1.14, whiteSpace: 'nowrap', ...vao(s, t0 + 0.2, 'no') }}>Hỗ Trợ Seller<br />Kiếm Tiền Quốc Tế</div>
          <div style={{ width: 352 * j, flex: 'none', height: 90, marginLeft: -22 * (1 - j), display: 'flex', alignItems: 'center' }}>{s >= tJ && <div style={{ flex: 'none', ...vao(s, tJ + 0.04, 'no') }}><Pill solid t="G" size={41} style={{ borderRadius: 24, padding: '16px 20px', transform: `scale(${pulse(s, W(19, 'nhóm') + 0.1, 0.07)})` }}>Tham gia nhóm</Pill></div>}</div>
        </div>
        <Gr s={s} t={tL} h={104}><Pill t="B" size={48}><Ico k="link" s={60} col={T.B.c} />Link nhóm ở <span style={{ color: T.B.c }}>bình luận</span></Pill></Gr>
        <Gr s={s} t={tQ} h={102}><div style={{ width: 920, display: 'flex', justifyContent: 'flex-end' }}><div style={{ background: T.B.c, borderRadius: '30px 30px 6px 30px', padding: '13px 30px', fontSize: 46, fontWeight: 900, color: '#FFF', whiteSpace: 'nowrap' }}>Bán Amazon nên dùng ví nào?</div></div></Gr>
        <Gr s={s} t={tR} h={146}><div style={{ width: 920, display: 'flex', alignItems: 'center', gap: 16 }}><div style={{ width: 96, height: 96, flex: 'none', borderRadius: 60, background: T.G.c, ...mid, transform: `scale(${pulse(s, W(20, 'hợp'), 0.22, 0.4)})` }}><Ico k="check" s={66} col="#FFF" /></div><div style={{ background: T.G.tint, border: `4px solid ${T.G.c}`, borderRadius: '30px 30px 30px 6px', padding: '8px 28px', color: INK, fontSize: 46, fontWeight: 900, lineHeight: 1.18, whiteSpace: 'nowrap' }}><div style={{ fontSize: 40, color: T.G.dk }}>Cao thủ trong nhóm</div>Để mình chỉ ví hợp với bạn</div></div></Gr>
      </div>
    </div>
  );
};

/* ================================================================== PHỤ ĐỀ */
const CAPY = GOC ? 1062 : 960, CAPH = GOC ? 160 : 136;
const GLUE = ['so tỷ giá', 'mười nghìn đô', 'về tay', 'phí sàn', 'phí rút', 'tỷ giá', 'gia dụng', 'phần trăm', 'tám nghìn rưỡi', 'tiền hàng', 'tiền ship', 'quảng cáo', 'hai tuần', 'một lần', 'một ít', 'trả hàng', 'người mới', 'ngân hàng Việt', 'thứ hai', 'thứ ba', 'nhìn thấy', 'trước khi', 'miễn phí', 'ba trăm đồng', 'hai triệu rưỡi', 'ngân hàng', 'bình luận', 'cao thủ', 'với bạn', 'như Payoneer', 'chọn ví nào'];
const capBreak = (t: string) => GLUE.reduce((a, g) => a.replace(new RegExp(g, 'gi'), (x) => x.replace(/ /g, '\u00a0')), t);
const Caption: React.FC<{ s: number; i: number; dx?: number }> = ({ s, i, dx = 0 }) => {
  // như AnimatedCaption (MascotExplainer.tsx) của tập 1-2: từ khoá màu cam, vệt bút dạ 26 % cao 34 % quét trái sang phải 0,3 s đúng lúc đọc tới từ
  const c = V.caps[i - 1], toks = c.text.split(' '), low = c.text.toLowerCase(), at = (g: string) => { const o: [number, number][] = []; let p = low.indexOf(g.toLowerCase()); while (p >= 0) { o.push([p, p + g.length]); p = low.indexOf(g.toLowerCase(), p + g.length); } return o; };
  const hl = c.hl.flatMap(at), gl = GLUE.concat(c.hl).flatMap(at), pos: number[] = []; toks.reduce((p, k) => { pos.push(p); return p + k.length + 1; }, 0);
  const y = i === 1 ? 0 : (1 - eo((s - c.start + 0.12) / 0.2)) * 12;
  const body = (halo: boolean) => {
    const out: React.ReactNode[] = []; let cur: React.ReactNode[] = [];
    toks.forEach((k, j) => {
      const a = pos[j], e = a + k.length, h = hl.some(([p, q]) => a < q && e > p), mk = h && !halo ? eo((s - c.words[j].start) / 0.3) : 0;
      cur.push(<span key={j} style={{ display: 'inline-block', marginRight: j < toks.length - 1 ? '0.27em' : 0, color: halo ? BG : h ? A : INK, backgroundImage: h && !halo ? 'linear-gradient(rgba(204,107,73,0.26), rgba(204,107,73,0.26))' : undefined, backgroundRepeat: 'no-repeat', backgroundPosition: '0 88%', backgroundSize: `${(mk * 100).toFixed(1)}% 34%`, borderRadius: 6 }}>{k}</span>);
      if (!gl.some(([p, q]) => p < e && q > e)) { out.push(<span key={`g${j}`} style={{ whiteSpace: 'nowrap', display: 'inline-block' }}>{cur}</span>); cur = []; }
    });
    return out;
  };
  const st: CS = { gridArea: '1/1', fontSize: F.cap, fontWeight: 900, lineHeight: 1.26, letterSpacing: -0.3, textWrap: 'balance' as any };
  return (
    <div style={{ ...abs(54 + dx, CAPY, 972, CAPH), ...mid, textAlign: 'center', zIndex: 90, transform: `translateY(${y.toFixed(1)}px)` }}>
      <div style={{ display: 'grid' }}><div style={{ ...st, color: BG, WebkitTextStroke: `20px ${BG}`, strokeLinejoin: 'round' } as CS}>{body(true)}</div><div style={st}>{body(false)}</div></div>
    </div>
  );
};

/* ================================================================== GHÉP */
const VIEW: Record<string, React.FC<{ s: number }>> = { hook: Hook, s2: S2, s3: S3, s45: S45, s6: S6, s7: S7, s8: S8, s9: S9, s12: S12, s13: S13, s15: S15, s17: S17, s18: S18, s19: S19, loop: ({ s }) => <Hook s={s} ending /> };
/** đổi cảnh: cảnh cũ rút đi, cảnh mới chỉ lộ ra ở phần vừa trống và mới có đúng phần tử đầu tiên (nở ra), không trượt nguyên khối đã đủ nội dung */
const Stage: React.FC<{ s: number; focus: number }> = ({ s, focus }) => {
  let i = 0; SC.forEach((x, j) => { if (s >= x.t) i = j; });
  const cur = SC[i], loop = cur.id === 'loop', k = i === 0 ? 1 : eio((s - cur.t) / (loop ? TR : 0.36)), Cur = VIEW[cur.id], Prev = i > 0 ? VIEW[SC[i - 1].id] : null, U = cur.dir === 'U', DY = cur.id === 's2' ? 790 : 640;
  const hx = cur.id === 's3' ? (1 - k) * 1080 : loop ? -k * 1080 : 0, showH = i >= 2 && !(loop && k >= 1), top = ['s3', 'loop', 's2'].includes(cur.id) ? 0 : 430;
  return (
    <>
      <AbsoluteFill style={{ zIndex: focus > 0.01 ? 60 : undefined }}>
        <AbsoluteFill style={k < 1 || (i > 1 && !loop) ? (loop ? { transform: `translateX(${((1 - k) * 1080).toFixed(1)}px)` } : { clipPath: U ? `inset(${(k < 1 ? 1056 - DY * k : 0).toFixed(1)}px 0 ${i > 1 ? 858 : 0}px 0)` : `inset(0 0 ${i > 1 ? 858 : 0}px ${(1080 * (1 - k)).toFixed(1)}px)` }) : undefined}><Cur s={s} /></AbsoluteFill>
        {k < 1 && Prev && <AbsoluteFill style={{ clipPath: `inset(${top}px 0 ${U ? 1920 - 1056 : 0}px 0)` }}><AbsoluteFill style={{ transform: U ? `translateY(${(-DY * k).toFixed(1)}px)` : `translateX(${(-1080 * k).toFixed(1)}px)` }}><Prev s={s} /></AbsoluteFill></AbsoluteFill>}
      </AbsoluteFill>
      {showH && <div style={{ position: 'absolute', inset: 0, transform: `translateX(${hx.toFixed(1)}px)`, filter: focus > 0.01 ? `blur(${(focus * 10).toFixed(2)}px)` : undefined, opacity: 1 - 0.22 * focus }}><Header s={s} /></div>}
    </>
  );
};
export const Tnt06V6: React.FC = () => {
  const s = useCurrentFrame() / 30 + (V.clip ? V.clip[0] : 0);
  let ci = 0; V.caps.forEach((c, j) => { if (s >= c.start - (j === 18 ? 0.3 : j === 17 ? 0.17 : 0.12)) ci = j + 1; });
  const focus = 0.3 * eio(P(s, M.focus - 0.12, 0.45)) * (1 - eio(P(s, sceneT('s17') - 0.02, 0.3)));
  const judging = s >= S(18) - 0.06 && s < M.out + 0.1, o: OW = judging ? judge(s) : owlState(s), d = s - M.hit, on = mouthOpen(s) && s < EN(20) + 0.1 && !(d > -0.2 && d < 0.5);
  const flying = EV.some((e) => s >= e.t0 && s < e.end + e.fall), shake = d >= 0 && d < 0.26 ? Math.exp(-d / 0.07) * Math.cos(d * 95) : 0, desk = s >= S(18) - 0.06 && s < M.out + 0.34;
  return (
    <AbsoluteFill style={{ backgroundColor: BG, ...paperBackground(s), fontFamily: TOK.font.family, color: INK, overflow: 'hidden' }}>
      {IN.voiceSrc && !V.clip && <Audio src={staticFile(IN.voiceSrc)} />}
      <AbsoluteFill style={{ transform: shake ? `translate(${(shake * 3).toFixed(1)}px,${(shake * 13).toFixed(1)}px) scale(1.012)` : undefined }}>
        {o.st.foot > 1100 && !(judging && !GOC && s > S(18) + 0.2) && <Shadow st={o.st} />}
        {GOC ? <Stage s={s} focus={focus} /> : <AbsoluteFill style={{ zIndex: focus > 0.01 ? 60 : undefined, clipPath: `inset(0 0 ${1920 - DAY}px 0)` }}><AbsoluteFill style={{ transformOrigin: `540px ${Y0}px`, transform: `translateY(${Y1 - Y0}px) scale(${K})` }}><Stage s={s} focus={focus} /></AbsoluteFill></AbsoluteFill>}
        <div style={{ position: 'absolute', inset: 0, zIndex: o.z || 40, clipPath: o.clip || !(GOC || (LIEN && judging)) ? `inset(0 0 ${1920 - (o.clip || DAY)}px 0)` : undefined }}><Owl st={o.st} pose={o.pose} open={on} nhay={!flying && blinkAt(s) && !(judging && s > M.block)} /></div>
        {desk && <div style={{ position: 'absolute', inset: 0, zIndex: 41, clipPath: GOC || LIEN ? undefined : `inset(0 0 ${1920 - DAY}px 0)` }}><Block s={s} /><Desk s={s} /></div>}
        {s < EN(20) + 0.24 && <Caption s={s} i={Math.max(1, ci)} />}
        {s >= M.loop0 && <div style={{ position: 'absolute', inset: 0, zIndex: 90, transform: `translateX(${((1 - eio((s - M.loop0) / TR)) * 1080).toFixed(1)}px)` }}><Caption s={0} i={1} /></div>}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
