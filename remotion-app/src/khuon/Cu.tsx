// Cú của khuôn mới: PNG gốc, mỗi khung đúng 1 ảnh (không tách bộ phận, không hoà mờ); đổi dáng ở đáy nhịp nhún.
import React from 'react';
import { Img, staticFile } from 'remotion';
import mascotMeta from '../mascot_meta.json';
import { OwlPose } from '../types';
import { boCucCua, cl, eio, eo, lerp, P, soDo } from './kit';
import { AR_BUA, BUA, choBua, dauBua } from './HienThi';
import { diemCham, dsViec, LamViec } from './tacDong';

export type TrangThai = { cx: number; chan: number; cao: number; sx: number; sy: number; rot: number; lat: boolean; dang: OwlPose };
// tên tệp của mỗi dáng lấy từ mascot_meta.json ("3_pointing" -> pointing): thêm dáng mới chỉ cần thêm ảnh + một dòng ở đó
const TEN: Record<string, string> = Object.fromEntries(Object.keys((mascotMeta as any).sprites).map((k) => [k.replace(/^\d+_/, ''), k]));
export const tiLe = (p: OwlPose) => {
  const z = (mascotMeta as any).sprites[TEN[p]];
  return z.w / z.h;
};
const RONG_MAX = 408; // cú cạnh phụ đề không được lấn sang chữ
const NHAY = 0.45; // đổi chỗ đứng giữa hai bố cục: đi êm, không nhảy (Sếp chốt 22/12/2026)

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
  return Math.sin((n + f) * Math.PI * 0.5) * 0.9 * Math.min(1, (s - cap.start) / 0.2, (cap.end - s) / 0.2);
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
  if (doi && d < 0.34) nhun = 1 - eo(d / 0.2);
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
  const bay = vaoA ? 0 : 4 * k * (1 - k) * 8;
  // vào A: thu nhỏ TRƯỚC khi cắt để mũ không chạm phụ đề nằm sát trên đầu
  const thu = sapVaoA ? P(s, sau.start - 0.2, 0.2) : 0;
  const caoNen = vaoA ? cur.cao : tuA ? lerp(truoc.cao, cur.cao, eo(P(s, beats[i].start, 0.24))) : lerp(truoc.cao, cur.cao, em);
  const tho = Math.sin(s * 2.3);
  return {
    cx: lerp(truoc.cx, cur.cx, em),
    chan: lerp(truoc.chan, cur.chan, em) - bay,
    cao: thu > 0 ? lerp(caoNen, Math.min(caoNen, choDung(sau).cao), eio(thu)) : caoNen,
    sx: (1 - 0.005 * tho) * (1 + 0.02 * nhun),
    sy: (1 + 0.01 * tho) * (1 - 0.045 * nhun),
    rot: nghiengTheoLoi(s, beats[i].caption) + 0.5 * Math.sin(s * 1.3),
    lat: cur.lat,
    dang: cur.dang,
  };
};

/* ------------------------------------------------------------ cú nhảy lên chạm vật (tách từ tập 3) */
const NGON = { x: 0.943, y: 0.372 }; // đầu ngón tay trong ảnh dáng chỉ tay
const LAY = 0.44; // lấy đà bắt đầu trước lúc chạm
const BAY = 0.3; // rời đất trước lúc chạm
const VOT = 5 / 30;
const ROI = 0.26; // rơi về chỗ đứng
/** đặt đầu ngón tay đúng (tx, ty). Cú quay trái (lật ảnh) vì đứng bên phải; vật thấp thì nghiêng người tới */
export const datNgon = (tx: number, ty: number, H: number, sanChan: number) => {
  const a = (NGON.x - 0.5) * H * tiLe('pointing');
  const b = H * (1 - NGON.y);
  const dy = (q: number) => -b * Math.cos(q) + a * Math.sin(q);
  let q = 0;
  if (ty + b > sanChan) {
    let lo = 0;
    let hi = 0.65;
    for (let n = 0; n < 22; n++) {
      q = (lo + hi) / 2;
      if (dy(q) < ty - sanChan) lo = q;
      else hi = q;
    }
  }
  return { cx: tx + (a * Math.cos(q) + b * Math.sin(q)), chan: ty - dy(q), rot: (-q * 180) / Math.PI };
};
/** điểm đầu ngón tay từ trạng thái cú (để kiểm sai số chạm) */
export const ngonTay = (t: TrangThai): [number, number] => {
  const a = (NGON.x - 0.5) * t.cao * tiLe(t.dang) * t.sx * (t.lat ? -1 : 1);
  const b = -t.cao * (1 - NGON.y) * t.sy;
  const r = (t.rot * Math.PI) / 180;
  return [t.cx + a * Math.cos(r) - b * Math.sin(r), t.chan + a * Math.sin(r) + b * Math.cos(r)];
};
const trongKhung = (x: number, w: number) => Math.max(w / 2 + 16, Math.min(1080 - w / 2 - 8, x));

