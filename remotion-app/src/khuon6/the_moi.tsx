// Kiểu thẻ thêm cho khuôn v6 để các tập không giống nhau. Cùng thẻ kem, màu, cỡ chữ; mọi chữ, ảnh, mốc lấy từ canh.json.
import React from 'react';
import { Img, staticFile } from 'remotion';
import { A, abs, boT, card, cl, coChu, eio, eo, Gr, Ico, INK, lerp, mid, Nhan, P, Photo, Pill, pulse, ring, SH, SUB, T, Tone, V, vao, vuaCo, WH, nhipAnh } from './nen';
import { conCach, vaCua } from './luc';
import { DAY_X, gatK, GAT_X0, GAT_X1, GAT_Y, remK, remY, XU_DAY, xuK } from './diem';
import type { KP } from './the';
import { BinhLuan, DanMo, LatMo, MatSau, nenMo, ThiepMoi } from './mo_ket';

/** thẻ có đề mục bắt đầu ở 445, không có thì ở 285 */
const top = (c: any) => (c.muc ? 445 : 285);
const noVao = (s: number, t: number): React.CSSProperties => ({ transform: `scale(${lerp(0.92, 1, boT(s, t + 0.05, 0.42, 1.2)).toFixed(4)})` });

/* ---- mở đầu 2: ảnh thật + số lớn; cú đu dây kéo rèm xuống, trên rèm là câu hỏi */
const KeoRem: React.FC<KP & { ending?: boolean }> = ({ s, c, ending }) => {
  const u = ending ? s - V.nenLoop : s, tv = ending ? -9 : s, k = remK(tv, c), H = 760, hr = 34 + (H - 34) * k, yd = ending ? 600 : remY(tv, c), sw = 3 * Math.sin((u + 0.4) * 2.2) * (1 - P(tv, c.m.nam - 0.1, 0.1)), len = coChu(c, 'lenDong', 0);
  return (
    <>
      <div style={{ ...abs(48, 285, 984, H), background: WH, borderRadius: 26, overflow: 'hidden', boxShadow: SH }}>
        <Img src={staticFile(c.anh)} style={{ position: 'absolute', left: 0, top: 0, width: 984, height: H, objectFit: 'cover', objectPosition: c.pos || '50% 50%', transform: `scale(${((1.05 + 0.012 * u) * nhipAnh(tv)).toFixed(4)})` }} />
        <div style={{ ...abs(0, 330 - len, 984, 430 + len), background: nenMo(len) }} />
        <div style={{ ...abs(40, 486 - len, 780, 60), display: 'flex', alignItems: 'center', gap: 22 }}><Pill solid t="Y" size={40}>{c.tem}</Pill><span style={{ fontSize: coChu(c, 'de', vuaCo(52, c.de, 540, 36)), fontWeight: 900, color: INK, whiteSpace: 'nowrap' }}>{c.de}</span></div>
        <div style={{ ...abs(36, 556, 912, 190), display: 'flex', alignItems: 'baseline', gap: 24, transformOrigin: '20% 60%', transform: `scale(${pulse(tv, c.m.so, 0.06)})` }}><span style={{ fontSize: vuaCo(196, c.so, 620, 90), fontWeight: 900, color: INK, letterSpacing: -7, lineHeight: 0.96 }}>{c.so}</span><span style={{ fontSize: coChu(c, 'donVi', 100), whiteSpace: 'nowrap', fontWeight: 900, color: T.A.c }}>{c.donVi}</span></div>
        <div style={{ ...abs(0, 0, 984, hr), background: `repeating-linear-gradient(180deg, ${T.B.c} 0 74px, #46709A 74px 78px)`, boxShadow: '0 12px 24px rgba(30,40,60,0.35)', overflow: 'hidden' }}>
          <div style={{ position: 'absolute', left: 0, bottom: 0, width: 984, height: H }}><MatSau c={c} tv={tv} w={850} t0={c.m.keo} /></div>
          <div style={{ position: 'absolute', left: 0, right: 0, bottom: 0, height: 26, background: '#345A80' }} />
        </div>
      </div>
      <div style={{ ...abs(38, 270, 1004, 40), borderRadius: 20, background: 'linear-gradient(180deg,#8A5A33,#5E3A1E)', boxShadow: '0 6px 12px rgba(60,40,20,0.3)' }} />
      <svg style={abs(0, 0, 1080, 1920)}><g transform={`rotate(${sw.toFixed(2)} ${DAY_X} 300)`}><line x1={DAY_X} y1={300} x2={DAY_X} y2={yd + 44} stroke="#6B4322" strokeWidth={9} /><circle cx={DAY_X} cy={yd + 58} r={20} fill="#C98B3C" stroke="#6B4322" strokeWidth={6} /></g></svg>
    </>
  );
};

