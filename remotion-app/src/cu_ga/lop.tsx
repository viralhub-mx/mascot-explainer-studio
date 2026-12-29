// Khuôn cu_ga: vẽ một lớp trong cảnh "dien". Danh sách lớp và trường khai: LOP trong scripts/khuon_cu_ga.py
import React from 'react';
import { Img, staticFile } from 'remotion';
import { DoanPhim } from '../doan_phim/DoanPhim';
import { abs, bo, eo, lerp, P, ring, Spark } from '../khuon6/nen';
import { ManHinh, nhanBam } from './man_hinh';
import { Ban, Bang, Bong, cho, Con, Den, Do, Hoi, K, Lop, LongBay, Mui, nhay, PhaoGiay, pic, Quang, sin, So, Tay, The, Tien, Tim, ToBay, Tru, V } from './hinh';

type D = { x: number; y: number; r: number };
/** động tác của nhân vật: cộng dồn vào vị trí. d = {k, tu, den, m} */
const dong = (ds: { k: string; tu: number; den: number; m: number }[], s: number, x: number): D => {
  const o: D = { x: 0, y: 0, r: 0 };
  ds.forEach(({ k, tu, den, m }) => {
    if (k === 'vao_trai') { o.x -= (x + 420) * (1 - eo(P(s, tu, 0.34))); return; }
    if (k === 'vao_phai') { o.x += (1500 - x) * (1 - eo(P(s, tu, 0.34))); return; }
    if (k === 'vao_tren') { const u = P(s, tu, 0.26); o.y -= s < tu + 0.26 ? 1500 * (1 - u * u) : 46 * nhay(s, tu + 0.26, 0.2); return; }
    if (k === 'ra_trai') { o.x -= (x + 420) * Math.pow(P(s, tu, 0.36), 2); return; }
    if (k === 'ra_phai') { o.x += (1500 - x) * Math.pow(P(s, tu, 0.36), 2); return; }
    if (s < tu || s >= den) return;
    if (k === 'nhun') { o.y -= 26 * m * Math.abs(sin((s - tu) * 7)); o.r += 1.5 * m * sin((s - tu) * 7); }
    if (k === 'run') { o.x += 4 * m * sin(s * 47); o.r += 1.5 * m * sin(s * 13); }
    if (k === 'giat') { o.y -= 96 * m * nhay(s, tu, 0.34) + 34 * m * nhay(s, tu + 0.34, 0.22); o.r += s < tu + 0.6 ? 3 * m * sin((s - tu) * 40) * (1 - (s - tu) / 0.6) : 0; }
    if (k === 'nhay') { o.y -= 88 * m * Math.abs(sin((s - tu) * 6.4)); o.r += 4 * m * sin((s - tu) * 6.4); }
    if (k === 'lac') o.r += 2.6 * m * sin((s - tu) * 5);
    if (k === 'gat') { const u = nhay(s, tu, 0.3) + nhay(s, tu + 0.36, 0.3); o.y += 14 * m * u; o.r += 4 * m * u; }
    if (k === 'giang') { o.x += 7 * m * sin(s * 55); o.r += 2 * m * sin(s * 60); }
  });
  return o;
};