const nhayCham = (s: number, beats: any[], e: LamViec): TrangThai => {
  const H = Math.min(470, soDo(boCucCua(e.beat)).cu.cao * 1.02);
  const wP = H * tiLe('pointing');
  const san = (x: number) => (boCucCua(e.beat) === 'C' ? 1364 : x >= 585 ? 1500 : 1064); // bên trái là phụ đề: chân không xuống tới chữ
  const cham = (u: number) => {
    const [x, y] = diemCham(e.beat, u);
    return datNgon(x, y, H, san(x));
  };
  const n0 = trangThaiNen(e.t - LAY, beats);
  const n1 = trangThaiNen(e.t + e.giu + ROI, beats);
  const het = e.t + e.giu;
  const chung = { sx: 1, sy: 1, rot: 0, lat: true, dang: 'pointing' as OwlPose };
  if (s < e.t - BAY) {
    const k = eo((s - e.t + LAY) / (LAY - BAY));
    const doi = s >= e.t - LAY + 0.08;
    return { ...n0, sx: 1 + 0.08 * k, sy: 1 - 0.15 * k, rot: 3 * k, ...(doi ? { dang: 'pointing' as OwlPose, lat: true } : {}) };
  }
  if (s < e.t) {
    const b = cham(e.t);
    const k = cl((s - e.t + BAY) / VOT);
    const st = Math.sin(k * Math.PI);
    if (k < 1) return { ...chung, cx: lerp(n0.cx, trongKhung(b.cx, wP), Math.pow(k, 1.8)), chan: lerp(n0.chan, b.chan - 34, k), cao: lerp(n0.cao, H, k), sx: 1 - 0.07 * st, sy: 1 + 0.1 * st, rot: -4 * st };
    const q = cl((s - e.t + BAY - VOT) / (BAY - VOT));
    return { ...chung, cx: lerp(trongKhung(b.cx, wP), b.cx, eio(q)), chan: b.chan - 34 * (1 - q * q), cao: H, rot: lerp(5, b.rot, eio(q)) };
  }
  if (s < het) return { ...chung, ...cham(s), cao: H };
  const b = cham(het);
  const d = s - het;
  if (d < 0.07) {
    const k = d / 0.07;
    return { ...chung, cx: lerp(b.cx, trongKhung(b.cx, wP), k), chan: b.chan - 22 * eo(k), rot: b.rot * (1 - k), cao: H };
  }
  const k = cl((d - 0.07) / (ROI - 0.07));
  const st = Math.sin(k * Math.PI);
  return { ...chung, cx: lerp(trongKhung(b.cx, wP), n1.cx, eo(k)), chan: lerp(b.chan - 22, n1.chan, Math.pow(k, 1.15)), cao: lerp(H, n1.cao, k), sx: 1 - 0.05 * st, sy: 1 + 0.07 * st, rot: 4 * st };
};

