// Khung dựng của khuôn mới (episode.json "khuon": "v5"). 3 bố cục B / C / A, số đo ở config/bang_so.json.
// 18 % đáy (y >= 1574) chỉ có nền giấy: không cú, không bảng, không chữ, không thẻ.
import React from 'react';
import { AbsoluteFill } from 'remotion';
import { BUA, CanhBan, judge, Owl } from '../khuon6/cu';
import { Cu, trangThai } from './Cu';
import { boCucCua, eio, INK, lerp, P, soDo } from './kit';

const VE_CHO = 0.3; // gõ xong, cú đi từ bàn búa về chỗ đứng của câu 1 trước khi đọc
/** búa mở màn (tập khai "buaDau"): cùng cú, cùng bàn, cùng nhịp với khuôn v6, vẽ bằng bộ vẽ của khuôn v6 */
export type BuaDau = { go: number; ra: number; cau_1: number };

export const KhungMoi: React.FC<{ sec: number; beat: any; beats: any[]; moMo: boolean; the: React.ReactNode; phuDe: React.ReactNode; anCu?: boolean; rung?: [number, number]; buaDau?: BuaDau }> = ({ rung = [0, 0], buaDau, anCu, sec, beat, beats, moMo, the, phuDe }) => {
  const b = boCucCua(beat);
  const L = soDo(b);
  const goc = trangThai(sec, beats);
  const dien = !!buaDau && sec < buaDau.ra;
  const j = dien || (buaDau && sec < buaDau.ra + VE_CHO) ? judge(Math.min(sec, buaDau!.ra - 0.001)) : null;
  const ve = buaDau ? eio(P(sec, buaDau.ra, VE_CHO)) : 1;
  const tt = j && !dien ? { ...goc, cx: lerp(j.st.cx, goc.cx, ve), chan: lerp(j.st.foot, goc.chan, ve) - 26 * Math.sin(Math.PI * ve), rot: goc.rot + 5 * Math.sin(Math.PI * ve) } : goc;
  const dGo = buaDau ? sec - BUA.hit : -1; // nhát búa rung nhẹ cả khung, như khuôn v6
  if (dGo >= 0 && dGo < 0.26) rung = [rung[0] + 3 * Math.exp(-dGo / 0.07) * Math.cos(dGo * 95), rung[1] + 13 * Math.exp(-dGo / 0.07) * Math.cos(dGo * 95)];
  const trai = L.phu_de.can === 'left';
  const cap = beat.caption;
  const vao = Math.min(1, Math.max(0, (sec - cap.start) / 0.16));
  return (
    <AbsoluteFill style={rung[0] || rung[1] ? { transform: `translate(${rung[0].toFixed(2)}px, ${rung[1].toFixed(2)}px)` } : undefined}>
      {the}
      {buaDau && sec < buaDau.cau_1 ? null : <div style={{ position: 'absolute', left: L.phu_de.x, top: L.phu_de.y, width: L.phu_de.w, height: L.phu_de.h, display: 'flex', alignItems: 'center', justifyContent: trai ? 'flex-start' : 'center', textAlign: trai ? 'left' : 'center', zIndex: 45, transform: `translateY(${((1 - vao) * 10).toFixed(1)}px)` }}>
        <div style={{ fontSize: L.phu_de.co, fontWeight: 900, color: INK, lineHeight: 1.26, letterSpacing: -0.3, filter: 'drop-shadow(0 0 3px #F5F1E8) drop-shadow(0 0 3px #F5F1E8)' }}>{phuDe}</div>
      </div>}
      {!anCu && dien && j ? <Owl st={j.st} pose={j.pose} open={false} /> : null}
      {!anCu && buaDau && sec < buaDau.ra + 0.34 ? <CanhBan s={sec} /> : null}
      {anCu || dien ? null : <Cu tt={tt} moMo={moMo} vien={b === 'C' || tt.chan < soDo(b).cu.chan - 60} />}
    </AbsoluteFill>
  );
};
