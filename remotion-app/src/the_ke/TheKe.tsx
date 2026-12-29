// KHUÔN the_ke: thẻ thông tin tràn vùng an toàn của Reels, không có nhân vật nào. Số đo ở config/bang_so.json, mục "the_ke"; mốc giây do scripts/khuon_the_ke.py tính.
import React from 'react';
import { AbsoluteFill, Audio, staticFile, useCurrentFrame } from 'remotion';
import BS from '../../../config/bang_so.json';
import { FONT_FAMILY } from '../MascotExplainer';
import { A, abs, bo, Ca, cl, D, eo, IN, INK, MAU_NEN, nenGiay, NHAN, NUT, P, PD, S, VET, VU } from './chung';
import { KIEU } from './canh';

/** hướng đẩy cảnh xoay vòng, chỉ đẩy ngang: đẩy dọc thì chữ của thẻ lướt qua 14 % trên cùng */
const HUONG: [number, number][] = [[-1, 0], [1, 0]];

/** số minh hoạ: nhãn nằm trên mép dưới vùng thẻ, né cột nút. Ô câu lệnh đã ghi "Ví dụ" ở đầu ô thì thôi */
const coNhan = (c: Ca) => c.viDu && !(c.kieu === 'lenh' && /ví dụ/i.test(c.nhan || ''));
const NhanViDu: React.FC = () => <div style={{ position: 'absolute', right: 1080 - NUT.x + 24, top: VU.day - 42, height: 62, boxShadow: '0 0 0 4px #FFF', padding: '0 26px', borderRadius: 999, background: INK, color: '#FFF', fontSize: S.chu.san, fontWeight: 900, lineHeight: '62px', whiteSpace: 'nowrap' }}>VÍ DỤ</div>;
const Canh: React.FC<{ s: number; c: Ca }> = ({ s, c }) => { const X = KIEU[c.kieu]; return <><X s={s} c={c} />{coNhan(c) && <NhanViDu />}</>; };

