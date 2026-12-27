// Khuôn cu_ga, cu_ke: các cảnh "màn hình" (ảnh lớn, trang web, khung chat, cửa sổ lệnh, hai cột, danh sách công cụ, bình luận ghim).
// Toạ độ, cỡ chữ, đường máy quay do scripts/canh_man_hinh.py tính sẵn; ở đây chỉ vẽ.
import React from 'react';
import { Img, staticFile } from 'remotion';
import { A, abs, bo, CS, eio, eo, INK, lerp, mid, P } from '../khuon6/nen';
import { DAM, DO, K, KEM, Lop, nhay, pic, sin, XANH } from './hinh';

type Ve = React.FC<{ l: Lop; s: number }>;
const BONG = '0 12px 0 rgba(90,50,24,0.24)', MONO = 'Menlo, Consolas, "DejaVu Sans Mono", monospace';
const hop = (x: number, y: number, w: number, h: number, st?: CS): CS => ({ ...abs(x, y, w, h), background: KEM, border: `9px solid ${K}`, borderRadius: 32, boxSizing: 'border-box', overflow: 'hidden', boxShadow: BONG, ...st });
/** khung trượt lên lúc vào cảnh, không mờ chồng */
const vao = (s: number, t: number, dy = 90) => `translateY(${((1 - bo(P(s, t, 0.3), 1.1)) * dy).toFixed(1)}px)`;
const nho = (s: number, t: number, tu = 0.6) => `scale(${lerp(tu, 1, bo(P(s, t, 0.26), 1.4)).toFixed(3)})`;
const dongChu = (w: number, h: number, co: number, st?: CS): CS => ({ ...abs(0, 0, w, h), display: 'flex', alignItems: 'center', fontSize: co, fontWeight: 900, whiteSpace: 'nowrap', ...st });
/** nhịp bấm nút ở cảnh mời: 0 → 1 → 0, lặp mỗi 1,1 giây */
export const nhanBam = (s: number, t: number) => (s < t ? 0 : nhay((s - t) % 1.1, 0, 0.34));

/* ảnh lớn, trang web: máy quay đi giữa các vị trí đã tính, ảnh luôn phủ kín khung */
const Khung: Ve = ({ l, s }) => {
  const thanh = l.diaChi ? 74 : 0, fw = l.w - 20, fh = l.h - 20 - thanh;
  let [, k, ox, oy] = l.cam[0];
  l.cam.slice(1).forEach(([t, k1, x1, y1]: number[]) => { const u = eio(P(s, t - 0.08, 0.5)); if (u > 0) { k = lerp(k, k1, u); ox = lerp(ox, x1, u); oy = lerp(oy, y1, u); } });
  const v = [...l.vung].reverse().find((q: number[]) => s >= q[0] + 0.3 && s < q[1]), ho = v?.[6] ? 0 : 12; // có v[6]: khung đã tính trọn trong khe giữa hai dòng chữ
  const troi = 1 + (l.troi ?? 0.03) * P(s, l.tu, Math.max(3, l.den - l.tu)), truot = l.truot ? (1 - eo(P(s, l.tu, 0.28))) * fw : 0;
  const trong = <div style={{ ...abs(0, thanh, fw, fh), overflow: 'hidden' }}><div style={{ ...abs(0, 0, fw, fh), transform: `translateX(${truot.toFixed(1)}px)` }}>
    <div style={{ ...abs(0, 0, fw, fh), transformOrigin: '50% 45%', transform: `scale(${troi.toFixed(4)})` }}>
      <Img src={staticFile(pic(l.n).src)} style={{ ...abs(ox, oy, l.iw * k, l.ih * k), maxWidth: 'none' }} />
      {v && <div style={{ ...abs(ox + v[2] * k - ho, oy + v[3] * k - ho, v[4] * k + 2 * ho, v[5] * k + 2 * ho), border: `${v?.[6] ?? 9}px solid ${A}`, borderRadius: 20, boxSizing: 'border-box', boxShadow: '0 0 0 3000px rgba(43,31,24,0.2)', transform: `scale(${(lerp(1.14, 1, eo(P(s, v[0] + 0.3, 0.22))) + (v[6] ? 0.003 : 0.012) * sin(s * 6)).toFixed(4)})` }} />}
    </div></div></div>;
  if (l.long) return <div style={{ ...abs(l.x - l.w / 2 + 10, l.y + 10, fw, fh), overflow: 'hidden', borderRadius: 24 }}>{trong}</div>;
  return <div style={{ ...hop(l.x - l.w / 2, l.y, l.w, l.h, { borderWidth: 10, borderRadius: 34, background: '#E9DFD0' }), transform: vao(s, l.tu) }}>
    {trong}
    {thanh > 0 && <div style={{ ...abs(0, 0, fw, thanh), background: '#E9DFD0', borderBottom: `6px solid ${K}`, boxSizing: 'border-box' }}>
      {['#E8503A', '#F0B63B', '#5F7F48'].map((c, i) => <div key={c} style={{ ...abs(26 + i * 38, 21, 26, 26), borderRadius: 13, background: c }} />)}
      <div style={{ ...abs(152, 8, fw - 176, 52), background: '#FFF', borderRadius: 26, border: '3px solid #C9B99F', boxSizing: 'border-box' }} /><div style={{ ...dongChu(fw - 200, 66, l.coDiaChi, { left: 180, fontWeight: 700, color: INK }) }}>{l.diaChi}</div>
    </div>}
  </div>;
};

