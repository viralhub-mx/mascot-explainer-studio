// Thêm 2 kiểu mở đầu và 2 kiểu kết cho khuôn v6, để có nhiều lựa chọn; khung kết phải khác 3 tập gần nhất, kiểu mở thì được trùng.
// Mở đầu dùng chung chữ với keo_rem (tem, de, so, donVi, anh, sau); kết dùng chung chữ với dien_thoai (anh, ten, nut, link, hoi, tra).
import React from 'react';
import { Img, staticFile } from 'remotion';
import { A, abs, boT, card, cl, coChu, eio, eo, Gr, Ico, INK, lerp, mid, Nhan, P, Photo, Pill, pulse, SH, T, V, vao, vuaCo, WH, nhipAnh } from './nen';
import { conCach, vaCua } from './luc';
import { batLat, KP } from './the';

const H = 760;
/** nền mờ dưới chữ mặt trước, cao thêm len px mà quãng chuyển vẫn dài như cũ */
export const nenMo = (len: number) => `linear-gradient(transparent, rgba(255,250,240,0.95) ${+((0.38 * 43000) / (430 + len)).toFixed(3)}%)`;
/** mặt trước của mọi mở đầu: ảnh thật + số lớn */
export const AnhSoLon: React.FC<{ c: any; u: number; tv: number; h?: number }> = ({ c, u, tv, h = H }) => {
  const len = coChu(c, 'lenDong', 0); // chữ hoa có dấu cao: dòng nhãn và nền mờ dời lên cho dấu có chỗ
  return (
  <>
    <Img src={staticFile(c.anh)} style={{ position: 'absolute', left: 0, top: 0, width: 984, height: h, objectFit: 'cover', objectPosition: c.pos || '50% 50%', transform: `scale(${((1.05 + 0.012 * u) * nhipAnh(tv)).toFixed(4)})` }} />
    <div style={{ ...abs(0, h - 430 - len, 984, 430 + len), background: nenMo(len) }} />
    <div style={{ ...abs(40, h - 274 - len, 880, 60), display: 'flex', alignItems: 'center', gap: 22 }}><Pill solid t="Y" size={40}>{c.tem}</Pill><span style={{ fontSize: coChu(c, 'de', vuaCo(52, c.de, 600, 36)), fontWeight: 900, color: INK, whiteSpace: 'nowrap' }}>{c.de}</span></div>
    <div style={{ ...abs(36, h - 204, 912, 190), display: 'flex', alignItems: 'baseline', gap: 24, transformOrigin: '20% 60%', transform: `scale(${pulse(tv, c.m.so, 0.06)})` }}><span style={{ fontSize: vuaCo(/\d/.test(c.so) ? 196 : 150, c.so, 620, 90), fontWeight: 900, color: INK, letterSpacing: -7, lineHeight: 0.96 }}>{c.so}</span><span style={{ fontSize: coChu(c, 'donVi', 100), whiteSpace: 'nowrap', fontWeight: 900, color: T.A.c }}>{c.donVi}</span></div>
  </>
  );
};
/** mặt sau của rèm và của thẻ lật: hiện ra là đã đủ nội dung (nhắc lại vế đầu kèm ảnh, câu hỏi, ô số chờ), số chốt điền vào ô chờ */
export const MatSau: React.FC<{ c: any; tv: number; w: number; t0: number }> = ({ c, tv, w, t0 }) => {
  const co = tv >= c.m.them, n = 1 + 0.02 * Math.sin(Math.max(0, tv - t0) * 7);
  return (
    <div style={{ ...abs(0, 0, w, H) }}>
      <div style={{ ...abs(40, 44, w - 80, 214), background: WH, borderRadius: 30, boxShadow: '0 10px 24px rgba(30,30,40,0.28)', overflow: 'hidden', display: 'flex', alignItems: 'center' }}>
        <Img src={staticFile(c.anh)} style={{ width: 270, height: 214, flex: 'none', objectFit: 'cover', objectPosition: c.pos || '50% 50%' }} />
        <div style={{ flex: 1, textAlign: 'center', color: INK, fontWeight: 900, whiteSpace: 'nowrap' }}><div style={{ fontSize: vuaCo(50, c.de, w - 400, 32), lineHeight: 1.2 }}>{c.de}</div><div style={{ fontSize: vuaCo(96, `${c.so} ${c.donVi}`, w - 400, 54), lineHeight: 1.1, marginTop: coChu(c, 'xuongSo', 0) }}>{c.so} <span style={{ color: T.A.c }}>{c.donVi}</span></div></div>
      </div>
      <div style={{ ...abs(40, 280, w - 80, 170), ...mid, fontSize: coChu(c, 'tren', vuaCo(150, c.sau[0], w - 90, 70)), fontWeight: 900, color: '#FFF', whiteSpace: 'nowrap' }}>{c.sau[0]}</div>
      <div style={{ ...abs(40, 470, w - 80, 240), ...mid, borderRadius: 36, boxSizing: 'border-box', background: co ? T.Y.tint : 'rgba(255,253,249,0.16)', border: co ? `8px solid ${T.Y.c}` : '8px dashed rgba(255,253,249,0.85)', color: co ? A : '#FFF', fontWeight: 900, whiteSpace: 'nowrap', transform: `scale(${(co ? pulse(tv, c.m.them, 0.07, 0.4) : n).toFixed(4)})` }}>
        {co ? <span style={{ fontSize: coChu(c, 'duoi', vuaCo(196, c.sau[1], w - 140, 80)), lineHeight: 1 }}>{c.sau[1]}</span> : <span style={{ fontSize: 190, lineHeight: 1 }}>?</span>}
      </div>
    </div>
  );
};
const giay = (ending: boolean | undefined, s: number) => ({ u: ending ? s - V.nenLoop : s, tv: ending ? -9 : s });

