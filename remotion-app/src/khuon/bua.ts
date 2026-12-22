// Nhát búa kết bài (Sếp chốt 22/12/2026): cú ở bố cục bình thường, quay về phía thẻ của câu chốt, gõ ĐÚNG MỘT PHÁT vào thẻ đó
// trong khoảng lặng trước câu mời nhóm. Không bục, không đế gỗ. Thẻ giật, nghiêng nhẹ, tới chữ mời thì văng đi nhường lời mời.
// Mỗi khung đúng một ảnh PNG nguyên con: đổi dáng bằng cắt thẳng, không hoà mờ, không tách bộ phận.
import { boCucCua, BS_CU, cl, eio, eo, lerp, P, ring, soDo } from './kit';
import { rectHT, theKhuon, vatCua } from './tacDong';

export type GoVao = 'mat' | 'canh'; // gõ lên mặt khung chữ | gõ hất vào cạnh dưới thẻ
export type BoDang = 'cu' | 'moi'; // dáng gavel có sẵn | bộ dáng vung búa vẽ mới (public/mascot_new)
export type Dang = 'gavel' | 'bua_nghi' | 'bua_giua' | 'bua_cao' | 'bua_xuong';
export type Khung = { cx: number; chan: number; cao: number; rot: number; sy: number; lat: boolean; dang: Dang };

/** điểm chạm của đầu búa trong ảnh, tính từ giữa đáy ảnh, theo chiều cao ảnh; x âm = bên trái (sau khi đã lật dáng mới) */
const NEO: Record<Dang, Partial<Record<GoVao, [number, number]>>> = {
  gavel: { mat: [-0.373, -0.62], canh: [-0.254, -0.735] },
  bua_xuong: { mat: [-0.405, -0.402] },
  bua_cao: { canh: [-0.235, -0.868] },
  bua_giua: {},
  bua_nghi: {},
};
const doc = (beat: any) => beat.cards.find((c: any) => c.kieu === 'go_bua');
export type Bua = { t: number; moi: number; truoc: any; vao: GoVao; bo: BoDang };
export const timBua = (beats: any[]): Bua | null => {
  const i = beats.findIndex((b) => b.cuLam?.viec === 'bua');
  if (i < 1) return null;
  const c = doc(beats[i]);
  const truoc = beats[i - 1];
  // bố cục C / A: cú không đứng dưới thẻ nên chỉ gõ lên mặt
  const vao = boCucCua(truoc) === 'B' ? c.goVao || BS_CU.bua.go_vao : 'mat';
  return { t: c.buaT, moi: c.moiT, truoc, vao, bo: c.dangBua || BS_CU.bua.bo_dang };
};
/** điểm trên thẻ bị gõ (toạ độ màn hình) */
export const diemBua = (b: Bua): [number, number] => {
  const the = soDo(boCucCua(b.truoc)).the;
  const c = theKhuon(b.truoc);
  if (b.vao === 'canh') return [NaN, the.y + the.h]; // x tuỳ chỗ cú đứng
  if (!c) return [the.x + the.w * 0.6, the.y + the.h * 0.45];
  const R = rectHT(b.truoc);
  const v = vatCua(c, R);
  return [R.x + v.cham[0], R.y + v.cham[1]];
};
const neo = (k: Khung, vao: GoVao): [number, number] | null => {
  const n = NEO[k.dang][vao];
  if (!n) return null;
  const r = (k.rot * Math.PI) / 180;
  const x = n[0] * k.cao;
  const y = n[1] * k.cao * k.sy;
  return [k.cx + x * Math.cos(r) - y * Math.sin(r), k.chan + x * Math.sin(r) + y * Math.cos(r)];
};
export const matBua = neo;

