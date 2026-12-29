// Lối vào của khuôn the_ke: npx remotion render src/the_ke/index.tsx TheKe --props=<k6_props.json do scripts/khuon6.py ghi>
import React from 'react';
import { Composition, registerRoot } from 'remotion';
import { D } from './chung';
import { TheKe } from './TheKe';

registerRoot(() => <Composition id="TheKe" component={TheKe} durationInFrames={Math.max(30, Math.round(D.dur * 30))} fps={30} width={1080} height={1920} />);
