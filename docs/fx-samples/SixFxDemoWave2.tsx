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
  <div style={{ position: 'absolute', top: 155, left: 56, right: 56, zIndex: 40 }}>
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
      zIndex: 40,
    }}
  >
    {text}
  </div>
);

/* ================= #7 (0:00-0:03): 3D CARD TILT + SPECULAR GLARE ================= */
const Fx7CardTilt3D: React.FC<{ f: number; fps: number }> = ({ f, fps }) => {
  const enter = spring({ frame: f, fps, config: { damping: 14, stiffness: 120 } });
  const scale = interpolate(enter, [0, 1], [0.82, 1]);
  const rotY = interpolate(f, [10, 45, 82], [-18, 16, -6], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.inOut(Easing.cubic),
  });
  const rotX = interpolate(f, [10, 45, 82], [11, -7, 4], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.inOut(Easing.cubic),
  });
  const glareX = interpolate(f, [14, 72], [-120, 140], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.inOut(Easing.quad),
  });
  const shadowX = -rotY * 1.4;
  const shadowY = 28 + rotX * 1.2;

  return (
    <PaperBase>
      <Badge num="7" title="THẺ NGHIÊNG 3D + ÁNH SÁNG LƯỚT" />
      <AbsoluteFill
        style={{
          justifyContent: 'center',
          alignItems: 'center',
          perspective: 1200,
        }}
      >
        <div
          style={{
            width: 880,
            borderRadius: 34,
            background: `linear-gradient(135deg, #222226 0%, #141417 100%)`,
            border: '2px solid rgba(255,255,255,0.14)',
            padding: '50px 52px',
            color: '#FFF',
            position: 'relative',
            overflow: 'hidden',
            transform: `scale(${scale}) rotateX(${rotX}deg) rotateY(${rotY}deg)`,
            boxShadow: `${shadowX}px ${shadowY}px 65px rgba(24, 24, 27, 0.34)`,
          }}
        >
          {/* Specular moving glare band */}
          <div
            style={{
              position: 'absolute',
              inset: -80,
              background:
                'linear-gradient(112deg, transparent 36%, rgba(255,255,255,0.22) 48%, rgba(255,255,255,0.06) 54%, transparent 64%)',
              transform: `translateX(${glareX}%)`,
              pointerEvents: 'none',
            }}
          />

          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 34 }}>
            <div style={{ fontSize: 22, fontWeight: 800, letterSpacing: 2, color: '#A1A1AA' }}>
              HÓA ĐƠN QUẢNG CÁO XUYÊN BIÊN GIỚI
            </div>
            <div
              style={{
                background: ACCENT,
                color: '#FFF',
                fontSize: 22,
                fontWeight: 900,
                padding: '8px 20px',
                borderRadius: 99,
              }}
            >
              THUẾ 15%
            </div>
          </div>

          <div style={{ fontSize: 28, fontWeight: 700, color: '#D4D4D8', marginBottom: 10 }}>
            Ngân sách thanh toán Meta / TikTok Ads
          </div>
          <div style={{ fontSize: 72, fontWeight: 900, letterSpacing: -1.5, color: '#FFF', marginBottom: 36 }}>
            100.000.000 đ
          </div>

          <div
            style={{
              borderTop: '1.5px solid rgba(255,255,255,0.15)',
              paddingTop: 26,
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
            }}
          >
            <div>
              <div style={{ fontSize: 21, color: '#A1A1AA', fontWeight: 700 }}>NGHĨA VỤ THUẾ NHÀ THẦU</div>
              <div style={{ fontSize: 42, fontWeight: 900, color: GOLD, marginTop: 4 }}>15.000.000 đ</div>
            </div>
            <div style={{ textAlign: 'right' }}>
              <div style={{ fontSize: 20, color: '#A1A1AA', fontWeight: 700 }}>CƠ CẤU</div>
              <div style={{ fontSize: 26, fontWeight: 800, color: '#FFF', marginTop: 6 }}>10% GTGT + 5% TNDN</div>
            </div>
          </div>
        </div>
      </AbsoluteFill>
      <Caption text="Thẻ nghiêng 3D + vệt sáng lướt — sang như thẻ thật!" />
    </PaperBase>
  );
};

