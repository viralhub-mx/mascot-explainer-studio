// Cú tác động lên thẻ (Đợt 2, mục 2.2; tách từ tập 3 v3/v4). MỘT công thức duy nhất cho cả hai bên:
//   dich(...)  = vật bị chạm đang dịch / xoay bao nhiêu ở giây s   -> thẻ vẽ vật theo số này
//   diemCham() = điểm chạm trên vật SAU khi dịch / xoay            -> cú đặt đầu ngón tay theo số này
// nên ngón tay và vật luôn trùng nhau, không phải canh tay từng cảnh.
import { boCucCua, eio, eo, lerp, P, Rect, ring, soDo } from './kit';

export type Viec = 'go' | 'day' | 'keo' | 'bam' | 'hat' | 'xe';
export type Dich = { dx: number; dy: number; rot: number };
/** thời gian ngón tay còn dính vào vật (giây) */
export const GIU: Record<Viec, number> = { go: 0.16, day: 0.42, keo: 0.42, bam: 0.16, hat: 0.16, xe: 0.26 };
export const DAU_H = 118; // thanh mục
export const DAU_GAP = 14;

export const theKhuon = (beat: any) => (beat?.cards || []).find((c: any) => c.type === 'hienThi' || c.type === 'khungCuoi');
/** khung của thẻ hiển thị (toạ độ màn hình) */
export const rectHT = (beat: any): Rect => {
  const r = soDo(boCucCua(beat)).the;
  const co = beat.cards.some((c: any) => c.type === 'header');
  const d = co ? DAU_H + DAU_GAP : 0;
  return { x: r.x, y: r.y + d, w: r.w, h: r.h - d };
};

type Vat = { r: Rect; cham: [number, number]; goc: [number, number]; quang: number };
/** vật chính của từng kiểu: ô chữ nhật, điểm chạm và tâm xoay (toạ độ trong thẻ), quãng đẩy / kéo */
export const vatCua = (c: any, R: Rect): Vat => {
  const bang = (w: number, h: number, x = 34, y = 34): Vat => ({ r: { x, y, w, h }, cham: [x + w - 36, y + h * 0.55], goc: [x, y + h], quang: 120 });
  switch (c.kieu) {
    case 'anh_so':
      return { r: { x: 26, y: 26, w: 524, h: R.h - 52 }, cham: [514, Math.min(300, R.h * 0.46)], goc: [26, R.h - 26], quang: 110 };
    case 'chong_anh': {
      const h = Math.min(R.h - 70, 500);
      return { r: { x: 320, y: 36, w: 344, h }, cham: [628, 36 + h * 0.4], goc: [492, 36 + h], quang: 90 };
    }
    case 'khung_may':
      return { r: { x: 44, y: R.h - 142, w: 560, h: 104 }, cham: [566, R.h - 92], goc: [324, R.h - 90], quang: 90 };
    case 'logo_vat':
      return { r: { x: 56, y: 92, w: 540, h: Math.min(360, R.h - 150) }, cham: [560, 92 + Math.min(360, R.h - 150) * 0.5], goc: [326, 0], quang: 90 };
    case 'dong_tien':
      return { r: { x: 520, y: 176, w: 124, h: 124 }, cham: [582, 238], goc: [582, 238], quang: 262 };
    case 'lo_ra':
      return { r: { x: 0, y: 0, w: R.w, h: R.h }, cham: [600, R.h * 0.42], goc: [0, R.h], quang: 120 };
    case 'anh_nen_cu':
      return bang(600, 250);
    case 'binh_luan':
      return { r: { x: 360, y: 368, w: 280, h: 112 }, cham: [600, 424], goc: [500, 424], quang: 0 };
    case 'the_nhom':
      return { r: { x: 44, y: R.h - 146, w: 560, h: 110 }, cham: [566, R.h - 92], goc: [324, R.h - 90], quang: 0 };
    default:
      return bang(560, 172); // anh_tran
  }
};

const KHONG: Dich = { dx: 0, dy: 0, rot: 0 };
/** vật dịch bao nhiêu ở giây s, khi cú chạm lúc t. hat / xe: số này là của TỜ CHE */
export const dich = (viec: Viec | undefined, s: number, t: number, quang: number): Dich => {
  if (!viec) return KHONG;
  const d = s - t;
  switch (viec) {
    case 'go': {
      const r = ring(d, 0.13, 24);
      return { dx: d < 0 ? 0 : -9 * r * Math.min(1, d / 0.03), dy: 0, rot: d < 0 ? 0 : -1.6 * r * Math.min(1, d / 0.03) };
    }
    case 'day':
      return { dx: lerp(quang, 0, eio(P(s, t, GIU.day))), dy: 0, rot: 0 };
    case 'keo':
      return { dx: lerp(-quang, 0, eio(P(s, t, GIU.keo))), dy: 0, rot: 0 };
    case 'bam':
      return { dx: 0, dy: d < 0 ? 0 : d < 0.05 ? (9 * d) / 0.05 : 9 * (1 - eo((d - 0.05) / 0.2)), rot: 0 };
    case 'hat': {
      if (d < 0) return KHONG;
      const k = d / GIU.hat;
      return { dx: -70 * k * k - (d > GIU.hat ? 900 * (d - GIU.hat) : 0), dy: -46 * k * k - (d > GIU.hat ? 1500 * (d - GIU.hat) : 0), rot: -5 * k * k - (d > GIU.hat ? 40 * (d - GIU.hat) : 0) };
    }
    case 'xe': {
      if (d < 0) return KHONG;
      const k = Math.min(1, d / GIU.xe);
      const f = Math.max(0, d - GIU.xe);
      return { dx: -118 * Math.pow(k, 1.3) - 1200 * f, dy: 900 * f * f, rot: -4 * Math.pow(k, 1.3) - 50 * f };
    }
  }
};
export const HET_CHE = 0.75; // sau chừng này giây tờ che đã ra khỏi thẻ

export const quayQuanh = (p: [number, number], g: [number, number], deg: number): [number, number] => {
  const r = (deg * Math.PI) / 180;
  const x = p[0] - g[0];
  const y = p[1] - g[1];
  return [g[0] + x * Math.cos(r) - y * Math.sin(r), g[1] + x * Math.sin(r) + y * Math.cos(r)];
};
/** điểm ngón tay phải chạm (toạ độ màn hình) ở giây s */
export const diemCham = (beat: any, s: number): [number, number] => {
  const R = rectHT(beat);
  const c = theKhuon(beat);
  const v = vatCua(c, R);
  const d = dich(beat.cuLam.viec, s, beat.cuLam.t, v.quang);
  const p = quayQuanh(v.cham, v.goc, d.rot);
  return [R.x + p[0] + d.dx, R.y + p[1] + d.dy];
};
export type LamViec = { viec: Viec; t: number; giu: number; beat: any };
export const dsViec = (beats: any[]): LamViec[] =>
  beats.filter((b) => b.cuLam && b.cuLam.cu !== false && b.cuLam.viec !== 'bua').map((b) => ({ viec: b.cuLam.viec, t: b.cuLam.t, giu: GIU[b.cuLam.viec as Viec], beat: b }));