export const LAY = 0.74; // bắt đầu lấy đà trước nhát búa
export const HET = 0.72; // cất búa xong sau nhát búa
/** dáng và độ nghiêng của người theo d = giây tính từ nhát búa. rot âm = ngả về phía thẻ */
const dangLuc = (d: number, vao: GoVao, bo: BoDang): { dang: Dang; rot: number } => {
  const q = eo(P(d, 0.2, 0.3));
  if (bo === 'cu') {
    const [da, cham] = vao === 'mat' ? [9, -22] : [-13, 12];
    if (d < -0.09) return { dang: 'gavel', rot: da * eo(P(d, -0.36, 0.24)) };
    if (d < 0) return { dang: 'gavel', rot: lerp(da, cham, Math.pow(P(d, -0.09, 0.09), 1.7)) };
    return { dang: 'gavel', rot: lerp(cham, 0, q) };
  }
  if (vao === 'mat') {
    if (d < -0.4) return { dang: 'bua_nghi', rot: 0 };
    if (d < -0.27) return { dang: 'bua_giua', rot: 2 };
    if (d < -0.084) return { dang: 'bua_cao', rot: lerp(3, 7, eo(P(d, -0.27, 0.17))) };
    if (d < -0.034) return { dang: 'bua_giua', rot: 0 };
    if (d < 0.34) return { dang: 'bua_xuong', rot: lerp(-6, -1, q) };
    return { dang: 'bua_nghi', rot: 0 };
  }
  if (d < -0.4) return { dang: 'bua_nghi', rot: 0 };
  if (d < -0.017) return { dang: 'bua_giua', rot: lerp(0, -5, eo(P(d, -0.4, 0.26))) };
  if (d < 0.3) return { dang: 'bua_cao', rot: lerp(3, 0, q) };
  return { dang: d < 0.42 ? 'bua_giua' : 'bua_nghi', rot: 0 };
};
/** trạng thái cú quanh nhát búa. dung = chỗ đứng bình thường (giữa chân, cao ảnh bộ dáng cũ) */
export const khungBua = (s: number, b: Bua, dung: { cx: number; chan: number }): Khung => {
  const d = s - b.t;
  const c0 = soDo(boCucCua(b.truoc)).cu.cao;
  const moi = b.bo === 'moi';
  const cao = moi ? c0 * 1.222 : c0; // dáng mới vẽ trên khung 1000 px có lề: phóng để thân cú bằng dáng cũ
  const dat = { cx: dung.cx, chan: dung.chan + (moi ? c0 * 0.012 : 0) };
  const g = dangLuc(d, b.vao, b.bo);
  const kh: Khung = { ...dat, cao, rot: g.rot, sy: 1, lat: moi, dang: g.dang };
  // chỗ đứng để đầu búa trúng điểm gõ
  const h = dangLuc(0, b.vao, b.bo);
  const [tx, ty] = diemBua(b);
  const [nx, ny] = neo({ ...kh, cx: 0, chan: 0, rot: h.rot, dang: h.dang }, b.vao)!;
  const V = { cx: b.vao === 'canh' ? dat.cx - (moi ? 0 : 36) : tx - nx, chan: ty - ny };
  if (b.vao === 'canh') {
    // đứng tại chỗ: khuỵu lấy đà rồi vươn lên hất búa
    if (d < -0.09) {
      const k = eio(P(d, -0.4, 0.26));
      return { ...kh, sy: 1 - 0.07 * k };
    }
    const k = d < 0 ? Math.pow(P(d, -0.09, 0.09), 1.6) : 1 - eio(P(d, 0.2, 0.24));
    return { ...kh, cx: lerp(dat.cx, V.cx, k), chan: lerp(dat.chan, V.chan, k), sy: d < 0 ? lerp(0.93, 1, k) : 1 };
  }
  // gõ lên mặt: bật lên cạnh khung chữ, ngả người lấy đà, bổ xuống
  const da = { cx: V.cx + 34, chan: V.chan - 26 };
  if (d < -0.33) {
    const k = P(d, -LAY + 0.1, LAY - 0.43);
    if (k <= 0) return { ...kh, sy: 1 - 0.07 * eo(P(d, -LAY, 0.1)) };
    return { ...kh, cx: lerp(dat.cx, da.cx, eio(k)), chan: lerp(dat.chan, da.chan, eio(k)), sy: 1 + 0.05 * Math.sin(k * Math.PI) };
  }
  if (d < 0) {
    const k = Math.pow(P(d, -0.09, 0.09), 1.7);
    return { ...kh, cx: lerp(da.cx, V.cx, k), chan: lerp(da.chan, V.chan, k) };
  }
  const k = eio(P(d, 0.34, HET - 0.34));
  return { ...kh, cx: lerp(V.cx, dat.cx, k), chan: lerp(V.chan, dat.chan, k), sy: 1 + 0.04 * Math.sin(k * Math.PI) };
};

/** thẻ bị gõ: giật mạnh rồi nảy tắt dần, còn nghiêng nhẹ; tới chữ mời thì văng sang trái ra khỏi màn */
export const VANG = 0.36;
export const theBiGo = (s: number, b: Bua): string | undefined => {
  const d = s - b.t;
  if (d < 0) return undefined;
  const r = ring(d, 0.13, 30);
  const yen = eo(P(d, 0, 0.12));
  const di = Math.pow(P(s, b.moi, VANG), 2);
  const [dy, rot, sc] = b.vao === 'mat' ? [15 * r, -1.1 * yen - 1.5 * r, 1 - 0.022 * r] : [-22 * r - 5 * yen, 0.9 * yen + 1.3 * r, 1];
  return `translate(${(-1180 * di).toFixed(1)}px, ${dy.toFixed(2)}px) rotate(${(rot - 7 * di).toFixed(3)}deg) scale(${sc.toFixed(4)})`;
};
export const conThe = (s: number, b: Bua) => cl((s - b.moi) / VANG) < 1;