/* ================= #8 (0:03-0:06): BEFORE-AFTER SPLIT CURTAIN ================= */
const Fx8BeforeAfter: React.FC<{ f: number }> = ({ f }) => {
  // Sweep divider: starts at 84%, slides left to 16%, then settles cleanly at 50%
  const splitPct =
    f < 48
      ? interpolate(f, [12, 48], [84, 16], {
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
          easing: Easing.inOut(Easing.cubic),
        })
      : interpolate(f, [52, 76], [16, 50], {
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
          easing: Easing.out(Easing.cubic),
        });

  return (
    <PaperBase>
      <Badge num="8" title="THANH KÉO SO SÁNH TRƯỚC / SAU" />
      <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center' }}>
        <div
          style={{
            width: 920,
            height: 680,
            borderRadius: 32,
            border: `4px solid ${INK}`,
            position: 'relative',
            overflow: 'hidden',
            boxShadow: '0 24px 60px rgba(24,24,27,0.16)',
            background: '#FFF',
          }}
        >
          {/* RIGHT / AFTER LAYER (Full underneath) */}
          <div
            style={{
              position: 'absolute',
              inset: 0,
              background: '#FFF8F5',
              display: 'flex',
              flexDirection: 'column',
              justifyContent: 'center',
              alignItems: 'center',
              padding: 48,
            }}
          >
            <div
              style={{
                background: ACCENT,
                color: '#FFF',
                fontSize: 24,
                fontWeight: 900,
                padding: '10px 26px',
                borderRadius: 99,
                marginBottom: 26,
              }}
            >
              TỪ 01/07/2025 · LUẬT MỚI
            </div>
            <div style={{ fontSize: 168, fontWeight: 900, color: ACCENT, lineHeight: 1 }}>10%</div>
            <div style={{ fontSize: 34, fontWeight: 800, color: INK, marginTop: 20 }}>
              Thuế GTGT dịch vụ nền tảng số
            </div>
            <div style={{ fontSize: 24, fontWeight: 700, color: '#71717A', marginTop: 10 }}>
              Tăng gấp đôi theo Luật 48/2024/QH15
            </div>
          </div>

          {/* LEFT / BEFORE LAYER (Clipped by splitPct) */}
          <div
            style={{
              position: 'absolute',
              inset: 0,
              clipPath: `inset(0 ${100 - splitPct}% 0 0)`,
              background: '#ECE8DF',
              display: 'flex',
              flexDirection: 'column',
              justifyContent: 'center',
              alignItems: 'center',
              padding: 48,
            }}
          >
            <div
              style={{
                background: '#52525B',
                color: '#FFF',
                fontSize: 24,
                fontWeight: 900,
                padding: '10px 26px',
                borderRadius: 99,
                marginBottom: 26,
              }}
            >
              TRƯỚC 01/07/2025 · LUẬT CŨ
            </div>
            <div style={{ fontSize: 168, fontWeight: 900, color: '#3F3F46', lineHeight: 1 }}>5%</div>
            <div style={{ fontSize: 34, fontWeight: 800, color: '#3F3F46', marginTop: 20 }}>
              Thuế GTGT dịch vụ nền tảng số
            </div>
            <div style={{ fontSize: 24, fontWeight: 700, color: '#71717A', marginTop: 10 }}>
              Mức cũ theo Thông tư 103/2014
            </div>
          </div>

          {/* VERTICAL DIVIDER LINE + HANDLE */}
          <div
            style={{
              position: 'absolute',
              top: 0,
              bottom: 0,
              left: `${splitPct}%`,
              width: 6,
              marginLeft: -3,
              background: INK,
              zIndex: 20,
              boxShadow: '0 0 24px rgba(0,0,0,0.28)',
            }}
          >
            <div
              style={{
                position: 'absolute',
                top: '50%',
                left: '50%',
                transform: 'translate(-50%, -50%)',
                width: 72,
                height: 72,
                borderRadius: '50%',
                background: ACCENT,
                border: `4px solid ${INK}`,
                color: '#FFF',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                fontSize: 28,
                fontWeight: 900,
                boxShadow: '0 8px 20px rgba(0,0,0,0.25)',
              }}
            >
              ◀▶
            </div>
          </div>
        </div>
      </AbsoluteFill>
      <Caption text="Kéo vén trực diện: Luật cũ 5% → Luật mới 10%!" />
    </PaperBase>
  );
};

