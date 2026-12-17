import React from 'react';
import { Composition } from 'remotion';
import { MascotExplainer, ReviewStills, SlotProbe, SCENE } from './MascotExplainer';

export const RemotionRoot: React.FC = () => {
  return (
    <>
      {/* Length comes from scene.json: last spoken word + tail hold (<= 3 s), computed by scripts/compose_scene.py */}
      <Composition id="Mascot-Explainer" component={MascotExplainer} durationInFrames={Math.max(30, SCENE.frames)} fps={SCENE.fps} width={1080} height={1920} />
 {/* Cổng Boss 2 (v3.8): frame i = the middle of sentence i (build_episode.py --stills) */}
      <Composition id="Review-Stills" component={ReviewStills} durationInFrames={Math.max(1, SCENE.beats.length)} fps={SCENE.fps} width={1080} height={1920} />
      <Composition id="Slot-Probe" component={SlotProbe} durationInFrames={Math.max(2, SCENE.probes.length * 2)} fps={SCENE.fps} width={1080} height={1920} />
    </>
  );
};
