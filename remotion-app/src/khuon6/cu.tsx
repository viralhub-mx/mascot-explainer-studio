// Cú của khuôn v6: đứng chờ (thở, chớp mắt), lên thẻ làm trò (đọc từ kho trò assets/kho/tro.json), cảnh gõ búa SIGNATURE.
// Mỗi khung đúng 1 PNG cú nguyên con, đổi dáng = cắt thẳng. Không tách bộ phận, không mờ chồng.
import React from 'react';
import { Img, staticFile } from 'remotion';
import { abs, AN_TOAN, Canh, cl, CUES, eio, eo, GOC, IN, lerp, LON, P, Tro, V } from './nen';
import { gatDi, remY, taut, TEAR, tearAng, tearDx, xuDi } from './diem';
import BS from '../../../config/bang_so.json';
import { conCach, khuyu, L, Nhun, nga, nhun, theoVat } from './luc';

/** các lần cú gõ vào ô link ở cảnh ghim_nhom: một cái đúng từ khoá, một cái nhắc lại, rồi cách đều để hình không đứng yên */
export const GO_LINK = [0, 0.42, 1.75, 3.1, 4.45, 5.8, 7.15, 8.5];
export const goLink = (s: number, bam: number) => GO_LINK.reduce((m, d) => { const x = (s - bam - d) / 0.2; return x > -0.5 && x < 1 ? Math.max(m, Math.sin((Math.PI * (x + 0.5)) / 1.5)) : m; }, 0);
type Pose = string;
/* bố cục: khối đề mục + thẻ thu K lần quanh trục giữa rồi kéo lên; cú, bàn búa đứng trọn trên vạch DAY (18 % đáy để trống) */
export const K = GOC ? 1 : LON?.thu ?? 0.9, Y0 = 285, Y1 = GOC ? 285 : LON?.tu_y ?? 269, DAY = GOC ? 1920 : 1574;
export const mapSt = <Q extends { cx: number; foot: number; H: number }>(q: Q): Q => ({ ...q, cx: 540 + (q.cx - 540) * K, foot: Y1 + (q.foot - Y0) * K, H: q.H * K });
export const GY = GOC ? 1836 : 1556, GH = GOC ? 565 : LON?.cu_cao ?? 446; // đường chân và chiều cao (chóp mũ tới chân) khi đứng ở dưới
type OS = { cx: number; foot: number; H: number; rot: number; sy: number; sx?: number; flip?: boolean };
type Cho = Omit<OS, 'sy'>;
/** đặt đúng điểm chạm của dáng p vào (tx,ty) khi cú nghiêng rot độ */
const place = (p: Pose, tx: number, ty: number, H: number, rot = 0, flip = false) => {
  const r = (rot * Math.PI) / 180, tip = V.cu[p].tip as [number, number], vx = (flip ? -1 : 1) * tip[0] * H, vy = -tip[1] * H;
  return { cx: tx - (vx * Math.cos(r) - vy * Math.sin(r)), foot: ty - (vx * Math.sin(r) + vy * Math.cos(r)), H, rot, flip };
};
const rotAbout = (x: number, y: number, px: number, py: number, deg: number) => { const r = (deg * Math.PI) / 180, dx = x - px, dy = y - py; return [px + dx * Math.cos(r) - dy * Math.sin(r), py + dx * Math.sin(r) + dy * Math.cos(r)] as [number, number]; };


/* ------------------------------------------------------------------ TRÒ: "dong" = cách cử động, còn lại (dáng, lối lên, cỡ, nhịp) là số trong kho trò.
   arc = bay vòng ngoài phụ đề · pop = thụt xuống rồi ló từ mép thẻ · climb = chạy ra mép rồi trèo lên · edgeR/edgeL = chạy khỏi khung, thò vào từ cạnh · top = trượt từ trên xuống */
