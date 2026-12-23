import React from 'react';
import { Composition } from 'remotion';
import { CardGallery, MascotExplainer, ReviewFrames3, ReviewStills, SlotProbe, KhungGiay, SO_KHUNG_GIAY, SCENE } from './MascotExplainer';

export const RemotionRoot: React.FC = () => {
  return (
    <>
      {/* Length comes from scene.json: last spoken word + tail hold (<= 3 s), computed by scripts/compose_scene.py */}
      <Composition id="Mascot-Explainer" component={MascotExplainer} durationInFrames={Math.max(30, SCENE.frames)} fps={SCENE.fps} width={1080} height={1920} />
 {/* Soát ảnh tĩnh (v3.8): frame i = the middle of sentence i (build_episode.py --stills) */}
      <Composition id="Review-Stills" component={ReviewStills} durationInFrames={Math.max(1, SCENE.beats.length)} fps={SCENE.fps} width={1080} height={1920} />
      {/* khuôn v5: khung hình ở các giây bất kỳ, --props có "giay": [1.2, 3.4] */}
      <Composition id="Khung-Giay" component={KhungGiay} durationInFrames={SO_KHUNG_GIAY} fps={SCENE.fps} width={1080} height={1920} />
      {/* v4.2 dry_check: 3 khung/câu (đầu 0,65 s, giữa, cuối −0,12 s) */}
      <Composition id="Review-Frames3" component={ReviewFrames3} durationInFrames={Math.max(3, SCENE.beats.length * 3)} fps={SCENE.fps} width={1080} height={1920} />
      {/* v4.2: so sánh màu hộp thẻ (design_tokens.cardThemes), --props '{"cardTheme":"b"}' */}
      <Composition id="Card-Gallery" component={CardGallery} durationInFrames={1} fps={30} width={1080} height={1920} />
      <Composition id="Slot-Probe" component={SlotProbe} durationInFrames={Math.max(2, SCENE.probes.length * 2)} fps={SCENE.fps} width={1080} height={1920} />
    </>
  );
};
