import React from 'react';
import { Composition } from 'remotion';
import { MascotExplainer, SlotProbe, SCENE } from './MascotExplainer';

export const RemotionRoot: React.FC = () => {
  return (
    <>
      {/* Length comes from scene.json: last spoken word + tail hold (<= 3 s), computed by scripts/compose_scene.py */}
      <Composition id="Mascot-Explainer" component={MascotExplainer} durationInFrames={Math.max(30, SCENE.frames)} fps={SCENE.fps} width={1080} height={1920} />
      <Composition id="Slot-Probe" component={SlotProbe} durationInFrames={Math.max(2, SCENE.probes.length * 2)} fps={SCENE.fps} width={1080} height={1920} />
    </>
  );
};
