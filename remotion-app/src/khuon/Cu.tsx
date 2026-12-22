// Cú của khuôn mới: PNG gốc, mỗi khung đúng 1 ảnh (không tách bộ phận, không hoà mờ); đổi dáng ở đáy nhịp nhún.
import React from 'react';
import { Img, staticFile } from 'remotion';
import mascotMeta from '../mascot_meta.json';
import { OwlPose } from '../types';
import { boCucCua, cl, eio, eo, lerp, P, soDo } from './kit';

export type TrangThai = { cx: number; chan: number; cao: number; sx: number; sy: number; rot: number; lat: boolean; dang: OwlPose };
const TEN: Record<OwlPose, string> = {
  curious: '1_curious', shocked: '2_shocked', pointing: '3_pointing', magnifier: '4_magnifier', eureka: '5_eureka', sign: '6_sign',
  warning: '7_warning', gavel: '8_gavel', book: '9_book', thumbsup: '10_thumbsup', sad: '11_sad', celebrate: '12_celebrate',
};
export const tiLe = (p: OwlPose) => {
  const z = (mascotMeta as any).sprites[TEN[p]];
  return z.w / z.h;
};
const RONG_MAX = 408; // cú cạnh phụ đề không được lấn sang chữ
const NHAY = 0.36;

/** chỗ đứng của cú ở một câu */
export const choDung = (beat: any) => {
  const b = boCucCua(beat);
  const c = soDo(b).cu;
  const dang = (beat.caption.pose || 'pointing') as OwlPose;
  const cao = Math.min(c.cao, RONG_MAX / tiLe(dang));
  // B và C: cú đứng bên phải nên dáng chỉ tay quay vào trong (về phía thẻ và chữ)
  return { cx: c.cx, chan: c.chan, cao, dang, lat: b !== 'A' && dang === 'pointing' };
};

const nghiengTheoLoi = (s: number, cap: any) => {
  const ws = cap.words || [];
  if (!ws.length || s < cap.start || s >= cap.end) return 0;
  let n = 0;
  let f = 0;
  ws.forEach((w: any, j: number) => {
    if (s >= w.start) {
      n = j;
      const nx = ws[j + 1]?.start ?? cap.end;
      f = cl((s - w.start) / Math.max(0.08, nx - w.start));
    }
  });
  return Math.sin((n + f) * Math.PI * 0.5) * 1.8 * Math.min(1, (s - cap.start) / 0.2, (cap.end - s) / 0.2);
};

export const trangThaiNen = (s: number, beats: any[]): TrangThai => {
  let i = 0;
  beats.forEach((b, j) => {
    if (s >= b.start) i = j;
  });
  const cur = choDung(beats[i]);
  const truoc = i ? choDung(beats[i - 1]) : cur;
  const d = s - beats[i].start;
  const doi = i > 0 && truoc.dang !== cur.dang;
  const xa = Math.hypot(cur.cx - truoc.cx, cur.chan - truoc.chan);
  // nhún: lấy đà 0,1 s trước khi đổi dáng (câu sau), bật lên sau khi đổi
  let nhun = 0;
  if (doi && d < 0.34) nhun = Math.exp(-d / 0.07) * Math.cos(d * 14);
  const sau = beats[i + 1];
  if (sau && choDung(sau).dang !== cur.dang) nhun = Math.max(nhun, eo(P(s, sau.start - 0.1, 0.1)) * (s < sau.start ? 1 : 0));
  // rời bố cục A thì đi TRƯỚC khi cắt cảnh (phụ đề mới nằm bên trái, đi sau sẽ quệt qua chữ); các trường hợp khác đi sau khi cắt
  const tuA = i > 0 && boCucCua(beats[i - 1]) === 'A' && boCucCua(beats[i]) !== 'A';
  const sapRoiA = !!sau && boCucCua(beats[i]) === 'A' && boCucCua(sau) !== 'A';
  const sapVaoA = !!sau && boCucCua(beats[i]) !== 'A' && boCucCua(sau) === 'A';
  if (sapRoiA && s > sau.start - NHAY) {
    const den = choDung(sau);
    const h = eio(P(s, sau.start - NHAY, NHAY));
    return { cx: lerp(cur.cx, den.cx, h), chan: lerp(cur.chan, den.chan, h), cao: cur.cao, sx: 1, sy: 1, rot: 3 * Math.sin(Math.PI * h), lat: cur.lat, dang: cur.dang };
  }
  const k = i > 0 && xa > 4 && !tuA ? P(s, beats[i].start, NHAY) : 1;
  const em = 0.5 - 0.5 * Math.cos(Math.PI * k);
  const vaoA = boCucCua(beats[i]) === 'A';
  const bay = vaoA ? 0 : 4 * k * (1 - k) * Math.min(70, 20 + xa * 0.12);
  // vào A: thu nhỏ TRƯỚC khi cắt để mũ không chạm phụ đề nằm sát trên đầu
  const thu = sapVaoA ? P(s, sau.start - 0.2, 0.2) : 0;
  const caoNen = vaoA ? cur.cao : tuA ? lerp(truoc.cao, cur.cao, eo(P(s, beats[i].start, 0.24))) : lerp(truoc.cao, cur.cao, em);
  const tho = Math.sin(s * 2.3);
  return {
    cx: lerp(truoc.cx, cur.cx, em),
    chan: lerp(truoc.chan, cur.chan, em) - bay,
    cao: thu > 0 ? lerp(caoNen, Math.min(caoNen, choDung(sau).cao), eio(thu)) : caoNen,
    sx: (1 - 0.005 * tho) * (1 + 0.06 * nhun),
    sy: (1 + 0.01 * tho) * (1 - 0.12 * nhun),
    rot: nghiengTheoLoi(s, beats[i].caption) + 0.7 * Math.sin(s * 1.3),
    lat: cur.lat,
    dang: cur.dang,
  };
};

export const Cu: React.FC<{ tt: TrangThai; moMo: boolean; vien?: boolean }> = ({ tt, moMo, vien }) => {
  const w = tt.cao * tiLe(tt.dang);
  // vien: viền kem quanh cú khi đứng trên ảnh (bố cục C) để không chìm vào ảnh
  const f = vien
    ? 'drop-shadow(4px 0 0 #FFFDF9) drop-shadow(-4px 0 0 #FFFDF9) drop-shadow(0 4px 0 #FFFDF9) drop-shadow(0 -4px 0 #FFFDF9) drop-shadow(0 10px 16px rgba(40,25,10,0.28))'
    : 'drop-shadow(0 5px 8px rgba(31,31,31,0.12))';
  return (
    <div style={{ position: 'absolute', left: tt.cx - w / 2, top: tt.chan - tt.cao, width: w, height: tt.cao, transformOrigin: '50% 100%', transform: `rotate(${tt.rot.toFixed(2)}deg) scale(${(tt.sx * (tt.lat ? -1 : 1)).toFixed(4)}, ${tt.sy.toFixed(4)})`, filter: f, zIndex: 40 }}>
      <Img src={staticFile(`mascot/mascot_${TEN[tt.dang]}_${moMo ? 'open' : 'closed'}.png`)} style={{ width: '100%', height: '100%' }} />
    </div>
  );
};