const Vien: Ve = ({ l, s }) => <div style={{ ...hop(l.x - l.w / 2, l.y, l.w, l.h, { borderWidth: 10, borderRadius: 34, background: '#E9DFD0' }), transform: vao(s, l.tu) }} />;

/* khung trò chuyện */
const Chat: Ve = ({ l, s }) => <div style={{ ...hop(l.x, l.y, l.w, l.h), transform: vao(s, l.tu) }}>
  <div style={{ ...abs(0, 0, l.w - 18, 104), background: '#F3EADC', borderBottom: `6px solid ${K}`, boxSizing: 'border-box' }} />
  <div style={{ ...abs(28, 14, 72, 72), ...mid, borderRadius: 36, background: l.logo ? '#FFF' : XANH, border: `4px solid ${K}`, boxSizing: 'border-box', overflow: 'hidden' }}>
    {l.logo ? <Img src={staticFile(l.logo)} style={{ width: 46, height: 46, objectFit: 'contain' }} /> : <svg viewBox="0 0 48 48" style={{ width: 44, height: 44 }}><path d="M8 11H40V32H24L14 40V32H8Z" fill="#FFF" /></svg>}</div>
  <div style={dongChu(700, 98, l.coTen, { left: 121, color: INK })}>{l.ten}</div>
  {l.tin.map((q: any, i: number) => {
    const kia = q.ai === 'kia';
    if (s < q.t) return q.go !== undefined && s >= q.go ? <div key={i} style={{ ...abs(q.x, q.y, 150, 94), ...mid, gap: 14, background: '#F3EADC', borderRadius: 30 }}>{[0, 1, 2].map((j) => <div key={j} style={{ width: 18, height: 18, borderRadius: 9, background: '#8C7A64', transform: `translateY(${(-12 * Math.max(0, sin(s * 9 - j * 0.9))).toFixed(1)}px)` }} />)}</div> : null;
    return <div key={i} style={{ ...abs(q.x, q.y, q.w, q.h), background: kia ? '#F3EADC' : '#DCE8F2', borderRadius: 30, boxSizing: 'border-box', padding: '12px 32px 0', fontSize: l.co, fontWeight: 800, lineHeight: '60px', color: INK, whiteSpace: 'nowrap', transformOrigin: kia ? '0 100%' : '100% 100%', transform: nho(s, q.t) }}>
      {q.loai ? <div style={{ display: 'flex', alignItems: 'center', gap: 20 }}><span style={{ background: DO, color: '#FFF', borderRadius: 12, padding: '0 18px', fontSize: 40, lineHeight: '54px', fontWeight: 900 }}>{q.loai}</span>{q.dong[0]}</div> : q.dong.map((d: string, j: number) => <div key={j}>{d}</div>)}
    </div>; })}
  <div style={{ ...abs(0, l.h - 18 - 92, l.w - 18, 92), background: '#F3EADC', borderTop: `5px solid ${K}`, boxSizing: 'border-box' }}>
    <div style={{ ...abs(26, 12, l.w - 160, 60), background: '#FFF', borderRadius: 30 }} /><div style={{ ...abs(l.w - 420, 22, 6, 40), background: Math.floor(s * 2.4) % 2 ? '#FFF' : INK }} />
    <div style={{ ...abs(l.w - 106, 10, 64, 64), ...mid, borderRadius: 32, background: A }}><svg viewBox="0 0 48 48" style={{ width: 36, height: 36 }}><path d="M24 40V10M11 22L24 9L37 22" fill="none" stroke="#FFF" strokeWidth={7} strokeLinecap="round" strokeLinejoin="round" /></svg></div>
  </div>