/* ---- ảnh + tờ hoá đơn, từng dòng hiện, dòng cuối là chỗ THIẾU */
const SoiHoaDon: React.FC<KP> = ({ s, c }) => {
  const y0 = top(c), H = 1045 - y0, n = c.dong.length, k = eio(P(s, c.m.dong[0] - 0.16, 0.42)), pw = lerp(984, 400, k), px = 466, hr = Math.min(132, (H - 330) / n), lo = s >= c.m.thieu;
  return (
    <>
      <div style={noVao(s, c.t)}><Photo n={c.anh} s={s} t0={c.t} t1={c.het} style={abs(48, y0, pw, H)} pos={c.pos} /></div>
      {k > 0.02 && <div style={{ ...abs(lerp(1040, px, k), y0, 566, H), overflow: 'hidden', opacity: cl(k * 4) }}>
        <div style={{ ...abs(0, 0, 566, H - 6), ...card('N', 5), borderRadius: 24 }} />
        <div style={{ ...abs(34, 30, 498, 90), display: 'flex', alignItems: 'center', gap: 18 }}><Ico k="doc" s={70} col={T.B.c} /><span style={{ fontSize: vuaCo(60, c.tieuDe, 400, 38), fontWeight: 900, color: INK, whiteSpace: 'nowrap' }}><Nhan s={c.tieuDe} /></span></div>
        <div style={{ ...abs(34, 136, 498, 4), background: '#D8CDBB' }} />
        {c.dong.map((d: any, i: number) => <div key={i} style={{ ...abs(34, 156 + i * hr, 498, hr), display: 'flex', alignItems: 'center', justifyContent: 'space-between', ...vao(s, c.m.dong[i], 'no') }}><span style={{ fontSize: vuaCo(46, d[0], 280, 32), fontWeight: 900, color: SUB }}>{d[0]}</span><span style={{ fontSize: vuaCo(50, d[1], 200, 32), fontWeight: 900, color: INK, whiteSpace: 'nowrap' }}>{d[1]}</span></div>)}
        <div style={{ ...abs(24, H - 172, 518, 140), borderRadius: 26, border: `6px dashed ${lo ? A : '#D8CDBB'}`, background: lo ? T.A.tint : 'transparent', boxSizing: 'border-box', display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '0 24px', transform: `scale(${pulse(s, c.m.thieu, 0.08, 0.4)})` }}>
          <span style={{ fontSize: vuaCo(46, c.thieu[0], 260, 32), fontWeight: 900, color: lo ? T.A.dk : SUB, lineHeight: 1.05, opacity: s >= c.m.dong[0] ? 1 : 0 }}>{c.thieu[0]}</span>
          {lo && <span style={{ ...vao(s, c.m.thieu, 'nay'), fontSize: vuaCo(54, c.thieu[1], 220, 34), fontWeight: 900, color: '#FFF', background: A, borderRadius: 18, padding: '8px 20px', whiteSpace: 'nowrap' }}>{c.thieu[1]}</span>}
        </div>
      </div>}
    </>
  );
};