/* ---- mở đầu 3: cú hất tung cả tấm thẻ, mặt sau là câu hỏi */
export const LatMo: React.FC<KP & { ending?: boolean }> = ({ s, c, ending }) => {
  const { u, tv } = giay(ending, s), va = vaCua(c, c.m.lat), f = va ? batLat(tv, va.t, 0.5) : eio(P(tv, c.m.lat, 0.5)), a = 180 * f, lift = Math.sin(Math.PI * f), truoc = a < 90;
  return (
    <div style={{ ...abs(48, 285, 984, H), perspective: 2600 }}>
      <div style={{ position: 'absolute', inset: 0, borderRadius: 26, overflow: 'hidden', background: truoc ? WH : `linear-gradient(165deg,${T.A.c},#B4573A)`, boxShadow: SH, transform: `translateY(${(-26 * lift).toFixed(1)}px) scale(${(1 - 0.07 * lift).toFixed(4)}) rotateX(${(truoc ? a : a - 180).toFixed(2)}deg)` }}>
        {truoc ? <AnhSoLon c={c} u={u} tv={tv} /> : (
          <MatSau c={c} tv={tv} w={984} t0={c.m.lat} />
        )}
      </div>
    </div>
  );
};

/* ---- mở đầu 4: ảnh + số; cú ấn hai tay dán tấm biển đỏ đè ngang ảnh, rồi câu hỏi hiện trên biển */
export const DanMo: React.FC<KP & { ending?: boolean }> = ({ s, c, ending }) => {
  const { u, tv } = giay(ending, s), d = tv - c.m.dan, h = d >= 0, va = vaCua(c, c.m.dan), yen = !!va || !!c.nghiem, cach = va ? conCach(tv, va.t, 60) : 0, som = va ? 0.24 : 0.12, no = eio(P(tv, c.m.them - 0.08, 0.36)), bh = lerp(180, 330, no);
  const rung = !yen && h && d < 0.4 ? 7 * Math.exp(-d / 0.09) * Math.sin(d * 60) : 0, sq = yen ? 1 : h ? 1 - 0.07 * Math.exp(-d / 0.09) * Math.cos(d * 30) : lerp(1.4, 1, eo((d + 0.12) / 0.12));
  return (
    <div style={{ ...abs(48, 285, 984, H), transform: `translate(${rung.toFixed(1)}px,${(rung * 0.6).toFixed(1)}px)` }}>
      <div style={{ position: 'absolute', inset: 0, background: WH, borderRadius: 26, overflow: 'hidden', boxShadow: SH }}><AnhSoLon c={c} u={u} tv={tv} /></div>
      {d >= -som && <div style={{ ...abs(226, 60 - cach, 720, bh), background: `linear-gradient(170deg,${T.A.c},#B4573A)`, border: `10px solid ${WH}`, borderRadius: 30, boxSizing: 'border-box', boxShadow: h ? '0 14px 26px rgba(60,30,15,0.35)' : '0 60px 80px rgba(60,30,15,0.25)', opacity: cl((d + som) / (va ? 0.1 : 0.06)), transform: `rotate(-3deg) scale(${sq.toFixed(4)})`, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 8 }}>
        <div style={{ fontSize: coChu(c, 'sau0', vuaCo(96, c.sau[0], 640, 54)), fontWeight: 900, color: '#FFF', lineHeight: 1.1, whiteSpace: 'nowrap' }}>{c.sau[0]}</div>
        <Gr s={tv} t={c.m.them} h={150} k="no"><div style={{ fontSize: coChu(c, 'sau1', vuaCo(138, c.sau[1], 640, 70)), fontWeight: 900, color: T.Y.mid, lineHeight: 1.1, whiteSpace: 'nowrap' }}>{c.sau[1]}</div></Gr>
        {[[-60, -8, -40], [620, -8, 38]].map(([a, b, r], i) => <div key={i} style={{ ...abs(a, b, 140, 48), background: 'rgba(246,220,160,0.9)', transform: `rotate(${r}deg)`, boxShadow: '0 2px 5px rgba(60,40,20,0.2)' }} />)}
      </div>}
    </div>
  );
};

