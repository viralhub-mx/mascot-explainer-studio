// Đoạn quay màn hình / phim thật trong khung điện thoại hoặc cửa sổ trình duyệt, dùng chung cho mọi khuôn (docs/DOAN_PHIM.md).
// Mọi số (hộp, giây, chỗ phóng) do scripts/doan_phim.py `dat` tính sẵn. File phim: 30 hình/giây đều, không tiếng.
import React from 'react';
import { Freeze, OffthreadVideo, staticFile } from 'remotion';

export type Phim = {
  ten: string; src: string; n: number; w: number; h: number; khung: 'trinh_duyet' | 'dien_thoai';
  hop: [number, number, number, number]; long: [number, number, number, number]; tu: number; thu: number; ghi?: string; ghiPhai?: boolean;
  /** bề cao dải ghi nguồn: máy tính để dải không cắt ngang dòng chữ nào; bỏ trống = bề cao cũ */
  dai?: number;
  /** [giây, x, y, rộng, cao] theo phần của phim: dòng chữ câu đang nói, khoanh sau khi trang đã cuộn tới nơi */
  nhin?: number[][];
  phong?: { x: number; y: number; to: number; luc: number; ra?: number };
};
const FPS = 30, PHONG = 0.55, VIEN = '#30221A';
const cl = (x: number, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const em = (k: number) => { const x = cl(k); return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };

/** hình thứ mấy của đoạn phim ở giây s: hết phim thì đứng ở hình cuối, không bao giờ chạy lại từ đầu */
export const hinhThu = (p: Phim, s: number) => cl(Math.round((s - p.tu) * FPS), 0, p.n - 1);

/** phim phủ kín w×h, phóng dần vào chỗ cần xem; không bao giờ lộ mép. -> [trái, trên, rộng, cao] của phim so với lòng khung */
export const cuaSo = (p: Phim, s: number, w: number, h: number): [number, number, number, number] => {
  const ti = p.w / p.h, W = Math.max(w, h * ti), H = W / ti, z = p.phong;
  const k = z ? em((s - z.luc) / PHONG) * (z.ra === undefined ? 1 : 1 - em((s - z.ra) / PHONG)) : 0, to = 1 + ((z?.to ?? 1) - 1) * k;
  const cx = 0.5 + ((z?.x ?? 0.5) - 0.5) * k, cy = 0.5 + ((z?.y ?? 0.5) - 0.5) * k;
  return [-cl(cx * W * to - w / 2, 0, W * to - w), -cl(cy * H * to - h / 2, 0, H * to - h), W * to, H * to];
};

/** khung khoanh dòng đang nói: vẽ nhanh từ trái sang, phần còn lại của trang dịu xuống để mắt dồn vào dòng đó; câu đổi ý thì khung nhảy sang dòng mới */
export const KhoanhDong: React.FC<{ ds: number[][]; s: number; x: number; y: number; W: number; H: number }> = ({ ds, s, x, y, W, H }) => {
  const q = ds.filter((d) => s >= d[0]).pop();
  if (!q) return null;
  const k = 1 - Math.pow(1 - cl((s - q[0]) / 0.35), 3), le = 10;
  return <div style={{ position: 'absolute', left: x + q[1] * W - le - 6, top: y + q[2] * H - le, width: (q[3] * W + 2 * le + 12) * k, height: q[4] * H + 2 * le, border: '7px solid #CC6B49', borderRadius: 14, boxSizing: 'border-box', boxShadow: '0 0 0 2400px rgba(245,241,232,0.42)' }} />;
};

/** riêng phần phim, phủ kín khối cha. Freeze + OffthreadVideo: mỗi khung hình của video lấy đúng một hình của đoạn phim, dựng lại lần nào cũng như nhau */
export const LongPhim: React.FC<{ p: Phim; s: number; w: number; h: number }> = ({ p, s, w, h }) => {
  const [x, y, W, H] = cuaSo(p, s, w, h);
  return <div style={{ position: 'absolute', left: 0, top: 0, width: w, height: h, overflow: 'hidden', background: '#EFE6D6' }}>
    <Freeze frame={hinhThu(p, s)}><OffthreadVideo src={staticFile(p.src)} muted style={{ position: 'absolute', left: 0, top: 0, width: W, height: H, maxWidth: 'none', transformOrigin: '0 0', transform: `translate(${x.toFixed(2)}px,${y.toFixed(2)}px)` }} /></Freeze>
    {p.nhin && <KhoanhDong ds={p.nhin} s={s} x={x} y={y} W={W} H={H} />}
  </div>;
};

/** cả khung lẫn phim, đặt ở p.hop. vao: giây khung bật ra (bỏ trống = có sẵn từ đầu cảnh) */
export const DoanPhim: React.FC<{ p: Phim; s: number; vao?: number }> = ({ p, s, vao }) => {
  const [x, y, w, h] = p.hop, [lx, ly, lw, lh] = p.long, dt = p.khung === 'dien_thoai', d = vao === undefined ? 1 : cl((s - vao) / 0.28), q = d - 1, nay = 1 + 2.4 * q * q * q + 1.4 * q * q, thanh = ly - y;
  return <div style={{ position: 'absolute', left: x, top: y, width: w, height: h, transform: `scale(${(0.86 + 0.14 * nay).toFixed(4)})`, borderRadius: dt ? 64 : 30, background: dt ? '#1D1714' : '#EDE3D3', border: dt ? undefined : `8px solid ${VIEN}`, boxSizing: 'border-box', boxShadow: '0 10px 0 rgba(90,50,24,0.24)', overflow: 'hidden' }}>
    <div style={{ position: 'absolute', left: dt ? 0 : -8, top: dt ? 0 : -8, width: w, height: h }}>
      {dt
        ? <div style={{ position: 'absolute', left: w / 2 - 92, top: thanh / 2 - 13, width: 184, height: 30, borderRadius: 20, background: '#000', border: '3px solid #3A302A', boxSizing: 'border-box' }} />
        : <>{['#CC6B49', '#E3AC45', '#5F7F48'].map((c, i) => <div key={c} style={{ position: 'absolute', left: 34 + i * 40, top: thanh / 2 - 8, width: 24, height: 24, borderRadius: 24, background: c }} />)}
          <div style={{ position: 'absolute', left: 172, top: thanh / 2 - 14, right: 34, height: 36, borderRadius: 18, background: '#FFFDF9', border: '3px solid #D8CDBB', boxSizing: 'border-box' }} /></>}
      <div style={{ position: 'absolute', left: lx - x, top: ly - y, width: lw, height: lh, overflow: 'hidden', borderRadius: dt ? '12px 12px 50px 50px' : 0 }}>
        <LongPhim p={p} s={s} w={lw} h={lh} />
        {p.ghi && <div style={{ position: 'absolute', left: 0, right: 0, bottom: 0, height: p.dai ?? (dt ? 92 : 78), background: '#EDE3D3' }} />}
        {p.ghi && <div style={{ position: 'absolute', [p.ghiPhai ? 'right' : 'left']: dt ? 34 : 18, bottom: dt ? 26 : 16, background: 'rgba(31,23,18,0.86)', color: '#FFF', borderRadius: 14, padding: '4px 18px 7px', fontSize: 34, fontWeight: 800, whiteSpace: 'nowrap' }}>{p.ghi}</div>}
      </div>
    </div>
  </div>;
};