/* ---- ảnh lớn, cú dán nhãn tên gọi lên */
const NhanDan: React.FC<KP> = ({ s, c }) => {
  const y0 = top(c), d = s - c.m.dan, tw = 640, th = 200, x = c.x ?? 372, y = c.y ?? y0 + (1045 - y0) * 0.5 - th / 2, h = d >= 0, va = vaCua(c, c.m.dan), cach = va ? conCach(s, va.t, 60) : 0, yen = !!va || !!c.nghiem;
  const sq = yen ? 1 : h ? 1 - 0.1 * Math.exp(-d / 0.09) * Math.cos(d * 30) : 1.35;
  return (
    <>
      <div style={noVao(s, c.t)}><Photo n={c.anh} s={s} t0={c.t} t1={c.het} style={abs(48, y0, 984, 1045 - y0)} pos={c.pos} z={[1.03, 1.1]} /></div>
      {s >= c.m.dan - (va ? 0.24 : 0.12) && <div style={{ ...abs(x, y - cach, tw, th), background: T[(c.mau || 'A') as Tone].c, borderRadius: 26, border: `8px solid ${WH}`, boxSizing: 'border-box', boxShadow: h ? '0 10px 20px rgba(60,40,20,0.3)' : '0 40px 60px rgba(60,40,20,0.25)', ...mid, opacity: cl((d + (va ? 0.24 : 0.12)) / (va ? 0.1 : 0.06)), transform: `rotate(${(-4 + (h || yen ? 0 : 6 * -d)).toFixed(2)}deg) scale(${(h || yen ? sq : lerp(1.35, 1, eo((d + 0.12) / 0.12))).toFixed(4)})` }}>
        <span style={{ fontSize: vuaCo(92, c.nhan, 560, 46), fontWeight: 900, color: '#FFF', whiteSpace: 'nowrap' }}>{c.nhan}</span>
        {[[-50, 8, -38], [tw - 100, 8, 36]].map(([a, b, r], i) => <div key={i} style={{ ...abs(a, b - 26, 130, 44), background: 'rgba(246,220,160,0.88)', transform: `rotate(${r}deg)`, boxShadow: '0 2px 5px rgba(60,40,20,0.2)' }} />)}
      </div>}
      {c.phu && <div style={{ ...abs(48, 1045 - 118, 984, 90), ...mid }}><div style={vao(s, c.m.phu, 'no')}><Pill t="B" size={50}><Nhan s={c.phu} c={T.B.c} /></Pill></div></div>}
    </>
  );
};

/* ---- 2-3 ảnh in đặt chồng lên nhau, mỗi ảnh 1 nhãn */
const ChongAnh: React.FC<KP> = ({ s, c }) => {
  const y0 = top(c), H = 1045 - y0, n = c.anhs.length, w = n > 2 ? 318 : 466, h = Math.min(H - 60, n > 2 ? 470 : w * 1.04);  // ảnh sau đè mép ảnh trước: scripts/khuon6.py (nhan_chong_anh, cùng hình học) dời / thu nhãn vào phần còn thấy
  return (
    <>
      <div style={{ ...abs(48, y0, 984, H), ...card((c.nen || 'Y') as Tone, 6) }} />
      {c.anhs.map((a: any, i: number) => {
        const t = c.m.anh[i], d = s - t; if (d < -0.02) return null;
        const k = eo(P(s, t, 0.3)), r = (i % 2 ? 4.5 : -4) + (i === 2 ? -3 : 0), x = 78 + i * ((924 - w) / Math.max(1, n - 1)), y = y0 + 26 + (i % 2) * (H - h - 52);
        return (
          <div key={i} style={{ ...abs(x, y, w, h), background: WH, borderRadius: 18, padding: 16, boxSizing: 'border-box', boxShadow: `0 ${lerp(50, 14, k)}px ${lerp(70, 28, k)}px rgba(60,40,20,0.28)`, opacity: cl((d + 0.02) / 0.08), transform: `translateY(${(-120 * (1 - k)).toFixed(1)}px) rotate(${lerp(r * 2.6, r, k).toFixed(2)}deg) scale(${(lerp(1.18, 1, k) + (c.nghiem ? 0 : 0.012 * ring(d - 0.3, 0.08, 30))).toFixed(4)})` }}>
            <div style={{ position: 'relative', width: '100%', height: h - 122, overflow: 'hidden', borderRadius: 10 }}><Img src={staticFile(a.anh)} style={{ width: '100%', height: '100%', objectFit: 'cover', objectPosition: a.pos || 'center', transform: `scale(${((1.02 + 0.014 * Math.max(0, d)) * nhipAnh(s)).toFixed(4)})` }} /></div>
            <div style={{ height: 88, ...mid, fontSize: coChu(c, 'anhs', vuaCo(n > 2 ? 46 : 54, a.nhan, w - 60, 34), i), fontWeight: 900, color: T[(a.mau || 'B') as Tone].dk, whiteSpace: 'nowrap', transform: `translateX(${coChu(c, 'anhsDx', 0, i)}px)` }}>{a.nhan}</div>
          </div>
        );
      })}
    </>
  );
};

