import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Img,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';

const BG = '#F5F1E8';
const INK = '#18181B';
const ACCENT = '#CC6B49';
const FONT = '"Be Vietnam Pro", "Segoe UI", system-ui, sans-serif';

const PaperBase: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <AbsoluteFill
    style={{
      backgroundColor: BG,
      backgroundImage:
        'linear-gradient(to right, rgba(160, 148, 132, 0.14) 1.5px, transparent 1.5px), linear-gradient(to bottom, rgba(160, 148, 132, 0.14) 1.5px, transparent 1.5px)',
      backgroundSize: '44px 44px',
      fontFamily: FONT,
      overflow: 'hidden',
    }}
  >
    {children}
  </AbsoluteFill>
);

const Badge: React.FC<{ num: string; title: string }> = ({ num, title }) => (
  <div style={{ position: 'absolute', top: 155, left: 56, right: 56, zIndex: 30 }}>
    <div style={{ display: 'inline-flex', alignItems: 'center', gap: 10, background: ACCENT, color: '#FFF', fontSize: 22, fontWeight: 900, padding: '9px 22px', borderRadius: 99, letterSpacing: 0.8, boxShadow: '0 6px 18px rgba(204,107,73,0.28)' }}>
      <span>#{num}</span>
      <span style={{ opacity: 0.7 }}>·</span>
      <span>{title}</span>
    </div>
  </div>
);