export const VeLop: React.FC<{ l: Lop; s: number; mo: boolean }> = ({ l, s, mo }) => {
  if (s < l.tu || s >= l.den) return null;
  const t = l.no ? l.tu : -9, [x, y] = cho(l.di, s, l.x, l.y);
  switch (l.k) {
    case 'con': {
      const b = [...l.buoc].reverse().find((q: any) => s >= q.t) || l.buoc[0], d = dong(l.dong || [], s, x), bam = l.bam === undefined ? 0 : nhanBam(s, l.bam), H = b.H || l.H, chan = y + (b.dy || 0);
      return <>{l.bong !== false && <Bong x={x + d.x + (b.dx || 0)} y={chan + 6} w={H * 0.44 * (1 - Math.min(0.4, Math.max(0, -d.y) / 400))} />}
        <Con n={b.n} H={H} x={x + (b.dx || 0)} chan={chan} s={s} t={b.t > l.tu || l.no ? b.t : -9} dx={d.x + 16 * bam * (l.lat ? -1 : 1)} dy={d.y} r={d.r + (b.r || 0) + 1.6 * bam * (l.lat ? -1 : 1)} lat={b.lat ?? l.lat} clip={b.clip} mo={mo && l.noi !== false} /></>;
    }
    case 'do': { const d = dong(l.dong || [], s, x), z = bo(P(s, t, 0.26), 1.6); return <Do n={l.n} x={x + d.x} y={y + d.y} w={l.w * (l.no ? lerp(0.4, 1, z) : 1)} r={(l.r || 0) + d.r} lat={l.lat} />; }
    case 'anh': { const z = l.no ? lerp(0.8, 1, bo(P(s, t, 0.28), 1.4)) : 1; return <div style={{ ...abs(x - l.w / 2, y - l.h / 2, l.w, l.h), transform: `rotate(${l.r || 0}deg) scale(${z.toFixed(3)})`, background: '#E9DFD0', border: `10px solid ${K}`, borderRadius: 34, boxSizing: 'border-box', overflow: 'hidden', boxShadow: '0 12px 0 rgba(90,50,24,0.24)' }}>{l.cam ? <div style={{ ...abs(0, 0, l.w - 20, l.h - 20), background: '#FFF', transformOrigin: '50% 45%', transform: `scale(${(1 + l.troi * P(s, l.tu, 6)).toFixed(4)})` }}><Img src={staticFile(pic(l.n).src)} style={{ position: 'absolute', left: l.cam[1], top: l.cam[2], width: l.anh[0] * l.cam[0], height: l.anh[1] * l.cam[0], maxWidth: 'none' }} /></div>
      : <Img src={staticFile(pic(l.n).src)} style={{ width: '100%', height: '100%', objectFit: 'cover', transform: `scale(${(1.03 + 0.05 * P(s, l.tu, 6)).toFixed(4)})` }} />}</div>; }
    case 'doan': return <DoanPhim p={l.phim} s={s} vao={l.no ? l.tu : undefined} />;
    case 'so': return <So s={s} t={t} x={x} y={y} w={l.w} co={l.co} mau={l.mau}>{l.chu}</So>;
    case 'the': return <The s={s} t={t} x={x} y={y} co={l.co} mau={l.mau} r={l.r}>{l.chu}</The>;
    case 'bang': return <Bang s={s} t={t} x={x} y={y} w={l.w} h={l.h} co={l.co} mau={l.mau} nen={l.nen} r={l.r} dong={l.chu} />;
    case 'bien': return <div style={{ ...abs(x - l.w / 2, y, l.w, l.h), transformOrigin: '50% 0', transform: `translateY(${lerp(-640, 0, bo(P(s, l.tu, 0.32), 1.2)).toFixed(1)}px) rotate(${(1.6 * ring(s - l.tu - 0.2, 0.3, 12)).toFixed(2)}deg)` }}><Bang s={s} t={-9} x={l.w / 2} y={0} w={l.w} h={l.h} co={l.co} mau="#FFF" nen={l.mau} dong={l.chu} /></div>;
    case 'tru': return <Tru s={s} y={y} co={l.co} dong={l.dong} con={l.con} />;
    case 'tien': return <Tien s={s} t={t} x={x} chan={y} n={l.n} w={l.w} />;
    case 'to_bay': return <ToBay s={s} t={l.tu} x={x} y={y} n={l.n} san={1366} to={l.to} />;
    case 'long_bay': return <LongBay s={s} t={l.tu} x={x} y={y} n={l.n} san={1368} w={l.w} />;
    case 'tay': return <Tay x={x} y={y + (s > l.giat ? -70 * eo(P(s, l.giat, 0.2)) : 0)} r={s > l.giat ? 10 * sin((s - l.giat) * 20) : 0} phai={l.phai} cam={s >= l.giat} />;
    case 'no': return <Spark s={s} t={l.tu} x={x} y={y} dirs={l.huong} />;
    case 'hoi': return <Hoi s={s} t={t} x={x} y={y} co={l.co} mau={l.mau}>{l.chu}</Hoi>;
    case 'mui': return <Mui s={s} x={x} y={y} w={l.w} r={l.r} ngang={l.ngang} />;
    case 'tim': return <Tim s={s} t={l.tu} x={x} y={y} n={l.n} />;
    case 'phao': return <PhaoGiay s={s} t={l.tu} n={l.n} />;
    case 'den': return <Den s={s} t={l.tu + 0.1} x={x} y={y} w={l.w} dai={l.dai} rong={l.rong} />;
    case 'quang': return <Quang x={x} y={y} r={l.r} c={l.mau} />;
    case 'ban': return <Ban x={x} y={y} w={l.w} />;
    case 'mep': return <div style={{ ...abs(-300, y, 1680, 34), background: '#C98A55', borderTop: `8px solid ${K}`, borderBottom: `6px solid ${K}`, boxSizing: 'border-box' }} />;
    case 'san_khau': { const z = V.hinh['do:san_khau'], h = (1080 * z.h) / z.w; return <Img src={staticFile(z.src)} style={{ ...abs(0, 1404 - h, 1080, h) }} />; }
    default: { const Ve = ManHinh[l.k]; if (Ve) return <Ve l={l} s={s} />; throw new Error(`khuôn cu_ga: không vẽ được lớp ${l.k}`); }
  }
};
