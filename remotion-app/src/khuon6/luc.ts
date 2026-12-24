// CHUYỂN ĐỘNG CÓ LỰC (docs/KHUON_V6.md mục "Chuyển động có lực"): hàm dùng chung cho mọi trò của cú và mọi thẻ. Số nằm ở config/bang_so.json, mục "luc".
// Mọi hàm tính theo KHUNG so với khung va (va = giây chạm, đúng từ khoá): âm = trước khi chạm, 0 = khung chạm. Không hàm nào dời khung va.
import BS from '../../../config/bang_so.json';
import { Canh, cl, eio, lerp, P, V } from './nen';

export const L = BS.luc;
export const khung = (s: number, va: number) => Math.round(s * 30) - Math.round(va * 30);
const em = (k: number) => (1 - Math.cos(Math.PI * cl(k))) / 2;
/** xuống nhanh: khung va đã đi nửa đường, tới đáy đúng sau n khung */
const xuong = (f: number, n: number) => Math.sin((Math.PI / 2) * cl((f + 1) / (n + 1)));

/** 1. Lấy đà rồi lao tới: 0 = đứng chờ, -tile = lùi hết đà, 1 = chạm (đúng khung va). da, lao tính bằng khung */
export const laoToi = (s: number, va: number, lao = L.lao_khung, da = L.da_khung, tile = L.da_ti_le) => {
  const f = khung(s, va);
  if (f >= 0) return 1;
  if (f <= -lao) return -tile * em((f + lao + da) / da);
  return lerp(-tile, 1, Math.pow((f + lao) / lao, 2));
};
/** còn cách vật bao xa: quang -> lùi thêm 10 % -> 0 đúng khung va */
export const conCach = (s: number, va: number, quang: number, lao?: number, da?: number) => quang * (1 - laoToi(s, va, lao, da));
/** người ngả ra sau lúc lấy đà: 0 -> 1 (hết đà) -> 0 (chạm) */
export const nga = (s: number, va: number) => { const f = khung(s, va), a = L.lao_khung, b = L.da_khung; return f >= 0 ? 0 : f <= -a ? em((f + a + b) / b) : 1 - Math.pow((f + a) / a, 2); };

/** 3. Vật bị chạm lún ngay khung va, px theo hướng lực. Nhẹ: về thẳng chỗ cũ. Mạnh (ý chốt): nhích ngược trước khi va, lún sâu, dội lại đúng một lần */
export const lun = (s: number, va: number, manh = false) => {
  const f = khung(s, va), n = L.lun_khung;
  if (!manh) return f < 0 ? 0 : f <= n ? L.lun_nhe_px * xuong(f, n) : L.lun_nhe_px * (1 - em((f - n) / L.ve_nhe_khung));
  const px = L.lun_chot_px, a = L.lao_khung, b = L.da_khung, doi = -px * L.doi_ti_le, giua = Math.round(L.ve_chot_khung * 0.6);
  if (f < 0) return -L.nhac_px * em((f + a + b) / b);
  if (f <= n) return lerp(-L.nhac_px, px, xuong(f, n));
  return f <= n + giua ? lerp(px, doi, em((f - n) / giua)) : doi * (1 - em((f - n - giua) / (L.ve_chot_khung - giua)));
};

/** 4. Cú đáp xuống: thấp và bè ra trong vài khung rồi về dáng, chân làm gốc (Owl co giãn quanh bàn chân) */
export type Nhun = { sx: number; sy: number };
export const nhun = (s: number, dap: number): Nhun => {
  const f = khung(s, Math.ceil(dap * 30 - 1e-6) / 30), n = L.nhun_khung, k = f < 0 ? 0 : f <= n ? xuong(f, n) : 1 - em((f - n) / L.nhun_ve_khung);
  return { sx: 1 + (L.nhun_sx - 1) * k, sy: 1 - (1 - L.nhun_sy) * k };
};
/** khuỵu chân lấy đà trước khi nhảy lên (nửa mức của cú đáp), thẳng lại trong lúc rời đất */
export const khuyu = (s: number, nhay: number): Nhun => {
  const f = khung(s, nhay), k = f <= -L.da_khung || f >= L.lao_khung ? 0 : f <= 0 ? em((f + L.da_khung) / L.da_khung) : 1 - em(f / L.lao_khung);
  return { sx: 1 + ((L.nhun_sx - 1) / 2) * k, sy: 1 - ((1 - L.nhun_sy) / 2) * k };
};

/** 5. Rời hình: chậm rồi nhanh dần, xong trong 0,25 giây. 0 = còn nguyên chỗ, 1 = đã ra hẳn */
export const roi = (s: number, t: number, d = L.ra_giay) => Math.pow(P(s, t, d), 2);

/* ------------------------------------------------------------------ danh sách cú va do scripts/khuon6.py tính (k6.va): thẻ nào, lúc nào, mạnh hay nhẹ, hướng lực.
   Thẻ không có cú va trong danh sách thì vẽ y như trước. Cảnh "nghiem" không có cú va nào. */
export type Va = { canh: string; t: number; manh: boolean; huong: [number, number]; rieng: boolean; tro?: string; dau?: boolean };
const DS: Va[] = (V as any).va || [];
/** cú va của thẻ c quanh mốc t (thẻ tự vẽ phản ứng cho phần bị chạm) */
export const vaCua = (c: Canh, t: number): Va | undefined => DS.find((v) => v.canh === c.id && Math.abs(v.t - t) < 0.25);
export const lunVa = (s: number, v?: Va): [number, number] => { if (!v) return [0, 0]; const k = lun(s, v.t, v.manh); return [k * v.huong[0], k * v.huong[1]]; };
/** cả tấm thẻ dời theo mọi cú va lên nó, trừ cú va mà thẻ tự lo */
export const lunThe = (s: number, c: Canh): [number, number] => DS.reduce(([x, y], v) => { if (v.canh !== c.id || v.rieng) return [x, y]; const [a, b] = lunVa(s, v); return [x + a, y + b]; }, [0, 0] as [number, number]);
/** cú đang chạm thì đi theo vật từ khung va */
export const theoVat = (s: number, tro: string): [number, number] => { const v = DS.find((x) => x.tro === tro); return v && khung(s, v.t) >= 0 ? lunVa(s, v) : [0, 0]; };
/** ý chốt đóng dấu: thanh đề mục (không có số đang đọc) mờ nhẹ quanh cú va để mắt dồn vào con dấu */
export const moPhu = (s: number) => DS.reduce((m, v) => (v.dau ? Math.max(m, 0.2 * eio(P(s, v.t - 0.24, 0.16)) * (1 - eio(P(s, v.t + 0.34, 0.2)))) : m), 0);