/* ================= #1 (0:00-0:03): PAPER TEAR & 3D PAGE TURN ================= */
const Fx1PaperTear: React.FC<{ f: number; fps: number }> = ({ f, fps }) => {
  const ripP = spring({ frame: Math.max(0, f - 16), fps, config: { damping: 16, stiffness: 120 } });
  const leftShift = interpolate(ripP, [0, 1], [0, -580]);
  const rightShift = interpolate(ripP, [0, 1], [0, 580]);
  const leftRot = interpolate(ripP, [0, 1], [0, -7]);
  const rightRot = interpolate(ripP, [0, 1], [0, 7]);
  const revealScale = interpolate(ripP, [0, 1], [0.92, 1.0]);

  // Jagged torn-paper polygon clips
  const leftClip = 'polygon(0% 0%, 51% 0%, 49% 8%, 52% 16%, 48% 25%, 51% 34%, 49% 43%, 52% 52%, 48% 61%, 51% 71%, 49% 81%, 52% 90%, 49% 100%, 0% 100%)';
  const rightClip = 'polygon(51% 0%, 100% 0%, 100% 100%, 49% 100%, 52% 90%, 49% 81%, 51% 71%, 48% 61%, 52% 52%, 49% 43%, 51% 34%, 48% 25%, 52% 16%, 49% 8%)';

  return (
    <PaperBase>
      {/* Underlying NEW scene revealed as paper tears open! */}
      <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center', transform: `scale(${revealScale})` }}>
        <div style={{ width: 920, borderRadius: 28, overflow: 'hidden', border: `4px solid ${INK}`, boxShadow: '0 24px 60px rgba(0,0,0,0.18)', background: '#FFF' }}>
          <Img src={staticFile('kte_tap01_assets/cross_border_map_usd.jpg')} style={{ width: '100%', height: 520, objectFit: 'cover' }} />
          <div style={{ padding: '26px 32px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div style={{ fontSize: 34, fontWeight: 900, color: INK }}>SỰ THẬT BÊN DƯỚI</div>
            <div style={{ background: ACCENT, color: '#FFF', fontSize: 24, fontWeight: 900, padding: '10px 22px', borderRadius: 12 }}>THUẾ NHÀ THẦU 15%</div>
          </div>
        </div>
      </AbsoluteFill>

      {/* Top old paper layer tearing in half (left half) */}
      <AbsoluteFill
        style={{
          clipPath: leftClip,
          transform: `translateX(${leftShift}px) rotate(${leftRot}deg)`,
          filter: 'drop-shadow(12px 0 18px rgba(0,0,0,0.28))',
        }}
      >
        <div style={{ width: '100%', height: '100%', background: '#ECE5D5', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          <div style={{ fontSize: 64, fontWeight: 900, color: INK, textAlign: 'center', lineHeight: 1.2 }}>
            CHỈ DÂN XÂY DỰNG
            <br />
            MỚI ĐÓNG THUẾ?
          </div>
        </div>
      </AbsoluteFill>

      {/* Top old paper layer tearing in half (right half) */}
      <AbsoluteFill
        style={{
          clipPath: rightClip,
          transform: `translateX(${rightShift}px) rotate(${rightRot}deg)`,
          filter: 'drop-shadow(-12px 0 18px rgba(0,0,0,0.28))',
        }}
      >
        <div style={{ width: '100%', height: '100%', background: '#ECE5D5', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          <div style={{ fontSize: 64, fontWeight: 900, color: INK, textAlign: 'center', lineHeight: 1.2 }}>
            CHỈ DÂN XÂY DỰNG
            <br />
            MỚI ĐÓNG THUẾ?
          </div>
        </div>
      </AbsoluteFill>

      <Badge num="1" title="XÉ GIẤY CHUYỂN CẢNH (PAPER TEAR)" />
      <div style={{ position: 'absolute', bottom: 200, left: 60, right: 60, textAlign: 'center', fontSize: 36, fontWeight: 900, color: INK, zIndex: 30 }}>
        Xé toạc hiểu nhầm — lộ ngay sự thật bên dưới!
      </div>
    </PaperBase>
  );
};

/* ================= #2 (0:03-0:06): CINEMATIC RACK FOCUS BLUR ================= */
const Fx2RackFocus: React.FC<{ f: number; fps: number }> = ({ f, fps }) => {
  const focusP = spring({ frame: Math.max(0, f - 18), fps, config: { damping: 16, stiffness: 120 } });
  const bgBlur = interpolate(focusP, [0, 1], [0, 10]);
  const bgDim = interpolate(focusP, [0, 1], [1, 0.55]);
  const heroScale = interpolate(focusP, [0, 1], [1.0, 1.13]);
  const heroShadow = interpolate(focusP, [0, 1], [14, 48]);

  return (
    <PaperBase>
      <Badge num="2" title="LẤY NÉT ỐNG KÍNH ĐIỆN ẢNH (RACK FOCUS)" />

      {/* Background elements that smoothly go out of focus */}
      <div style={{ position: 'absolute', top: 310, left: 56, right: 56, filter: `blur(${bgBlur}px)`, opacity: bgDim }}>
        <div style={{ background: '#FFF', borderRadius: 24, padding: '24px 30px', border: '2px solid rgba(24,24,27,0.1)', marginBottom: 24 }}>
          <div style={{ fontSize: 30, fontWeight: 900, color: INK }}>Chi phí quảng cáo Facebook / TikTok</div>
          <div style={{ fontSize: 22, fontWeight: 600, color: '#52525B', marginTop: 6 }}>Khoản thanh toán xuyên biên giới mỗi tháng của chủ shop</div>
        </div>
        <div style={{ display: 'flex', gap: 20 }}>
          <div style={{ flex: 1, height: 260, background: '#FFF', borderRadius: 24, padding: 24, border: '2px solid rgba(24,24,27,0.1)' }}>
            <div style={{ fontSize: 24, fontWeight: 800, color: '#71717A' }}>Ngân sách chạy Ads</div>
            <div style={{ fontSize: 44, fontWeight: 900, color: INK, marginTop: 18 }}>100.000.000 đ</div>
          </div>
          <div style={{ flex: 1, height: 260, opacity: 0 }} />
        </div>
      </div>

      {/* Owl in bottom also goes softly out of focus */}
      <div style={{ position: 'absolute', bottom: 160, left: 0, right: 0, display: 'flex', justifyContent: 'center', filter: `blur(${bgBlur * 0.85}px)`, opacity: bgDim }}>
        <Img src={staticFile('mascot/mascot_2_shocked_open.png')} style={{ height: 470, width: 'auto' }} />
      </div>

      {/* HERO FOCUSED ELEMENT (stays 100% razor sharp & pulls forward!) */}
      <div
        style={{
          position: 'absolute',
          top: 474,
          right: 56,
          width: 474,
          height: 260,
          background: '#18181B',
          borderRadius: 26,
          padding: 28,
          border: `4px solid ${ACCENT}`,
          transform: `scale(${heroScale})`,
          transformOrigin: 'center center',
          boxShadow: `0 ${heroShadow}px ${heroShadow * 1.8}px rgba(24,24,27,0.42)`,
          zIndex: 20,
        }}
      >
        <div style={{ display: 'inline-block', background: ACCENT, color: '#FFF', fontSize: 18, fontWeight: 900, padding: '5px 14px', borderRadius: 99 }}>TÂM ĐIỂM CHÚ Ý</div>
        <div style={{ fontSize: 26, fontWeight: 800, color: '#E4E4E7', marginTop: 14 }}>Thuế nhà thầu (VAT + TNDN)</div>
        <div style={{ fontSize: 56, fontWeight: 900, color: '#FACC15', marginTop: 6 }}>15.000.000 đ</div>
      </div>

      <div style={{ position: 'absolute', bottom: 105, left: 60, right: 60, textAlign: 'center', fontSize: 34, fontWeight: 900, color: INK, zIndex: 25 }}>
        Mờ hậu cảnh — hút 100% ánh mắt vào đúng 1 con số!
      </div>
    </PaperBase>
  );
};

/* ================= #3 (0:06-0:09): SPLIT-FLIP AIRPORT MECHANICAL COUNTER ================= */
const FlipDigit: React.FC<{ prev: string; curr: string; progress: number }> = ({ prev, curr, progress }) => {
  const topRot = interpolate(progress, [0, 0.5], [0, -90], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const botRot = interpolate(progress, [0.5, 1], [90, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const tileStyle: React.CSSProperties = {
    position: 'relative',
    width: 155,
    height: 220,
    perspective: 700,
    fontFamily: FONT,
    fontWeight: 900,
    fontSize: 148,
    color: '#FFFFFF',
  };
  const halfCommon: React.CSSProperties = {
    position: 'absolute',
    left: 0,
    right: 0,
    height: 108,
    overflow: 'hidden',
    display: 'flex',
    justifyContent: 'center',
    background: '#18181B',
    border: '2px solid #27272A',
  };

  return (
    <div style={tileStyle}>
      {/* Static top (new digit) */}
      <div style={{ ...halfCommon, top: 0, borderRadius: '18px 18px 4px 4px', alignItems: 'flex-start', lineHeight: '220px' }}>{curr}</div>
      {/* Static bottom (old digit) */}
      <div style={{ ...halfCommon, bottom: 0, borderRadius: '4px 4px 18px 18px', alignItems: 'flex-end', lineHeight: '220px', background: '#111113' }}>
        <span style={{ transform: 'translateY(0px)' }}>{prev}</span>
      </div>
      {/* Flipping top flap (old digit) */}
      {progress < 0.5 && (
        <div style={{ ...halfCommon, top: 0, borderRadius: '18px 18px 4px 4px', alignItems: 'flex-start', lineHeight: '220px', transformOrigin: 'center bottom', transform: `rotateX(${topRot}deg)`, backfaceVisibility: 'hidden', zIndex: 4 }}>
          {prev}
        </div>
      )}
      {/* Flipping bottom flap (new digit) */}
      {progress >= 0.5 && (
        <div style={{ ...halfCommon, bottom: 0, borderRadius: '4px 4px 18px 18px', alignItems: 'flex-end', lineHeight: '220px', background: '#111113', transformOrigin: 'center top', transform: `rotateX(${botRot}deg)`, backfaceVisibility: 'hidden', zIndex: 5 }}>
          {curr}
        </div>
      )}
      {/* Center mechanical hinge split line */}
      <div style={{ position: 'absolute', left: 0, right: 0, top: 108, height: 4, background: '#09090B', zIndex: 10 }} />
    </div>
  );
};

const Fx3SplitFlip: React.FC<{ f: number }> = ({ f }) => {
  const steps = ['00', '05', '10', '12', '15'];
  const stepDur = 14;
  const idx = Math.min(steps.length - 1, Math.floor(f / stepDur));
  const prevIdx = Math.max(0, idx - 1);
  const localP = idx === 0 ? 1 : Math.min(1, (f % stepDur) / 8);
  const prevStr = steps[prevIdx];
  const currStr = steps[idx];

  return (
    <PaperBase>
      <Badge num="3" title="BẢNG LẬT SỐ CƠ KHÍ SÂN BAY (SPLIT-FLIP)" />
      <div style={{ position: 'absolute', top: 430, left: 0, right: 0, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 28 }}>
        <div style={{ fontSize: 30, fontWeight: 900, color: '#52525B', letterSpacing: 2 }}>TỔNG THUẾ NHÀ THẦU</div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 18, padding: '32px 38px', borderRadius: 34, background: '#27272A', boxShadow: '0 26px 60px rgba(0,0,0,0.25)', border: '4px solid #18181B' }}>
          <FlipDigit prev={prevStr[0]} curr={currStr[0]} progress={localP} />
          <FlipDigit prev={prevStr[1]} curr={currStr[1]} progress={localP} />
          <div style={{ fontSize: 100, fontWeight: 900, color: ACCENT, marginLeft: 8 }}>%</div>
        </div>
        <div style={{ background: ACCENT, color: '#FFF', fontSize: 32, fontWeight: 900, padding: '14px 36px', borderRadius: 16, boxShadow: '0 10px 24px rgba(204,107,73,0.3)' }}>
          = 15.000.000 Đ / 100 TRIỆU ADS
        </div>
      </div>
      <div style={{ position: 'absolute', bottom: 200, left: 60, right: 60, textAlign: 'center', fontSize: 36, fontWeight: 900, color: INK }}>
        Lật từng lá số cơ khí kèm tiếng <span style={{ color: ACCENT }}>tách-tách</span> cực đã tai!
      </div>
    </PaperBase>
  );
};

/* ================= #4 (0:09-0:12): INK BRUSH REVEAL ================= */
const Fx4InkBrush: React.FC<{ f: number }> = ({ f }) => {
  const s1 = interpolate(f, [6, 28], [1150, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const s2 = interpolate(f, [22, 46], [1150, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const s3 = interpolate(f, [38, 62], [1150, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });

  return (
    <PaperBase>
      <Badge num="4" title="CỌ MỰC QUÉT LỘ ẢNH (INK BRUSH REVEAL)" />
      <div style={{ position: 'absolute', top: 360, left: 60, right: 60, height: 780, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
        <svg viewBox="0 0 960 640" style={{ width: 960, height: 640, filter: 'drop-shadow(0 18px 36px rgba(0,0,0,0.16))' }}>
          <defs>
            <mask id="inkMask">
              <rect width="960" height="640" fill="black" />
              <path d="M -40 120 Q 480 75 1000 135" fill="none" stroke="white" strokeWidth="230" strokeLinecap="round" strokeDasharray="1150" strokeDashoffset={s1} />
              <path d="M 1000 325 Q 480 285 -40 345" fill="none" stroke="white" strokeWidth="240" strokeLinecap="round" strokeDasharray="1150" strokeDashoffset={s2} />
              <path d="M -40 530 Q 480 485 1000 545" fill="none" stroke="white" strokeWidth="245" strokeLinecap="round" strokeDasharray="1150" strokeDashoffset={s3} />
            </mask>
          </defs>
          <image href={staticFile('kte_tap01_assets/demo_story_comic_owl.jpg')} x="0" y="0" width="960" height="640" preserveAspectRatio="xMidYMid slice" mask="url(#inkMask)" />
        </svg>
      </div>
      <div style={{ position: 'absolute', bottom: 200, left: 60, right: 60, textAlign: 'center', fontSize: 36, fontWeight: 900, color: INK }}>
        Quét cọ mực lộ ảnh — nghệ thuật hơn hẳn hiệu ứng mờ dần!
      </div>
    </PaperBase>
  );
};

/* ================= #5 (0:12-0:15): STOP-MOTION 12FPS + HAND-DRAWN BOIL ================= */
const Fx5StopMotion: React.FC<{ f: number }> = ({ f }) => {
  // Quantize to 12fps (every ~2.5 frames) and cycle 3 organic hand-drawn wobble states!
  const step12 = Math.floor(f / 3);
  const boil = step12 % 3;
  const rotJitter = [-1.1, 0.9, -0.4][boil];
  const yJitter = [-3, 2, -1][boil];
  const paths = [
    'M 80 120 C 260 112, 680 124, 880 116 C 888 260, 876 420, 884 520 C 660 528, 280 516, 76 524 C 72 390, 84 250, 80 120 Z',
    'M 84 116 C 270 124, 670 112, 876 122 C 882 268, 888 412, 878 516 C 670 514, 270 528, 82 518 C 86 382, 74 258, 84 116 Z',
    'M 78 122 C 255 116, 690 122, 882 114 C 876 254, 884 426, 880 524 C 655 522, 285 512, 78 522 C 74 396, 82 246, 78 122 Z',
  ];

  return (
    <PaperBase>
      <Badge num="5" title="NHỊP THỦ CÔNG 12FPS + NÉT RUNG PHIM VẼ TAY" />
      <div style={{ position: 'absolute', top: 370, left: 60, right: 60, display: 'flex', justifyContent: 'center' }}>
        <div style={{ position: 'relative', width: 960, height: 640, transform: `rotate(${rotJitter}deg) translateY(${yJitter}px)` }}>
          <svg viewBox="0 0 960 640" style={{ width: '100%', height: '100%' }}>
            <path d={paths[boil]} fill="#FFFDF8" stroke={INK} strokeWidth="9" strokeLinecap="round" strokeLinejoin="round" />
            {/* Animated boiling hand-drawn underline & arrow */}
            <path d={boil === 0 ? 'M 200 355 Q 480 340 760 358' : boil === 1 ? 'M 204 358 Q 482 346 756 352' : 'M 198 352 Q 476 344 762 360'} fill="none" stroke={ACCENT} strokeWidth="12" strokeLinecap="round" />
          </svg>
          <div style={{ position: 'absolute', inset: 0, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', padding: 60, textAlign: 'center' }}>
            <div style={{ fontSize: 28, fontWeight: 900, color: ACCENT, letterSpacing: 2, marginBottom: 12 }}>KIỂU SPIDER-VERSE / VOX</div>
            <div style={{ fontSize: 66, fontWeight: 900, color: INK, lineHeight: 1.15 }}>THUẾ NHÀ THẦU</div>
            <div style={{ fontSize: 32, fontWeight: 700, color: '#52525B', marginTop: 26 }}>Nét vẽ rung nhẹ 12 khung/giây — có hồn thủ công!</div>
          </div>
        </div>
      </div>
      {/* Animated fine film-grain noise overlay */}
      <svg style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', opacity: 0.08, pointerEvents: 'none' }}>
        <filter id="grain"><feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="2" seed={step12} /></filter>
        <rect width="100%" height="100%" filter="url(#grain)" />
      </svg>
      <div style={{ position: 'absolute', bottom: 200, left: 60, right: 60, textAlign: 'center', fontSize: 36, fontWeight: 900, color: INK }}>
        Xóa sạch cảm giác đồ họa vi tính phẳng lì!
      </div>
    </PaperBase>
  );
};

/* ================= #6 (0:15-0:18): SMOOTH SVG SHAPE MORPH ================= */
// 12-point closed polygons for crisp 1-to-1 morphing: Construction Helmet -> Shopping Bag -> Tax Shield
const SHAPE_HELMET: Array<[number, number]> = [
  [120, 320], [140, 235], [195, 165], [270, 125], [350, 125], [425, 165],
  [480, 235], [500, 320], [540, 345], [480, 370], [140, 370], [80, 345],
];
const SHAPE_BAG: Array<[number, number]> = [
  [155, 180], [220, 180], [235, 110], [310, 95], [385, 110], [400, 180],
  [465, 180], [495, 455], [420, 475], [310, 475], [200, 475], [125, 455],
];
const SHAPE_SHIELD: Array<[number, number]> = [
  [150, 145], [230, 125], [310, 105], [390, 125], [470, 145], [470, 275],
  [445, 365], [385, 435], [310, 495], [235, 435], [175, 365], [150, 275],
];

function lerpShape(a: Array<[number, number]>, b: Array<[number, number]>, t: number): string {
  const pts = a.map(([ax, ay], i) => {
    const [bx, by] = b[i];
    return `${(ax + (bx - ax) * t).toFixed(1)},${(ay + (by - ay) * t).toFixed(1)}`;
  });
  return `M ${pts[0]} ` + pts.slice(1).map((p) => `L ${p}`).join(' ') + ' Z';
}

const Fx6ShapeMorph: React.FC<{ f: number; fps: number }> = ({ f, fps }) => {
  const m1 = spring({ frame: Math.max(0, f - 18), fps, config: { damping: 14, stiffness: 120 } });
  const m2 = spring({ frame: Math.max(0, f - 52), fps, config: { damping: 14, stiffness: 120 } });
  const d = f < 52 ? lerpShape(SHAPE_HELMET, SHAPE_BAG, m1) : lerpShape(SHAPE_BAG, SHAPE_SHIELD, m2);
  const label = f < 26 ? 'MŨ XÂY DỰNG' : f < 60 ? 'BIẾN THÀNH GIỎ SHOP ONLINE' : 'BIẾN THÀNH KHIÊN THUẾ VN';

  return (
    <PaperBase>
      <Badge num="6" title="BIẾN HÌNH MƯỢT GIỮA CÁC BIỂU TƯỢNG (MORPH)" />
      <div style={{ position: 'absolute', top: 370, left: 0, right: 0, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 20 }}>
        <svg viewBox="0 0 620 560" style={{ width: 620, height: 560, filter: 'drop-shadow(0 20px 36px rgba(204,107,73,0.22))' }}>
          <path d={d} fill={ACCENT} stroke={INK} strokeWidth="12" strokeLinejoin="round" />
        </svg>
        <div style={{ background: INK, color: '#FACC15', fontSize: 32, fontWeight: 900, padding: '14px 36px', borderRadius: 99, letterSpacing: 1 }}>
          {label}
        </div>
      </div>
      <div style={{ position: 'absolute', bottom: 185, left: 60, right: 60, textAlign: 'center', fontSize: 36, fontWeight: 900, color: INK }}>
        Hình khối tự uốn dẻo biến hình liền mạch sang cảnh mới!
      </div>
    </PaperBase>
  );
};

export const SixFxDemo: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  return (
    <AbsoluteFill>
      <link rel="stylesheet" href={staticFile('fonts/be-vietnam-pro.css')} />
      <Audio src={staticFile('bgm/bgm_o5_modern_lofi_89bpm_cc0.mp3')} volume={0.28} />

      {/* Crisp synced SFX for each of the 6 FX */}
      <Sequence from={16} durationInFrames={35}><Audio src={staticFile('sfx/appear-burst.wav')} volume={0.68} /></Sequence>
      <Sequence from={108} durationInFrames={35}><Audio src={staticFile('sfx/move-zoom-in.wav')} volume={0.62} /></Sequence>
      <Sequence from={194} durationInFrames={20}><Audio src={staticFile('sfx/data-tick.wav')} volume={0.65} /></Sequence>
      <Sequence from={208} durationInFrames={20}><Audio src={staticFile('sfx/data-tick.wav')} volume={0.65} /></Sequence>
      <Sequence from={222} durationInFrames={20}><Audio src={staticFile('sfx/data-tick.wav')} volume={0.65} /></Sequence>
      <Sequence from={236} durationInFrames={25}><Audio src={staticFile('sfx/click-button-firm.wav')} volume={0.75} /></Sequence>
      <Sequence from={276} durationInFrames={35}><Audio src={staticFile('sfx/move-spring.wav')} volume={0.62} /></Sequence>
      <Sequence from={366} durationInFrames={35}><Audio src={staticFile('sfx/appear-poof.wav')} volume={0.55} /></Sequence>
      <Sequence from={468} durationInFrames={35}><Audio src={staticFile('sfx/move-spin.wav')} volume={0.6} /></Sequence>
      <Sequence from={502} durationInFrames={35}><Audio src={staticFile('sfx/sfx_ding.wav')} volume={0.65} /></Sequence>

      {frame < 90 && <Fx1PaperTear f={frame} fps={fps} />}
      {frame >= 90 && frame < 180 && <Fx2RackFocus f={frame - 90} fps={fps} />}
      {frame >= 180 && frame < 270 && <Fx3SplitFlip f={frame - 180} />}
      {frame >= 270 && frame < 360 && <Fx4InkBrush f={frame - 270} />}
      {frame >= 360 && frame < 450 && <Fx5StopMotion f={frame - 360} />}
      {frame >= 450 && <Fx6ShapeMorph f={frame - 450} fps={fps} />}
    </AbsoluteFill>
  );
};