/* ---- hai bên + một cần gạt: gạt sang bên phải chịu trách nhiệm */
const CongTac: React.FC<KP> = ({ s, c }) => {
  const k = gatK(s, c), kx = lerp(GAT_X0, GAT_X1, k), t = [c.t, c.m.hai];
  return (
    <>
      {c.hai.map((h: any, i: number) => {
        const on = i ? k : 1 - k, tt = t[i]; const x = 48 + i * 502; if (s < tt) return <div key={i} style={{ ...abs(x, 673, 482, 372), borderRadius: 30, border: '6px dashed #D8CDBB', boxSizing: 'border-box', background: 'rgba(255,253,249,0.6)', ...mid, fontSize: 150, fontWeight: 900, color: '#D8CDBB' }}>?</div>;
        return (
          <div key={i} style={{ ...abs(x, 673, 482, 372), borderRadius: 30, overflow: 'hidden', border: `7px solid ${on > 0.5 ? T[h.mau as Tone].c : '#D8CDBB'}`, boxSizing: 'border-box', boxShadow: SH, background: WH, ...vao(s, tt, 'no') }}>
            {h.anh ? <Img src={staticFile(h.anh)} style={{ position: 'absolute', width: '100%', height: '100%', objectFit: 'cover', objectPosition: h.pos || 'center', filter: `saturate(${lerp(0.25, 1, on)}) brightness(${lerp(1.06, 1, on)})`, transform: `scale(${((1.03 + 0.01 * (s - tt)) * nhipAnh(s)).toFixed(4)})` }} /> : <div style={{ position: 'absolute', inset: 0, ...mid }}><Ico k={h.hinh} s={210} col={T[h.mau as Tone].c} /></div>}
            <div style={{ position: 'absolute', left: 0, right: 0, bottom: 0, height: 104, background: T[h.mau as Tone].c, opacity: lerp(0.72, 1, on), ...mid, fontSize: vuaCo(56, h.chu, 430, 34), fontWeight: 900, color: T[h.mau as Tone].on, whiteSpace: 'nowrap' }}>{h.chu}</div>
          </div>
        );
      })}
      {<div style={{ ...abs(48, 445, 984, 208), ...card(k > 0.5 ? (c.hai[1].mau as Tone) : 'N', 6), ...noVao(s, c.t) }}>
        <div style={{ ...abs(GAT_X0 - 48 - 90, GAT_Y - 445 - 52, GAT_X1 - GAT_X0 + 180, 104), borderRadius: 60, background: k > 0.5 ? T[c.hai[1].mau as Tone].c : '#CFC4B2', boxShadow: 'inset 0 6px 14px rgba(40,30,20,0.3)', ...mid }}>
          <span style={{ position: 'absolute', right: 150, left: 40, textAlign: 'center', fontSize: vuaCo(56, c.ket, 400, 34), fontWeight: 900, color: '#FFF', whiteSpace: 'nowrap', opacity: cl((s - c.m.ket) / 0.12) }}>{c.ket}</span>
          {k < 0.3 && c.truoc && <span style={{ position: 'absolute', left: 150, right: 40, textAlign: 'center', fontSize: vuaCo(52, c.truoc, 400, 34), fontWeight: 900, color: INK, whiteSpace: 'nowrap', opacity: (1 - k * 3.3) * cl((s - (c.m.truoc ?? c.t)) / 0.12) }}>{c.truoc}</span>}
        </div>
        <div style={{ ...abs(kx - 48 - 66, GAT_Y - 445 - 66, 132, 132), borderRadius: 90, background: 'radial-gradient(circle at 36% 30%, #FFFFFF, #E9DFD0 70%, #CDBFA9)', border: `7px solid ${INK}`, boxSizing: 'border-box', boxShadow: '0 12px 20px rgba(40,30,20,0.35)' }} />
      </div>}
    </>
  );
};

