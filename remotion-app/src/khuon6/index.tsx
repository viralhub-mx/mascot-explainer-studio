// Lối vào riêng của khuôn v6: npx remotion render src/khuon6/index.tsx Khuon6 --props=<props do scripts/khuon6.py ghi>
import React from 'react';
import { Composition, registerRoot } from 'remotion';
import { Khuon6 } from './Khuon6';
import { SO_KHUNG } from './nen';

registerRoot(() => <Composition id="Khuon6" component={Khuon6} durationInFrames={SO_KHUNG} fps={30} width={1080} height={1920} />);