type Mode = 'arc' | 'pop' | 'climb' | 'edgeR' | 'edgeL' | 'top';
type Q = Tro & { dang: Pose; dang2?: Pose; loi: Mode; ra?: Mode; vong?: number; tren?: boolean; truoc: number; toi: number; giu: number; ve: number; dong: string; H: number; x: number; y: number; flip?: boolean; the: Canh };
/** còn cách chỗ chạm bao xa (lùi lấy đà rồi lao tới, chạm đúng khung va) và người ngả ra sau; cảnh nghiêm túc thì chỉ đi chậm tới rồi dừng */
const cach = (s: number, q: Q, quang: number) => (q.the?.nghiem ? quang * (1 - eio(P(s, q.luc - 0.5, 0.5))) : conCach(s, q.luc, quang));
const ngua = (s: number, q: Q) => (q.the?.nghiem ? 0 : nga(s, q.luc));
const DONG: Record<string, (s: number, q: Q) => Cho> = {
  // 7 cử động gốc của khuôn v6
  xe: (s, q) => { const M = { rip: q.the.m.xe, grab: q.the.m.nam }, [x, y] = rotAbout(TEAR.gx, TEAR.gy, TEAR.px, TEAR.py, tearAng(s, M)); return place(q.dang, x + tearDx(s, M), y, q.H, 5.5 * taut(s, M) + 5 * P(s, M.rip - 0.02, 0.07), true); },
  go: (s, q) => { const f = q.flip ? -1 : 1, e = eo((s - q.luc - 0.12) / 0.14); return place(q.dang, q.x - f * (cach(s, q, 70) + 16 * e), q.y, q.H, 2.5 - f * 4 * ngua(s, q) - 2.5 * e, q.flip); },
  lay: (s, q) => { const j = s - q.luc - 0.02, x = q.x - 26 + cach(s, q, 34); return j < 0 ? place(q.dang, x, q.y, q.H, 4 * ngua(s, q) - 4 * (1 - cach(s, q, 1)), q.flip) : { ...place(q.dang, q.x - 26, q.y, q.H, 0, q.flip), cx: place(q.dang, q.x - 26, q.y, q.H, -4, q.flip).cx + 34 * eo(j / 0.1), rot: 5 * Math.exp(-j / 0.15) }; }, // với tay lấy, ổ khoá sập thì rụt lại một mạch
  bung: (s, q) => { const f = q.flip ? -1 : 1, e = eo((s - q.luc) / 0.12); return place(q.dang, q.x - f * (cach(s, q, 46) - 10 * e), q.y, q.H, 5 + 4 * ngua(s, q) - 9 * e, q.flip); },
  choc: (s, q) => { const f = q.flip ? -1 : 1, e = eo((s - q.luc - 0.12) / 0.14); return place(q.dang, q.x + f * (14 - cach(s, q, 60) - 14 * e), q.y + 6 * (1 - e), q.H, f * (3 - 5 * ngua(s, q) - 3 * e), q.flip); },
  hat: (s, q) => { const u = eo((s - q.luc) / 0.2); return place(q.dang, q.x + 8 * u, q.y + cach(s, q, 56) - 60 * u, q.H, 3 + 3 * ngua(s, q) - 8 * u, q.flip); }, // hạ tay xuống rồi hất lên
  dua: (s, q) => { const u = eo(P(s, q.luc, 0.16)), b = place(q.dang, q.x - 6 * u, q.y, q.H, 0, q.flip); return { ...b, foot: q.y + 148, rot: -2.5 * u + 0.5 * Math.sin((s - q.luc) * 3) }; },
  // cử động thêm trong kho
  keo: (s, q) => { const y = remY(s, q.the), n = P(s, q.luc - 0.34, 0.3); return place(q.dang, q.x, y, q.H, -3 * Math.sin(Math.PI * n), q.flip); }, // đu dây, dây xuống tới đâu cú xuống tới đó
  soi: (s, q) => { const D = (q.di || [[q.luc, q.x, q.y]]) as [number, number, number][]; let x = D[0][1], y = D[0][2]; for (const [t, a, b] of D.slice(1)) { const k = eio(P(s, t - 0.3, 0.34)); x = lerp(x, a, k); y = lerp(y, b, k); } return place(q.dang, x + 5 * Math.sin(s * 2.6), y, q.H, 1.2 * Math.sin(s * 2.1), q.flip); },
  dan: (s, q) => { const f = q.flip ? -1 : 1, k = cach(s, q, 1), e = eio(P(s, q.luc + 0.3, 0.16)); return place(q.dang, q.x - f * (30 * k + 46 * e), q.y - 60 * k, q.H, f * (2 - 4 * ngua(s, q) + 2 * Math.exp(-Math.max(0, s - q.luc) / 0.1) * (s < q.luc ? 0 : 1)), q.flip); }, // nhấc tay lên, ấn cả bàn tay xuống, giữ một nhịp rồi nhấc ra
  gat: (s, q) => { const u = q.the?.nghiem ? eio(P(s, q.luc - 0.4, 0.4)) : gatDi(s, q.luc); return place(q.dang, q.x + (q.dx || 0) * u, q.y + (q.dy ?? 40) * u, q.H, (q.flip ? 1 : -1) * 4 * (1 - cl(u)), q.flip); }, // kéo cần theo quãng dx, dy, tới nơi đúng khung va
  day: (s, q) => { const f = q.flip ? -1 : 1, d = s - q.luc; return place(q.dang, q.x - f * cach(s, q, 40) + (q.dx || 0) * (d < 0 ? 0 : xuDi(s, q.luc)), q.y, q.H, f * (5 * (1 - cach(s, q, 1)) * (1 - eo(d / 0.3)) - 4 * ngua(s, q)), q.flip); }, // tay chạm vật ở khung va rồi đẩy đi quãng dx
  ngoi: (s, q) => { const d = s - q.luc; return { cx: q.x, foot: q.y + V.cu[q.dang].tip[1] * q.H, H: q.H, rot: 2.4 * Math.sin(Math.max(0, d) * 5) * Math.exp(-Math.max(0, d) / 0.9), flip: q.flip }; }, // ngồi phịch xuống, đung đưa
  lac: (s, q) => { const d = s - q.luc; return place(q.dang, q.x, q.y, q.H, 5 * Math.sin(d * 7) * Math.exp(-Math.max(0, d) / 1.2), q.flip); },
};
export const DS_DONG = Object.keys(DONG);
/** nhún (đáp, khuỵu) chồng lên dáng đang có; chân làm gốc nên bàn chân không rời chỗ */
const chong = (st: OS, ...ds: Nhun[]): OS => ds.reduce((a, n) => ({ ...a, sx: (a.sx ?? 1) * n.sx, sy: a.sy * n.sy }), st);
/** trò rời đất (arc, climb): khuỵu lấy đà; về tới đất: nhún. Cảnh nghiêm túc thì không */
const matDat = (s: number): Nhun[] => EV.filter((e) => !e.the?.nghiem).flatMap((e) => [...(NHAY_LEN.includes(e.loi) ? [khuyu(s, e.luc + e.truoc)] : []), ...(NHAY_LEN.includes(e.ra || e.loi) ? [nhun(s, e.luc + e.giu + e.ve)] : [])]);
const EV = V.tro as Q[], NHAY_LEN: Mode[] = ['arc', 'climb'];
export type OW = { st: OS; pose: Pose; clip?: number; z?: number };
/* dáng ở dưới: mỗi câu 1 dáng, cắt thẳng ở ranh giới câu; chỗ đứng chỉ đổi khi sang mục mới */
const GD = V.dang.length ? V.dang : [{ t: -9, p: 'nguoc_nhin', x: 430 }];
/* chớp mắt: đổi sang PNG nguyên con cùng dáng, mắt nhắm, 3 khung; 1-2 lần mỗi câu, nhịp không đều, không sát lúc đổi dáng */
const NHAY: Record<string, string> = Object.fromEntries(Object.entries(V.cu).filter(([, z]) => z.nhay).map(([p, z]) => [p, z.nhay]));
const BLINK: number[] = GD.flatMap((g, i) => { const e = i + 1 < GD.length ? GD[i + 1].t : 99, a = Math.max(0, g.t) + 0.62 + ((i * 0.37) % 0.55); return NHAY[g.p] ? [a, a + 1.55 + ((i * 0.29) % 0.4)].filter((x) => x < e - 0.3) : []; });
export const blinkAt = (s: number) => BLINK.some((b) => s >= b - 0.001 && s < b + 0.099);
const gdAt = (s: number) => { let j = 0; GD.forEach((g, i) => { if (s >= g.t) j = i; }); return j; };
/** thở <= 0,7 %, nghiêng chậm <= 1,8 độ; chu kỳ chia hết độ dài video để khung cuối khớp khung đầu */
const breath = (s: number) => 1 + 0.006 * Math.sin((2 * Math.PI * s * 15) / V.nenLoop);
const lean = (s: number) => 1.8 * Math.sin((2 * Math.PI * s * 7) / V.nenLoop);
const settle = (s: number) => { const d = s - GD[gdAt(s)].t; return d >= 0 && d < 0.2 && s > 0.3 ? -0.014 * Math.exp(-d / 0.06) : 0; };
const dung = (s: number): OS => { const g = GD[gdAt(s)] as any; return { cx: g.x, foot: (g.chan ?? GY) - (g.bam ? 30 * goLink(s, g.bam) : 0), H: g.cao ?? GH, rot: lean(s), sy: breath(s) + settle(s), flip: g.flip }; };
const stand = (s: number): OS => chong(dung(s), ...matDat(s));
export const owlState = (s: number): OW => {
  const g = GD[gdAt(s)], base = stand(s);
  for (const e of EV) {
    const t0 = e.luc + e.truoc - 1e-4, tt = e.luc + e.toi - 1e-4, end = e.luc + e.giu, fall = e.ve;
    if (s < t0 || s >= end + fall) continue;
    const pUp = e.dang2 && s >= e.luc + 0.02 ? e.dang2 : e.dang, clip = e.loi === 'pop' ? (e.the?.lon ? BS.tran_khung.day_hinh - 8 : Y1 + (1039 - Y0) * K) : undefined, at = (x: number) => { const q = DONG[e.dong](x, e), [vx, vy] = theoVat(x, e.ten); return mapSt({ ...q, cx: q.cx + vx, foot: q.foot + vy }); }, yen = !!e.the?.nghiem, z = e.tren ? 75 : undefined;
    if (s >= tt && s < end) return { pose: pUp, st: chong({ ...at(s), sy: 1 }, ...(e.dap && !yen ? [nhun(s, tt)] : [])), clip, z };
    const inn = s < tt, m = inn ? e.loi : e.ra || e.loi, u = inn ? (s - t0) / (tt - t0) : 1 - (s - end) / fall; // u: 0 = dưới đất, 1 = chỗ làm trò
    const a = at(inn ? tt : end - 0.001), b = dung(inn ? t0 : end + fall), fl = a.flip;
    if (m === 'arc') { const k = inn ? eio(u * 1.07) : yen ? eio(u) : 1 - Math.pow(1 - u, 2), dir = fl ? -1 : 1; return { pose: pUp, st: chong({ cx: lerp(b.cx, a.cx, k) + (e.vong || 0) * Math.sin(Math.PI * k), foot: lerp(GY, a.foot, k), H: lerp(b.H, a.H, k), rot: lerp(b.rot, a.rot, k) + dir * 4 * Math.sin(Math.PI * k), sy: 1 + 0.02 * Math.sin(Math.PI * k), flip: fl }, ...(inn && !yen ? [khuyu(s, t0)] : [])) }; }
    if (m === 'climb') { // chạy sát đất ra mép phải rồi trèo lên 2 nhịp; về thì tuột xuống một mạch
      if (u < 0.4) { const k = eio(u / 0.4); return { pose: g.p, st: { ...b, cx: lerp(b.cx, 1090, k), H: lerp(b.H, a.H * 1.25, k), rot: 7 * Math.sin(Math.PI * k), sy: 1 } }; }
      const v = (u - 0.4) / 0.6, k = inn ? (v < 0.5 ? 0.5 * eio(2 * v) : 0.5 + 0.5 * eio(2 * v - 1)) : 1 - Math.pow(1 - v, 2);
      return { pose: pUp, st: { cx: lerp(1090, a.cx, eio((v - 0.62) / 0.38)), foot: lerp(GY, a.foot, k), H: lerp(a.H * 1.25, a.H, k), rot: lerp(0, a.rot, k) + (inn ? 5 * Math.sin(2 * Math.PI * v) : 0), sy: 1, flip: true } };
    }
    const cat = inn || yen ? 0.44 : 1 - Math.min(0.75, L.ra_giay / fall); // rời thẻ trong 0,25 giây, chậm rồi nhanh dần
    if (u < cat) { const k = Math.pow(u / cat, inn ? 1.7 : 1.5); // rời khung ở dưới (thụt xuống, hoặc chạy ra cạnh)
      if (m === 'pop') return { pose: g.p, st: { ...b, foot: GY + 680 * k } };
      return { pose: g.p, st: { ...b, cx: lerp(b.cx, m === 'edgeL' ? -330 : 1420, k), rot: (m === 'edgeL' ? -7 : 7) * Math.sin(Math.PI * Math.min(1, k * 1.4)) } }; }
    const v = (u - cat) / (1 - cat), k = inn ? eo(v) : 1 - Math.pow(1 - v, 2);
    if (m === 'pop') return { pose: pUp, clip, z, st: { ...a, foot: a.foot + 560 * (1 - k), sy: 1 } };
    if (m === 'top') return { pose: pUp, z, st: { ...a, foot: lerp(-40, a.foot, inn ? Math.pow(v, 1.6) : k), rot: a.rot + 4 * (1 - v), sy: 1 } };
    return { pose: pUp, z, st: { ...a, cx: lerp(m === 'edgeL' ? -230 : 1310, a.cx, k), rot: a.rot + (m === 'edgeL' ? 8 : -8) * (1 - k), sy: 1 } };
  }
  return { pose: g.p, st: base };
};
/* bàn búa: 'chan' = bàn thấp có chân, đứng trọn trên vạch đáy · 'lien' = khối gỗ dày liền đáy như v6, mọi thứ có diễn vẫn nằm trên vạch */
const LIEN = !GOC && (V.bua?.ban || 'lien') === 'lien';
const M = V.bua ? { hit: V.bua.go, out: V.bua.ra, block: V.bua.dat } : { hit: 1e9, out: 1e9, block: 1e9 };
const S0 = V.bua ? V.bua.s : 1e9;
const JH = LIEN ? 505 : GH, JY = LIEN ? 1621 : GY; // cú sau bàn: chiều cao, chân (bàn liền đáy che chân nên cú to hơn, gần cỡ v6)
const FR = 1 / 30, JX = 430, HIT = { x: JX + 0.492 * JH, y: JY - 0.281 * JH };
const DESK = HIT.y + 6, BK = JH / 565, BW = 250 * BK, BH = 66 * BK; // mép sau mặt bàn, bề ngang và bề cao đế gỗ
export const judge = (s: number): { st: OS; pose: Pose } => {
  const d = s - M.hit, g = LIEN ? eio((s - S0 + 0.06) / 0.4) * (1 - eio((s - M.out - 0.02) / 0.08)) : 1, b = { cx: JX, foot: lerp(GY, JY, g), H: lerp(GH, JH, g) };
  const o = (pose: Pose, rot: number, sy = 1, dy = 0) => ({ pose, st: { ...b, foot: b.foot + dy, rot, sy } });
  const t = M.block, r0 = t + 0.24, r1 = V.bua.lay, r2 = V.bua.nang, r3 = V.bua.gio;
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
export const mouthOpen = (s: number) => { const c = CUES.find((x) => s >= x.start && s < x.end); return !!c && ['C', 'D', 'E', 'F', 'H'].includes(c.value); };
const NOBEAK = ['bua_xuong', 'bua_ha', 'bua_go'];
export const Owl: React.FC<{ st: OS; pose: Pose; open: boolean; dx?: number; nhay?: boolean }> = ({ st, pose, open, dx = 0, nhay }) => {
  const z = V.cu[pose], k = st.H / z.fig;
  return (
    <div style={{ position: 'absolute', left: st.cx - z.fx * k + dx, top: st.foot - z.fy * k, width: z.w * k, height: z.h * k, transformOrigin: `${(z.fx * k).toFixed(2)}px ${(z.fy * k).toFixed(2)}px`, transform: `rotate(${st.rot.toFixed(3)}deg) scale(${st.flip ? -(st.sx ?? 1) : st.sx ?? 1},${st.sy.toFixed(5)})`, filter: 'drop-shadow(0 12px 20px rgba(31,31,31,0.14))', zIndex: 40 }}>
      <Img src={staticFile(`${nhay && NHAY[pose] ? NHAY[pose] : z.src}_${open && !NOBEAK.includes(pose) ? 'open' : 'closed'}.png`)} style={{ width: '100%', height: '100%' }} />
    </div>
  );
};
/** bục gỗ cho cú đứng cao hơn ở cảnh mời (dáng tay với thấp, config/bang_so.json: tran_khung.ghim_dang) */
export const Buc: React.FC<{ s: number }> = ({ s }) => {
  const g = GD[gdAt(s)] as any;
  return g.chan ? <div style={{ ...abs(g.x - 190, g.chan - 16, 380, DAY - g.chan + 16), background: 'linear-gradient(180deg,#B0713F 0%,#8F5630 60%,#6E4022 100%)', border: '5px solid #3A2012', borderRadius: '18px 18px 0 0', boxSizing: 'border-box' }}><div style={{ ...abs(-14, -5, 398, 26), background: '#C98A54', border: '5px solid #3A2012', borderRadius: 12, boxSizing: 'border-box' }} /></div> : null;
};
export const Shadow: React.FC<{ st: OS; dx?: number }> = ({ st, dx = 0 }) => { const h = cl((GY - st.foot) / 700); return <div style={{ ...abs(st.cx + dx - 170, GY - 34, 340, 40), borderRadius: '50%', background: 'rgba(70,45,20,0.20)', filter: 'blur(9px)', transform: `scale(${((1 - 0.55 * h) * (st.H > 600 ? st.H / GH : 1)).toFixed(3)}${AN_TOAN ? `,${(1 - 0.55 * h).toFixed(3)}` : ''})`, opacity: 1 - 0.75 * h }} />; };

/** bàn gỗ thấp: mặt bàn + mặt trước; đế gỗ nằm trên mặt bàn, hiện từ sau bàn rồi được cú đặt xuống */
const BAN = GOC ? 420 : LIEN ? 540 : 150;
const deskY = (s: number) => (1 - eo(P(s, S0 - 0.06, 0.4))) * BAN + BAN * eio(P(s, M.out - 0.02, 0.34));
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
/** cảnh búa đang diễn? (cú do judge() cầm, bàn hiện) */
export const dangBua = (s: number) => s >= S0 - 0.06 && s < M.out + 0.1;
export const coBan = (s: number) => s >= S0 - 0.06 && s < M.out + 0.34;
export const BUA = M, BUA_S = S0, BAN_LIEN = LIEN;
export const dangBay = (s: number) => EV.some((e) => s >= e.luc + e.truoc && s < e.luc + e.giu + e.ve);
export const CanhBan: React.FC<{ s: number }> = ({ s }) => <div style={{ position: 'absolute', inset: 0, zIndex: 41, clipPath: GOC || LIEN ? undefined : `inset(0 0 ${1920 - DAY}px 0)` }}><Block s={s} /><Desk s={s} /></div>;
