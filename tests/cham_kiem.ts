// bundle bằng esbuild (có sẵn trong node_modules): đo sai số giữa đầu ngón tay / mặt búa của cú và điểm chạm trên vật, mọi khung khi chạm
import { ngonTay, matBua, trangThai } from '../remotion-app/src/khuon/Cu';
import { diemBua } from '../remotion-app/src/khuon/HienThi';
import { DAU_GAP, DAU_H, diemCham, GIU, rectHT, Viec } from '../remotion-app/src/khuon/tacDong';
import BS from '../config/bang_so.json';
const V = { anh_tran: ['go', 'day', 'keo', 'hat', 'xe'], anh_so: ['go', 'hat', 'xe'], chong_anh: ['day', 'go', 'keo'], khung_may: ['bam'], logo_vat: ['go', 'day'], dong_tien: ['keo'], lo_ra: ['xe', 'hat'], anh_nen_cu: ['go', 'day', 'keo'], binh_luan: ['bam'], the_nhom: ['bam'] };
const ra = [];
const beat = (type, kieu, bc, viec, extra = {}) => ({ start: 0, end: 5, boCuc: bc, caption: { pose: 'book', start: 0, end: 5, words: [] }, cards: [{ type: 'header' }, { type, kieu, ...extra }], cuLam: { viec, t: 2 } });
for (const bc of ['B', 'C']) {
  for (const [k, ds] of Object.entries(V)) {
    for (const v of ds) {
      const b = beat(['binh_luan', 'the_nhom'].includes(k) ? 'khungCuoi' : 'hienThi', k, bc, v);
      let lech = 0, day = 0;
      for (let f = 0; f <= 150; f++) {
        const s = f / 30;
        const t = trangThai(s, [b]);
        day = Math.max(day, t.chan);
        if (s >= 2 && s < 2 + GIU[v]) { const [x, y] = ngonTay(t), [u, w] = diemCham(b, s); lech = Math.max(lech, Math.hypot(x - u, y - w)); }
      }
      ra.push({ ten: `${bc}/${k}/${v}`, lech, day });
    }
  }
}
const b = beat('khungCuoi', 'go_bua', 'B', 'bua', { buaT: 2, moiT: 3.6 });
b.start = 1.6; // cảnh bục mở 0,4 s trước nhát búa
const truoc = beat('hienThi', 'anh_tran', 'B', undefined); delete truoc.cuLam;
let lech = 0, day = 0;
for (const t0 of [2]) for (const d of [0, 0.03, 0.06]) { const [x, y] = matBua(trangThai(t0 + d, [truoc, b])), [u, w] = diemBua(b); lech = Math.max(lech, Math.hypot(x - u, y - w)); }
for (let f = 0; f <= 150; f++) day = Math.max(day, trangThai(f / 30, [truoc, b]).chan);
const cam = []; for (let f = 0; f <= 150; f++) if (trangThai(f / 30, [truoc, b]).dang === 'gavel') cam.push(f / 30);
ra.push({ ten: 'B/go_bua/bua', lech, day });
console.log(JSON.stringify({ ra, cam: [cam[0], cam[cam.length - 1]], dayMax: BS.khung.day_sach_tu_y }));
