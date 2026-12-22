// bundle bằng esbuild (có sẵn trong node_modules): đo sai số giữa đầu ngón tay / mặt búa của cú và điểm chạm trên vật, mọi khung khi chạm
import { choDung, ngonTay, trangThai } from '../remotion-app/src/khuon/Cu';
import { diemBua, khungBua, matBua, timBua } from '../remotion-app/src/khuon/bua';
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
const cam = [9, 0];
for (const goVao of ['mat', 'canh']) for (const dangBua of ['cu', 'moi']) for (const bc of ['B', 'C']) {
  const b = beat('khungCuoi', 'go_bua', 'B', 'bua', { buaT: 2, moiT: 3.6, goVao, dangBua });
  b.start = 2.17;
  const truoc = beat('hienThi', 'anh_tran', bc, undefined); delete truoc.cuLam;
  const ds = [truoc, b], q = timBua(ds);
  let lech = 0, day = 0;
  for (const d of [0, 0.03, 0.06]) { const [x, y] = matBua(khungBua(2 + d, q, choDung(truoc)), q.vao), [u, w] = diemBua(q); lech = Math.max(lech, q.vao === 'mat' ? Math.hypot(x - u, y - w) : Math.abs(y - w)); }
  for (let f = 0; f <= 150; f++) { const t = trangThai(f / 30, ds); day = Math.max(day, t.chan); if (/gavel|bua/.test(t.dang)) { cam[0] = Math.min(cam[0], f / 30); cam[1] = Math.max(cam[1], f / 30); } }
  ra.push({ ten: `${bc}/go_bua/bua`, lech, day });
}
console.log(JSON.stringify({ ra, cam, dayMax: BS.khung.day_sach_tu_y }));