const San: React.FC<{ s: number }> = ({ s }) => {
  let i = 0; D.canh.forEach((c, j) => { if (s >= c.t - 1e-6) i = j; });
  const c = D.canh[i], tr = D.canh[i - 1];
  if (!c) return null;
  const k = i ? eo(P(s, c.t, S.chuyen_giay)) : 1, [hx, hy] = HUONG[i % HUONG.length];
  // cảnh cũ bị đẩy ra cùng lúc cảnh mới vào: không mờ chồng, không có khung trống. Cắt ở mép dưới vùng thẻ nên phụ đề và đáy luôn sạch
  const o = (a: number): React.CSSProperties => ({ transform: `translate(${(hx * a * 1100).toFixed(1)}px,${(hy * a * 1330).toFixed(1)}px)` });
  return (
    <div style={{ ...abs(0, 0, 1080, VU.day + (coNhan(c) || (tr && coNhan(tr)) ? 26 : 14)), overflow: 'hidden' }}>
      {k < 1 && tr && <AbsoluteFill style={o(k)}><Canh s={s} c={tr} /></AbsoluteFill>}
      <AbsoluteFill style={k < 1 ? o(k - 1) : undefined}><Canh s={s} c={c} /></AbsoluteFill>
    </div>
  );
};
/** phụ đề hạ xuống chỗ đứng từ phía trên, kể cả lúc nảy quá đà cũng không xuống thấp hơn chỗ đứng: dưới nó là đáy sạch */
const truotPhuDe = (k: number) => -Math.max(0, 1 - k) * PD.truot;
const PhuDe: React.FC<{ s: number }> = ({ s }) => {
  const c = D.phu.find((x) => s >= (x.tu ?? x.start - 0.06) && s < x.het);
  if (!c) return null;
  const k = c.tu === 0 ? 1 : bo(P(s, c.start - 0.06, 0.2), 1.4);
  return (
    <div style={{ ...abs(PD.x, PD.y, PD.w, PD.h), display: 'flex', alignItems: 'center' }}>
      <div style={{ width: 12, alignSelf: 'stretch', margin: '24px 0', background: A, borderRadius: 9, flex: 'none', position: 'absolute', left: -30 }} />
      <div style={{ fontSize: PD.co, fontWeight: 900, lineHeight: 1.24, letterSpacing: -0.6, color: INK, textWrap: 'balance' as any, transform: `translateY(${truotPhuDe(k).toFixed(1)}px)`, opacity: cl(k * 2) }}>
        {c.words.map((w, i) => { const m = w.hl ? eo(P(s, w.start, 0.2)) : 0; return <React.Fragment key={i}><span style={{ whiteSpace: 'nowrap', color: w.hl ? A : INK, backgroundImage: `linear-gradient(${VET},${VET})`, backgroundRepeat: 'no-repeat', backgroundPosition: '0 88%', backgroundSize: `${(m * 100).toFixed(1)}% 32%` }}>{w.w}</span>{i < c.words.length - 1 ? ' ' : ''}</React.Fragment>; })}
      </div>
    </div>
  );
};
/** tên kênh (config/kenh.json): một dòng nhỏ giữa vùng thẻ và phụ đề, nền cùng màu trang nên cảnh trượt qua không lẫn vào chữ */
const TenKenh: React.FC = () => {
  const n = S.ten_kenh;
  return D.kenh?.ten ? <div style={{ ...abs(n.x - 30, n.y, 'auto' as any, n.h), display: 'flex', alignItems: 'center', gap: 14, background: MAU_NEN, borderRadius: n.h / 2, padding: '0 16px 0 0', whiteSpace: 'nowrap', zIndex: 3 }}><div style={{ width: 18, height: 18, borderRadius: 99, background: A, flex: 'none' }} /><div style={{ fontSize: n.co, lineHeight: `${n.h}px`, fontWeight: 900, letterSpacing: 0.2, color: INK }}>{D.kenh.ten}</div></div> : null;
};
/** hình vẽ sẵn cho nhãn, gốc toạ độ ở tâm vòng tròn. Danh sách tên = BIEU_TUONG trong scripts/kenh.py */
const BIEU_TUONG: Record<string, (mau: string) => React.ReactNode> = {
  can_can: (m) => <g stroke={m} strokeWidth={4.2} strokeLinecap="round" fill="none"><path d="M0 -19 V17 M-9 18 H9 M-15 -11 H15" />{[-15, 15].map((x) => <React.Fragment key={x}><path d={`M${x - 7.5} 4 L${x} -11 L${x + 7.5} 4`} strokeWidth={2.6} strokeLinejoin="round" /><path d={`M${x - 9} 4 A9 9 0 0 0 ${x + 9} 4 Z`} fill={m} stroke="none" /></React.Fragment>)}</g>,
};
/** nhãn tên kênh phía trên thẻ: đứng yên suốt video, không theo cảnh, nằm trên mọi lớp */
const NhanKenh: React.FC = () => {
  const n = S.nhan_kenh, k = NHAN;
  return k ? <div style={{ ...abs(0, n.y, 1080, n.h), display: 'flex', justifyContent: 'center', zIndex: 9 }}><div style={{ height: n.h, boxSizing: 'border-box', borderRadius: n.h / 2, background: k.nen, boxShadow: `0 0 0 ${n.vien}px ${k.mau_chu}, 0 9px 22px ${n.vien}px rgba(90,30,30,0.28)`, display: 'flex', alignItems: 'center', gap: n.khe, padding: `0 ${n.phai}px 0 ${n.trai}px`, whiteSpace: 'nowrap' }}>
    <svg width={n.tron} height={n.tron} viewBox="-32 -32 64 64" style={{ flex: 'none' }}><circle r={32} fill={k.nen_bieu_tuong} />{BIEU_TUONG[k.bieu_tuong]?.(k.nen)}</svg>
    <div style={{ fontSize: n.co, lineHeight: `${n.h}px`, fontWeight: 900, color: k.mau_chu }}>{k.chu}</div>
  </div></div> : null;
};
export const TheKe: React.FC = () => {
  const s = useCurrentFrame() / 30, K = BS.khung;
  return (
    <AbsoluteFill style={{ ...nenGiay(), fontFamily: FONT_FAMILY, color: INK }}>
      <San s={s} />
      {!NHAN && <TenKenh />}
      <PhuDe s={s} />
      <NhanKenh />
      {IN.voiceSrc && <Audio src={staticFile(IN.voiceSrc)} />}
      {IN.luoi && <><div style={{ ...abs(0, 0, 1080, K.dau_khong_chu_den_y), background: 'rgba(255,0,0,0.18)' }} /><div style={{ ...abs(0, K.day_sach_tu_y, 1080, 1920 - K.day_sach_tu_y), background: 'rgba(255,0,0,0.18)' }} /><div style={{ ...abs(S.cot_nut.x, S.cot_nut.y, 1080 - S.cot_nut.x, K.day_sach_tu_y - S.cot_nut.y), background: 'rgba(0,0,255,0.18)' }} /></>}
    </AbsoluteFill>
  );
};