/* ================= #9 (0:06-0:09): EDITORIAL DOCUMENT HIGHLIGHTER + ZOOM ================= */
const Fx9DocumentHighlighter: React.FC<{ f: number }> = ({ f }) => {
  const zoom = interpolate(f, [0, 75], [1.0, 1.18], {
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });
  const panY = interpolate(f, [0, 75], [20, -34], {
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });
  const hl1 = interpolate(f, [18, 42], [0, 100], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });
  const hl2 = interpolate(f, [42, 62], [0, 100], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });

  return (
    <PaperBase>
      <Badge num="9" title="PHÓNG CẬN VĂN BẢN + BÚT NHỚ DÒNG" />
      <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center' }}>
        <div
          style={{
            width: 860,
            background: '#FFFDF8',
            borderRadius: 18,
            border: '2px solid rgba(24,24,27,0.18)',
            boxShadow: '0 26px 70px rgba(24,24,27,0.16)',
            padding: '54px 58px',
            transform: `scale(${zoom}) translateY(${panY}px)`,
          }}
        >
          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              borderBottom: `3px solid ${INK}`,
              paddingBottom: 18,
              marginBottom: 28,
            }}
          >
            <div style={{ fontSize: 22, fontWeight: 900, letterSpacing: 1.5, color: INK }}>
              QUỐC HỘI · LUẬT SỐ 48/2024/QH15
            </div>
            <div style={{ fontSize: 20, fontWeight: 800, color: ACCENT }}>HIỆU LỰC 01/07/2025</div>
          </div>

          <div style={{ fontSize: 27, lineHeight: 1.72, color: '#3F3F46', fontWeight: 500 }}>
            <div style={{ opacity: 0.55, marginBottom: 18 }}>
              Điều 9. Quy định về thuế suất giá trị gia tăng đối với nhà cung cấp nước ngoài không có cơ sở thường trú tại Việt Nam...
            </div>

            <div style={{ color: INK, fontWeight: 800, fontSize: 31, lineHeight: 1.65 }}>
              Các dịch vụ quảng cáo số và phần mềm nền tảng nước ngoài{' '}
              <span style={{ position: 'relative', display: 'inline-block', padding: '0 6px' }}>
                <span
                  style={{
                    position: 'absolute',
                    left: 0,
                    top: 6,
                    bottom: 4,
                    width: `${hl1}%`,
                    background: 'rgba(250, 204, 21, 0.72)',
                    borderRadius: 4,
                    zIndex: 0,
                  }}
                />
                <span style={{ position: 'relative', zIndex: 1 }}>chịu mức thuế GTGT 10%</span>
              </span>{' '}
              thay cho mức 5% trước đây, kết hợp{' '}
              <span style={{ position: 'relative', display: 'inline-block', padding: '0 6px' }}>
                <span
                  style={{
                    position: 'absolute',
                    left: 0,
                    top: 6,
                    bottom: 4,
                    width: `${hl2}%`,
                    background: 'rgba(204, 107, 73, 0.24)',
                    borderBottom: `4px solid ${ACCENT}`,
                    borderRadius: 4,
                    zIndex: 0,
                  }}
                />
                <span style={{ position: 'relative', zIndex: 1, color: ACCENT }}>5% thuế TNDN nhà thầu.</span>
              </span>
            </div>

            <div style={{ opacity: 0.45, marginTop: 22, fontSize: 24 }}>
              Áp dụng đối với mọi tổ chức, cá nhân kinh doanh thương mại điện tử phát sinh chi trả...
            </div>
          </div>
        </div>
      </AbsoluteFill>
      <Caption text="Phóng cận văn bản + quét bút nhớ dòng — tăng độ uy tín!" />
    </PaperBase>
  );
};

