import React from 'react';
import { Composition } from 'remotion';
import { CanhRieng, taoCuGa } from './CuGa';
import { SO_KHUNG } from './hinh';

/** gốc phim cho registerRoot; rieng = cảnh viết riêng của một tập (episodes/<id>/canh_rieng.tsx, ngoài git) */
export const goc = (rieng: CanhRieng): React.FC => {
  const Phim = taoCuGa(rieng);
  return () => <Composition id="CuGa" component={Phim} durationInFrames={SO_KHUNG} fps={30} width={1080} height={1920} />;
};
