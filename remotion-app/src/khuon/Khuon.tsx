// Khung dựng của khuôn mới (episode.json "khuon": "v5"). 3 bố cục B / C / A, số đo ở config/bang_so.json.
// 18 % đáy (y >= 1574) chỉ có nền giấy: không cú, không bảng, không chữ, không thẻ.
import React from 'react';
import { AbsoluteFill } from 'remotion';
import { Cu, trangThai } from './Cu';
import { boCucCua, INK, soDo } from './kit';

export const KhungMoi: React.FC<{ sec: number; beat: any; beats: any[]; moMo: boolean; the: React.ReactNode; phuDe: React.ReactNode; anCu?: boolean; rung?: [number, number] }> = ({ rung = [0, 0], anCu, sec, beat, beats, moMo, the, phuDe }) => {
  const b = boCucCua(beat);
  const L = soDo(b);
  const tt = trangThai(sec, beats);
  const trai = L.phu_de.can === 'left';
  const cap = beat.caption;
  const vao = Math.min(1, Math.max(0, (sec - cap.start) / 0.16));
  return (
    <AbsoluteFill style={rung[0] || rung[1] ? { transform: `translate(${rung[0].toFixed(2)}px, ${rung[1].toFixed(2)}px)` } : undefined}>
      {the}
      <div style={{ position: 'absolute', left: L.phu_de.x, top: L.phu_de.y, width: L.phu_de.w, height: L.phu_de.h, display: 'flex', alignItems: 'center', justifyContent: trai ? 'flex-start' : 'center', textAlign: trai ? 'left' : 'center', zIndex: 45, transform: `translateY(${((1 - vao) * 10).toFixed(1)}px)` }}>
        <div style={{ fontSize: L.phu_de.co, fontWeight: 900, color: INK, lineHeight: 1.26, letterSpacing: -0.3, filter: 'drop-shadow(0 0 3px #F5F1E8) drop-shadow(0 0 3px #F5F1E8)' }}>{phuDe}</div>
      </div>
      {anCu ? null : <Cu tt={tt} moMo={moMo} vien={b === 'C' || tt.chan < soDo(b).cu.chan - 60} />}
    </AbsoluteFill>
  );
};