/* ---- 10 cọc tiền, đẩy 1 cọc tách riêng */
const Coc: React.FC<{ x: number; y: number; n?: number; w?: number }> = ({ x, y, n = 6, w = 66 }) => <>{Array.from({ length: n }, (_, j) => <div key={j} style={{ ...abs(x - w / 2, y - 26 - j * 19, w, 28), borderRadius: 14, background: 'linear-gradient(180deg,#FBE3A6,#E3AC45 55%,#B07C1E)', border: '3px solid #8A5E12', boxSizing: 'border-box' }} />)}</>;
const ChiaXu: React.FC<KP> = ({ s, c }) => {
  const n = 10, k = xuK(s, c), y = 806, h = eio(P(s, c.m.pct - 0.05, 0.4));
  return (
    <>
      <div style={{ ...abs(48, 445, 984, 600), ...card('Y', 6), ...noVao(s, c.t) }} />
      <div style={{ ...abs(80, 468, 920, 150), display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 34 * h }}>
        <span style={{ fontSize: vuaCo(68, c.tieuDe, 560, 40), fontWeight: 900, color: INK, whiteSpace: 'nowrap' }}><Nhan s={c.tieuDe} /></span>
        <div style={{ width: 330 * h, height: 150, ...mid, overflow: 'visible' }}>{s >= c.m.pct && <span style={{ ...vao(s, c.m.pct, 'so'), fontSize: vuaCo(128, c.pct, 320, 70), fontWeight: 900, color: A, whiteSpace: 'nowrap', letterSpacing: -4 }}>{c.pct}</span>}</div>
      </div>
      {Array.from({ length: n }, (_, i) => { const t = c.t + 0.18 + i * 0.05, x = 112 + i * 74 + (i === n - 1 ? XU_DAY * k : 0), v = eo(P(s, t, 0.26)); return s >= t && <div key={i} style={{ position: 'absolute', inset: 0, transform: `translateY(${(-60 * (1 - v)).toFixed(1)}px)`, opacity: v }}><Coc x={x} y={y} /></div>; })}
      <div style={{ ...abs(76, y + 6, 928, 8), borderRadius: 6, background: '#D8B873' }} />
      <div style={{ ...abs(76, y + 84, 660, 130), ...mid, gap: 18 }}><div style={{ display: 'flex', alignItems: 'center', gap: 20, ...vao(s, c.m.tong, 'no') }}><span style={{ fontSize: 44, fontWeight: 900, color: SUB }}>{c.tong[0]}</span><span style={{ fontSize: vuaCo(70, c.tong[1], 380, 44), fontWeight: 900, color: INK, whiteSpace: 'nowrap' }}>{c.tong[1]}</span></div></div>
      {k > 0.5 && <div style={{ ...abs(744, y + 76, 276, 146), ...mid }}><div style={{ width: 276, height: 140, borderRadius: 26, background: A, color: '#FFF', display: 'flex', flexDirection: 'column', ...mid, ...vao(s, c.m.tach + 0.12, 'nay') }}><span style={{ fontSize: 38, fontWeight: 900, lineHeight: 1.1 }}>{c.tach[0]}</span><span style={{ fontSize: vuaCo(64, c.tach[1], 250, 40), fontWeight: 900, lineHeight: 1.1, whiteSpace: 'nowrap' }}>{c.tach[1]}</span></div></div>}
    </>
  );
};