const NutNhom: React.FC<KP & { w: number }> = ({ s, c, w }) => { const xong = s >= c.m.nut + 0.5; return s < c.m.nut ? null : <div style={{ width: w, height: 104, ...vao(s, c.m.nut, 'nay') }}><div style={{ width: '100%', height: '100%', borderRadius: 28, background: xong ? T.G.dk : T.G.c, ...mid, gap: 14, fontSize: vuaCo(50, c.nut, w - 90, 32), fontWeight: 900, color: '#FFF', whiteSpace: 'nowrap', transform: `scale(${pulse(s, c.m.nut + 0.5, -0.07, 0.3)})` }}>{xong && <Ico k="check" s={52} col="#FFF" />}{c.nut}</div></div>; };
const Mat: React.FC<{ d: number; nen: string; cu?: boolean }> = ({ d, nen, cu }) => <div style={{ width: d, height: d, flex: 'none', borderRadius: d, background: nen, overflow: 'hidden', ...mid }}>{cu ? <Img src={staticFile(`${V.cu.nguoc_nhin.src}_closed.png`)} style={{ height: d * 1.5, marginTop: d * 0.36 }} /> : <Ico k="user" s={d * 0.62} col="#FFF" />}</div>;

/* ---- kết 3: trước mốc link là ảnh đầy thẻ; đúng mốc link ảnh lùi xuống nửa dưới, khung nhóm + dòng ghim hiện ở trên; ảnh mờ đi khi bình luận hiện lên */
export const BinhLuan: React.FC<KP> = ({ s, c }) => {
  const khung = Math.max(c.t + 0.1, c.m.link), k = c.m.link <= c.t + 0.1 ? 1 : eio(P(s, khung - 0.2, 0.34)), y = lerp(466, 772, k), h = 1030 - y;
  return (
  <>
    <div style={{ ...abs(48, 445, 984, 600), ...card('B', 6), transform: `scale(${lerp(0.92, 1, boT(s, c.t + 0.05, 0.42, 1.2)).toFixed(4)})` }} />
    <div style={{ ...abs(76, 466, 928, 292), background: WH, borderRadius: 26, border: `5px solid ${T.B.mid}`, boxSizing: 'border-box', ...vao(s, khung, 'no') }}>
      <div style={{ ...abs(26, 20, 860, 56), display: 'flex', alignItems: 'center', gap: 14 }}><Ico k="link" s={46} col={T.B.c} /><span style={{ fontSize: 40, fontWeight: 900, color: T.B.dk, whiteSpace: 'pre' }}><Nhan s={c.link} c={T.B.c} /></span></div>
      <div style={{ ...abs(26, 90, 470, 170), display: 'flex', alignItems: 'center', gap: 20 }}><Mat d={124} nen={T.Y.mid} cu /><div style={{ fontSize: Math.min(vuaCo(44, c.ten[0], 320, 30), vuaCo(44, c.ten[1], 320, 30)), fontWeight: 900, color: INK, lineHeight: 1.18, whiteSpace: 'nowrap' }}><div>{c.ten[0]}</div><div>{c.ten[1]}</div></div></div>
      <div style={abs(514, 122, 384, 110)}><NutNhom s={s} c={c} w={380} /></div>
    </div>
    <div style={{ ...abs(0, 0, 1080, 1920), ...vao(s, c.t + 0.14, 'no'), transformOrigin: `540px ${y + h / 2}px` }}>
      <Photo n={c.anh} s={s} t0={c.t} t1={c.het} style={abs(76, y, 928, h)} pos={c.pos} r={26} />
      <div style={{ ...abs(76, y, 928, h), borderRadius: 26, background: WH, opacity: 0.6 * eo(P(s, c.m.gui - 0.1, 0.3)) }} />
    </div>
    <div style={{ ...abs(76, 776, 928, 250), display: 'flex', flexDirection: 'column', justifyContent: 'center' }}>
      <Gr s={s} t={c.m.gui} h={122}><div style={{ width: 928, paddingLeft: 16, boxSizing: 'border-box', display: 'flex', alignItems: 'center', gap: 18 }}><Mat d={84} nen={T.B.c} /><div style={{ background: T.B.tint, borderRadius: '8px 30px 30px 30px', padding: '16px 26px', fontSize: vuaCo(44, c.hoi.replace('\n', ' '), 740, 30), fontWeight: 900, color: INK, whiteSpace: 'nowrap' }}>{c.hoi.replace('\n', ' ')}</div></div></Gr>
      <Gr s={s} t={c.m.tra} h={122}><div style={{ width: 928, paddingLeft: 116, boxSizing: 'border-box', display: 'flex', alignItems: 'center', gap: 18 }}><Mat d={84} nen={T.G.c} /><div style={{ background: T.G.tint, border: `4px solid ${T.G.c}`, borderRadius: '8px 30px 30px 30px', padding: '8px 26px', fontSize: 42, fontWeight: 900, color: INK, lineHeight: 1.18, whiteSpace: 'pre' }}><div style={{ fontSize: 34, color: T.G.dk }}>{c.tra[0]}</div>{c.tra[1]}</div></div></Gr>
    </div>
  </>
  );
};

