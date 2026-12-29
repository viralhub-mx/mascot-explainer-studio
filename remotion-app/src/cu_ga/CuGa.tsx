// Khuôn cu_ga: phim ghép từ dữ liệu (episodes/<id>/canh.json -> scripts/khuon_cu_ga.py -> props). Cắt thẳng giữa các cảnh, không mờ chồng.
import React from 'react';
import { AbsoluteFill, Audio, staticFile, useCurrentFrame } from 'remotion';
import TOK from '../design_tokens.json';
import { paperBackground } from '../MascotExplainer';
import { A, abs, BG, eo, IN, INK, lerp, mid, P } from '../khuon6/nen';
import { BuaMo, KET } from './co_dinh';
import { Canh, May, moMo, Quang, rung, San, sin, Tia, V, ViDu } from './hinh';
import { VeLop } from './lop';

export type CanhRieng = Record<string, React.FC<{ s: number; c: Canh }>>;

const Dien: React.FC<{ s: number; c: Canh; Rieng?: React.FC<{ s: number; c: Canh }> }> = ({ s, c, Rieng }) => {
  const m = c.may || {}, r = (m.rung || []).reduce((a: number, t: number) => a + rung(s, t, 1), 0), mo = moMo(s), n = c.nen || {};
  return <May z={lerp(m.tu ?? 1, m.den ?? 1, eo(P(s, c.t, m.giay ?? 0.4)))} fx={m.x ?? 540} fy={m.y ?? 1100} dx={r * 5 + (m.lac ? m.lac * sin(s * 70) * Math.exp(-(s - c.t) / 0.25) : 0)} dy={r * 12}>
    {n.dac && <div style={{ ...abs(-200, -400, 1480, 1974), background: `linear-gradient(${n.dac} 0, ${n.dac} 78%, rgba(246,211,178,0) 98%)` }} />}
    {n.tia && <Tia s={s} />}{n.quang && <Quang x={n.quang[0]} y={n.quang[1]} r={n.quang[2]} c={n.mau} />}{n.san && <San y={n.san} />}
    {Rieng && <Rieng s={s} c={c} />}
    {c.lop.map((l, i) => <VeLop key={i} l={l} s={s} mo={mo} />)}
  </May>;
};

const PhuDe: React.FC<{ s: number }> = ({ s }) => {
  const c = [...V.caps].reverse().find((x) => s >= x.start - (x === V.caps[0] ? 0 : 0.1)); // câu 1 đi ngay sau búa: chưa đọc thì chưa có phụ đề
  if (!c) return null;
  const toks = c.text.split(' '), pos: number[] = [], thap = c.text.toLowerCase();
  toks.reduce((p, k) => { pos.push(p); return p + k.length + 1; }, 0);
  const vung = (ds: string[]) => ds.flatMap((g) => { const o: [number, number][] = []; let i = thap.indexOf(g.toLowerCase()); while (g && i >= 0) { o.push([i, i + g.length]); i = thap.indexOf(g.toLowerCase(), i + 1); } return o; });
  const hl = vung(c.hl || []), dinh = [...(c.tachHl ? [] : hl), ...vung(V.glue || [])];
  const nhom: number[][] = [];
  toks.forEach((_, j) => { if (j && dinh.some(([a, b]) => pos[j] > a && pos[j] < b)) nhom[nhom.length - 1].push(j); else nhom.push([j]); });
  const ve = (j: number) => { const h = hl.some(([a, b]) => pos[j] >= a && pos[j] < b), mk = h ? eo((s - (c.words[j]?.start ?? c.start)) / 0.3) : 0; return <span key={j} style={{ display: 'inline-block', marginRight: j < toks.length - 1 ? '0.27em' : 0, color: h ? A : INK, backgroundImage: h ? 'linear-gradient(rgba(204,107,73,0.26), rgba(204,107,73,0.26))' : undefined, backgroundRepeat: 'no-repeat', backgroundPosition: '0 88%', backgroundSize: `${(mk * 100).toFixed(1)}% 34%`, borderRadius: 6 }}>{toks[j]}</span>; };
  return <div style={{ ...abs(54, 1408, 972, 142), ...mid, textAlign: 'center', transform: `translateY(${((1 - eo((s - c.start + 0.12) / 0.2)) * 12).toFixed(1)}px)` }}><div style={{ fontSize: c.co ?? 50, fontWeight: 900, lineHeight: 1.28, letterSpacing: -0.3, textWrap: 'balance' as any }}>{nhom.map((n) => <span key={n[0]} style={{ whiteSpace: 'nowrap', display: 'inline-block' }}>{n.map(ve)}</span>)}</div></div>;
};

export const taoCuGa = (rieng: CanhRieng): React.FC => () => {
  const s = useCurrentFrame() / 30 + (V.clip ? V.clip[0] : 0);
  const c = [...V.canh].reverse().find((x) => s >= x.t) || V.canh[0];
  if (!c) return null;
  const R = c.kieu === 'rieng' ? rieng[c.ve] : undefined;
  if (c.kieu === 'rieng' && !R) throw new Error(`khuôn cu_ga: canh_rieng.tsx không có cảnh "${c.ve}"`);
  const Ket = c.kieu === 'chu_ky' ? KET[c.ket] : undefined;
  return <AbsoluteFill style={{ backgroundColor: BG, ...paperBackground(s), fontFamily: TOK.font.family, color: INK, overflow: 'hidden' }}>
    <div style={{ ...abs(0, 0, 1080, c.kieu === 'chu_ky' ? 1920 : 1400), overflow: 'hidden' }}>
      {c.kieu === 'bua_mo' ? <BuaMo s={s} c={c} /> : Ket ? <Ket s={s} c={c} /> : <Dien s={s} c={c} Rieng={R} />}
    </div>
    {c.viDu && c.kieu !== 'bua_mo' && <ViDu />}
    <PhuDe s={s} />
    {!V.clip && IN.voiceSrc && <Audio src={staticFile(IN.voiceSrc)} />}
  </AbsoluteFill>;
};