</div>;

/* cửa sổ lệnh: dòng "$ …" gõ từng chữ, con trỏ nháy ở dòng cuối */
const Lenh: Ve = ({ l, s }) => {
  const co = [...l.dong].reverse().findIndex((d: any) => s >= d.t), cuoi = co < 0 ? 0 : l.dong.length - 1 - co, nhap = Math.floor(s * 2.6) % 2 === 0;
  return <div style={{ ...hop(l.x, l.y, l.w, l.h, { background: '#1D1F21' }), transform: vao(s, l.tu) }}>
    <div style={{ ...abs(0, 0, l.w - 18, 86), background: '#E9DFD0' }}>{['#E8503A', '#F0B63B', '#5F7F48'].map((c, i) => <div key={c} style={{ ...abs(28 + i * 40, 29, 28, 28), borderRadius: 14, background: c }} />)}<div style={dongChu(700, 82, 42, { left: 161, color: INK })}>{l.tieuDe}</div></div>
    {l.dong.map((d: any, i: number) => {
      if (s < d.t && i) return null;
      const lenh = d.chu.startsWith('$ '), n = d.go ? Math.floor(d.chu.length * P(s, d.t, d.go)) : d.chu.length, than = s < d.t ? '' : d.chu.slice(0, n);
      return <div key={i} style={{ ...abs(31, d.y, l.w - 60, l.co * 1.4), whiteSpace: 'pre', fontFamily: MONO, fontSize: l.co, fontWeight: 700, lineHeight: 1.4, color: lenh ? '#FFF' : '#A9D39A', transform: lenh ? undefined : `translateX(${((1 - eo(P(s, d.t, 0.2))) * -30).toFixed(1)}px)` }}>
        {lenh && than ? <><span style={{ color: '#F2B48F' }}>$</span>{than.slice(1)}</> : than}{i === cuoi && <span style={{ color: '#F2B48F', opacity: nhap ? 1 : 0 }}>▌</span>}</div>; })}
  </div>;
};

const Dau: React.FC<{ k: string; c: string; t: number; s: number; co: number }> = ({ k, c, t, s, co, l0 = co * 0.615 - 21 }: any) => <svg viewBox="0 0 48 48" style={{ ...abs(22, l0, 46, 46), overflow: 'visible', transform: nho(s, t, 0.2) }}>
  <circle cx={24} cy={24} r={k === 'cham' ? 11 : 24} fill={c} />{k === 'dung' && <path d="M13 25L21 33L36 16" fill="none" stroke="#FFF" strokeWidth={6} strokeLinecap="round" strokeLinejoin="round" />}{k === 'sai' && <path d="M15 15L33 33M33 15L15 33" fill="none" stroke="#FFF" strokeWidth={6} strokeLinecap="round" />}</svg>;
const HaiCot: Ve = ({ l, s }) => <>{l.cot.map((c: any, i: number) => {
  const chon = l.chon && s >= l.chonLuc ? (l.chon === c.ben ? 1 : -1) : 0, u = chon ? eo(P(s, l.chonLuc, 0.25)) : 0;
  return <div key={c.ben} style={{ ...hop(c.x, l.y, l.w, l.h, { borderColor: chon > 0 ? c.mau : K, borderWidth: chon > 0 ? 14 : 9 }), transform: `${vao(s, l.tu + i * 0.1)} scale(${(1 + (chon > 0 ? 0.022 : -0.03) * u + (chon > 0 ? 0.006 * sin(s * 5) : 0)).toFixed(4)})`, filter: chon < 0 ? `grayscale(${(0.75 * u).toFixed(2)})` : undefined }}>
    <div style={{ ...abs(0, 0, l.w, 100), ...mid, width: l.w - (chon > 0 ? 28 : 18), background: c.mau, color: '#FFF', fontSize: c.co, fontWeight: 900, whiteSpace: 'nowrap', paddingBottom: 6, boxSizing: 'border-box' }}>{c.ten}</div>
    {c.n && <div style={{ ...abs(0, 100, l.w - 18, 296), overflow: 'hidden', borderBottom: `6px solid ${K}`, boxSizing: 'border-box' }}><Img src={staticFile(pic(c.n).src)} style={{ width: '100%', height: '100%', objectFit: 'cover', transform: `scale(${(1.02 + 0.05 * P(s, l.tu, 5)).toFixed(4)})` }} /></div>}
    {c.dong.map((d: any, j: number) => s >= d.t && <div key={j} style={abs(0, d.y - 9, l.w - 18, d.h)}><Dau k={c.dau} c={c.mau} t={d.t} s={s} co={l.co} /><div style={{ ...abs(83, 0, l.w - 110, d.h), fontSize: l.co, lineHeight: `${Math.round(l.co * 1.23)}px`, fontWeight: 900, color: INK, whiteSpace: 'nowrap', transform: `translateX(${((1 - eo(P(s, d.t, 0.2))) * 26).toFixed(1)}px)` }}>{d.dong.map((q: string) => <div key={q}>{q}</div>)}</div></div>)}
  </div>; })}</>;