/* ---- kết 4: phong bì mở nắp, thiệp mời vào nhóm trượt lên; câu hỏi đáp hiện hai bên thân thiệp */
export const ThiepMoi: React.FC<KP> = ({ s, c }) => {
  const mo = eio(P(s, c.m.mo, 0.34)), len = eo(P(s, c.m.mo + 0.2, 0.5)), xep = eio(P(s, c.m.gui - 0.14, 0.4)), y = lerp(720, 466, len);
  return (
    <>
      <div style={{ ...abs(48, 445, 984, 600), ...card('Y', 6), overflow: 'hidden', transform: `scale(${lerp(0.92, 1, boT(s, c.t + 0.05, 0.42, 1.2)).toFixed(4)})` }} />
      <div style={{ ...abs(48, 445, 984, 600), clipPath: 'inset(6px round 26px)' }}>
        <div style={{ ...abs(102, 255, 780, 400), background: '#C98B3C', borderRadius: 26 }} />
        <div style={{ ...abs(102, 255, 780, 220), transformOrigin: '50% 0%', transform: `scaleY(${lerp(1, -1, mo).toFixed(3)})`, zIndex: mo < 0.5 ? 6 : 0 }}><svg width={780} height={220}><path d="M14 4 L390 206 L766 4 Z" fill={mo < 0.5 ? '#E0A856' : '#B97C30'} stroke="#8A5E12" strokeWidth={6} strokeLinejoin="round" /></svg></div>
        <div style={{ ...abs(142, y - 445, 700, 420), background: WH, border: `6px solid ${T.A.c}`, borderRadius: 26, boxSizing: 'border-box', overflow: 'hidden', zIndex: 3, boxShadow: '0 10px 24px rgba(60,40,20,0.2)' }}>
          <div style={{ ...abs(26, 24, 636, 128), display: 'flex', alignItems: 'center', gap: 22 }}><Mat d={124} nen={T.Y.mid} cu /><div style={{ fontSize: Math.min(vuaCo(52, c.ten[0], 470, 32), vuaCo(52, c.ten[1], 470, 32)), fontWeight: 900, color: INK, lineHeight: 1.18, whiteSpace: 'nowrap' }}><div>{c.ten[0]}</div><div>{c.ten[1]}</div></div></div>
          <div style={abs(34, 172, 620, 110)}><NutNhom s={s} c={c} w={620} /></div>
          {s >= c.m.link && <div style={{ ...abs(34, 288, 620, 80), ...mid, opacity: 1 - xep }}><div style={vao(s, c.m.link, 'no')}><Pill t="B" size={42}><Ico k="link" s={46} col={T.B.c} /><span style={{ whiteSpace: 'pre' }}><Nhan s={c.link} c={T.B.c} /></span></Pill></div></div>}
        </div>
        <div style={{ ...abs(102, 330, 780, 330), zIndex: 5 }}><svg width={780} height={330}><path d="M0 0 L390 150 L780 0 V330 H0 Z" fill="#E9B665" stroke="#8A5E12" strokeWidth={6} strokeLinejoin="round" /></svg></div>
        <div style={{ ...abs(30, 316, 924, 262), zIndex: 7, display: 'flex', flexDirection: 'column', justifyContent: 'center' }}>
          <Gr s={s} t={c.m.gui} h={124}><div style={{ width: 924, display: 'flex', justifyContent: 'flex-end' }}><div style={{ background: T.B.c, borderRadius: '30px 30px 6px 30px', padding: '16px 28px', fontSize: vuaCo(46, c.hoi.replace('\n', ' '), 780, 30), fontWeight: 900, color: '#FFF', whiteSpace: 'nowrap', boxShadow: SH }}>{c.hoi.replace('\n', ' ')}</div></div></Gr>
          <Gr s={s} t={c.m.tra} h={132}><div style={{ width: 924, display: 'flex' }}><div style={{ background: T.G.tint, border: `5px solid ${T.G.c}`, borderRadius: '30px 30px 30px 6px', padding: '8px 28px', fontSize: 44, fontWeight: 900, color: INK, lineHeight: 1.18, whiteSpace: 'pre', boxShadow: SH }}><div style={{ fontSize: 36, color: T.G.dk }}>{c.tra[0]}</div>{c.tra[1]}</div></div></Gr>
        </div>
      </div>
    </>
  );
};