/* ---- ảnh lớn + dải số ở dưới */
const AnhSo: React.FC<KP> = ({ s, c }) => {
  const y0 = top(c), h = 226 * eio(P(s, c.m.so - 0.1, 0.4)), H = 1045 - y0;
  return (
    <>
      <div style={noVao(s, c.t)}><Photo n={c.anh} s={s} t0={c.t} t1={c.het} style={abs(48, y0, 984, H - h - (h > 1 ? 18 : 0))} pos={c.pos} /></div>
      {c.tag && <div style={{ ...abs(82, y0 + 30), ...vao(s, c.m.tag ?? c.t + 0.2, 'no') }}><Pill solid t={(c.tagMau || 'B') as Tone} size={coChu(c, 'tag', 48)}>{c.tag}</Pill></div>}
      {h > 1 && <div style={{ ...abs(48, 1045 - h, 984, h), ...card((c.mau || 'A') as Tone, 6), overflow: 'hidden' }}><div style={{ position: 'absolute', left: 0, right: 0, top: 0, height: 214, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 34 }}><span style={{ ...vao(s, c.m.so, 'so'), fontSize: coChu(c, 'so', vuaCo(168, c.so, 480, 80)), fontWeight: 900, color: T[(c.mau || 'A') as Tone].c, letterSpacing: -5, whiteSpace: 'nowrap' }}>{c.so}</span><span style={{ fontSize: coChu(c, 'nhan', 52), fontWeight: 900, color: INK, lineHeight: 1.12, whiteSpace: 'pre', ...vao(s, c.m.so + 0.16, 'no') }}>{c.nhan}</span></div></div>}
    </>
  );
};

/* ---- ảnh + các cột tiền mọc dần. Chiều cao cột do scripts/khuon6.py tính đúng tỉ lệ số (c.bo); số và tên nằm dưới chân cột nên cú ngồi lên đầu cột không che số.
   Ảnh đổi chỗ 2 lần: đầy khung -> lùi về ô trên các cột thấp (hoặc bên trái) -> nhường chỗ cho tổng */
const CongDon: React.FC<KP> = ({ s, c }) => {
  const B = c.bo, day = B.day, k = eio(P(s, c.m.cot[0] - 0.3, 0.44)), [ax, ay, aw, ah] = B.anh, tk = c.tong ? eio(P(s, c.m.tong - 0.06, 0.34)) : 0, tt = B.tren ? ah : 210;
  const chon = Math.min(...c.cot.map((b: any, i: number) => vuaCo(76, b.so, B.cot[i].w - 14, 40))), ten = Math.min(...c.cot.map((b: any, i: number) => vuaCo(46, b.chu, B.cot[i].w + 22, 30)));
  return (
    <>
      <div style={{ ...abs(48, 445, 984, 600), ...card('A', 6), ...noVao(s, c.t) }} />
      {k > 0.5 && <div style={{ ...abs(76, 462, 928, 78), ...mid, fontSize: vuaCo(60, c.tieuDe, 900, 38), fontWeight: 900, color: INK, whiteSpace: 'nowrap', ...vao(s, c.m.cot[0] - 0.06, 'no') }}><Nhan s={c.tieuDe} /></div>}
      {k > 0.5 && <div style={{ ...abs(76, day, 928, 7), borderRadius: 5, background: '#C9B9A2' }} />}
      {c.cot.map((b: any, i: number) => {
        const t = c.m.cot[i], moc = B.moc?.[i] ?? t, q = B.cot[i], h = q.h * boT(s, moc, 0.42, 1.3), m = b.mau as Tone;
        return s >= moc && (
          <React.Fragment key={i}>
            <div style={{ ...abs(q.x, day - h, q.w, Math.max(0, h)), borderRadius: '18px 18px 0 0', background: q.ro ? `repeating-linear-gradient(135deg, ${T[m].tint} 0 16px, ${T[m].mid} 16px 32px)` : `repeating-linear-gradient(180deg, ${T[m].c} 0 26px, ${T[m].dk}33 26px 29px), ${T[m].c}`, border: `4px ${q.ro ? 'dashed' : 'solid'} ${T[m].dk}`, borderBottom: 'none', boxSizing: 'border-box' }} />
            <div style={{ ...abs(q.x - 12, day + 12, q.w + 24, 86), ...mid, fontSize: chon, fontWeight: 900, color: T[m].dk, whiteSpace: 'nowrap', ...vao(s, t + 0.06, 'so') }}>{b.so}</div>
            <div style={{ ...abs(q.x - 12, day + 98, q.w + 24, 58), ...mid, fontSize: ten, fontWeight: 900, color: INK, whiteSpace: 'nowrap', ...vao(s, t + 0.12, 'no') }}>{b.chu}</div>
          </React.Fragment>
        );
      })}
      {(tk < 1 || !B.tren) && <div style={{ position: 'absolute', inset: 0, opacity: B.tren ? 1 - tk : 1, ...(k === 0 ? noVao(s, c.t) : {}) }}><Photo n={c.anh} s={s} t0={c.t} t1={c.het} style={abs(lerp(48, ax, k), lerp(445, ay, k), lerp(984, aw, k), lerp(600, ah, k))} pos={c.pos} z={[1.04, 1.2]} /></div>}
      {c.tong && s >= c.m.tong && <div style={{ ...abs(ax, ay, aw, tt), ...vao(s, c.m.tong, 'nay') }}><div style={{ width: '100%', height: '100%', borderRadius: 30, background: A, color: '#FFF', ...mid, flexDirection: 'column', gap: 6, boxShadow: SH }}><span style={{ fontSize: vuaCo(56, c.tong[0], aw - 40, 30), fontWeight: 900, lineHeight: 1.12 }}>{c.tong[0]}</span><span style={{ fontSize: vuaCo(120, c.tong[1], aw - 50, 44), fontWeight: 900, lineHeight: 1.06, whiteSpace: 'nowrap' }}>{c.tong[1]}</span></div></div>}
    </>
  );
};