/* ------------------------------------------------------------ gõ búa kết phiên: ĐÚNG MỘT PHÁT xuống đế gỗ, ngay trước câu mời nhóm */
const VUNG = { gio: 0.26, dap: 0.09, giu: 0.16 };
const vungBua = (d: number) => {
  if (d < -VUNG.gio) return { th: 0, up: 0 };
  if (d < -VUNG.dap) {
    const k = eo((d + VUNG.gio) / (VUNG.gio - VUNG.dap));
    return { th: -9 * k, up: 64 * k };
  }
  if (d < 0) {
    const k = Math.pow((d + VUNG.dap) / VUNG.dap, 1.7); // đập nhanh dần -> có lực
    return { th: lerp(-9, BUA.th, k), up: 64 * (1 - k) };
  }
  return { th: d < VUNG.giu ? BUA.th : lerp(BUA.th, 0, eio((d - VUNG.giu) / 0.4)), up: 0 };
};
const BUA_LAY = 0.64; // lấy đà trước nhát búa
const BUA_LEN = 0.54; // rời đất
const VE = 0.34;
/** t = nhát búa, moi = lúc lời mời hiện: cú đứng yên bên bục tới lúc đó rồi mới về chỗ. Dáng cầm búa chỉ có từ lúc cắt sang cảnh bục. */
const goBua = (s: number, beats: any[], beat: any, t: number, moi: number): TrangThai | null => {
  const xong = moi - 0.1;
  if (s < t - BUA_LAY || s >= xong + VE) return null;
  const g = choBua(beat);
  const n0 = trangThaiNen(Math.min(t - BUA_LAY, beat.start - 0.12), beats);
  const c = { sx: 1, sy: 1, rot: 0, lat: false, dang: 'gavel' as OwlPose, cao: BUA.H };
  if (s < t - BUA_LEN) {
    const k = eo((s - t + BUA_LAY) / (BUA_LAY - BUA_LEN));
    return { ...n0, sx: 1 + 0.06 * k, sy: 1 - 0.11 * k, rot: 0 };
  }
  if (s < t - VUNG.gio) {
    const k = (s - t + BUA_LEN) / (BUA_LEN - VUNG.gio);
    const st = Math.sin(k * Math.PI);
    return { ...c, ...(s < beat.start ? { dang: n0.dang, lat: n0.lat } : {}), cx: lerp(n0.cx, g.cx, eio(k)), chan: lerp(n0.chan, g.chan, eo(k)) - 40 * st, cao: lerp(n0.cao, BUA.H, k), sx: 1 - 0.04 * st, sy: 1 + 0.06 * st, rot: 3 * st };
  }
  if (s < xong) {
    const v = vungBua(s - t);
    const tho = Math.min(1, P(s, t + 0.6, 0.4)) * Math.sin((s - t) * 2.3);
    return { ...c, cx: g.cx, chan: g.chan - v.up, sx: 1 - 0.004 * tho, sy: 1 + 0.008 * tho, rot: -v.th };
  }
  const n1 = trangThaiNen(xong + VE, beats);
  const k = (s - xong) / VE;
  const st = Math.sin(k * Math.PI);
  const cam = s < moi; // lời mời hiện là búa đã hết vai
  return { ...n1, cx: lerp(g.cx, n1.cx, k), chan: lerp(g.chan, n1.chan, Math.pow(k, 1.15)) - 30 * st, cao: lerp(BUA.H, n1.cao, k), sx: 1 - 0.04 * st, sy: 1 + 0.05 * st, rot: -2 * st, dang: cam ? 'gavel' : n1.dang, lat: cam ? false : n1.lat };
};
/** mặt búa ở giây s (để kiểm sai số) */
export const matBua = (t: TrangThai): [number, number] => {
  const d = dauBua(-t.rot, AR_BUA);
  return [t.cx + d.x, t.chan + d.y];
};

/** trạng thái cú ở giây s: gõ búa > chạm vật > đứng nói */
export const trangThai = (s: number, beats: any[]): TrangThai => {
  const bua = beats.find((b) => b.cuLam?.viec === 'bua');
  if (bua) {
    const c = bua.cards.find((x: any) => x.type === 'khungCuoi');
    const g = goBua(s, beats, bua, c.buaT, c.moiT);
    if (g) return g;
  }
  for (const e of dsViec(beats)) if (s >= e.t - LAY && s < e.t + e.giu + ROI) return nhayCham(s, beats, e);
  return trangThaiNen(s, beats);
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
