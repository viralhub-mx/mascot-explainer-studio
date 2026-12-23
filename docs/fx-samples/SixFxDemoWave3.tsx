import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Easing,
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
const GOLD = '#FACC15';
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
  <div style={{ position: 'absolute', top: 155, left: 56, right: 56, zIndex: 50 }}>
    <div
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: 10,
        background: ACCENT,
        color: '#FFF',
        fontSize: 22,
        fontWeight: 900,
        padding: '9px 22px',
        borderRadius: 99,
        letterSpacing: 0.8,
        boxShadow: '0 6px 18px rgba(204,107,73,0.28)',
      }}
    >
      <span>#{num}</span>
      <span style={{ opacity: 0.7 }}>·</span>
      <span>{title}</span>
    </div>
  </div>
);

const Caption: React.FC<{ text: string }> = ({ text }) => (
  <div
    style={{
      position: 'absolute',
      bottom: 185,
      left: 60,
      right: 60,
      textAlign: 'center',
      fontSize: 36,
      fontWeight: 900,
      color: INK,
      lineHeight: 1.35,
      zIndex: 50,
    }}
  >
    {text}
  </div>
);

/* ================= #13 (0:00-0:03): ZOOM-THROUGH TEXT PORTAL ("10%") ================= */
const Fx13ZoomThroughText: React.FC<{ f: number }> = ({ f }) => {
  // Exponential zoom directly through the hole inside the "0" of "10%"
  const zoomP = interpolate(f, [14, 62], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.in(Easing.exp),
  });
  const portalScale = 1 + zoomP * 26;
  const portalOpacity = interpolate(f, [54, 66], [1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const portalBlur = interpolate(f, [32, 60], [0, 9], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const innerSceneScale = interpolate(f, [14, 72], [0.76, 1.0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });

  return (
    <PaperBase>
      {/* Underlying NEW scene visible RIGHT THROUGH the hole of "0" */}
      <AbsoluteFill
        style={{
          justifyContent: 'center',
          alignItems: 'center',
          transform: `scale(${innerSceneScale})`,
        }}
      >
        <div
          style={{
            width: 920,
            borderRadius: 30,
            overflow: 'hidden',
            border: `4px solid ${INK}`,
            background: '#FFF',
            boxShadow: '0 26px 64px rgba(24,24,27,0.18)',
          }}
        >
          <Img
            src={staticFile('kte_tap01_assets/cross_border_map_usd.jpg')}
            style={{ width: '100%', height: 500, objectFit: 'cover' }}
          />
          <div style={{ padding: '28px 34px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div>
              <div style={{ fontSize: 22, fontWeight: 800, color: ACCENT }}>BÊN TRONG CON SỐ 10%</div>
              <div style={{ fontSize: 34, fontWeight: 900, color: INK, marginTop: 4 }}>Thuế GTGT mới áp dụng từ 01/07</div>
            </div>
            <div style={{ background: INK, color: GOLD, fontSize: 30, fontWeight: 900, padding: '12px 22px', borderRadius: 14 }}>
              +5% TNDN
            </div>
          </div>
        </div>
      </AbsoluteFill>

      {/* Top cream-paper wall with transparent cutout inside the "0" */}
      {portalOpacity > 0.01 && (
        <AbsoluteFill
          style={{
            opacity: portalOpacity,
            filter: `blur(${portalBlur}px)`,
            transform: `scale(${portalScale})`,
            transformOrigin: '50% 50%',
            pointerEvents: 'none',
            zIndex: 20,
          }}
        >
          <svg viewBox="0 0 1080 1920" width="1080" height="1920" style={{ display: 'block' }}>
            <defs>
              <mask id="zero-portal-mask">
                <rect x="0" y="0" width="1080" height="1920" fill="white" />
                {/* Transparent oval hole centered EXACTLY at (540, 960) */}
                <rect x="462" y="846" width="156" height="228" rx="78" ry="78" fill="black" />
              </mask>
            </defs>
            {/* Solid cream paper wall masked with the hole of "0" */}
            <rect x="0" y="0" width="1080" height="1920" fill={BG} mask="url(#zero-portal-mask)" />

            {/* Crisp bold "1" on the left */}
            <path d="M 190 830 L 280 770 L 348 770 L 348 1150 L 256 1150 L 256 868 L 190 906 Z" fill={INK} />

            {/* Crisp bold outer ring of "0" around the transparent hole */}
            <rect
              x="418"
              y="792"
              width="244"
              height="336"
              rx="122"
              ry="122"
              fill="none"
              stroke={ACCENT}
              strokeWidth="58"
            />
            <rect
              x="448"
              y="824"
              width="184"
              height="272"
              rx="92"
              ry="92"
              fill="none"
              stroke={INK}
              strokeWidth="10"
            />

            {/* Crisp "%" on the right */}
            <text
              x="725"
              y="1120"
              fill={INK}
              fontSize="310"
              fontWeight="900"
              fontFamily={FONT}
            >
              %
            </text>
          </svg>
        </AbsoluteFill>
      )}

      <Badge num="13" title="BAY XUYÊN QUA LỖ SỐ 0 (PORTAL ZOOM)" />
      <Caption text="Lao thẳng xuyên qua lỗ số 0 — mở cảnh mới không vết cắt!" />
    </PaperBase>
  );
};

/* ================= #14 (0:03-0:06): 3D ARCHITECTURAL POP-UP BOOK ================= */
const Fx14PopUpBook: React.FC<{ f: number; fps: number }> = ({ f, fps }) => {
  const stageTilt = interpolate(f, [0, 26], [12, 56], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });
  const stageRotZ = interpolate(f, [0, 88], [-4, 4], { extrapolateRight: 'clamp' });

  const layer1 = spring({ frame: Math.max(0, f - 14), fps, config: { damping: 13, stiffness: 120 } });
  const layer2 = spring({ frame: Math.max(0, f - 24), fps, config: { damping: 13, stiffness: 120 } });
  const layer3 = spring({ frame: Math.max(0, f - 34), fps, config: { damping: 12, stiffness: 130 } });

  const stand1 = interpolate(layer1, [0, 1], [0, -82]);
  const stand2 = interpolate(layer2, [0, 1], [0, -82]);
  const stand3 = interpolate(layer3, [0, 1], [0, -80]);

  return (
    <PaperBase>
      <Badge num="14" title="SÁCH NỔI 3D BẬT DỰNG TRÊN MẶT GIẤY" />
      <AbsoluteFill
        style={{
          justifyContent: 'center',
          alignItems: 'center',
          perspective: 1400,
        }}
      >
        {/* Tilted 3D Paper Table Stage */}
        <div
          style={{
            width: 860,
            height: 760,
            background: '#EFE9DC',
            border: `4px solid ${INK}`,
            borderRadius: 32,
            position: 'relative',
            transformStyle: 'preserve-3d',
            transform: `translateY(110px) rotateX(${stageTilt}deg) rotateZ(${stageRotZ}deg)`,
            boxShadow: '0 40px 80px rgba(24,24,27,0.22)',
          }}
        >
          {/* Center fold crease line of pop-up book */}
          <div
            style={{
              position: 'absolute',
              left: 0,
              right: 0,
              top: '50%',
              height: 3,
              background: 'rgba(24,24,27,0.18)',
            }}
          />

          {/* BACK LAYER: Map Board Pop-Up */}
          <div
            style={{
              position: 'absolute',
              left: 90,
              right: 90,
              top: 190,
              height: 340,
              transformOrigin: 'bottom center',
              transform: `translateY(-220px) rotateX(${stand1}deg)`,
              background: '#FFF',
              border: `4px solid ${INK}`,
              borderRadius: 22,
              overflow: 'hidden',
              boxShadow: '0 -14px 30px rgba(0,0,0,0.2)',
            }}
          >
            <Img
              src={staticFile('kte_tap01_assets/cross_border_map_usd.jpg')}
              style={{ width: '100%', height: '100%', objectFit: 'cover' }}
            />
          </div>
          {/* Ground Cast Shadow for Layer 1 */}
          <div
            style={{
              position: 'absolute',
              left: 110,
              right: 110,
              top: 315,
              height: 60,
              background: 'rgba(24,24,27,0.22)',
              filter: 'blur(14px)',
              opacity: layer1,
            }}
          />

          {/* MIDDLE LAYER: 15% Tax Pillar Card Pop-Up */}
          <div
            style={{
              position: 'absolute',
              left: 170,
              right: 170,
              top: 310,
              height: 240,
              transformOrigin: 'bottom center',
              transform: `translateY(-140px) rotateX(${stand2}deg)`,
              background: INK,
              border: `5px solid ${ACCENT}`,
              borderRadius: 22,
              display: 'flex',
              flexDirection: 'column',
              justifyContent: 'center',
              alignItems: 'center',
              color: '#FFF',
              boxShadow: '0 -12px 26px rgba(0,0,0,0.26)',
            }}
          >
            <div style={{ fontSize: 22, fontWeight: 800, color: ACCENT, letterSpacing: 2 }}>THUẾ NHÀ THẦU</div>
            <div style={{ fontSize: 88, fontWeight: 900, color: GOLD, lineHeight: 1.05 }}>15%</div>
          </div>

          {/* FRONT LAYER: Lawyer Owl Pop-Up Standing Upright */}
          <div
            style={{
              position: 'absolute',
              left: 240,
              right: 240,
              top: 410,
              height: 360,
              transformOrigin: 'bottom center',
              transform: `translateY(-160px) rotateX(${stand3}deg)`,
              display: 'flex',
              justifyContent: 'center',
              alignItems: 'flex-end',
              filter: 'drop-shadow(0 -10px 18px rgba(0,0,0,0.25))',
            }}
          >
            <Img src={staticFile('mascot/mascot_2_shocked_open.png')} style={{ height: 350, width: 'auto' }} />
          </div>
        </div>
      </AbsoluteFill>
      <Caption text="3 lớp mô hình bật dựng 90° như sách nổi 3D thật!" />
    </PaperBase>
  );
};

/* ================= #15 (0:06-0:09): INFINITE EDITORIAL DESK CAMERA ================= */
const Fx15InfiniteDesk: React.FC<{ f: number }> = ({ f }) => {
  // Single unbroken camera swooping across 3 stations on a huge investigation desk
  const camX =
    f < 44
      ? interpolate(f, [6, 42], [280, -340], {
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
          easing: Easing.inOut(Easing.cubic),
        })
      : interpolate(f, [48, 82], [-340, 20], {
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
          easing: Easing.inOut(Easing.cubic),
        });

  const camY =
    f < 44
      ? interpolate(f, [6, 42], [380, 30], {
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
          easing: Easing.inOut(Easing.cubic),
        })
      : interpolate(f, [48, 82], [30, -390], {
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
          easing: Easing.inOut(Easing.cubic),
        });

  const camRot =
    f < 44
      ? interpolate(f, [6, 42], [-4.5, 4.0], {
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
          easing: Easing.inOut(Easing.cubic),
        })
      : interpolate(f, [48, 82], [4.0, -1.5], {
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
          easing: Easing.inOut(Easing.cubic),
        });

  const camScale = interpolate(f, [0, 24, 45, 68, 88], [1.14, 1.02, 1.16, 1.04, 1.18], {
    extrapolateRight: 'clamp',
  });

  return (
    <PaperBase>
      {/* Massive virtual editorial table */}
      <AbsoluteFill
        style={{
          justifyContent: 'center',
          alignItems: 'center',
        }}
      >
        <div
          style={{
            width: 2200,
            height: 2200,
            position: 'relative',
            transform: `scale(${camScale}) rotate(${camRot}deg) translate(${camX}px, ${camY}px)`,
            backgroundImage:
              'linear-gradient(to right, rgba(160, 148, 132, 0.2) 2px, transparent 2px), linear-gradient(to bottom, rgba(160, 148, 132, 0.2) 2px, transparent 2px)',
            backgroundSize: '48px 48px',
          }}
        >
          {/* Red investigation string connecting all 3 desk exhibits */}
          <svg width="2200" height="2200" style={{ position: 'absolute', inset: 0, pointerEvents: 'none' }}>
            <path
              d="M 820 720 C 1100 840, 1180 960, 1440 1070"
              fill="none"
              stroke={ACCENT}
              strokeWidth="8"
              strokeDasharray="18 12"
            />
            <path
              d="M 1440 1070 C 1340 1280, 1200 1350, 1080 1490"
              fill="none"
              stroke={ACCENT}
              strokeWidth="8"
              strokeDasharray="18 12"
            />
            <circle cx="820" cy="720" r="16" fill={ACCENT} stroke={INK} strokeWidth="5" />
            <circle cx="1440" cy="1070" r="16" fill={ACCENT} stroke={INK} strokeWidth="5" />
            <circle cx="1080" cy="1490" r="16" fill={ACCENT} stroke={INK} strokeWidth="5" />
          </svg>

          {/* STATION 1 (Top Left): Cross-Border Map Exhibit */}
          <div
            style={{
              position: 'absolute',
              left: 480,
              top: 460,
              width: 660,
              background: '#FFF',
              border: `4px solid ${INK}`,
              borderRadius: 24,
              overflow: 'hidden',
              transform: 'rotate(-3deg)',
              boxShadow: '0 20px 50px rgba(24,24,27,0.18)',
            }}
          >
            <Img src={staticFile('kte_tap01_assets/cross_border_map_usd.jpg')} style={{ width: '100%', height: 320, objectFit: 'cover' }} />
            <div style={{ padding: '20px 26px', fontSize: 28, fontWeight: 900, color: INK }}>
              01 · TIỀN CHẢY RA NƯỚC NGOÀI
            </div>
          </div>

          {/* STATION 2 (Mid Right): Invoice Exhibit */}
          <div
            style={{
              position: 'absolute',
              left: 1120,
              top: 880,
              width: 650,
              background: '#FFFDF8',
              border: `4px solid ${INK}`,
              borderRadius: 24,
              padding: '34px 38px',
              transform: 'rotate(3deg)',
              boxShadow: '0 20px 50px rgba(24,24,27,0.18)',
            }}
          >
            <div style={{ fontSize: 22, fontWeight: 900, color: ACCENT }}>02 · HÓA ĐƠN ADS THÁNG 07</div>
            <div style={{ fontSize: 60, fontWeight: 900, color: INK, marginTop: 10 }}>100.000.000 đ</div>
            <div style={{ fontSize: 24, fontWeight: 700, color: '#52525B', marginTop: 8 }}>Meta / TikTok Singapore</div>
          </div>

          {/* STATION 3 (Bottom Center): Final Stamp Conclusion */}
          <div
            style={{
              position: 'absolute',
              left: 740,
              top: 1340,
              width: 680,
              background: INK,
              border: `5px solid ${ACCENT}`,
              borderRadius: 26,
              padding: '38px 42px',
              color: '#FFF',
              transform: 'rotate(-1.5deg)',
              boxShadow: '0 24px 60px rgba(24,24,27,0.28)',
            }}
          >
            <div style={{ fontSize: 22, fontWeight: 900, color: ACCENT, letterSpacing: 1.5 }}>03 · CHỐT NGHĨA VỤ</div>
            <div style={{ fontSize: 64, fontWeight: 900, color: GOLD, marginTop: 8 }}>15.000.000 đ</div>
            <div style={{ fontSize: 26, fontWeight: 700, color: '#E4E4E7', marginTop: 6 }}>Thuế Nhà Thầu = 10% GTGT + 5% TNDN</div>
          </div>
        </div>
      </AbsoluteFill>

      <Badge num="15" title="CAMERA BAY TRÊN BÀN ĐIỀU TRA VÔ TẬN" />
      <Caption text="1 góc máy lướt liền mạch 3 hồ sơ — chuẩn phim tài liệu!" />
    </PaperBase>
  );
};

/* ================= #16 (0:09-0:12): 3D ORIGAMI ACCORDION PAPER FOLD ================= */
const Fx16OrigamiFold: React.FC<{ f: number }> = ({ f }) => {
  // Fold closed (12..40), swap content at 42, unfold open (44..76)
  const isNew = f >= 42;
  const foldAngle = !isNew
    ? interpolate(f, [12, 42], [0, 88], {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
        easing: Easing.inOut(Easing.cubic),
      })
    : interpolate(f, [42, 74], [88, 0], {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
        easing: Easing.out(Easing.back(1.1)),
      });

  const shade = interpolate(foldAngle, [0, 88], [0, 0.42]);
  const panelH = 220;
  const rad = (foldAngle * Math.PI) / 180;
  const collapsedOffset = panelH * (1 - Math.cos(rad));

  const content = !isNew
    ? [
        { bg: '#ECE8DF', label: 'HIỂU NHẦM CŨ', big: 'CHỈ XÂY DỰNG', color: INK },
        { bg: '#E5DFD3', label: 'SUY NGHĨ SAI', big: 'MỚI ĐÓNG', color: INK },
        { bg: '#ECE8DF', label: 'THỰC TẾ LÀ...', big: 'THUẾ NHÀ THẦU?', color: ACCENT },
      ]
    : [
        { bg: '#FFF', label: 'SỰ THẬT PHÁP LÝ', big: '100% SHOP ONLINE', color: INK },
        { bg: '#FFF8F5', label: 'CHẠY ADS / PHẦN MỀM', big: 'ĐỀU PHẢI NỘP', color: ACCENT },
        { bg: INK, label: 'MỨC THUẾ TỔNG', big: '15% NHÀ THẦU', color: GOLD },
      ];

  return (
    <PaperBase>
      <Badge num="16" title="GẤP MỞ GIẤY 3D KIỂU ORIGAMI" />
      <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center', perspective: 1300 }}>
        <div style={{ width: 840, position: 'relative', transformStyle: 'preserve-3d' }}>
          {/* TOP PANEL */}
          <div
            style={{
              height: panelH,
              background: content[0].bg,
              border: `4px solid ${INK}`,
              borderBottomWidth: 2,
              borderRadius: '26px 26px 0 0',
              transformOrigin: 'bottom center',
              transform: `translateY(${collapsedOffset * 0.5}px) rotateX(${foldAngle}deg)`,
              display: 'flex',
              flexDirection: 'column',
              justifyContent: 'center',
              alignItems: 'center',
              position: 'relative',
              overflow: 'hidden',
            }}
          >
            <div style={{ fontSize: 22, fontWeight: 800, color: ACCENT, letterSpacing: 1.5 }}>{content[0].label}</div>
            <div style={{ fontSize: 58, fontWeight: 900, color: content[0].color }}>{content[0].big}</div>
            <div style={{ position: 'absolute', inset: 0, background: `rgba(0,0,0,${shade * 0.6})`, pointerEvents: 'none' }} />
          </div>

          {/* MIDDLE PANEL */}
          <div
            style={{
              height: panelH,
              background: content[1].bg,
              borderLeft: `4px solid ${INK}`,
              borderRight: `4px solid ${INK}`,
              transformOrigin: 'center center',
              transform: `rotateX(${-foldAngle}deg)`,
              display: 'flex',
              flexDirection: 'column',
              justifyContent: 'center',
              alignItems: 'center',
              position: 'relative',
              overflow: 'hidden',
            }}
          >
            <div style={{ fontSize: 22, fontWeight: 800, color: '#71717A', letterSpacing: 1.5 }}>{content[1].label}</div>
            <div style={{ fontSize: 58, fontWeight: 900, color: content[1].color }}>{content[1].big}</div>
            <div style={{ position: 'absolute', inset: 0, background: `rgba(0,0,0,${shade})`, pointerEvents: 'none' }} />
          </div>

          {/* BOTTOM PANEL */}
          <div
            style={{
              height: panelH,
              background: content[2].bg,
              border: `4px solid ${INK}`,
              borderTopWidth: 2,
              borderRadius: '0 0 26px 26px',
              transformOrigin: 'top center',
              transform: `translateY(${-collapsedOffset * 0.5}px) rotateX(${foldAngle}deg)`,
              display: 'flex',
              flexDirection: 'column',
              justifyContent: 'center',
              alignItems: 'center',
              position: 'relative',
              overflow: 'hidden',
            }}
          >
            <div style={{ fontSize: 22, fontWeight: 800, color: isNew ? '#A1A1AA' : ACCENT, letterSpacing: 1.5 }}>
              {content[2].label}
            </div>
            <div style={{ fontSize: 58, fontWeight: 900, color: content[2].color }}>{content[2].big}</div>
            <div style={{ position: 'absolute', inset: 0, background: `rgba(0,0,0,${shade * 0.6})`, pointerEvents: 'none' }} />
          </div>
        </div>
      </AbsoluteFill>
      <Caption text="Gấp 3 nếp giấy 3D có đổ bóng thật → bung ra poster mới!" />
    </PaperBase>
  );
};

/* ================= #17 (0:12-0:15): INFINITE PICTURE-IN-PICTURE ZOOM ================= */
const Fx17InfinitePipZoom: React.FC<{ f: number }> = ({ f }) => {
  // Continuous exponential zoom from Phone -> Invoice -> 15% Box -> Final 15.000.000 đ!
  const t = interpolate(f, [8, 82], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.inOut(Easing.cubic),
  });
  // Master camera zoom from 1x -> 14x
  const masterScale = Math.pow(14, t);
  const level1Opacity = interpolate(t, [0.42, 0.58], [1, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const level3Opacity = interpolate(t, [0.55, 0.78], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });

  return (
    <PaperBase>
      <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center' }}>
        <div
          style={{
            position: 'relative',
            width: 520,
            height: 860,
            transform: `scale(${masterScale})`,
            transformOrigin: 'center center',
            display: 'flex',
            justifyContent: 'center',
            alignItems: 'center',
          }}
        >
          {/* LEVEL 1: Sleek Smartphone Frame */}
          <div
            style={{
              position: 'absolute',
              inset: 0,
              borderRadius: 56,
              background: INK,
              border: '10px solid #3F3F46',
              padding: 26,
              boxShadow: '0 30px 70px rgba(24,24,27,0.32)',
              opacity: level1Opacity,
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
            }}
          >
            <div style={{ width: 130, height: 18, borderRadius: 99, background: '#27272A', marginBottom: 24 }} />
            <div
              style={{
                flex: 1,
                width: '100%',
                borderRadius: 34,
                background: BG,
                padding: 26,
                display: 'flex',
                flexDirection: 'column',
                justifyContent: 'center',
                alignItems: 'center',
              }}
            >
              <div style={{ fontSize: 18, fontWeight: 900, color: ACCENT, letterSpacing: 1 }}>TRÌNH QUẢN LÝ QUẢNG CÁO</div>
              <div style={{ fontSize: 28, fontWeight: 900, color: INK, marginTop: 6, marginBottom: 20 }}>
                Hóa đơn tháng 07
              </div>

              {/* LEVEL 2: Mini Invoice Card inside the phone */}
              <div
                style={{
                  width: '100%',
                  background: '#FFF',
                  border: `3px solid ${INK}`,
                  borderRadius: 20,
                  padding: '22px 18px',
                  textAlign: 'center',
                }}
              >
                <div style={{ fontSize: 16, fontWeight: 700, color: '#71717A' }}>Chi phí Ads: 100.000.000 đ</div>
                {/* Target zoom portal box */}
                <div
                  style={{
                    marginTop: 14,
                    background: ACCENT,
                    color: '#FFF',
                    borderRadius: 14,
                    padding: '16px 12px',
                    fontSize: 34,
                    fontWeight: 900,
                  }}
                >
                  THUẾ 15%
                </div>
              </div>
            </div>
          </div>

          {/* LEVEL 3: Razor-sharp zoomed-in core revealed seamlessly inside the 15% box */}
          <div
            style={{
              position: 'absolute',
              width: 68,
              height: 52,
              borderRadius: 4,
              background: INK,
              border: `0.5px solid ${ACCENT}`,
              opacity: level3Opacity,
              display: 'flex',
              flexDirection: 'column',
              justifyContent: 'center',
              alignItems: 'center',
              textAlign: 'center',
              padding: 4,
            }}
          >
            <div style={{ fontSize: 2.2, fontWeight: 900, color: ACCENT, letterSpacing: 0.2 }}>BẠN PHẢI TRẢ THÊM</div>
            <div style={{ fontSize: 6.8, fontWeight: 900, color: GOLD, lineHeight: 1.1, marginTop: 1 }}>15 TRIỆU</div>
            <div style={{ fontSize: 2.4, fontWeight: 700, color: '#FFF', marginTop: 1.5 }}>Mỗi 100 triệu chạy Ads</div>
          </div>
        </div>
      </AbsoluteFill>

      <Badge num="17" title="LAO XUYÊN KHUNG VÔ TẬN (INFINITE ZOOM)" />
      <Caption text="Lao từ điện thoại → hóa đơn → con số 15% không 1 vết cắt!" />
    </PaperBase>
  );
};

/* ================= #18 (0:15-0:18): SEAMLESS INFINITE LOOP (2x 1.5s CYCLES) ================= */
const Fx18SeamlessLoop: React.FC<{ f: number }> = ({ f }) => {
  // Exact 45-frame (1.5s) seamless cycle repeated TWICE so Boss sees frame 45 === frame 0!
  const cycle = (f % 45) / 45; // 0 -> 1
  const scaleA = Math.pow(4.2, cycle);
  const scaleB = scaleA / 4.2;
  const rotA = cycle * 12;
  const rotB = (cycle - 1) * 12;
  const opacityA = interpolate(cycle, [0.65, 0.98], [1, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const opacityB = interpolate(cycle, [0.0, 0.4], [0.25, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });

  const LoopCard: React.FC<{ scale: number; rot: number; opacity: number }> = ({ scale, rot, opacity }) => (
    <div
      style={{
        position: 'absolute',
        width: 720,
        height: 720,
        borderRadius: 48,
        border: `16px solid ${ACCENT}`,
        background: '#FFF',
        boxShadow: '0 24px 60px rgba(24,24,27,0.14)',
        transform: `scale(${scale}) rotate(${rot}deg)`,
        opacity,
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'center',
        alignItems: 'center',
        textAlign: 'center',
        padding: 40,
      }}
    >
      <div style={{ fontSize: 26, fontWeight: 900, color: ACCENT, letterSpacing: 2 }}>KIẾN THỨC ECOM</div>
      <div style={{ fontSize: 72, fontWeight: 900, color: INK, lineHeight: 1.1, marginTop: 14 }}>15% THUẾ</div>
      <div style={{ fontSize: 28, fontWeight: 800, color: '#52525B', marginTop: 12 }}>CUỐI VIDEO KHỚP KHÍT ĐẦU VIDEO</div>
    </div>
  );

  return (
    <PaperBase>
      <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center' }}>
        <LoopCard scale={scaleA} rot={rotA} opacity={opacityA} />
        <LoopCard scale={scaleB} rot={rotB} opacity={opacityB} />
      </AbsoluteFill>
      <Badge num="18" title="VÒNG LẶP VÔ TẬN KHÔNG VẾT NỐI" />
      <Caption text="Cuối video xoay khớp 100% vào đầu video — kéo xem lại!" />
    </PaperBase>
  );
};

export const SixFxDemoWave3: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  return (
    <AbsoluteFill>
      <link rel="stylesheet" href={staticFile('fonts/be-vietnam-pro.css')} />
      <Audio src={staticFile('bgm/bgm_o5_modern_lofi_89bpm_cc0.mp3')} volume={0.28} />

      {/* Crisp synced SFX */}
      <Sequence from={16} durationInFrames={40}><Audio src={staticFile('sfx/move-zoom-in.wav')} volume={0.72} /></Sequence>
      <Sequence from={104} durationInFrames={30}><Audio src={staticFile('sfx/appear-poof.wav')} volume={0.62} /></Sequence>
      <Sequence from={114} durationInFrames={30}><Audio src={staticFile('sfx/appear-poof.wav')} volume={0.62} /></Sequence>
      <Sequence from={124} durationInFrames={30}><Audio src={staticFile('sfx/sfx_ding.wav')} volume={0.68} /></Sequence>
      <Sequence from={188} durationInFrames={35}><Audio src={staticFile('sfx/move-spring.wav')} volume={0.6} /></Sequence>
      <Sequence from={228} durationInFrames={35}><Audio src={staticFile('sfx/move-spring.wav')} volume={0.6} /></Sequence>
      <Sequence from={282} durationInFrames={32}><Audio src={staticFile('sfx/move-spin.wav')} volume={0.62} /></Sequence>
      <Sequence from={314} durationInFrames={32}><Audio src={staticFile('sfx/appear-burst.wav')} volume={0.68} /></Sequence>
      <Sequence from={370} durationInFrames={45}><Audio src={staticFile('sfx/move-zoom-in.wav')} volume={0.7} /></Sequence>
      <Sequence from={454} durationInFrames={35}><Audio src={staticFile('sfx/move-spin.wav')} volume={0.58} /></Sequence>
      <Sequence from={499} durationInFrames={35}><Audio src={staticFile('sfx/move-spin.wav')} volume={0.58} /></Sequence>

      {frame < 90 && <Fx13ZoomThroughText f={frame} />}
      {frame >= 90 && frame < 180 && <Fx14PopUpBook f={frame - 90} fps={fps} />}
      {frame >= 180 && frame < 270 && <Fx15InfiniteDesk f={frame - 180} />}
      {frame >= 270 && frame < 360 && <Fx16OrigamiFold f={frame - 270} />}
      {frame >= 360 && frame < 450 && <Fx17InfinitePipZoom f={frame - 360} />}
      {frame >= 450 && <Fx18SeamlessLoop f={frame - 450} />}
    </AbsoluteFill>
  );
};