/* ---- tóm 3 ý: ba thẻ úp lật ngửa từng cái theo lời */
const BaTheLat: React.FC<KP> = ({ s, c }) => (
  <>{c.o.map((o: any, i: number) => {
    const x = 48 + i * 334, t = c.m.o[i], k = eio(P(s, t - 0.08, 0.34)), a = 180 * (1 - k), m = o.mau as Tone, f = a < 90, y0 = top(c);
    return (
      <div key={i} style={{ ...abs(x, y0, 316, 1045 - y0), perspective: 1400, ...vao(s, c.t + 0.04 + i * 0.07, 'no') }}>
        <div style={{ position: 'absolute', inset: 0, borderRadius: 32, border: `7px solid ${f ? T[m].c : '#B9AB96'}`, background: f ? `linear-gradient(170deg,#FFFCF6,${T[m].tint})` : `repeating-linear-gradient(45deg,#F2E8D8 0 22px,#E9DCC7 22px 44px)`, boxSizing: 'border-box', boxShadow: SH, transform: `rotateY(${(f ? a : a - 180).toFixed(1)}deg) scale(${(1 + 0.07 * Math.sin(Math.PI * k)).toFixed(4)})`, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 30 }}>
          {f ? <>
            <div style={{ width: 176, height: 176, borderRadius: 48, background: T[m].c, ...mid }}><Ico k={o.hinh} s={126} col={T[m].on} /></div>
            <div style={{ fontSize: Math.min(...o.chu.split('\n').map((z: string) => vuaCo(54, z, 270, 34))), fontWeight: 900, color: INK, textAlign: 'center', lineHeight: 1.14, whiteSpace: 'pre' }}>{o.chu}</div>
          </> : <div style={{ fontSize: 190, fontWeight: 900, color: '#B9AB96' }}>{i + 1}</div>}
        </div>
      </div>
    );
  })}</>
);

