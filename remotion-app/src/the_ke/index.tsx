// Lối vào của khuôn the_ke: npx remotion render src/the_ke/index.tsx TheKe --props=<props do scripts/khuon_the_ke.py ghi>
import React from 'react';
import { Composition, registerRoot } from 'remotion';
import { D, TheKe } from './TheKe';

registerRoot(() => <Composition id="TheKe" component={TheKe} durationInFrames={Math.max(30, Math.round(D.dur * 30))} fps={30} width={1080} height={1920} />);