/* tên các công cụ xếp dọc cạnh cú: đang nói thì nền cam, nói rồi thì có dấu đã xong, chưa tới thì để ô trống */
const Muc: Ve = ({ l, s }) => <>{l.ds.map((m: any, i: number) => {
  const toi = s >= m.t, dang = toi && !(l.ds[i + 1] && s >= l.ds[i + 1].t);
  return <div key={i} style={{ ...abs(l.x, m.y, l.w, l.h), background: dang ? A : KEM, border: toi ? `6px solid ${K}` : '6px dashed #B9A78F', borderRadius: 22, boxSizing: 'border-box', transform: toi ? nho(s, m.t, 0.85) : undefined, transformOrigin: '0 50%' }}>
    <div style={{ ...abs(12, 0, 46, l.h - 12), ...mid }}>{toi && !dang ? <svg viewBox="0 0 48 48" style={{ width: 40, height: 40 }}><circle cx={24} cy={24} r={23} fill={DAM} /><path d="M13 25L21 33L36 16" fill="none" stroke="#FFF" strokeWidth={6} strokeLinecap="round" strokeLinejoin="round" /></svg> : <div style={{ width: 20, height: 20, borderRadius: 10, background: dang ? '#FFF' : '#B9A78F' }} />}</div>
    {toi && <div style={dongChu(l.w - 90, l.h - 12, l.co, { left: 74, color: dang ? '#FFF' : INK, paddingBottom: 4, boxSizing: 'border-box' })}>{m.ten}</div>}
  </div>; })}</>;