/* ---- kết: điện thoại mở trang nhóm + bong bóng hỏi đáp */
const DienThoai: React.FC<KP> = ({ s, c }) => {
  const mo = c.m.gui < c.m.link ? c.m.gui - 0.25 : c.m.link, k = eio(P(s, mo - 0.1, 0.4)), px = lerp(330, 84, k), nut = s >= c.m.nut + 0.5;
  const bx = 540;
  return (
    <>
      <div style={{ ...abs(48, 445, 984, 600), ...card('G', 6), ...noVao(s, c.t) }} />
      <div style={{ ...abs(px, 466, 420, 558), borderRadius: 52, background: '#24262B', padding: 14, boxSizing: 'border-box', boxShadow: '0 20px 40px rgba(30,30,40,0.35)', ...vao(s, c.t + 0.08, 'no') }}>
        <div style={{ position: 'relative', width: '100%', height: '100%', borderRadius: 40, background: WH, overflow: 'hidden' }}>
          <Img src={staticFile(c.anh)} style={{ width: '100%', height: 200, objectFit: 'cover', objectPosition: c.pos || 'center', transform: `scale(${(1.03 + 0.012 * (s - c.t)).toFixed(4)})` }} />
          <div style={{ ...abs(146, 144, 100, 100), borderRadius: 60, background: T.Y.mid, border: `6px solid ${WH}`, overflow: 'hidden', ...mid }}><Img src={staticFile(`${V.cu.nguoc_nhin.src}_closed.png`)} style={{ height: 140, marginTop: 28 }} /></div>
          <div style={{ ...abs(10, 258, 372, 120), ...mid, flexDirection: 'column', fontSize: Math.min(vuaCo(46, c.ten[0], 350, 32), vuaCo(46, c.ten[1], 350, 32)), fontWeight: 900, color: INK, lineHeight: 1.16, whiteSpace: 'nowrap' }}><div>{c.ten[0]}</div><div>{c.ten[1]}</div></div>
          {s >= c.m.nut && <div style={{ ...abs(26, 396, 340, 104), ...vao(s, c.m.nut, 'nay') }}><div style={{ width: '100%', height: '100%', borderRadius: 28, background: nut ? T.G.dk : T.G.c, ...mid, gap: 14, fontSize: vuaCo(46, c.nut, 260, 32), fontWeight: 900, color: '#FFF', whiteSpace: 'nowrap', transform: `scale(${pulse(s, c.m.nut + 0.5, -0.07, 0.3)})` }}>{nut && <Ico k="check" s={50} col="#FFF" />}{c.nut}</div></div>}
        </div>
      </div>
      {s >= mo && <div style={{ ...abs(bx - 14, 470, 480, 550), display: 'flex', flexDirection: 'column', justifyContent: 'center' }}>
        <Gr s={s} t={c.m.link} h={118}><Pill t="B" size={42} style={{ padding: '9px 20px' }}><Ico k="link" s={50} col={T.B.c} /><span style={{ whiteSpace: 'pre' }}><Nhan s={c.link} c={T.B.c} /></span></Pill></Gr>
        <Gr s={s} t={c.m.gui} h={176}><div style={{ background: T.B.c, borderRadius: '30px 30px 6px 30px', padding: '16px 26px', fontSize: 44, fontWeight: 900, color: '#FFF', lineHeight: 1.16, whiteSpace: 'pre' }}>{c.hoi}</div></Gr>
        <Gr s={s} t={c.m.tra} h={190}><div style={{ background: T.G.tint, border: `5px solid ${T.G.c}`, borderRadius: '30px 30px 30px 6px', padding: '12px 26px', color: INK, fontSize: 44, fontWeight: 900, lineHeight: 1.2, whiteSpace: 'pre' }}><div style={{ fontSize: 38, color: T.G.dk }}>{c.tra[0]}</div>{c.tra[1]}</div></Gr>
      </div>}
    </>
  );
};
export const THE_MOI: Record<string, React.FC<KP>> = { keo_rem: KeoRem as React.FC<KP>, soi_hoa_don: SoiHoaDon, nhan_dan: NhanDan, chong_anh: ChongAnh, cong_tac: CongTac, chia_xu: ChiaXu, anh_so: AnhSo, cong_don: CongDon, ba_the_lat: BaTheLat, dien_thoai: DienThoai, lat_mo: LatMo as React.FC<KP>, dan_mo: DanMo as React.FC<KP>, binh_luan: BinhLuan, thiep_moi: ThiepMoi };
