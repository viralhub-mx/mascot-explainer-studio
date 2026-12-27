// thay cho gói remotion khi đo (scripts/ne_chu.py) và khi test: vẽ một khung của khuôn v6 ra HTML bằng react-dom/server, không cần trình duyệt (tests/test_luc.py)
import React from 'react';
const g = globalThis as any;
export const getInputProps = () => g.PROPS;
export const staticFile = (x: string) => x;
export const useCurrentFrame = () => g.KHUNG;
export const Img = (p: any) => React.createElement('img', p);
export const Audio = () => null;
export const AbsoluteFill = ({ style, children }: any) => React.createElement('div', { style: { position: 'absolute', inset: 0, ...style } }, children);
export const Sequence = AbsoluteFill, OffthreadVideo = Img, Video = Img;
export const interpolate = () => 0, spring = () => 0, useVideoConfig = () => ({ fps: 30, width: 1080, height: 1920, durationInFrames: 1 }), Easing = {} as any, random = () => 0.5, continueRender = () => {}, cancelRender = () => {}, delayRender = () => 0;
export const Freeze = ({ children }: any) => children;
