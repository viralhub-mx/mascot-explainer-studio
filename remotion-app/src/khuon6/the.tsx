// 13 kiểu thẻ gốc của khuôn v6, nhận chữ / ảnh / logo / mốc từ file cảnh (episodes/<id>/canh.json qua scripts/khuon6.py).
// Toạ độ trong thẻ giữ như v6 (khung 1080×1920 gốc); việc thu và kéo lên khỏi vùng đáy làm ở Khuon6.tsx.
import React from 'react';
import { Img, staticFile } from 'remotion';
import { A, abs, bo, boT, Canh, card, cl, coChu, Coin, CS, eio, eo, F, Gr, hang, Ico, INK, lerp, Logo, LogoHinh, mid, nhipAnh, Nhan, P, Photo, Pill, pulse, ring, rise, SH, Spark, SUB, T, Tone, V, vao, vuaCo, WH } from './nen';
import { lun, lunVa, vaCua } from './luc';
import { BOARD_X, CARD14, KNOCK_Y, taut, TEAR, tearAng, tearDx } from './diem';

type Pt = [number, number];
export type KP = { s: number; c: Canh };
export const mixHex = (a: string, b: string, k: number) => { const h = (x: string) => [1, 3, 5].map((i) => parseInt(x.slice(i, i + 2), 16)); const p = h(a), q = h(b); return `rgb(${p.map((v, i) => Math.round(lerp(v, q[i], k))).join(',')})`; };
/* ================================================================== MỞ ĐẦU: FX-01 xé giấy */
const TX: Pt[] = (() => { const c: Pt[] = [[214, 1045], [300, 968], [420, 902], [560, 838], [720, 786], [880, 744], [1040, 712]]; const o: Pt[] = []; for (let i = 0; i < c.length - 1; i++) for (let j = 0; j < 9; j++) { const u = j / 9, z = i * 9 + j; const wob = (Math.sin(z * 2.4) * 9 + Math.sin(z * 5.1) * 6) * (z ? 1 : 0); o.push([lerp(c[i][0], c[i + 1][0], u) + wob * 0.35, lerp(c[i][1], c[i + 1][1], u) + wob]); } o.push([1040, 712]); return o; })();
const line = (p: Pt[]) => p.map(([x, y]) => `${x.toFixed(1)}px ${y.toFixed(1)}px`).join(',');
const Sheet: React.FC<{ ph: number; s: number; c: Canh }> = ({ ph, s, c }) => (
  <div style={{ ...abs(48, 285, 984, 760), background: WH, borderRadius: 26, overflow: 'hidden' }}>
    <div style={{ ...abs(0, 0, 984, 380), background: `linear-gradient(170deg,#FFFCF6,${T.Y.tint})` }} />
    <div style={{ ...abs(0, 26, 984, 124), ...mid, gap: 26 }}><div style={{ fontSize: 76, fontWeight: 900, color: INK }}>{c.truoc}</div><div style={{ transform: `scale(${pulse(s, c.m.logo, 0.1)})` }}><Logo src={c.logo} w={390} h={122} /></div><Pill solid t="Y" size={38}>{c.tem}</Pill></div>
    <div style={{ ...abs(38, 154, 920, 200), display: 'flex', gap: 22, transformOrigin: '30% 50%', transform: `scale(${pulse(s, c.m.so, 0.05)})` }}>
      <div style={{ fontSize: vuaCo(180, c.so, 640, 90), fontWeight: 900, color: INK, letterSpacing: -7, lineHeight: 1 }}>{c.so}</div>
      <div style={{ fontSize: 100, fontWeight: 900, color: T.G.c, lineHeight: 1.1 }}>{c.donVi}</div>
    </div>
    <div style={{ ...abs(0, 372, 984, 388), overflow: 'hidden', borderTop: `8px solid ${T.Y.c}` }}><Img src={staticFile(c.anh)} style={{ position: 'absolute', left: -60, top: -170, width: 1120, filter: 'brightness(1.14) contrast(0.9)', transform: `translate(${(-26 * ph).toFixed(2)}px,${(-8 * ph).toFixed(2)}px) scale(${((1.05 + 0.02 * ph) * nhipAnh(s)).toFixed(4)})` }} /></div>
  </div>
);
export const XeGiay: React.FC<KP & { ending?: boolean }> = ({ s, c, ending }) => {
  const M = { rip: c.m.xe, grab: c.m.nam, end: V.nenLoop };
  const ph = ending ? s - M.end : s, tv = ending ? -9 : s;
  const sway = 0.7 * Math.sin((ph + 0.35) * 2.6) * (1 - P(tv, M.grab - 0.3, 0.3));
  const tug = ending ? 0 : ring(s - M.grab, 0.07, 30) * 0.5 + 0.7 * taut(s, M) * (s < M.rip ? 1 : 0) + (vaCua(c, M.rip) || c.nghiem ? 0 : ring(s - M.rip, 0.1, 26) * 0.9);
  const ang = ending ? 0 : tearAng(s, M), off = M.rip + 0.12;
  const fall = tv > off ? tv - off : 0;
  const torn = tv >= M.grab, gone = tv >= M.rip - 0.02;
  const reach = gone ? lerp(0.86, 1, P(tv, M.rip - 0.02, 0.08)) : 0.52 * eo(P(tv, M.grab, 0.2)) + 0.34 * Math.pow(P(tv, M.grab + 0.16, M.rip - M.grab - 0.2), 1.4); // vết rách nứt dần từ mép phải, tới chữ hụt thì đứt hẳn
  const tipX = lerp(1040, 214, reach);
  const edge = TX.slice(Math.floor((1 - reach) * (TX.length - 1)));
  const [dx, dy] = [(ending ? 0 : tearDx(s, M)) + 60 * fall, 4200 * fall * fall + 520 * fall];
  return (
    <div style={{ position: 'absolute', inset: 0, transformOrigin: '540px 285px', transform: `rotate(${(sway + tug).toFixed(3)}deg)` }}>
      {torn && !gone && <Sheet ph={ph} s={tv} c={c} />}
      {torn && <div style={{ ...abs(48, 285, 984, 760), clipPath: gone ? undefined : `inset(0 0 0 ${(tipX - 48).toFixed(1)}px)`, background: `linear-gradient(160deg,${T.A.c},#B4573A)`, borderRadius: 26, boxShadow: SH }}>
        {gone && <div style={{ position: 'absolute', right: 44, bottom: 24, textAlign: 'right', color: '#FFF', fontWeight: 900, lineHeight: 1.02 }}>
          <div style={{ fontSize: 88 }}>{c.sau[0]}</div><div style={{ fontSize: 150, letterSpacing: -4, transformOrigin: '100% 100%', transform: `scale(${lerp(0.8, 1, bo(P(s, M.rip + 0.06, 0.4)))})` }}>{c.sau[1]}</div>
        </div>}
      </div>}
      <div style={{ position: 'absolute', inset: 0, filter: 'drop-shadow(0 16px 26px rgba(70,45,20,0.24))' }}>
        <div style={{ position: 'absolute', inset: 0, clipPath: torn ? `polygon(0px 0px,1080px 0px,1080px 700px,${line([...TX].reverse())},0px 1060px)` : undefined }}><Sheet ph={ph} s={tv} c={c} /></div>
      </div>
      {torn && <svg style={{ ...abs(0, 0, 1080, 1920) }}><polyline points={edge.map((p) => p.join(',')).join(' ')} fill="none" stroke="#FFFFFF" strokeWidth={13} strokeLinejoin="round" /></svg>}
      {torn && dy < 1500 && <div style={{ position: 'absolute', inset: 0, transformOrigin: `${TEAR.px}px ${TEAR.py}px`, transform: `translate(${dx.toFixed(1)}px,${dy.toFixed(1)}px) rotate(${(ang + 16 * fall).toFixed(2)}deg)`, opacity: 1 - cl((dy - 330) / 330), filter: gone ? 'drop-shadow(0 18px 22px rgba(70,45,20,0.32))' : undefined, zIndex: 30 }}>
        <div style={{ position: 'absolute', inset: 0, clipPath: `polygon(${line(TX)},1080px 1060px)` }}><Sheet ph={ph} s={tv} c={c} /></div>
        <svg style={{ ...abs(0, 0, 1080, 1920) }}><polyline points={edge.map((p) => p.join(',')).join(' ')} fill="none" stroke="#FFFFFF" strokeWidth={15} strokeLinejoin="round" /></svg>
      </div>}
      {torn && [...Array(9)].map((_, i) => { const d = s - M.rip - 0.02, a = -2.6 + i * 0.27; return d > 0 && d < 0.6 ? <div key={i} style={{ ...abs(620 + i * 42 + Math.cos(a) * 260 * d, 850 - i * 14 + Math.sin(a) * 300 * d + 900 * d * d, 16, 12), background: i % 2 ? '#FFF' : T.Y.mid, transform: `rotate(${i * 50 + d * 600}deg)`, opacity: 1 - d / 0.6 }} /> : null; })}
    </div>
  );
};
/* 3 chỗ hụt: thẻ tiền có 6 đồng; mỗi từ khoá 1 đồng rơi vào ô vừa nở. Dùng ở câu 2 và nhắc lại ở câu 18 */
export const BaO: React.FC<KP> = ({ s, c }) => {
  const t0 = c.m.t0, ts = c.m.o as number[], y0 = c.muc ? 445 : 285, y1 = 1045, tt = c.m.tieuDe, THREE = c.o as { hinh: string; chu: string; mau: Tone }[];
  const title = c.pill ? <Pill size={84} t="A"><span style={{ whiteSpace: 'pre' }}><Nhan s={c.tieuDe} /></span></Pill> : <div style={{ fontSize: vuaCo(86, c.tieuDe, 760, 60), fontWeight: 900, color: INK, whiteSpace: 'nowrap' }}><Nhan s={c.tieuDe} /></div>;
  const H = y1 - y0, k = eio(P(s, ts[0] - 0.12, 0.44)), bh = lerp(H, 190, k), R = hang(s, ts.map((t) => t - 0.06), 48, 984, 18), cy = y0 + bh + 20, ch = Math.max(0, y1 - cy);
  const cs = lerp(130, 84, k), cx0 = (i: number) => lerp(150 + i * 156, 546 + i * 86, Math.sqrt(k)), yb = lerp(y0 + H * 0.66, y0 + 95, k);
  return (
    <>
      <div style={{ ...abs(48, y0, 984, bh), ...card('Y', 6), transform: `scale(${lerp(0.9, 1, boT(s, t0 + 0.06, 0.4, 1.2)).toFixed(4)})` }} />
      <div style={{ ...abs(lerp(48, 62, k), y0, lerp(984, 440, k), lerp(H * 0.62, 190, k)), ...mid }}>{s >= tt && <div style={vao(s, tt, 'no')}><div style={{ transform: `scale(${lerp(1, 0.6, k).toFixed(4)})` }}>{title}</div></div>}</div>
      {R.map((r, i) => r.q > 0.01 && (
        <div key={i} style={{ ...abs(r.x, cy, r.w, ch), ...card(THREE[i].mau, 6), overflow: 'hidden', opacity: cl(r.q * 5) }}>
          <div style={{ position: 'absolute', left: '50%', top: '50%', width: 300, marginLeft: -156, height: 330, marginTop: -171, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 26, transform: `scale(${lerp(0.7, 1, boT(s, ts[i], 0.42, 1.8)).toFixed(4)})` }}>
            <div style={{ width: 186, height: 186, borderRadius: 50, background: T[THREE[i].mau].c, ...mid, boxShadow: '0 10px 20px rgba(70,45,20,0.18)', transform: `scale(${pulse(s, ts[i] + 0.42, 0.1, 0.3)})` }}><Ico k={THREE[i].hinh} s={132} col={THREE[i].mau === 'Y' ? INK : '#FFF'} /></div>
            <div style={{ fontSize: vuaCo(60, THREE[i].chu, 280, 34), fontWeight: 900, color: INK, whiteSpace: 'nowrap' }}>{THREE[i].chu}</div>
          </div>
        </div>
      ))}
      {[0, 1, 2, 3, 4, 5].map((i) => {
        const j = 5 - i, go = j < 3 ? P(s, ts[j] + 0.04, 0.42) : 0, a = vao(s, t0 + 0.14 + i * 0.04, 'nay');
        const r = R[Math.min(j, 2)], tx = r ? r.x + r.w / 2 : 0, x = lerp(cx0(i), tx, eio(go)), y = lerp(yb, cy + ch * 0.36, go * go);
        return (
          <React.Fragment key={i}>
            {go > 0 && <div style={{ ...abs(cx0(i) - cs / 2, yb - cs / 2, cs, cs), borderRadius: 99, border: `5px dashed ${A}`, boxSizing: 'border-box', background: T.A.tint }} />}
            {go < 1 && <div style={{ ...abs(x - cs / 2, y - cs / 2, cs, cs), zIndex: 6, opacity: go > 0.8 ? 1 - (go - 0.8) / 0.2 : a.opacity, transform: a.transform }}><Coin s={cs} ky={c.ky} style={{ transform: `rotate(${(go * 200).toFixed(0)}deg)` }} /></div>}
          </React.Fragment>
        );
      })}
    </>
  );
};
/** ảnh thật + ô hãng + thanh tiền bị cắt một mẩu */
export const AnhThe: React.FC<KP> = ({ s, c }) => {
  const t0 = c.t, tA = c.m.logo, k = eio(P(s, tA - 0.1, 0.46)), tB = tA + 0.22, h = eio(P(s, tB, 0.4)), cut = eio(P(s, c.m.cat + 0.06, 0.36)), go = eio(P(s, c.m.tra - 0.05, 0.4));
  const ph = lerp(600, 312, h);
  return (
    <>
      <div style={{ position: 'absolute', inset: 0, transformOrigin: '540px 745px', transform: `scale(${lerp(0.88, 1, boT(s, t0 + 0.04, 0.42, 1.2)).toFixed(4)})` }}><Photo n={c.anh} s={s} t0={t0} t1={c.het} style={abs(48, 445, lerp(984, 484, k), ph)} pos={c.pos} z={[1.02, 1.08]} /></div>
      <div style={{ ...abs(78, 474), transformOrigin: '0 0', ...vao(s, c.m.nhan, 'no') }}><Pill solid size={50}>{c.nhan}</Pill></div>
      {s >= tA - 0.1 && <div style={{ ...abs(lerp(1032, 548, k), 445, lerp(0, 484, k), ph), ...card('N'), overflow: 'hidden' }}><div style={{ position: 'absolute', left: '50%', marginLeft: -205, top: 0, bottom: 0, width: 400, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 22 }}>
        <div style={vao(s, tA, 'nay')}><LogoHinh o={c} w={390} h={150} t="Y" /></div><div style={{ fontSize: 46, fontWeight: 900, color: INK, whiteSpace: 'nowrap', ...vao(s, tA + 0.14, 'no') }}>{c.phu}</div></div></div>}
      {s >= tB && <div style={{ ...abs(48, 1045 - 268 * h, 984, 268), ...card('Y'), opacity: cl(h * 4), overflow: 'hidden' }}>
        <div style={{ ...abs(34, 18), fontSize: 46, fontWeight: 900, color: INK }}>{c.thanh[0]}</div>
        <div style={{ ...abs(30, 92, 700, 144), borderRadius: 22, background: go > 0.02 ? mixHex(T.Y.c, T.G.c, go) : T.Y.c, ...mid, fontSize: 54, fontWeight: 900, color: '#FFF' }}><span style={{ position: 'absolute', opacity: 1 - cl(go * 2), color: INK }}>{c.thanh[1]}</span><span style={{ opacity: cl(go * 2 - 1) }}>{c.thanh[2]}</span></div>
        <div style={{ ...abs(730 + 22 * cut, 92 - 14 * cut, 204, 144), borderRadius: 22, background: mixHex(T.Y.c, A, cut), ...mid, fontSize: 54, fontWeight: 900, color: '#FFF', transform: `rotate(${4 * cut}deg)` }}><span style={{ opacity: cut }}>{c.thanh[3]}</span></div>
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
/** "10.000" / "8.500" -> từng cột số, canh phải; dấu chấm đứng trước 3 cột cuối */
const cot = (a: string, b: string) => { const p = a.replace(/\./g, ''), q = b.replace(/\./g, ''), n = Math.max(p.length, q.length); return Array.from({ length: n }, (_, i) => [p.padStart(n)[i], q.padStart(n)[i]]); };
export const BangLat: React.FC<KP> = ({ s, c }) => {
  const t0 = c.t, tA = c.m.logo, t15 = c.m.so, t5 = c.m.mo, REEL = cot(c.tu, c.den), cham = REEL.length > 3 ? REEL.length - 3 : -1;
  const a = eio(P(s, tA - 0.1, 0.45)), b = eio(P(s, t5, 0.55)), ks = s - c.m.go, va = vaCua(c, c.m.go), hit = va || c.nghiem ? 0 : ring(ks, 0.13, 26), [lx, ly] = lunVa(s, va);
  const pw = lerp(lerp(984, 484, a), 352, b), bx = lerp(lerp(1062, 552, a), BOARD_X, b), bw = 1032 - lerp(552, BOARD_X, b);
  return (
    <>
      <Photo fl={c.fl} n={c.anh} s={s} t0={t0} t1={c.het} style={abs(48, 445, pw, 600)} pos={c.pos} />
      <div style={{ ...abs(78, 474), opacity: 1 - cl(b * 3) }}><div style={rise(s, c.m.nhan)}><Pill solid t="B" size={46}>{c.nhan}</Pill></div></div>
      {s >= tA - 0.1 && (
        <div style={{ ...abs(bx, 445, bw, 600), ...card(b > 0.22 ? (ks > 0.3 ? 'G' : 'Y') : 'A', 6), overflow: 'hidden', transformOrigin: '0% 60%', transform: `translate(${(hit * 13 + lx).toFixed(2)}px,${ly.toFixed(2)}px) rotate(${(hit * 1).toFixed(3)}deg)` }}>
          {b < 0.25 && <div style={{ ...abs(0, 0, 468, 588), opacity: 1 - cl(b * 4.5), display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center' }}>
            <Gr s={s} t={tA} h={138} k="nay"><LogoHinh o={c} w={350} h={120} t="Y" /></Gr>
            <Gr s={s} t={c.m.truoc} h={78}><div style={{ fontSize: 60, fontWeight: 900, color: INK }}>{c.pct[0]}</div></Gr>
            <Gr s={s} t={t15} h={204} k="so"><div style={{ fontSize: 196, fontWeight: 900, color: A, lineHeight: 1, letterSpacing: -6 }}>{c.pct[1]}</div></Gr>
            <Gr s={s} t={c.m.sau - 0.06} h={72}><div style={{ fontSize: 50, fontWeight: 900, color: INK }}>{c.pct[2]}</div></Gr>
            <Gr s={s} t={c.m.nguon} h={54}><div style={{ fontSize: 33, fontWeight: 800, color: SUB }}>{c.nguon}</div></Gr>
          </div>}
          {b > 0.2 && <div style={{ ...abs(0, lerp(58, 0, eo(P(s, c.m.go + 0.02, 0.25))), bw - 12, 588), opacity: cl((b - 0.2) * 5) }}>
            <div style={{ position: 'absolute', left: 0, right: 0, top: 34, ...mid, gap: 18 }}><Pill solid t="Y" size={36}>VÍ DỤ</Pill><span style={{ fontSize: 54, fontWeight: 900, color: ks > 0.2 ? T.G.dk : INK }}>{ks > 0.2 ? c.nhanSo[1] : c.nhanSo[0]}</span></div>
            <div style={{ position: 'absolute', left: 0, right: 0, top: 138, display: 'flex', justifyContent: 'center', gap: 7 }}>
              {REEL.map((r, i) => <React.Fragment key={i}>{i === cham && <div style={{ width: 20, height: TH, position: 'relative' }}><div style={{ ...abs(0, 138, 20, 20), borderRadius: 7, background: INK }} /></div>}<Flap a={r[0]} b={r[1]} p={cl((ks - 0.03 - i * 0.08) / 0.24)} /></React.Fragment>)}
            </div>
            <div style={{ position: 'absolute', left: 0, right: 0, top: 336, textAlign: 'center', fontSize: 68, fontWeight: 900, color: INK, lineHeight: 1 }}>{c.donVi}</div>
            {ks >= 0.1 && <div style={{ position: 'absolute', left: 0, right: 0, top: 448, ...mid, ...rise(s, c.m.go + 0.1, -26) }}><Pill t="A" size={44}><span style={{ color: A }}>{c.tru[0]}</span> {c.tru[1]}</Pill></div>}
          </div>}
        </div>
      )}
      <Spark s={s} t={c.m.go} x={BOARD_X + 4} y={KNOCK_Y} dirs={[120, 150, 210, 240]} />
    </>
  );
};
/** máy in hoá đơn: in ra từng dòng theo lời */
export const HoaDon: React.FC<KP> = ({ s, c }) => {
  const step = (t: number, h: number) => { const k = cl((s - t) / 0.36); return h * (Math.floor(k * 6) + eo((k * 6) % 1)) / 6; };
  const tD = c.m.dong as number[], tC = tD[tD.length - 1], dh = tD.length > 3 ? 384 / tD.length : 128, dk = dh / 128; // 4, 5 dòng: thu dòng lại cho vừa tờ giấy
  const yTop = 950 - step(c.m.mo, 88) - tD.reduce((q, t, i) => q + step(t, i === tD.length - 1 ? dh + 16 : dh), 0);
  const act = [c.m.mo, ...tD].some((t) => s > t && s < t + 0.36), jit = act ? Math.sin(s * 170) * 1.6 : 0;
  const wav = ring(s - tC - 0.36, 0.14, 18) * 0.5;
  return (
    <>
      <Photo n={c.anh} s={s} t0={c.t} t1={c.het} style={abs(48, 445, 984, 600)} pos={c.pos} pan={[-16, 0]} />
      <div style={{ ...abs(424, 441, 592, 506), overflow: 'hidden' }}>
        <div style={{ ...abs(28, yTop - 441, 552, 520), background: WH, boxShadow: '0 10px 26px rgba(70,45,20,0.18)', transformOrigin: '50% 100%', transform: `rotate(${wav.toFixed(2)}deg)`, clipPath: `polygon(0 100%,100% 100%,${Array.from({ length: 27 }, (_, i) => `${(100 - (i * 100) / 26).toFixed(2)}% ${i % 2 ? '0%' : '3%'}`).join(',')})` }}>
          <div style={{ ...abs(0, 22, 552, 74), ...mid, fontSize: 48, fontWeight: 900, color: A }}>{c.dauDe}</div>
          {(c.dong as { hinh: string; chu: string; mau: Tone }[]).map(({ hinh: ic, chu: tx, mau: t }, i) => (
            <div key={i} style={{ ...abs(22, 100 + i * dh, 508, dh - 10), borderRadius: 22, background: T[t].tint, border: `3px solid ${T[t].mid}`, boxSizing: 'border-box', display: 'flex', alignItems: 'center', gap: 26, paddingLeft: 26 }}>
              <div style={{ width: 88 * dk, height: 88 * dk, borderRadius: 24 * dk, background: T[t].c, ...mid }}><Ico k={ic} s={62 * dk} col={T[t].on} /></div><span style={{ fontSize: vuaCo(Math.max(42, 58 * dk), tx, 370, 38), fontWeight: 900, color: INK, whiteSpace: 'nowrap' }}>{tx}</span>
            </div>
          ))}
        </div>
      </div>
      <div style={{ ...abs(416, 940 + jit, 600, 92), borderRadius: 26, background: 'linear-gradient(180deg,#FFFDF9,#E4DACA)', border: '5px solid #B9AB94', boxSizing: 'border-box', boxShadow: '0 14px 28px rgba(40,30,20,0.32)' }}>
        <div style={{ ...abs(16, 5, 562, 12), borderRadius: 8, background: '#5B4F40' }} />
        <div style={{ ...abs(0, 18, 590, 62), ...mid, fontSize: 44, fontWeight: 900, color: INK }}>{c.may}</div>
        <div style={{ position: 'absolute', right: 30, top: 38, width: 20, height: 20, borderRadius: 20, background: act ? T.G.c : '#B9AB94' }} />
      </div>
    </>
  );
};

/* ---- lịch hai tuần, phóng to kín khung; đồng tiền nằm dưới số 14 */
export const Lich: React.FC<KP> = ({ s, c }) => {
  const t0 = c.t, t1 = c.m.dem, t2 = c.m.chot, D = c.soNgay || 14, rung = c.nghiem ? 0 : 1, n = cl((s - t1) / (c.m.tra - 0.1 - t1)) * (D - 1), hit = rung * ring(s - c.m.tra, 0.12, 24), kp = eio(P(s, t2 - 0.05, 0.4)), ch = lerp(228, 178, kp);
  return (
    <div style={{ ...abs(48, 459, 984, 586), ...card('B'), transformOrigin: '50% 0%', transform: `rotate(${(hit * 0.15).toFixed(3)}deg) scale(${lerp(0.9, 1, boT(s, t0 + 0.05, 0.42, 1.2)).toFixed(4)})` }}>
      <div style={{ ...abs(-5, -5, 984, 108), background: T.B.c, borderRadius: '30px 30px 0 0', display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '8px 40px 0', boxSizing: 'border-box' }}>
        <span style={{ fontSize: 54, fontWeight: 900, color: '#FFF' }}><Nhan s={c.tieuDe} /></span>
        {c.logo && <div style={{ background: '#FFF', borderRadius: 14, padding: '9px 20px' }}><Img src={staticFile(c.logo)} style={{ height: 52, display: 'block' }} /></div>}
      </div>
      {[120, 320, 640, 840].map((x) => <div key={x} style={{ ...abs(x, -24, 18, 48), borderRadius: 10, background: T.B.dk }} />)}
      {Array.from({ length: D }, (_, i) => {
        const last = i === D - 1, past = !last && n > i + 0.35, pay = last ? boT(s, c.m.tra, 0.4, 2.2) : 0, v = vao(s, t0 + 0.14 + i * 0.022, 'no');
        return (
          <div key={i} style={{ ...abs(24 + (i % 7) * 133, 114 + Math.floor(i / 7) * (ch + 8), 127, ch), opacity: v.opacity, transform: `${v.transform || ''} scale(${1 + 0.04 * pay})`, borderRadius: 22, background: last && pay ? T.Y.mid : past ? T.B.mid : WH, border: `4px solid ${last ? T.Y.c : past ? T.B.c : 'rgba(31,31,31,0.12)'}`, boxSizing: 'border-box', zIndex: last ? 3 : 1 }}>
            <div style={{ position: 'absolute', left: 0, right: 0, top: 6, textAlign: 'center', fontSize: 54, fontWeight: 900, lineHeight: 1.1, color: past ? T.B.dk : INK }}>{i + 1}</div>
            {past && <svg style={{ position: 'absolute', left: 21, bottom: 12, width: 78, height: 78 }} viewBox="0 0 48 48"><path d="M10 25l9 9 19-20" fill="none" stroke={T.B.dk} strokeWidth={6} strokeLinecap="round" strokeLinejoin="round" pathLength={1} strokeDasharray="1" strokeDashoffset={1 - cl((n - i - 0.35) * 2)} /></svg>}
            {last && s >= c.m.tra && <Coin s={88} ky={c.ky} style={{ left: 15, bottom: 9, transform: `scale(${pay})` }} />}
          </div>
        );
      })}
      {s >= t2 - 0.05 && <div style={{ ...abs(0, 484, 974, 92), ...mid }}><div style={vao(s, t2, 'no')}><Pill solid t="Y" size={54}>{c.nhan}</Pill></div></div>}
    </div>
  );
};
/* ---- Amazon giữ lại: đồng tiền hiện từng đồng, một đồng trượt vào ô khoá; ảnh hàng trả nở ra khi nói tới */
export const GiuLai: React.FC<KP> = ({ s, c }) => {
  const t0 = c.t, SNAP = c.m.sap, tP = c.m.anh, k = eio(P(s, tP, 0.44)), tL = c.m.giu - 0.3, l = eio(P(s, tL, 0.36)), inn = s - SNAP, va = vaCua(c, SNAP), [rx, ry] = lunVa(s, va), rung = va || c.nghiem ? 0 : 1, lock = eo(P(s, SNAP - 0.02, 0.1));
  const h = lerp(600, 292, k), cs = lerp(lerp(150, 112, l), 100, k), y = 445 + lerp(360, 190, k), sp = lerp(lerp(172, 118, l), 118, k), x = (i: number) => lerp(196, 122, l) + i * sp, lw = 282 * l, lx = lerp(892, 1016, k) - lw, gx = lx + lw / 2, cx = i5(s, c.m.giu);
  return (
    <>
      <div style={{ ...abs(48, 445, 984, h), ...card('Y'), overflow: 'hidden', transform: `scale(${lerp(0.9, 1, boT(s, t0 + 0.05, 0.42, 1.2)).toFixed(4)})` }} />
      <div style={{ ...abs(76, 445 + lerp(56, 22, k)), display: 'flex', alignItems: 'center', gap: 22, transformOrigin: '0 0' }}><div style={vao(s, t0 + 0.12, 'nay')}>{c.logo && <Img src={staticFile(c.logo)} style={{ height: lerp(lerp(86, 62, l), 56, k), display: 'block' }} />}</div><span style={{ fontSize: lerp(lerp(50, 42, l), 42, k), fontWeight: 900, color: INK, whiteSpace: 'nowrap', ...vao(s, t0 + 0.24, 'no') }}>{c.chu}</span></div>
      {l > 0.01 && <div style={{ ...abs(lx, 461, lw, h - 32), overflow: 'hidden', borderRadius: 28, border: `6px ${lock > 0.5 ? 'solid' : 'dashed'} ${A}`, background: lock > 0.5 ? T.A.mid : T.A.tint, boxSizing: 'border-box', transform: `translate(${(9 * rung * ring(inn, 0.1, 55) + rx).toFixed(1)}px,${ry.toFixed(1)}px) scale(${1 + 0.05 * rung * ring(inn, 0.12, 22)})` }}>
        <div style={{ position: 'absolute', left: 22, top: lerp(30, 14, k), fontSize: 50, fontWeight: 900, color: T.A.dk, whiteSpace: 'nowrap' }}>{c.ngan}</div>
        <div style={{ position: 'absolute', left: '50%', marginLeft: -50, bottom: lerp(36, 18, k), opacity: lock * (1 - k), transform: `scale(${lerp(1.5, 1, lock)})` }}><Ico k="lock" s={92} col={T.A.dk} /></div>
        <div style={{ position: 'absolute', right: 10, top: 14, opacity: k }}><Ico k="lock" s={58} col={T.A.dk} /></div>
      </div>}
      {[0, 1, 2, 3, 4].map((i) => { const xx = i === 4 ? lerp(x(4), gx, cx) : x(i), v = vao(s, t0 + 0.3 + i * 0.09, 'nay'); return <div key={i} style={{ ...abs(xx - cs / 2, y - cs / 2, cs, cs), zIndex: i === 4 ? 5 : 2, ...v }}><Coin s={cs} ky={c.ky} style={i === 4 ? { transform: `rotate(${(cx * 300).toFixed(0)}deg)` } : undefined} /></div>; })}
      {k > 0.01 && <Photo n={c.anh} s={s} t0={tP} t1={c.het} style={{ ...abs(48, 1045 - 292 * k, 984, 292), opacity: cl(k * 4) }} pos={c.pos} z={[1.02, 1.1]} />}
      {s >= c.m.nhan && <div style={{ ...abs(80, 948), transformOrigin: '0 50%', ...vao(s, c.m.nhan, 'no') }}><Pill solid size={52}>{c.nhan}</Pill></div>}
    </>
  );
};
const i5 = (s: number, t: number) => eio(P(s, t, 0.42));

/* ---- sơ đồ dòng tiền lớn 3 chặng, đồng tiền chạy qua */
const LANE = 838;
export const DongTien: React.FC<KP> = ({ s, c: q0 }) => {
  const t0 = q0.t, M = q0.m, FLICK = M.bung, w1 = eio(P(s, M.node[0], 0.44)), w2 = eio(P(s, M.node[1], 0.44)), a1 = eio(P(s, M.leg[0], 0.34)), a2 = eio(P(s, M.leg[1], 0.34)), tG = M.gan, tR = M.rut, tH = M.hut, tF = M.phi;
  const z = eio(P(s, M.to, 0.5)), g1 = lerp(92, 34, z) * a1, g2 = lerp(92, 222, z) * a2, R = (600 - g1 - g2) / (1 + w1 + w2);
  const Y = [445, 445 + R + g1, 445 + R + g1 + R * w1 + g2], Hh = [R, R * w1, R * w2], c = (i: number) => Y[i] + Hh[i] / 2;
  const nd: [Tone, string, string][] = q0.nut.map((x: any) => [x.mau, x.logo || '', x.chu]), tn = [t0 + 0.06, M.node[0], M.node[1]];
  const hot = s >= tR, on1 = s >= FLICK, on2 = s >= M.node[1] + 0.3;
  const arrow = (i: number, a: number, y: number, g: number) => a > 0.01 && <div style={{ ...abs(LANE - 75, y, 150, g) }}>
    <div style={{ position: 'absolute', left: 38, right: 38, top: -4, bottom: 20, height: (g - 12) * a, background: i && hot ? A : T.B.c, transform: `scaleX(${i && hot ? 1 + 0.12 * Math.max(0, Math.sin(s * 9)) : 1})` }} />
    <svg style={{ position: 'absolute', left: 0, bottom: -4, width: 150, height: 54, opacity: cl(a * 2) }} viewBox="0 0 150 54"><path d="M8 4h134L75 52z" fill={i && hot ? A : T.B.c} /></svg>
  </div>;
  /* đồng tiền: chặng 1 chạy từ khi gắn ví; chặng 2 chạy từ khi có ngân hàng; tới câu 11 đồng tiền lớn hơn, rơi mất một mẩu giữa chặng rút */
  const run = (i: number, st: number, end: number, per: number, big: number) => { const out: React.ReactNode[] = []; for (let n = 0; n < 12; n++) { const q = st + n * per; if (q > end) break; const u = (s - q) / 0.86; if (u < 0 || u > 1.12) continue; const e = i === 0 && n === 0 && vaCua(q0, FLICK) ? 1 - Math.pow(1 - cl(u + 0.04), 2) : eio(u), y = lerp(c(i), c(i + 1), e); out.push(<div key={`${i}-${n}`} style={{ ...abs(LANE - big / 2, y - big / 2, big, big), zIndex: 8, opacity: cl(u * 10) * cl((1.12 - u) * 9) }}><Coin s={big} style={i && hot && e > 0.5 ? { clipPath: 'polygon(0 0,42% 0,30% 30%,8% 44%,0 72%,18% 100%,100% 100%,100% 0,42% 0,0 0)', clip: 'auto' } : undefined} /></div>);
    if (i && q >= tR - 0.3) { const v = (u - 0.5) / 0.42; if (v > 0 && v < 1) out.push(<div key={`v${n}`} style={{ ...abs(lerp(LANE - 34, 560, v) - 27, Y[1] + Hh[1] + g2 / 2 + 46 * v * v - 40 * Math.sin(Math.PI * v) - 27, 54, 54), zIndex: 9, opacity: cl((1 - v) * 5) }}><Coin s={54} style={{ transform: `rotate(${(-300 * v).toFixed(0)}deg)` }} /></div>); } } return out; };
  const ym = Y[1] + Hh[1];
  return (
    <>
      {arrow(0, a1, 445 + R, g1)}{arrow(1, a2, ym, g2)}
      {nd.map(([t, lg, lb], i) => { if (i && Hh[i] < 4) return null; const h = Hh[i], tall = cl((h - 260) / 320), v = i ? { opacity: cl(P(s, tn[i], 0.1)), transform: 'none' } : { opacity: 1, transform: `scale(${lerp(0.9, 1, boT(s, tn[0], 0.42, 1.2)).toFixed(4)})` }, av = Math.max(16, h - lerp(32, 56, cl((h - 140) / 70))), lab = i === 2 ? 0 : cl((h - 188) / 46), q = i === 1 ? eio(P(s, M.logo2 - 0.06, 0.34)) : 1, asp = i ? 0.2 : 0.336, ih = Math.max(0, Math.min(150, av - 78 * lab)) * q, iw = Math.min(i ? 560 : 500, ih / asp);
        return (
          <div key={i} style={{ ...abs(48, Y[i], 984, h), ...card(t, 7), overflow: 'hidden', ...v }}>
            <div style={{ position: 'absolute', left: lerp(34, 172, tall), top: '50%', height: 0, width: 630, display: 'flex', alignItems: 'center', gap: 26 }}>
              <div style={{ display: 'flex', flexDirection: i < 2 ? 'column' : 'row', alignItems: i < 2 ? 'flex-start' : 'center', gap: i < 2 ? 0 : 28 }}>
                {lg ? <div style={{ width: iw, height: ih, flex: 'none', overflow: 'hidden', transformOrigin: '0 50%', ...vao(s, i ? M.logo2 - 0.04 : tn[0] + 0.04, 'nay') }}><Img src={staticFile(lg)} style={{ width: iw, height: 'auto', display: 'block', marginTop: i ? -iw * 0.078 : 0 }} /></div> : <div style={{ width: Math.min(118, av), height: Math.min(118, av), ...vao(s, tn[2] + 0.04, 'nay'), borderRadius: 32, background: T.G.c, ...mid, flex: 'none' }}><Ico k={q0.nut[i].hinh || "bank"} s={Math.min(92, av - 14)} col="#FFF" /></div>}
                {(i === 2 || lab > 0.02) && <div style={{ height: i === 2 ? undefined : 78 * lab, display: 'flex', alignItems: 'flex-end', overflow: 'visible', transformOrigin: '0 50%', fontSize: i === 2 ? 62 : lerp(30, 50, lab), fontWeight: 900, color: T[t].dk, whiteSpace: 'nowrap', ...vao(s, tn[i] + 0.16, 'no') }}>{lb}</div>}
              </div>
            </div>
            <div style={{ ...abs(LANE - 48 - 7 - 62, h / 2 - 7 - 62, 124, 124), borderRadius: 99, border: `6px dashed ${T[t].c}`, background: T[t].tint, boxSizing: 'border-box', opacity: h > 130 || i ? 1 : 1, transform: `scale(${Math.min(1, h / 140).toFixed(3)})`, ...mid }}>{i === 0 && (s < FLICK || s > FLICK + 0.3) && <div style={{ position: 'relative', width: 96, height: 96, transform: `scale(${pulse(s, M.nhay, 0.18)})` }}><Coin s={96} /></div>}</div>
          </div>
        ); })}
      {s >= tG && z < 0.9 && <div style={{ ...abs(90, 445 + R + g1 / 2 - 40, 620, 80), opacity: 1 - cl(z * 4), zIndex: 7, display: 'flex' }}><div style={{ transformOrigin: '0 50%', ...vao(s, tG, 'no') }}><Pill solid t="B" size={46}><Ico k="link" s={54} col="#FFF" />{q0.gan}</Pill></div></div>}
      {on1 && run(0, FLICK, M.den[0], 0.5, 92)}
      {on2 && run(1, M.node[1] + 0.3, M.den[1], 0.5, 92)}
      {hot && run(1, tR, M.den[2], 0.52, 112)}
      {s >= M.nhan && <div style={{ ...abs(86, ym + 16), transformOrigin: '0 50%', zIndex: 7, ...vao(s, M.nhan, 'no') }}><Pill t="A" size={50}><span style={{ whiteSpace: 'pre' }}><Nhan s={q0.nhan} /></span></Pill></div>}
      {s >= tF && <div style={{ ...abs(86, ym + 112), transformOrigin: '0 50%', zIndex: 7, ...vao(s, tF, 'lat') }}><Pill solid size={62}>{q0.tru}</Pill></div>}
      {s >= tH && s < tH + 0.3 && <Spark s={s} t={tH} x={LANE - 60} y={ym + g2 / 2} dirs={[130, 160, 200, 230]} />}
    </>
  );
};
/* ---- phiếu rút: từng dòng hiện theo lời, rồi bấm nút */
export const Phieu: React.FC<KP> = ({ s, c }) => {
  const t0 = c.t, PRESS = c.m.bam, tN = c.m.sang, tX = c.m.xem, tB = c.m.nut, on = eo(P(s, tN, 0.3)), pr = P(s, PRESS - 0.02, 0.05) * (1 - P(s, PRESS + 0.14, 0.12)), ok = s >= PRESS, va = vaCua(c, PRESS), an = va ? lun(s, va.t, va.manh) : 8 * pr;
  const row: CS = { width: 900, display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '0 34px', borderRadius: 26, boxSizing: 'border-box', fontSize: 52, fontWeight: 900, color: INK, whiteSpace: 'nowrap' };
  return (
    <div style={{ ...abs(48, 445, 984, 600), ...card('B', 6), overflow: 'hidden', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', transform: `scale(${lerp(0.9, 1, boT(s, t0 + 0.05, 0.42, 1.2)).toFixed(4)})` }}>
      <Gr s={s} t={t0} h={118} k="nay"><div style={{ width: 900, display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>{c.logo ? <Img src={staticFile(c.logo)} style={{ width: 410, maxHeight: 100, objectFit: 'contain' }} /> : <Ico k={c.hinh} s={92} col={T.B.dk} />}<span style={{ fontSize: coChu(c, 'tieuDe', 58), fontWeight: 900, color: T.B.dk, whiteSpace: 'nowrap' }}><Nhan s={c.tieuDe} /></span></div></Gr>
      <Gr s={s} t={t0 + 0.22} h={112}><div style={{ ...row, height: 98, background: T.Y.tint, border: `4px solid ${T.Y.c}` }}><span style={{ fontSize: coChu(c, 'dong', 52, 0) }}>{c.dong[0]}</span><span style={{ fontSize: coChu(c, 'dong', 60, 1) }}>{c.dong[1]}</span></div></Gr>
      <Gr s={s} t={c.m.muc} h={118}><div style={{ ...row, height: 104, background: on > 0 ? T.A.mid : WH, border: `${4 + 3 * on}px solid ${on > 0 ? A : T.N.c}` }}><span style={{ fontSize: coChu(c, 'muc2', 58, 0) }}>{c.muc2[0]}</span><span style={{ fontSize: coChu(c, 'muc2', 52, 1), color: T.A.dk, display: 'flex', alignItems: 'center', gap: 16, ...vao(s, tN, 'lat') }}><Ico k="eye" s={74} col={T.A.dk} />{c.muc2[1]}</span></div></Gr>
      <Gr s={s} t={tX} h={106}><div style={{ ...mid, gap: 18, fontSize: coChu(c, 'xem', 54), whiteSpace: 'nowrap', fontWeight: 900, color: T.G.dk }}><Ico k="check" s={76} col={T.G.c} />{c.xem}</div></Gr>
      <Gr s={s} t={tB} h={120}><div style={{ width: 900, height: 100, borderRadius: 28, background: ok ? T.G.dk : T.G.c, ...mid, fontSize: coChu(c, 'nut', 60), whiteSpace: 'nowrap', fontWeight: 900, color: '#FFF', transform: `translateY(${an.toFixed(1)}px) scale(${(va ? 1 : 1 - 0.03 * pr).toFixed(3)})`, boxShadow: `0 ${lerp(9, 2, pr)}px 0 ${T.G.dk}` }}>{c.nut}</div></Gr>
    </div>
  );
};

/** thẻ bị hất: nhanh nhất ngay khung va rồi chậm dần. 0 -> 1 */
export const batLat = (s: number, t: number, d: number) => 1 - Math.pow(1 - P(s, Math.round(t * 30) / 30 - 1 / 30, d), 2);
/** ảnh thật rõ dần, thẻ hai mặt được hất lật */
export const TheLat: React.FC<KP> = ({ s, c }) => {
  const t0 = c.t, tT = c.m.nhan, tF = c.m.the, k = eio(P(s, tF, 0.42)), va = vaCua(c, c.m.lat), f = va ? batLat(s, va.t, 0.6) : eio(P(s, c.m.lat + 0.06, 0.6)), lift = Math.sin(f * Math.PI), dong: string[] = c.truoc.chu.split('\n');
  const face: CS = { position: 'absolute', inset: 0, borderRadius: 34, backfaceVisibility: 'hidden', WebkitBackfaceVisibility: 'hidden', boxSizing: 'border-box', overflow: 'hidden', display: 'flex', alignItems: 'center', gap: 30, paddingLeft: 66, boxShadow: '0 20px 40px rgba(70,45,20,0.28)' };
  return (
    <>
      <div style={{ filter: `blur(${(7 * (1 - eo(P(s, c.m.ro + 0.1, 0.8)))).toFixed(2)}px)`, transformOrigin: '540px 745px', transform: `scale(${lerp(0.9, 1, boT(s, t0 + 0.05, 0.42, 1.2)).toFixed(4)})` }}><Photo n={c.anh} s={s} t0={t0} t1={c.het} style={abs(48, 445, 984, 600)} pos={c.pos} /></div>
      {s >= tT && <div style={{ ...abs(lerp(48, 372, k), lerp(850, 888, k), lerp(984, 660, k)), ...mid }}><div style={vao(s, tT, 'lat')}><Pill t="Y" size={lerp(72, 62, k)}><Ico k={c.hinh} s={70} col={T.Y.dk} /> <span style={{ whiteSpace: 'pre' }}><Nhan s={c.nhan} c={T.B.c} /></span></Pill></div></div>}
      {s >= tF && (
        <div style={{ ...abs(CARD14.x, CARD14.y, CARD14.w, CARD14.h), perspective: 1900, transformOrigin: '60% 50%', ...vao(s, tF, 'no') }}>
          <div style={{ position: 'absolute', inset: 0, transformStyle: 'preserve-3d', transform: `translateY(${(-18 * lift).toFixed(1)}px) scale(${(1 - 0.05 * lift).toFixed(4)}) rotateX(${(180 * f).toFixed(2)}deg)` }}>
            <div style={{ ...face, background: `linear-gradient(170deg,#FFFCF6,${T[c.truoc.mau as Tone].tint})`, border: `7px solid ${T[c.truoc.mau as Tone].c}` }}>
              <div style={{ width: 150, height: 150, flex: 'none', borderRadius: 42, background: T[c.truoc.mau as Tone].c, ...mid }}><Ico k={c.truoc.hinh} s={112} col="#FFF" /></div>
              <div><div style={{ fontSize: coChu(c, 'truocDe', 50), fontWeight: 900, color: T[c.truoc.mau as Tone].dk, lineHeight: 1, marginBottom: dong.length > 1 ? 14 : 36, whiteSpace: 'nowrap' }}>{c.truoc.de}</div>{<div style={{ fontSize: coChu(c, 'truoc', Math.min(...dong.map((x) => vuaCo(dong.length > 1 ? 74 : 98, x, 470, 54)))), fontWeight: 900, color: INK, lineHeight: dong.length > 1 ? 1.18 : 1.05, letterSpacing: -4, whiteSpace: 'pre', transformOrigin: '0 50%', ...vao(s, c.m.chu, 'so') }}>{c.truoc.chu}</div>}</div>
            </div>
            <div style={{ ...face, transform: 'rotateX(180deg)', background: `linear-gradient(170deg,${T.A.mid},#EDB9A3)`, border: `7px solid ${A}` }}>
              <div style={{ width: 150, height: 150, flex: 'none', borderRadius: 42, background: A, ...mid }}><Ico k={c.sau.hinh} s={112} col="#FFF" /></div>
              <div style={{ fontSize: coChu(c, 'sau', Math.min(...c.sau.chu.split('\n').map((x: string) => vuaCo(88, x, 470, 50)))), fontWeight: 900, color: T.A.dk, lineHeight: 1.14, letterSpacing: -2, whiteSpace: 'pre' }}>{c.sau.chu}</div>
            </div>
          </div>
        </div>
      )}
    </>
  );
};
/* ---- câu 15-16: khoảng lệch vẽ đúng cỡ (300 đ chỉ hơn 1 % thanh), ô phóng to riêng mới thấy rõ; rồi phép tính */
export const Lech: React.FC<KP> = ({ s, c }) => {
  const t0 = c.t, M = { gap: c.m.lech, focus: c.m.ro }, LEAN = c.m.dua, va = vaCua(c, LEAN), [dx] = lunVa(s, va), tD = c.m.tinh, tH = c.m.kq, k = eio(P(s, tD - 0.1, 0.42)), f = eio(P(s, M.focus - 0.12, 0.45)), bl = f * 3, tM = c.m.de, t3 = c.m.so, zz = eio(P(s, M.gap, 0.42)), full = 928, vi = full * (1 - c.tiLe * eo(P(s, M.gap, 0.3))), xs = 76 + vi;
  const e1 = eio(P(s, tH - 0.22, 0.26));
  return (
    <>
      <div style={{ position: 'absolute', inset: 0, filter: bl > 0.05 ? `blur(${bl.toFixed(2)}px)` : undefined, opacity: 1 - 0.1 * f }}>
        <Photo n={c.anh} s={s} t0={t0} t1={c.het} style={{ ...abs(48, 781, lerp(984, 484, zz), 264), transform: `scale(${lerp(0.9, 1, boT(s, t0 + 0.05, 0.42, 1.2)).toFixed(4)})` }} pos={`${lerp(0, 62, zz).toFixed(1)}% 66%`} z={[1.3, 1.36]} pan={[0, -6]} />
        {zz > 0.01 && <div style={{ ...abs(1032 - 484 * zz, 781, 484 * zz, 264), ...card('A', 7), overflow: 'hidden', opacity: cl(zz * 5) }}>
          <div style={{ position: 'absolute', right: 0, top: 0, width: 470, height: 250 }}>
            <div style={{ ...abs(0, 26, 470, 84), background: T.G.c }} /><div style={{ ...abs(0, 130, 150, 84), background: T.B.c }} />
            <div style={{ ...abs(150, 130, 320, 84), border: `6px dashed ${A}`, boxSizing: 'border-box', background: T.A.tint, ...mid }}>{s >= t3 && <span style={{ fontSize: 66, fontWeight: 900, color: A, whiteSpace: 'nowrap', ...vao(s, t3, 'so') }}>{c.lech}</span>}</div>
            <div style={{ ...abs(20, 42), fontSize: 40, fontWeight: 900, color: '#FFF' }}>{c.phong}</div>
          </div>
        </div>}
        {k < 1 && <div style={{ position: 'absolute', inset: 0, transformOrigin: '540px 605px', transform: `scale(${(1 - 0.12 * k).toFixed(4)})`, opacity: 1 - cl(k * 2.2) }}>
          <div style={{ ...abs(48, 445, 984, 320), ...card('N') }} />
          <div style={{ ...abs(76, 462, 928, 72), display: 'flex', alignItems: 'center', gap: 22 }}><div style={vao(s, t0 + 0.26, 'no')}><Pill solid t="Y" size={42} style={{ padding: '7px 24px' }}>VÍ DỤ</Pill></div>{s >= tM && <div style={{ fontSize: 48, fontWeight: 900, color: INK, whiteSpace: 'nowrap', ...vao(s, tM, 'no') }}>{c.de}</div>}</div>
          {([[c.thanh[0].mau, c.thanh[0].hinh, c.thanh[0].chu, full, 548], [c.thanh[1].mau, c.thanh[1].hinh, c.thanh[1].chu, vi, 654]] as [Tone, string, string, number, number][]).map(([t, ic, lb, w, y], i) => <div key={lb} style={{ ...abs(76, y, w * eo(P(s, t0 + 0.2 + i * 0.14, 0.4)), 94), borderRadius: i ? 0 : 0, background: T[t].c, display: 'flex', alignItems: 'center', gap: 20, paddingLeft: 26, boxSizing: 'border-box', fontSize: 50, fontWeight: 900, color: '#FFF', overflow: 'hidden', whiteSpace: 'nowrap' }}><Ico k={ic} s={68} col="#FFF" />{lb}</div>)}
          {s >= M.gap && <div style={{ ...abs(xs, 654, 76 + full - xs, 94), background: A, transformOrigin: '50% 50%', transform: `scaleY(${1 + 0.16 * Math.max(0, Math.sin((s - M.gap) * 12)) * (1 - P(s, M.gap, 0.8))})` }} />}
        </div>}
        {zz > 0.2 && k < 0.4 && <svg style={{ ...abs(0, 0, 1080, 1920), opacity: 1 - cl(k * 3) }}><path d={`M${xs - 8} 640h28v118h-28z`} fill="none" stroke={A} strokeWidth={5} /><path d={`M${xs - 8} 758L${lerp(990, 552, zz).toFixed(0)} 784M${xs + 20} 758L1028 784`} stroke={A} strokeWidth={5} strokeDasharray="12 9" /></svg>}
        {k > 0 && <div style={{ position: 'absolute', inset: 0, transformOrigin: '540px 605px', transform: `scale(${lerp(0.86, 1, bo(k, 1.2)).toFixed(4)})`, opacity: cl(k * 2.6 - 0.2) }}>
          <div style={{ ...abs(48, 445, 984, 320), ...card('Y') }} />
          <div style={{ ...abs(lerp(48, 66, eio(P(s, tH - 0.3, 0.3))), 462, lerp(984, 770, eio(P(s, tH - 0.3, 0.3))), 92), transform: `translateY(${(95 * (1 - e1)).toFixed(1)}px) scale(${lerp(1.22, 1, e1).toFixed(3)})`, ...mid, fontSize: 60, fontWeight: 900, color: INK, whiteSpace: 'nowrap' }}>
            <span style={{ flex: 'none', ...vao(s, c.m.a, 'so'), background: T.Y.mid, borderRadius: 24, padding: '4px 26px' }}>{c.tinh[0]}</span>
            {(() => { const q = eo(P(s, c.m.b, 0.3)); return <span style={{ flex: 'none', display: 'flex', alignItems: 'center', gap: 20, width: 330 * q, overflow: q < 1 ? 'hidden' : 'visible', paddingLeft: 20 * q, boxSizing: 'border-box', whiteSpace: 'nowrap', opacity: cl(q * 3) }}><span style={{ fontSize: 84, lineHeight: 0.8 }}>×</span><span style={{ color: '#FFF', background: A, borderRadius: 24, padding: '4px 26px' }}>{c.tinh[1]}</span></span>; })()}
            {s >= tH - 0.1 && <span style={{ paddingLeft: 14, ...vao(s, tH - 0.1, 'no') }}>=</span>}
          </div>
        </div>}
      </div>
      {s >= tH - 0.02 && <div style={{ ...abs(44, 566, 790, 186), zIndex: 70, transform: va ? `translateX(${dx.toFixed(1)}px)` : `translateX(${(-12 * eo(P(s, LEAN, 0.1)) * (1 - 0.6 * P(s, LEAN + 0.1, 0.25))).toFixed(1)}px) rotate(${(-1.6 * (c.nghiem ? 0 : ring(s - LEAN, 0.16, 20))).toFixed(2)}deg)` }}>
        <div style={{ width: '100%', height: '100%', ...vao(s, tH - 0.02, 'no'), background: WH, border: `${lerp(5, 8, f)}px solid ${A}`, borderRadius: 34, boxSizing: 'border-box', ...mid, gap: 18, boxShadow: `0 ${lerp(10, 34, f)}px ${lerp(20, 70, f)}px rgba(90,45,20,${lerp(0.15, 0.36, f)})` }}>
          <Pill solid t="Y" size={32} style={{ boxShadow: 'none', padding: '8px 20px' }}>VÍ DỤ</Pill>
          <span style={{ fontSize: vuaCo(96, c.kq, 560, 50), fontWeight: 900, color: A, letterSpacing: -4, whiteSpace: 'nowrap', lineHeight: 1, filter: `blur(${(10 * (1 - eo(P(s, M.focus - 0.05, 0.42)))).toFixed(2)}px)` }}>{c.kq}</span>
        </div>
      </div>}
    </>
  );
};
/* ---- so hai thẻ thẳng hàng, kín khung: thẻ ví -> thẻ ngân hàng -> dấu so sánh */
export const SoHai: React.FC<KP> = ({ s, c }) => {
  const t0 = c.t, tb = c.m.hai, tc = c.m.dau, tr = c.m.ten, R = hang(s, [t0, tb], 48, 984, 20), pT = c.m.nhan, top = lerp(0, 104, eio(P(s, pT, 0.36)));
  const it: [Tone, string][] = c.hai.map((x: any) => [x.mau, x.chu]);
  return (
    <>
      <div style={{ ...abs(48, 445, 984, 90), ...mid }}><div style={vao(s, pT, 'no')}><Pill t="Y" size={56}>{c.nhan}</Pill></div></div>
      {R.map((r, i) => { if (r.q < 0.01) return null; const [t, lb] = it[i], tt = i ? tb : t0, wide = cl((r.w - 484) / 480); return (
        <div key={i} style={{ ...abs(r.x, 445 + top, r.w, 600 - top), ...card(t, 7), overflow: 'hidden', opacity: cl(r.q * 5), transform: i ? undefined : `scale(${lerp(0.9, 1, boT(s, t0 + 0.05, 0.42, 1.2)).toFixed(4)})` }}>
          <div style={{ position: 'absolute', left: '50%', marginLeft: -235, width: 456, top: 0, bottom: 0, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', transform: `scale(${lerp(1, 1.62 - 0.22 * eio(P(s, tr, 0.34)) - 0.24 * eio(P(s, c.m.dong - 0.04, 0.34)), wide).toFixed(4)})` }}>
            <div style={{ height: 148, ...mid, ...vao(s, tt + 0.06, 'nay') }}><LogoHinh o={c.hai[i]} w={416} h={142} t={t} /></div>
            <Gr s={s} t={i ? tt + 0.08 : tr} h={104}><div style={{ fontSize: vuaCo(i ? 48 : 58, lb, 400, 34), fontWeight: 900, color: T[t].dk, whiteSpace: 'nowrap' }}>{lb}</div></Gr>
            <Gr s={s} t={i ? tt + 0.16 : c.m.dong} h={124} k="lat"><div style={{ background: WH, border: `5px solid ${T[t].c}`, borderRadius: 26, padding: '12px 26px', fontSize: 58, fontWeight: 900, color: INK, whiteSpace: 'pre' }}><Nhan s={c.hai[i].dong} c={T[t].c} /></div></Gr>
          </div>
        </div>
      ); })}
      {s >= tc && <div style={{ ...abs(467, 560, 146, 146), zIndex: 5, ...vao(s, tc, 'nay') }}><div style={{ width: 146, height: 146, borderRadius: 90, background: T.Y.c, border: `10px solid ${WH}`, boxSizing: 'border-box', boxShadow: SH, ...mid }}><Ico k={c.dau || "swap"} s={92} col={INK} /></div></div>}
    </>
  );
};

/* ---- nhóm hỏi đáp: tên nhóm -> nút tham gia -> link ở bình luận -> câu hỏi -> câu trả lời */
export const Nhom: React.FC<KP> = ({ s, c }) => {
  const t0 = c.t, tJ = c.m.nut, tL = c.m.link, tQ = c.m.hoi, tR = c.m.tra, j = eio(P(s, tJ, 0.4)), sh = eo(P(s, tL, 0.34)) * 0.3 + eo(P(s, tQ, 0.34)) * 0.3 + eo(P(s, tR, 0.34)) * 0.4, cov = lerp(lerp(330, 300, j), 92, sh), av = lerp(150, 104, Math.max(j, sh));
  return (
    <div style={{ ...abs(48, 445, 984, 600), ...card('B', 6), overflow: 'hidden', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'flex-start', transform: `scale(${lerp(0.9, 1, boT(s, t0 + 0.05, 0.42, 1.2)).toFixed(4)})` }}>
      <div style={{ width: '100%', height: cov, flex: 'none', overflow: 'hidden' }}><Img src={staticFile(c.anh)} style={{ width: '100%', height: '100%', objectFit: 'cover', objectPosition: '50% 34%', transform: `scale(${1.03 + 0.018 * (s - t0)})` }} /></div>
      <div style={{ flex: 1, width: '100%', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center' }}>
        <div style={{ height: lerp(200, 128, sh), flex: 'none', display: 'flex', alignItems: 'center', gap: 22 }}>
          <div style={{ width: av, height: av, flex: 'none', borderRadius: 90, background: T.Y.mid, border: `5px solid ${WH}`, boxSizing: 'border-box', overflow: 'hidden', ...mid, ...vao(s, t0 + 0.12, 'nay') }}><Img src={staticFile(`${V.cu.nguoc_nhin.src}_closed.png`)} style={{ height: av * 1.44, marginTop: av * 0.29 }} /></div>
          <div style={{ fontSize: lerp(62, 44, j), fontWeight: 900, color: INK, lineHeight: 1.14, whiteSpace: 'nowrap', ...vao(s, t0 + 0.2, 'no') }}>{c.ten[0]}<br />{c.ten[1]}</div>
          <div style={{ width: 352 * j, flex: 'none', height: 90, marginLeft: -22 * (1 - j), display: 'flex', alignItems: 'center' }}>{s >= tJ && <div style={{ flex: 'none', ...vao(s, tJ + 0.04, 'no') }}><Pill solid t="G" size={41} style={{ borderRadius: 24, padding: '16px 20px', transform: `scale(${pulse(s, c.m.nhay, 0.07)})` }}>{c.nut}</Pill></div>}</div>
        </div>
        <Gr s={s} t={tL} h={104}><Pill t="B" size={48}><Ico k="link" s={60} col={T.B.c} /><span style={{ whiteSpace: 'pre' }}><Nhan s={c.link} c={T.B.c} /></span></Pill></Gr>
        <Gr s={s} t={tQ} h={102}><div style={{ width: 920, display: 'flex', justifyContent: 'flex-end' }}><div style={{ background: T.B.c, borderRadius: '30px 30px 6px 30px', padding: '13px 30px', fontSize: vuaCo(46, c.hoi, 800, 34), fontWeight: 900, color: '#FFF', whiteSpace: 'nowrap' }}>{c.hoi}</div></div></Gr>
        <Gr s={s} t={tR} h={146}><div style={{ width: 920, display: 'flex', alignItems: 'center', gap: 16 }}><div style={{ width: 96, height: 96, flex: 'none', borderRadius: 60, background: T.G.c, ...mid, transform: `scale(${pulse(s, c.m.hop, 0.22, 0.4)})` }}><Ico k="check" s={66} col="#FFF" /></div><div style={{ background: T.G.tint, border: `4px solid ${T.G.c}`, borderRadius: '30px 30px 30px 6px', padding: '8px 28px', color: INK, fontSize: 46, fontWeight: 900, lineHeight: 1.18, whiteSpace: 'nowrap' }}><div style={{ fontSize: 40, color: T.G.dk }}>{c.tra[0]}</div>{c.tra[1]}</div></div></Gr>
      </div>
    </div>
  );
};

