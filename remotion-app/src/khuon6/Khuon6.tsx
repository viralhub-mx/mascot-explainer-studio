// KHUÔN v6 (bật bằng "khuon": "v6" trong episode.json): đề mục + thẻ + phụ đề vệt bút dạ + cú + cảnh búa.
// Khối đề mục và thẻ vẽ ở toạ độ gốc rồi thu K lần và kéo lên, nên 18 % đáy luôn sạch.
import React from 'react';
import { AbsoluteFill, Audio, staticFile, useCurrentFrame } from 'remotion';
import TOK from '../design_tokens.json';
import { paperBackground } from '../MascotExplainer';
import { A, abs, BG, Canh, cl, CS, eio, eo, F, GOC, HL, IN, INK, lerp, LON, mid, P, SH, T, V, vuaCo, nhipMay } from './nen';
import { BAN_LIEN, BUA, BUA_S, blinkAt, Buc, CanhBan, coBan, dangBay, dangBua, DAY, judge, K, mouthOpen, OW, Owl, owlState, Shadow, Y0, Y1 } from './cu';
import { AnhThe, BangLat, BaO, DongTien, GiuLai, HoaDon, KP, Lech, Lich, mixHex, Nhom, Phieu, SoHai, TheLat, XeGiay } from './the';
import { THE_MOI } from './the_moi';
import { ConDau, VetMuc } from './dau';
import { lunThe, moPhu } from './luc';
import { AnhLon, coMuc, DAY_GOC, GhimNhom } from './anh_lon';
import { DoanPhim } from '../doan_phim/DoanPhim';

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
Object.assign(POLY, {
  doc: [[11, 5], [29, 5], [38, 14], [38, 43], [30, 43], [24, 43], [18, 43], [11, 43], [11, 32], [11, 22]],
  user: [[24, 6], [32, 11], [32, 20], [28, 25], [39, 31], [42, 42], [6, 42], [9, 31], [20, 25], [16, 20], [16, 11]],
  pct: [[12, 40], [6, 34], [30, 6], [38, 6], [42, 14], [18, 42]],
  warn: [[24, 5], [44, 41], [34, 41], [24, 41], [14, 41], [4, 41]],
  card: [[5, 12], [9, 9], [39, 9], [43, 12], [43, 36], [39, 39], [9, 39], [5, 36]],
  globe: [[24, 5], [37, 11], [43, 24], [37, 37], [24, 43], [11, 37], [5, 24], [11, 11]],
} as Record<string, Pt[]>);
const NP = 120;
const samp = (p: Pt[]): Pt[] => { const L = p.map((a, i) => { const b = p[(i + 1) % p.length]; return Math.hypot(b[0] - a[0], b[1] - a[1]); }), tot = L.reduce((a, b) => a + b, 0); return Array.from({ length: NP }, (_, n) => { let d = (n / NP) * tot, i = 0; while (d > L[i]) { d -= L[i]; i++; } const a = p[i], b = p[(i + 1) % p.length], k = d / L[i]; return [lerp(a[0], b[0], k), lerp(a[1], b[1], k)]; }); };
const SP: Record<string, Pt[]> = Object.fromEntries(Object.entries(POLY).map(([k, v]) => [k, samp(v)]));
const Header: React.FC<{ s: number }> = ({ s }) => {
  const L = V.canh.filter((x) => x.muc && x.mucMoi); let i = 0; L.forEach((x, j) => { if (s >= x.t + 0.04) i = j; });
  const cur = L[i].muc!, prev = L[Math.max(0, i - 1)].muc!;
  const t = L[i].t + 0.04, k = i ? eio((s - t) / 0.42) : 1, q = i ? eio((s - t) / 0.42) : 1;
  const a = SP[prev.hinh], b = SP[cur.hinh], pts = a.map((p, j) => `${lerp(p[0], b[j][0], k).toFixed(2)},${lerp(p[1], b[j][1], k).toFixed(2)}`).join(' ');
  const col = mixHex(T[prev.mau].c, T[cur.mau].c, k), tint = mixHex(T[prev.mau].tint, T[cur.mau].tint, k);
  const row = (x: typeof cur, dy: number, live: boolean) => (
    <div style={{ position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', transform: `translateY(${dy.toFixed(1)}px)` }}>
      <div style={{ width: x.so ? 148 : 34, flex: 'none', textAlign: 'center', fontSize: 86, fontWeight: 900, color: A, letterSpacing: -2, lineHeight: 1 }}>{x.so}</div>
      <div style={{ width: 128, flex: 'none' }} />
      <div style={{ fontSize: x.co ?? vuaCo(F.h2, x.ten, x.so ? 520 : 640, 40), fontWeight: 900, color: INK, whiteSpace: 'nowrap' }}><HL s={live ? s : 999} t={t + 0.45} tone={x.mau}>{x.ten}</HL></div>
    </div>
  );
  const icoX = lerp(prev.so ? 148 : 34, cur.so ? 148 : 34, k);
  const MS = V.canh.filter((x) => x.mucMoi && x.muc?.so).map((x) => x.muc!), n = cur.cham === 'het' ? 99 : cur.cham || 0;
  return (
    <div style={{ ...abs(48, 285, 984, 136), background: `linear-gradient(170deg,#FFFCF6,${tint})`, borderRadius: 30, border: `5px solid ${col}`, boxShadow: SH, boxSizing: 'border-box', overflow: 'hidden' }}>
      {k < 1 && row(prev, -140 * q, false)}{row(cur, k < 1 ? 140 * (1 - q) : 0, true)}
      <div style={{ ...abs(icoX, 14, 100, 100), borderRadius: 26, background: '#FFF', boxShadow: '0 6px 14px rgba(70,45,20,0.12)', ...mid, transform: `scale(${(1 + 0.12 * Math.sin(Math.PI * k)).toFixed(3)})` }}><svg width={78} height={78} viewBox="0 0 48 48"><polygon points={pts} fill={col} stroke={col} strokeWidth={2.5} strokeLinejoin="round" /></svg></div>
      <div style={{ position: 'absolute', right: 34, top: 0, bottom: 0, display: 'flex', alignItems: 'center', gap: 12 }}>
        {n > 0 && MS.map((x, q) => <div key={q} style={{ width: q + 1 === n ? 54 : 24, height: 24, borderRadius: 20, background: q + 1 <= n ? T[x.mau].c : '#E6DDCD' }} />)}
      </div>
    </div>
  );
};

/* ================================================================== PHỤ ĐỀ */
const CAPY = GOC ? 1062 : LON?.phu_de_y ?? 960, CAPH = GOC ? 160 : 136;
const GLUE = V.glue;
const capBreak = (t: string) => GLUE.reduce((a, g) => a.replace(new RegExp(g, 'gi'), (x) => x.replace(/ /g, '\u00a0')), t);
const Caption: React.FC<{ s: number; i: number; dx?: number }> = ({ s, i, dx = 0 }) => {
  // như AnimatedCaption (MascotExplainer.tsx) của khuôn cũ: từ khoá màu cam, vệt bút dạ 26 % cao 34 % quét trái sang phải 0,3 s đúng lúc đọc tới từ
  const T2 = !GOC && V.bua?.cau === i ? V.bua.tach : undefined, bo = T2 && s >= T2.t ? T2.tu : 0; // câu búa 2 dòng: từ vế sau chỉ còn 1 dòng, đầu búa giơ cao không chạm chữ
  const c = V.caps[i - 1], toks = c.text.split(' '), low = c.text.toLowerCase(), at = (g: string) => { const o: [number, number][] = []; let p = low.indexOf(g.toLowerCase()); while (p >= 0) { o.push([p, p + g.length]); p = low.indexOf(g.toLowerCase(), p + g.length); } return o; };
  const hl = c.hl.flatMap(at), gl = GLUE.concat(c.hl).flatMap(at), pos: number[] = []; toks.reduce((p, k) => { pos.push(p); return p + k.length + 1; }, 0);
  const y = i === 1 && !V.bua?.dau ? 0 : (1 - eo((s - c.start + 0.12) / 0.2)) * 12;
  const body = (halo: boolean) => {
    const out: React.ReactNode[] = []; let cur: React.ReactNode[] = [];
    toks.forEach((k, j) => {
      if (j < bo) return;
      const a = pos[j], e = a + k.length, h = hl.some(([p, q]) => a < q && e > p), mk = h && !halo ? eo((s - c.words[j].start) / 0.3) : 0;
      cur.push(<span key={j} style={{ display: 'inline-block', marginRight: j < toks.length - 1 ? '0.27em' : 0, color: halo ? BG : h ? A : INK, backgroundImage: h && !halo ? 'linear-gradient(rgba(204,107,73,0.26), rgba(204,107,73,0.26))' : undefined, backgroundRepeat: 'no-repeat', backgroundPosition: '0 88%', backgroundSize: `${(mk * 100).toFixed(1)}% 34%`, borderRadius: 6 }}>{k}</span>);
      if (!gl.some(([p, q]) => p < e && q > e)) { out.push(<span key={`g${j}`} style={{ whiteSpace: 'nowrap', display: 'inline-block' }}>{cur}</span>); cur = []; }
    });
    return out;
  };
  const st: CS = { gridArea: '1/1', fontSize: F.cap, fontWeight: 900, lineHeight: 1.26, letterSpacing: -0.3, textWrap: 'balance' as any };
  const L = V.canh.find((x) => x.lon && x.cau?.includes(i))?.lon; // cảnh tràn khung: phụ đề đứng cạnh cú
  if (L) { const z: CS = { ...st, fontSize: L.co, textAlign: 'left', width: L.w }; return <div style={{ ...abs(L.x + dx, L.y, L.w), zIndex: 90, transform: `translateY(${y.toFixed(1)}px)` }}><div style={{ display: 'grid' }}><div style={{ ...z, color: BG, WebkitTextStroke: `20px ${BG}`, strokeLinejoin: 'round' } as CS}>{body(true)}</div><div style={z}>{body(false)}</div></div></div>; }
  return (
    <div style={{ ...abs(54 + dx, CAPY - (!GOC && V.bua?.cau === i ? V.bua.phu?.nang[bo ? 1 : 0] ?? 0 : 0), 972, CAPH), ...mid, textAlign: 'center', zIndex: 90, transform: `translateY(${y.toFixed(1)}px)` }}>
      <div style={{ display: 'grid' }}><div style={{ ...st, color: BG, WebkitTextStroke: `20px ${BG}`, strokeLinejoin: 'round' } as CS}>{body(true)}</div><div style={st}>{body(false)}</div></div>
    </div>
  );
};

/* ================================================================== GHÉP */
/** câu búa dài: phụ đề dời lên nên thẻ thu lại vừa đủ (mép trên đứng yên) trước khi phụ đề hiện, trả lại cỡ cũ lúc bàn trượt xuống */
const thuThe = (s: number) => { const the = V.bua?.phu?.the; return the ? lerp(1, the, eio(P(s, BUA_S - 0.42, 0.25)) * (1 - eio(P(s, BUA.out, 0.34)))) : 1; };
const TR = 0.44;
const VIEW: Record<string, React.FC<KP>> = {
  xe_giay: XeGiay, ba_o: BaO, anh_the: AnhThe, bang_lat: BangLat, hoa_don: HoaDon, lich: Lich, giu_lai: GiuLai, dong_tien: DongTien, phieu: Phieu, the_lat: TheLat, lech: Lech, so_hai: SoHai, nhom: Nhom, ...THE_MOI, anh_lon: AnhLon, ghim_nhom: GhimNhom,
  doan_phim: ({ s, c }) => <DoanPhim p={c.phim} s={s} />,
};
const MoDau: React.FC<{ s: number; c: Canh; ending?: boolean }> = (p) => { const X = VIEW[p.c.kieu] as React.FC<KP & { ending?: boolean }>; return <X {...p} />; };
VIEW.lap = ({ s }) => <MoDau s={s} c={V.canh[0]} ending />; // tấm mở đầu trượt vào lại để video lặp liền
export const DS_KIEU = Object.keys(VIEW);
/** một cảnh: thẻ, vết mực của con dấu (nằm trên thẻ, dời cùng thẻ) */
const MotCanh: React.FC<KP> = ({ s, c }) => { const X = VIEW[c.kieu]; return <><X s={s} c={c} /><VetMuc s={s} c={c} /></>; };
/** đổi cảnh: cảnh cũ rút đi, cảnh mới chỉ lộ ra ở phần vừa trống và mới có đúng phần tử đầu tiên (nở ra), không trượt nguyên khối đã đủ nội dung */
const Stage: React.FC<{ s: number; focus: number }> = ({ s, focus }) => {
  const SC = V.canh; let i = 0; SC.forEach((x, j) => { if (s >= x.t) i = j; });
  const cur = SC[i], tr = SC[i - 1], co = coMuc(cur), loop = cur.kieu === 'lap', k = i === 0 ? 1 : eio((s - cur.t) / (loop ? TR : 0.36)), U = cur.huong === 'U', R = cur.huong === 'R', ng = R ? -1 : 1, dau = co && !coMuc(tr);
  const hx = ng * (dau ? (1 - k) * 1080 : loop || (cur.lon && !co) ? -k * 1080 : 0), [lx, ly] = lunThe(s, cur), mo = Math.max(focus, moPhu(s)), showH = (co || (loop && i > 0 && !(tr.lon && !coMuc(tr)))) && !(loop && k >= 1), raH = !!cur.lon && !co && coMuc(tr) && k < 1, top = dau || loop || !co || tr?.lon ? (tr?.lon ? -20 : 0) : 430;
  // cảnh tràn khung (lon) rộng hơn khối thẻ 60 px mỗi bên và cao từ mép trên màn hình, nên vùng cắt và quãng trượt cũng rộng hơn
  const DY = cur.lon ? DAY_GOC + 20 : cur.muc ? 640 : 790, day = cur.lon ? DAY_GOC : 1056, xa = cur.lon ? 1200 : 1080, ben = cur.lon ? -60 : 0, duoi = cur.lon ? 1920 - DAY_GOC : co ? 858 : 0;
  const DYc = tr?.lon ? DAY_GOC + 20 : DY, xc = tr?.lon || cur.lon ? 1200 : 1080, bc = tr?.lon ? -60 : 0;
  return (
    <>
      <AbsoluteFill style={{ zIndex: focus > 0.01 ? 60 : undefined }}>
        <AbsoluteFill style={lx || ly ? { transform: `translate(${lx.toFixed(2)}px,${ly.toFixed(2)}px)` } : undefined}><AbsoluteFill style={k < 1 || cur.lon || (co && !loop) ? (loop ? { transform: `translateX(${((1 - k) * 1080).toFixed(1)}px)` } : { clipPath: U ? `inset(${(k < 1 ? day - DY * k : cur.lon ? -20 : 0).toFixed(1)}px ${ben}px ${duoi}px ${ben}px)` : `inset(${cur.lon ? -20 : 0}px ${R ? (ben + xa * (1 - k)).toFixed(1) : ben}px ${duoi}px ${R ? ben : (ben + xa * (1 - k)).toFixed(1)}px)` }) : undefined}><MotCanh s={s} c={cur} /></AbsoluteFill></AbsoluteFill>
        <ConDau s={s} c={cur} tren={cur.muc ? 430 : 270} />
        {k < 1 && i > 0 && <AbsoluteFill style={{ clipPath: `inset(${top}px ${bc}px ${tr.lon ? 1920 - DAY_GOC : U ? 1920 - 1056 : 0}px ${bc}px)` }}><AbsoluteFill style={{ transform: U ? `translateY(${(-DYc * k).toFixed(1)}px)` : `translateX(${(-ng * xc * k).toFixed(1)}px)` }}><MotCanh s={s} c={tr} /></AbsoluteFill></AbsoluteFill>}
      </AbsoluteFill>
      {(showH || raH) && <div style={{ position: 'absolute', inset: 0, transform: `translateX(${hx.toFixed(1)}px)`, filter: mo > 0.01 ? `blur(${(mo * 10).toFixed(2)}px)` : undefined, opacity: 1 - 0.22 * mo }}><Header s={s} /></div>}
    </>
  );
};
export const Khuon6: React.FC = () => {
  const s = useCurrentFrame() / 30 + (V.clip ? V.clip[0] : 0);
  const dau = !!V.bua?.dau; // búa mở màn: chưa đọc thì chưa có phụ đề
  let ci = 0; V.caps.forEach((c, j) => { if (s >= c.start - (V.bua && !dau && j === V.bua.cau ? 0.3 : V.bua && !dau && j === V.bua.cau - 1 ? 0.17 : dau && j === 0 ? 0 : 0.12)) ci = j + 1; });
  const mo = V.canh.find((x) => x.m?.ro && x.kieu === 'lech' && s > x.m.ro - 0.2 && s < x.het + 0.4), focus = mo ? 0.3 * eio(P(s, mo.m.ro - 0.12, 0.45)) * (1 - eio(P(s, mo.het - 0.02, 0.3))) : 0;
  const M = BUA, het = V.het, loop0 = V.canh.find((x) => x.kieu === 'lap')?.t ?? 1e9;
  const judging = dangBua(s), o: OW = judging ? judge(s) : owlState(s), d = s - M.hit, on = mouthOpen(s) && s < het + 0.1 && !(d > -0.2 && d < 0.5);
  const flying = dangBay(s), shake = d >= 0 && d < 0.26 ? Math.exp(-d / 0.07) * Math.cos(d * 95) : 0, desk = coBan(s), nm = nhipMay(s); // nhịp phóng cả khối thẻ: mép dưới đứng yên, không chạm phụ đề
  return (
    <AbsoluteFill style={{ backgroundColor: BG, ...paperBackground(s), fontFamily: TOK.font.family, color: INK, overflow: 'hidden' }}>
      {IN.voiceSrc && !V.clip && <Audio src={staticFile(IN.voiceSrc)} />}
      <AbsoluteFill style={{ transform: shake ? `translate(${(shake * 3).toFixed(1)}px,${(shake * 13).toFixed(1)}px) scale(1.012)` : undefined }}>
        {o.st.foot > ((V as any).neChu ? 1200 : 1100) && !(judging && !GOC && s > BUA_S + 0.2) && <Shadow st={o.st} />}
        {GOC ? <Stage s={s} focus={focus} /> : <AbsoluteFill style={{ zIndex: focus > 0.01 ? 60 : undefined, clipPath: `inset(0 0 ${1920 - DAY}px 0)` }}><AbsoluteFill style={{ transformOrigin: `540px ${Y0}px`, transform: `translateY(${Y1 - Y0 - (nm - 1) * 684}px) scale(${K * thuThe(s) * nm})` }}><Stage s={s} focus={focus} /></AbsoluteFill></AbsoluteFill>}
        <Buc s={s} />
        <div style={{ position: 'absolute', inset: 0, zIndex: o.z || 40, clipPath: o.clip || !(GOC || (BAN_LIEN && judging)) ? `inset(0 0 ${1920 - (o.clip || DAY)}px 0)` : undefined }}><Owl st={o.st} pose={o.pose} open={on} nhay={!flying && blinkAt(s) && !(judging && s > M.block)} /></div>
        {desk && <CanhBan s={s} />}
        {s < het + 0.24 && (ci > 0 || !dau) && <Caption s={s} i={Math.max(1, ci)} />}
        {s >= loop0 && !dau && <div style={{ position: 'absolute', inset: 0, zIndex: 90, transform: `translateX(${((1 - eio((s - loop0) / TR)) * 1080).toFixed(1)}px)` }}><Caption s={0} i={1} /></div>}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