/* ================= #10 (0:09-0:12): RED-THREAD ROUTE / MONEY FLOW ================= */
const Fx10RedThreadFlow: React.FC<{ f: number; fps: number }> = ({ f, fps }) => {
  const n1 = spring({ frame: Math.max(0, f - 4), fps, config: { damping: 14, stiffness: 150 } });
  const line1 = interpolate(f, [18, 40], [260, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic) });
  const n2 = spring({ frame: Math.max(0, f - 34), fps, config: { damping: 14, stiffness: 150 } });
  const line2 = interpolate(f, [46, 68], [260, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic) });
  const n3 = spring({ frame: Math.max(0, f - 60), fps, config: { damping: 14, stiffness: 150 } });

  const NodeCard: React.FC<{ num: string; title: string; sub: string; p: number; highlight?: boolean }> = ({
    num,
    title,
    sub,
    p,
    highlight,
  }) => (
    <div
      style={{
        width: 780,
        background: highlight ? INK : '#FFF',
        color: highlight ? '#FFF' : INK,
        border: `3.5px solid ${highlight ? ACCENT : INK}`,
        borderRadius: 24,
        padding: '26px 34px',
        display: 'flex',
        alignItems: 'center',
        gap: 24,
        transform: `scale(${interpolate(p, [0, 1], [0.82, 1])})`,
        opacity: p,
        boxShadow: '0 14px 36px rgba(24,24,27,0.12)',
      }}
    >
      <div
        style={{
          width: 68,
          height: 68,
          borderRadius: 18,
          background: ACCENT,
          color: '#FFF',
          fontSize: 28,
          fontWeight: 900,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          flexShrink: 0,
        }}
      >
        {num}
      </div>
      <div>
        <div style={{ fontSize: 30, fontWeight: 900 }}>{title}</div>
        <div style={{ fontSize: 23, fontWeight: 600, color: highlight ? GOLD : '#52525B', marginTop: 4 }}>{sub}</div>
      </div>
    </div>
  );

  return (
    <PaperBase>
      <Badge num="10" title="ĐƯỜNG NỐI DÒNG TIỀN / QUY TRÌNH" />
      <div
        style={{
          position: 'absolute',
          top: 340,
          left: 0,
          right: 0,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
        }}
      >
        <NodeCard num="01" title="CHỦ SHOP VIỆT NAM" sub="Quẹt thẻ trả 100 triệu chạy quảng cáo" p={n1} />

        <svg width="160" height="120" viewBox="0 0 160 120">
          <path
            d="M 80 6 C 80 44, 80 76, 80 106"
            fill="none"
            stroke={ACCENT}
            strokeWidth="7"
            strokeDasharray="14 10"
            strokeDashoffset={line1}
            strokeLinecap="round"
          />
          <polygon
            points="66,94 94,94 80,114"
            fill={ACCENT}
            opacity={interpolate(f, [32, 40], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' })}
          />
        </svg>

        <NodeCard num="02" title="SÀN / NỀN TẢNG NƯỚC NGOÀI" sub="Meta, TikTok, Shopify nhận tiền xuyên biên giới" p={n2} />

        <svg width="160" height="120" viewBox="0 0 160 120">
          <path
            d="M 80 6 C 80 44, 80 76, 80 106"
            fill="none"
            stroke={ACCENT}
            strokeWidth="7"
            strokeDasharray="14 10"
            strokeDashoffset={line2}
            strokeLinecap="round"
          />
          <polygon
            points="66,94 94,94 80,114"
            fill={ACCENT}
            opacity={interpolate(f, [60, 68], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' })}
          />
        </svg>

        <NodeCard num="03" title="CƠ QUAN THUẾ VIỆT NAM" sub="Phát sinh Thuế Nhà Thầu 15% (= 15 triệu)" p={n3} highlight />
      </div>
      <Caption text="Vẽ nối từng mắt xích — nhìn 1 giây hiểu ngay dòng tiền!" />
    </PaperBase>
  );
};

/* ================= #11 (0:12-0:15): 3D CARD FLIP (QUESTION -> ANSWER) ================= */
const Fx11CardFlip3D: React.FC<{ f: number; fps: number }> = ({ f, fps }) => {
  const flipP = spring({ frame: Math.max(0, f - 28), fps, config: { damping: 14, stiffness: 100 } });
  const rotY = interpolate(flipP, [0, 1], [0, 180]);
  const popScale = 1 + Math.sin(flipP * Math.PI) * 0.08;

  return (
    <PaperBase>
      <Badge num="11" title="LẬT THẺ 3D: HỎI BẪY → ĐÁP THẬT" />
      <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center', perspective: 1500 }}>
        <div
          style={{
            width: 860,
            height: 640,
            position: 'relative',
            transformStyle: 'preserve-3d',
            transform: `scale(${popScale}) rotateY(${rotY}deg)`,
          }}
        >
          {/* FRONT FACE */}
          <div
            style={{
              position: 'absolute',
              inset: 0,
              backfaceVisibility: 'hidden',
              background: '#FFF',
              border: `4px solid ${INK}`,
              borderRadius: 34,
              padding: 56,
              display: 'flex',
              flexDirection: 'column',
              justifyContent: 'center',
              alignItems: 'center',
              textAlign: 'center',
              boxShadow: '0 26px 60px rgba(24,24,27,0.16)',
            }}
          >
            <div
              style={{
                background: '#ECE8DF',
                color: INK,
                fontSize: 24,
                fontWeight: 900,
                padding: '10px 26px',
                borderRadius: 99,
                marginBottom: 34,
              }}
            >
              LẦM TƯỞNG PHỔ BIẾN
            </div>
            <div style={{ fontSize: 56, fontWeight: 900, color: INK, lineHeight: 1.28 }}>
              “Chạy Ads Facebook có được miễn thuế không?”
            </div>
          </div>

          {/* BACK FACE */}
          <div
            style={{
              position: 'absolute',
              inset: 0,
              backfaceVisibility: 'hidden',
              transform: 'rotateY(180deg)',
              background: INK,
              border: `4px solid ${ACCENT}`,
              borderRadius: 34,
              padding: 56,
              display: 'flex',
              flexDirection: 'column',
              justifyContent: 'center',
              alignItems: 'center',
              textAlign: 'center',
              boxShadow: '0 26px 60px rgba(204,107,73,0.28)',
            }}
          >
            <div
              style={{
                background: ACCENT,
                color: '#FFF',
                fontSize: 24,
                fontWeight: 900,
                padding: '10px 26px',
                borderRadius: 99,
                marginBottom: 30,
              }}
            >
              SỰ THẬT PHÁP LÝ
            </div>
            <div style={{ fontSize: 82, fontWeight: 900, color: GOLD, lineHeight: 1.05, marginBottom: 22 }}>
              KHÔNG!
            </div>
            <div style={{ fontSize: 38, fontWeight: 800, color: '#FFF', lineHeight: 1.38 }}>
              Vẫn phải nộp đủ <span style={{ color: GOLD }}>15% Thuế Nhà Thầu</span>
            </div>
          </div>
        </div>
      </AbsoluteFill>
      <Caption text="Lật thẻ 3D dứt khoát — bẻ lái câu hỏi ngay trên khung!" />
    </PaperBase>
  );
};

/* ================= #12 (0:15-0:18): KINETIC SHUTTER WIPE TRANSITION ================= */
const Fx12ShutterWipe: React.FC<{ f: number }> = ({ f }) => {
  // 4 staggered vertical shutter blades sweep closed (14..32) then open (34..54)
  const blades = [0, 1, 2, 3];
  const showNewScene = f >= 33;

  return (
    <PaperBase>
      {/* Underlying scene switches right when shutters cover 100% */}
      {!showNewScene ? (
        <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center' }}>
          <div
            style={{
              width: 860,
              padding: '64px 56px',
              borderRadius: 32,
              background: '#FFF',
              border: `4px solid ${INK}`,
              textAlign: 'center',
              boxShadow: '0 22px 54px rgba(0,0,0,0.12)',
            }}
          >
            <div style={{ fontSize: 26, fontWeight: 900, color: ACCENT, letterSpacing: 2, marginBottom: 18 }}>
              PHẦN 01 · TỔNG QUAN
            </div>
            <div style={{ fontSize: 58, fontWeight: 900, color: INK, lineHeight: 1.25 }}>
              Thuế Nhà Thầu là gì?
            </div>
          </div>
        </AbsoluteFill>
      ) : (
        <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center' }}>
          <div
            style={{
              width: 900,
              borderRadius: 30,
              overflow: 'hidden',
              border: `4px solid ${INK}`,
              background: '#FFF',
              boxShadow: '0 24px 60px rgba(0,0,0,0.16)',
            }}
          >
            <Img
              src={staticFile('kte_tap01_assets/cross_border_map_usd.jpg')}
              style={{ width: '100%', height: 480, objectFit: 'cover' }}
            />
            <div style={{ padding: '30px 36px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div style={{ fontSize: 36, fontWeight: 900, color: INK }}>PHẦN 02 · CÁCH TÍNH 15%</div>
              <div style={{ background: ACCENT, color: '#FFF', fontSize: 24, fontWeight: 900, padding: '10px 22px', borderRadius: 12 }}>
                CẢNH MỚI
              </div>
            </div>
          </div>
        </AbsoluteFill>
      )}

      {/* 4 Staggered Kinetic Shutter Blades */}
      <AbsoluteFill style={{ pointerEvents: 'none', zIndex: 25 }}>
        {blades.map((idx) => {
          const delay = idx * 3;
          const isEven = idx % 2 === 0;
          const enterY = interpolate(f - delay, [12, 28], [isEven ? -100 : 100, 0], {
            extrapolateLeft: 'clamp',
            extrapolateRight: 'clamp',
            easing: Easing.inOut(Easing.cubic),
          });
          const exitY = interpolate(f - delay, [33, 50], [0, isEven ? 100 : -100], {
            extrapolateLeft: 'clamp',
            extrapolateRight: 'clamp',
            easing: Easing.inOut(Easing.cubic),
          });
          const yPct = f - delay < 32 ? enterY : exitY;

          return (
            <div
              key={idx}
              style={{
                position: 'absolute',
                top: 0,
                bottom: 0,
                left: `${idx * 25}%`,
                width: '25.5%',
                background: idx === 1 || idx === 2 ? INK : ACCENT,
                transform: `translateY(${yPct}%)`,
                borderRight: '2px solid rgba(255,255,255,0.12)',
              }}
            />
          );
        })}
      </AbsoluteFill>

      <Badge num="12" title="MÀN TRẬP CHUYỂN CẢNH (SHUTTER WIPE)" />
      <Caption text="4 dải màn trập chạy so le — cắt cảnh cực sắc, hiện đại!" />
    </PaperBase>
  );
};

export const SixFxDemoWave2: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  return (
    <AbsoluteFill>
      <link rel="stylesheet" href={staticFile('fonts/be-vietnam-pro.css')} />
      <Audio src={staticFile('bgm/bgm_o5_modern_lofi_89bpm_cc0.mp3')} volume={0.28} />

      {/* Synced crisp SFX */}
      <Sequence from={6} durationInFrames={35}><Audio src={staticFile('sfx/move-zoom-in.wav')} volume={0.6} /></Sequence>
      <Sequence from={102} durationInFrames={35}><Audio src={staticFile('sfx/move-spring.wav')} volume={0.62} /></Sequence>
      <Sequence from={198} durationInFrames={25}><Audio src={staticFile('sfx/data-tick.wav')} volume={0.62} /></Sequence>
      <Sequence from={222} durationInFrames={25}><Audio src={staticFile('sfx/data-tick.wav')} volume={0.62} /></Sequence>
      <Sequence from={274} durationInFrames={22}><Audio src={staticFile('sfx/click-button-firm.wav')} volume={0.65} /></Sequence>
      <Sequence from={304} durationInFrames={22}><Audio src={staticFile('sfx/click-button-firm.wav')} volume={0.65} /></Sequence>
      <Sequence from={330} durationInFrames={30}><Audio src={staticFile('sfx/sfx_ding.wav')} volume={0.68} /></Sequence>
      <Sequence from={388} durationInFrames={32}><Audio src={staticFile('sfx/move-spin.wav')} volume={0.65} /></Sequence>
      <Sequence from={466} durationInFrames={32}><Audio src={staticFile('sfx/appear-burst.wav')} volume={0.68} /></Sequence>

      {frame < 90 && <Fx7CardTilt3D f={frame} fps={fps} />}
      {frame >= 90 && frame < 180 && <Fx8BeforeAfter f={frame - 90} />}
      {frame >= 180 && frame < 270 && <Fx9DocumentHighlighter f={frame - 180} />}
      {frame >= 270 && frame < 360 && <Fx10RedThreadFlow f={frame - 270} fps={fps} />}
      {frame >= 360 && frame < 450 && <Fx11CardFlip3D f={frame - 360} fps={fps} />}
      {frame >= 450 && <Fx12ShutterWipe f={frame - 450} />}
    </AbsoluteFill>
  );
};
