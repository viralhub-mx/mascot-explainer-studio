// Lớp thẻ khi có nhát búa: thẻ câu chốt giật theo búa, ở lại tới chữ mời rồi văng đi, lộ khung lời mời.
import React from 'react';
import { AbsoluteFill } from 'remotion';
import { conThe, diemBua, khungBua, matBua, theBiGo, timBua } from './bua';
import { choDung } from './Cu';
import { eo, MAU, KEM } from './kit';

const TIA = [-118, -88, -58, -28, 20]; // không toé sang trái: chỗ đó là chữ
export const BuaVaoThe: React.FC<{ sec: number; beat: any; beats: any[]; the: React.ReactNode; veThe: (beat: any) => React.ReactNode }> = ({ sec, beat, beats, the, veThe }) => {
  const b = timBua(beats);
  if (!b || sec < b.t || !conThe(sec, b)) return <>{the}</>;
  const d = sec - b.t;
  const o = khungBua(b.t, b, choDung(b.truoc));
  const [x, y] = b.vao === 'canh' ? matBua(o, 'canh')! : diemBua(b);
  const k = eo(d / 0.3);
  return (
    <>
      {sec >= b.moi && beat !== b.truoc ? the : null}
      <AbsoluteFill style={{ transform: theBiGo(sec, b), transformOrigin: '50% 34%' }}>{veThe(b.truoc)}</AbsoluteFill>
      {d < 0.3 && (
        <svg width={1080} height={1920} style={{ position: 'absolute', left: 0, top: 0, zIndex: 39 }}>
          {[...TIA, ...(b.vao === 'canh' ? [-150] : [])].filter((g) => b.vao === 'mat' || g < 0).map((g) => {
            const r = (g * Math.PI) / 180;
            const [a, c] = [44 + 62 * k, 44 + 62 * k + 46 * (1 - k) + 6];
            const p = { x1: x + a * Math.cos(r), y1: y + a * Math.sin(r), x2: x + c * Math.cos(r), y2: y + c * Math.sin(r), strokeLinecap: 'round' as const };
            return (
              <g key={g} opacity={d < 0.2 ? 1 : 1 - (d - 0.2) / 0.1}>
                <line {...p} stroke={KEM} strokeWidth={22} />
                <line {...p} stroke={MAU.canh_bao.dam} strokeWidth={11} />
              </g>
            );
          })}
        </svg>
      )}
    </>
  );
};