/* bình luận được ghim: khung trượt lên, bình luận hiện, thẻ nhóm hiện, nút bấm nhịp theo ngón tay cú */
const Ghim: Ve = ({ l, s }) => {
  const [tx, ty, tw, th] = l.the, [nx, ny, nw, nh] = l.nut, t0 = l.hienThe + 0.35, b = nhanBam(s, t0), q = s < t0 ? 1 : ((s - t0) % 1.1) / 0.7, h = pic(l.dai), nut = l.ben === 'trai' ? nx : nx + nw;
  return <><div style={{ ...hop(l.x, l.y, l.w, l.h), transform: vao(s, l.tu, 500) }}>
    <div style={{ ...abs(0, 0, l.w - 18, 116), ...mid, background: A, color: '#FFF', fontSize: 74, fontWeight: 900, letterSpacing: -1, whiteSpace: 'nowrap', paddingBottom: 8, boxSizing: 'border-box' }}>{l.tieu}</div></div>
    {s >= l.hien && <div style={{ ...abs(0, 0, 1080, 1400), transformOrigin: '120px 460px', transform: nho(s, l.hien, 0.8) }}>
      <div style={{ ...abs(72, 432, 108, 108), borderRadius: 54, border: `6px solid ${K}`, background: '#F6CFB4', overflow: 'hidden', boxSizing: 'border-box' }}><Img src={staticFile(`${h.src}_closed${h.ext}`)} style={{ position: 'absolute', width: h.w * 0.21, left: 48 - (h.fx || 0) * 0.21, top: 8 - ((h.fy || 0) - (h.fig || 0)) * 0.21, maxWidth: 'none' }} /></div>
      <div style={{ ...abs(198, 422, 300, 44), display: 'flex', alignItems: 'center', gap: 10, fontSize: 38, fontWeight: 900, color: DO, whiteSpace: 'nowrap' }}><svg viewBox="0 0 48 48" style={{ width: 40, height: 40, transform: `rotate(${(30 + 7 * sin(s * 5)).toFixed(1)}deg)` }}><path d="M15 5H33L30 9V20L37 28H11L18 20V9Z" fill={DO} /><path d="M24 28V45" stroke={DO} strokeWidth={5} strokeLinecap="round" /></svg>Đã ghim</div>
      <div style={{ ...abs(198, 476, 800, l.cao), background: '#EFE6D6', borderRadius: 30 }} /><div style={dongChu(740, 56, 42, { left: 228, top: 476 + l.cao * 0.09, color: XANH })}>{l.kenh}</div><div style={dongChu(740, 80, l.coMoi, { left: 228, top: 476 + l.cao * 0.46, color: INK })}>{l.moi}</div></div>}
    {s >= l.hienThe && <div style={{ ...abs(0, 0, 1080, 1400), transformOrigin: `${tx + tw / 2}px ${ty}px`, transform: nho(s, l.hienThe, 0.8) }}>
      <div style={{ ...abs(tx, ty, tw, th), background: '#FFF', border: `6px solid ${K}`, borderRadius: 26, boxSizing: 'border-box' }} />
      <div style={{ ...abs(tx + 20, ty + 20, 80, 80), ...mid, borderRadius: 20, background: '#DCE8F2' }}><svg viewBox="0 0 48 48" style={{ width: 60, height: 60 }}>{[[13, 19, 5], [35, 19, 5], [24, 16, 7]].map(([x, y, r], i) => <g key={i} fill={i === 2 ? XANH : '#7FA3C7'}><circle cx={x} cy={y} r={r} /><path d={`M${x - r * 1.7} ${y + r * 3.3}C${x - r * 1.7} ${y + r * 0.9} ${x + r * 1.7} ${y + r * 0.9} ${x + r * 1.7} ${y + r * 3.3}Z`} /></g>)}</svg></div>
      <div style={{ ...abs(tx + 114, ty + (l.nhom.length > 1 ? 14 : 34), tw - 120, 112), fontSize: l.coNhom ?? 48, lineHeight: '56px', fontWeight: 900, color: INK, whiteSpace: 'nowrap' }}>{l.nhom.map((d: string) => <div key={d}>{d}</div>)}</div>
      {q < 1 && [0, 0.22].map((tre) => q > tre && <div key={tre} style={{ ...abs(nut - 70, ny + nh / 2 - 70, 140, 140), borderRadius: 70, border: `9px solid ${A}`, boxSizing: 'border-box', opacity: 1 - q, transform: `scale(${(0.3 + 1.5 * (q - tre)).toFixed(3)})` }} />)}
      <div style={{ ...abs(nx, ny, nw, nh), ...mid, background: b > 0.3 ? '#A94F30' : A, border: `6px solid ${K}`, borderRadius: 26, boxSizing: 'border-box', color: '#FFF', fontSize: 54, fontWeight: 900, whiteSpace: 'nowrap', paddingBottom: 6, transform: `scale(${(1 - 0.06 * b).toFixed(4)})`, boxShadow: `0 ${(8 * (1 - b)).toFixed(1)}px 0 ${K}` }}>Bấm vào đây</div>
      {l.link && <div style={{ ...abs(tx + 14, ny - 62, tw - 28, 50), ...mid, fontSize: l.coLink, fontWeight: 800, color: XANH, whiteSpace: 'nowrap', textDecoration: 'underline' }}>{l.link}</div>}
    </div>}
  </>;
};
const Buc: Ve = ({ l }) => <div style={{ ...abs(l.x - l.w / 2, l.y, l.w, 1376 - l.y), background: 'linear-gradient(#D69555,#BD7A41)', border: `8px solid ${K}`, borderRadius: 18, boxSizing: 'border-box' }} />;

/** tên lớp -> hình vẽ; thêm kiểu mới: một hàm ở đây, một hàm ở scripts/canh_man_hinh.py */
export const ManHinh: Record<string, Ve> = { khung: Khung, vien: Vien, chat: Chat, lenh: Lenh, hai_cot: HaiCot, muc: Muc, ghim: Ghim, buc: Buc };
