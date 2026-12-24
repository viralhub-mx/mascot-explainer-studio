// Con dấu cho ý chốt (canh.json: "chot": {"luc", "chu"}): dấu gỗ nhấc lên lấy đà, đập xuống đúng khung va, rút đi trong 0,25 giây để lại vết mực.
// Chỗ đóng và cỡ chữ do scripts/khuon6.py tính (c.chot.x, y, w, h, co). Vết mực không co giãn ở khung nào.
import React from 'react';
import { abs, Canh, cl, eo, INK, mid, P, T, Tone } from './nen';
import { conCach, khung, L, lun, roi } from './luc';

const XOAY = -5, CAN = 104, NHAC = 90; // độ nghiêng · cán dấu cao · dấu treo cách mặt thẻ (px)
/** vết mực nằm trên thẻ, dời cùng thẻ */
export const VetMuc: React.FC<{ s: number; c: Canh }> = ({ s, c }) => {
  const d = c.chot; if (!d?.chu || khung(s, d.luc) < 0) return null;
  const t = T[(d.mau || 'A') as Tone];
  return (
    <div style={{ ...abs(d.x - d.w / 2, d.y - d.h / 2, d.w, d.h), transform: `rotate(${XOAY}deg)`, background: 'rgba(255,250,240,0.95)', border: `9px solid ${t.c}`, borderRadius: 24, boxSizing: 'border-box', zIndex: 20 }}>
      <div style={{ position: 'absolute', inset: 7, border: `3px solid ${t.c}`, borderRadius: 12, ...mid, textAlign: 'center', whiteSpace: 'pre', fontSize: d.co, fontWeight: 900, lineHeight: 1.34, paddingTop: d.co * 0.2, boxSizing: 'border-box', color: d.mau === 'Y' ? INK : t.dk }}>{d.chu}</div>
    </div>
  );
};
/** con dấu gỗ: chỉ lộ ở vùng thẻ (tren = mép trên), không đi qua thanh đề mục */
export const ConDau: React.FC<{ s: number; c: Canh; tren: number }> = ({ s, c, tren }) => {
  const d = c.chot; if (!d?.chu) return null;
  const f = khung(s, d.luc), dai = d.y + d.h / 2 - tren + 60, vao = (L.lao_khung + L.da_khung) / 30, rut = d.luc + L.lun_khung / 30;
  if (f < -Math.ceil((vao + L.vao_giay) * 30) || s >= rut + L.ra_giay) return null;
  const y = f < 0 ? -conCach(s, d.luc, NHAC) - (dai - NHAC) * (1 - eo(P(s, d.luc - vao - L.vao_giay, L.vao_giay))) : lun(Math.min(s, rut), d.luc, true) - dai * roi(s, rut);
  const gan = cl(1 + y / 200);
  return (
    <div style={{ ...abs(0, tren, 1080, 1062 - tren), overflow: 'hidden', zIndex: 21 }}>
      <div style={{ ...abs(d.x - d.w / 2, d.y - d.h / 2 - tren + y, d.w, d.h), transform: `rotate(${XOAY}deg)` }}>
        <div style={{ ...abs(d.w / 2 - 62, -CAN, 124, CAN + 12), borderRadius: '62px 62px 10px 10px', background: 'linear-gradient(90deg,#8A5A33,#C08A5E 45%,#7A4426)', border: '4px solid #3A2012', boxSizing: 'border-box' }} />
        <div style={{ ...abs(-8, -8, d.w + 16, d.h + 16), borderRadius: 26, background: 'linear-gradient(180deg,#B0713F 0%,#8F5630 55%,#5A311A 100%)', border: '4px solid #3A2012', boxSizing: 'border-box', boxShadow: `0 ${(46 - 34 * gan).toFixed(0)}px ${(54 - 36 * gan).toFixed(0)}px rgba(60,30,15,${(0.2 + 0.18 * gan).toFixed(2)})` }} />
      </div>
    </div>
  );
};
