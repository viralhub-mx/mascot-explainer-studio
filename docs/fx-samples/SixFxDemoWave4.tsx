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

/* ================= #19 (0:00-0:03): X-RAY TRUTH SCANNER ================= */
const Fx19XRayScanner: React.FC<{ f: number }> = ({ f }) => {
  const scanPct = interpolate(f, [10, 70], [0, 100], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.inOut(Easing.cubic),
  });
  const barVisible = f >= 8 && f <= 74;

  return (
    <PaperBase>
      <Badge num="19" title="THANH QUÉT X-QUANG SOI SỰ THẬT ẨN" />
      <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center' }}>
        <div
          style={{
            width: 880,
            height: 700,
            borderRadius: 30,
            border: `4px solid ${INK}`,
            position: 'relative',
            overflow: 'hidden',
            boxShadow: '0 26px 64px rgba(24,24,27,0.18)',
          }}
        >
          {/* NORMAL SURFACE LAYER (looks innocent: "0đ thuế") */}
          <div
            style={{
              position: 'absolute',
              inset: 0,
              background: '#FFFDF8',
              padding: '50px 54px',
              display: 'flex',
              flexDirection: 'column',
              justifyContent: 'space-between',
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div style={{ fontSize: 24, fontWeight: 900, color: '#71717A', letterSpacing: 1.5 }}>
                HÓA ĐƠN QUẢNG CÁO META
              </div>
              <div style={{ background: '#E4E4E7', color: '#3F3F46', fontSize: 20, fontWeight: 800, padding: '8px 18px', borderRadius: 99 }}>
                NHÌN BỀ NGOÀI
              </div>
            </div>

            <div>
              <div style={{ fontSize: 26, fontWeight: 700, color: '#71717A' }}>Tổng chi phí quảng cáo tháng 07</div>
              <div style={{ fontSize: 74, fontWeight: 900, color: INK, marginTop: 8 }}>100.000.000 đ</div>
            </div>

            <div
              style={{
                borderTop: '2px dashed #D4D4D8',
                paddingTop: 28,
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
              }}
            >
              <div style={{ fontSize: 28, fontWeight: 800, color: '#52525B' }}>Thuế hiển thị trên biên lai</div>
              <div style={{ fontSize: 54, fontWeight: 900, color: '#16A34A' }}>0 đ</div>
            </div>
          </div>

          {/* X-RAY HIDDEN TRUTH LAYER (revealed cleanly behind the scanner beam!) */}
          <div
            style={{
              position: 'absolute',
              inset: 0,
              clipPath: `inset(0 0 ${100 - scanPct}% 0)`,
              background: '#111317',
              backgroundImage:
                'repeating-linear-gradient(0deg, rgba(204,107,73,0.08) 0px, rgba(204,107,73,0.08) 2px, transparent 2px, transparent 10px)',
              padding: '50px 54px',
              display: 'flex',
              flexDirection: 'column',
              justifyContent: 'space-between',
              color: '#FFF',
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div style={{ fontSize: 24, fontWeight: 900, color: ACCENT, letterSpacing: 2 }}>
                [ X-RAY · PHÁT HIỆN NGHĨA VỤ ẨN ]
              </div>
              <div style={{ background: ACCENT, color: '#FFF', fontSize: 20, fontWeight: 900, padding: '8px 18px', borderRadius: 99 }}>
                CẢNH BÁO TRUY THU
              </div>
            </div>

            <div>
              <div style={{ fontSize: 26, fontWeight: 700, color: '#A1A1AA' }}>Nghĩa vụ thuế nhà thầu thực tế (10% + 5%)</div>
              <div style={{ fontSize: 76, fontWeight: 900, color: GOLD, marginTop: 8, textShadow: '0 0 28px rgba(250,204,21,0.35)' }}>
                15.000.000 đ
              </div>
            </div>

            <div
              style={{
                borderTop: `2px dashed ${ACCENT}`,
                paddingTop: 28,
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
              }}
            >
              <div style={{ fontSize: 28, fontWeight: 800, color: '#E4E4E7' }}>Bị ẩn khỏi hóa đơn thẻ Visa</div>
              <div style={{ fontSize: 44, fontWeight: 900, color: ACCENT }}>+15% THUẾ</div>
            </div>
          </div>

          {/* GLOWING OPTICAL SCANNER BAR */}
          {barVisible && (
            <div
              style={{
                position: 'absolute',
                left: 0,
                right: 0,
                top: `${scanPct}%`,
                height: 8,
                marginTop: -4,
                background: '#FFF',
                boxShadow: `0 0 18px 6px ${ACCENT}, 0 0 44px 14px rgba(204,107,73,0.65)`,
                zIndex: 30,
              }}
            />
          )}
        </div>
      </AbsoluteFill>
      <Caption text="Quét X-Quang bóc trần con số ẩn giấu dưới tờ hóa đơn!" />
    </PaperBase>
  );
};

/* ================= #20 (0:03-0:06): MATCH-CUT KEYWORD LOCK (VOX / JOHNNY HARRIS) ================= */
const DOC_PAGES = [
  { header: 'CỔNG THÔNG TIN TỔNG CỤC THUẾ', date: '01/07/2025', before: 'Mọi doanh nghiệp, hộ kinh doanh chi trả phí quảng cáo nền tảng nước ngoài đều phát sinh', after: 'theo quy định mới tại Luật 48/2024/QH15.', rot: -2.2 },
  { header: 'THÔNG TƯ 103/2014/TT-BTC', date: 'ĐIỀU 1 · PHẠM VI', before: 'Tổ chức nước ngoài không có cơ sở thường trú tại Việt Nam có thu nhập phát sinh phải chịu', after: 'gồm thuế GTGT và thuế TNDN.', rot: 1.8 },
  { header: 'BẢN TIN KINH DOANH & ECOM', date: 'TIN NÓNG 2026', before: 'Hàng loạt chủ shop chạy Facebook Ads, TikTok Ads giật mình khi bị kiểm tra nghĩa vụ', after: 'do bỏ quên suốt nhiều quý liên tiếp.', rot: -1.4 },
  { header: 'CÔNG VĂN HƯỚNG DẪN KÊ KHAI', date: 'MẪU 01/NTNN', before: 'Trường hợp nhà cung cấp nước ngoài chưa đăng ký tại Việt Nam, bên mua phải khấu trừ', after: 'trước khi thanh toán ra nước ngoài.', rot: 2.4 },
  { header: 'CHÍNH SÁCH SÀN THƯƠNG MẠI ĐIỆN TỬ', date: 'CẬP NHẬT MỚI', before: 'Chi phí dịch vụ phần mềm SaaS, Shopify, Canva và quảng cáo quốc tế đều thuộc diện', after: 'với tổng mức thuế suất lên tới 15%.', rot: -1.9 },
  { header: 'QUYẾT ĐỊNH KIỂM TRA THUẾ', date: 'HỒ SƠ #2026', before: 'Không kê khai đúng hạn sẽ bị truy thu toàn bộ phần tiền', after: 'kèm tiền chậm nộp 0,03% mỗi ngày.', rot: 1.2 },
];

const Fx20KeywordMatchCut: React.FC<{ f: number }> = ({ f }) => {
  // Fast rhythmic cut every 11 frames (~0.36s), locking "THUẾ NHÀ THẦU" dead-center!
  const idx = Math.min(DOC_PAGES.length - 1, Math.floor(f / 13));
  const doc = DOC_PAGES[idx];
  const localF = f % 13;
  const microScale = interpolate(localF, [0, 12], [1.03, 1.07]);

  return (
    <PaperBase>
      <Badge num="20" title="KHÓA CHỮ GIỮA KHUNG · CHỚP BÁO CHÍ" />

      {/* Rapidly swapping newspaper/decree pages behind the locked keyword */}
      <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center' }}>
        <div
          style={{
            width: 900,
            height: 740,
            background: idx % 2 === 0 ? '#FFFDF8' : '#F2EDE2',
            border: `3px solid ${INK}`,
            borderRadius: 20,
            padding: '44px 52px',
            boxShadow: '0 24px 60px rgba(24,24,27,0.16)',
            transform: `rotate(${doc.rot}deg) scale(${microScale})`,
            display: 'flex',
            flexDirection: 'column',
            justifyContent: 'space-between',
          }}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: `3px solid ${INK}`, paddingBottom: 14 }}>
            <div style={{ fontSize: 22, fontWeight: 900, color: INK, letterSpacing: 1.2 }}>{doc.header}</div>
            <div style={{ fontSize: 20, fontWeight: 800, color: ACCENT }}>{doc.date}</div>
          </div>

          <div style={{ fontSize: 30, lineHeight: 1.65, color: 'rgba(24,24,27,0.42)', fontWeight: 600 }}>
            <div style={{ marginBottom: 110 }}>{doc.before}</div>
            <div style={{ marginTop: 110 }}>{doc.after}</div>
          </div>

          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 18, fontWeight: 700, color: '#71717A', borderTop: '1.5px solid rgba(24,24,27,0.2)', paddingTop: 14 }}>
            <span>HỒ SƠ PHÁP LÝ #{idx + 1}/06</span>
            <span>NGUỒN XÁC THỰC · VIỆT NAM</span>
          </div>
        </div>
      </AbsoluteFill>

      {/* DEAD-CENTER LOCKED KEYWORD (NEVER MOVES 1 PIXEL!) */}
      <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center', pointerEvents: 'none', zIndex: 30 }}>
        <div
          style={{
            background: GOLD,
            color: INK,
            fontSize: 66,
            fontWeight: 900,
            padding: '18px 44px',
            borderRadius: 14,
            border: `4px solid ${INK}`,
            boxShadow: '0 14px 36px rgba(24,24,27,0.25)',
            letterSpacing: 1,
          }}
        >
          THUẾ NHÀ THẦU
        </div>
      </AbsoluteFill>

      <Caption text="Khóa cứng 1 từ khóa tâm điểm — chớp đổi 6 văn bản bằng chứng!" />
    </PaperBase>
  );
};

/* ================= #21 (0:06-0:09): LIVE THERMAL RECEIPT PRINTER ================= */
const Fx21ReceiptPrinter: React.FC<{ f: number; fps: number }> = ({ f, fps }) => {
  // Stepped mechanical feed out of slot (frames 6..62), then crisp tear-off drop at frame 66!
  const step1 = interpolate(f, [6, 16], [0, 125], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const step2 = interpolate(f, [18, 28], [0, 130], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const step3 = interpolate(f, [30, 42], [0, 145], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const step4 = interpolate(f, [44, 58], [0, 210], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const feedHeight = step1 + step2 + step3 + step4; // Total 610px

  const tearP = spring({ frame: Math.max(0, f - 66), fps, config: { damping: 14, stiffness: 130 } });
  const tearDropY = interpolate(tearP, [0, 1], [0, 72]);
  const tearRot = interpolate(tearP, [0, 1], [0, -2.8]);

  return (
    <PaperBase>
      <Badge num="21" title="MÁY IN HÓA ĐƠN NHIỆT CHẠY TRỰC TIẾP" />

      {/* Sleek dark printer slot mounted at top */}
      <div
        style={{
          position: 'absolute',
          top: 330,
          left: '50%',
          transform: 'translateX(-50%)',
          width: 780,
          height: 68,
          background: INK,
          borderRadius: 20,
          border: '3px solid #3F3F46',
          boxShadow: '0 18px 40px rgba(24,24,27,0.28)',
          zIndex: 30,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          padding: '0 32px',
        }}
      >
        <div style={{ fontSize: 20, fontWeight: 900, color: '#A1A1AA', letterSpacing: 2 }}>ECOM-TAX PRINTER</div>
        <div style={{ width: 16, height: 16, borderRadius: '50%', background: f < 66 ? '#22C55E' : ACCENT, boxShadow: `0 0 12px ${f < 66 ? '#22C55E' : ACCENT}` }} />
      </div>

      {/* Clipped receipt feed viewport right below the slot */}
      <div
        style={{
          position: 'absolute',
          top: 378,
          left: 0,
          right: 0,
          height: 1050,
          overflow: 'hidden',
          display: 'flex',
          justifyContent: 'center',
          zIndex: 20,
        }}
      >
        <div
          style={{
            width: 680,
            height: 640,
            background: '#FFF',
            borderLeft: '2px solid rgba(24,24,27,0.14)',
            borderRight: '2px solid rgba(24,24,27,0.14)',
            boxShadow: '0 24px 54px rgba(24,24,27,0.16)',
            padding: '44px 44px 56px 44px',
            transform: `translateY(${feedHeight - 640 + tearDropY}px) rotate(${tearRot}deg)`,
            clipPath:
              'polygon(0% 0%, 100% 0%, 100% 97%, 96% 100%, 92% 97%, 88% 100%, 84% 97%, 80% 100%, 76% 97%, 72% 100%, 68% 97%, 64% 100%, 60% 97%, 56% 100%, 52% 97%, 48% 100%, 44% 97%, 40% 100%, 36% 97%, 32% 100%, 28% 97%, 24% 100%, 20% 97%, 16% 100%, 12% 97%, 8% 100%, 4% 97%, 0% 100%)',
            display: 'flex',
            flexDirection: 'column',
            justifyContent: 'space-between',
          }}
        >
          <div style={{ textAlign: 'center', borderBottom: `2px dashed ${INK}`, paddingBottom: 18 }}>
            <div style={{ fontSize: 28, fontWeight: 900, color: INK, letterSpacing: 2 }}>PHIẾU TÍNH THUẾ NHÀ THẦU</div>
            <div style={{ fontSize: 20, fontWeight: 700, color: '#71717A', marginTop: 4 }}>KIẾN THỨC ECOM · 2026</div>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: 22, fontSize: 26, fontWeight: 700, color: INK }}>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <span>1. Ngân sách Meta Ads</span>
              <span>100.000.000 đ</span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', color: ACCENT }}>
              <span>2. Thuế GTGT (10%)</span>
              <span>+10.000.000 đ</span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', color: ACCENT }}>
              <span>3. Thuế TNDN (5%)</span>
              <span>+5.000.000 đ</span>
            </div>
          </div>

          <div style={{ borderTop: `3px solid ${INK}`, paddingTop: 20, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div style={{ fontSize: 28, fontWeight: 900, color: INK }}>TỔNG PHẢI NỘP</div>
            <div style={{ fontSize: 44, fontWeight: 900, color: ACCENT }}>15.000.000 đ</div>
          </div>
        </div>
      </div>

      <Caption text="In hóa đơn nhiệt từng dòng rồi xé phắt — cực đời thực!" />
    </PaperBase>
  );
};

/* ================= #22 (0:09-0:12): 3D SPINNING GLOBE + MONEY ARCS ================= */
const Fx22Globe3DArc: React.FC<{ f: number }> = ({ f }) => {
  const rot = interpolate(f, [0, 89], [-20, 40]);
  const arc1 = interpolate(f, [14, 50], [420, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic) });
  const arc2 = interpolate(f, [26, 66], [480, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic) });
  const pulse = 1 + Math.sin(f * 0.25) * 0.18;

  // Longitude ellipse widths based on globe rotation
  const longitudes = [-60, -30, 0, 30, 60];

  return (
    <PaperBase>
      <Badge num="22" title="QUẢ ĐỊA CẦU 3D + ĐƯỜNG BAY DÒNG TIỀN" />
      <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center' }}>
        <svg viewBox="0 0 760 760" width="760" height="760" style={{ overflow: 'visible' }}>
          <defs>
            <radialGradient id="globe-sphere" cx="38%" cy="34%" r="65%">
              <stop offset="0%" stopColor="#FFFDF8" />
              <stop offset="68%" stopColor="#EAE3D2" />
              <stop offset="100%" stopColor="#D3C8B2" />
            </radialGradient>
            <clipPath id="globe-clip">
              <circle cx="380" cy="380" r="295" />
            </clipPath>
          </defs>

          {/* Soft Ground Shadow */}
          <ellipse cx="380" cy="705" rx="230" ry="26" fill="rgba(24,24,27,0.16)" />

          {/* Main 3D Sphere */}
          <circle cx="380" cy="380" r="295" fill="url(#globe-sphere)" stroke={INK} strokeWidth="6" />

          {/* Rotating Latitude & Longitude Grid clipped inside the sphere */}
          <g clipPath="url(#globe-clip)">
            {[-180, -90, 0, 90, 180].map((latY) => (
              <ellipse
                key={latY}
                cx="380"
                cy={380 + latY}
                rx={Math.sqrt(Math.max(0, 295 * 295 - latY * latY))}
                ry={26}
                fill="none"
                stroke="rgba(24,24,27,0.16)"
                strokeWidth="2.5"
              />
            ))}
            {longitudes.map((lon) => {
              const rad = ((lon + rot) * Math.PI) / 180;
              const rx = Math.abs(Math.sin(rad) * 295);
              return (
                <ellipse
                  key={lon}
                  cx="380"
                  cy="380"
                  rx={Math.max(4, rx)}
                  ry="295"
                  fill="none"
                  stroke="rgba(24,24,27,0.16)"
                  strokeWidth="2.5"
                />
              );
            })}

            {/* Stylized Editorial Continents shifting with rotation */}
            <g transform={`translate(${rot * 2.2}, 0)`} opacity="0.22" fill={INK}>
              <path d="M 160 220 Q 260 170 360 210 Q 430 260 390 360 Q 330 410 270 370 Q 190 330 160 220 Z" />
              <path d="M 430 230 Q 540 200 610 270 Q 590 380 510 420 Q 440 370 430 230 Z" />
              <path d="M 280 440 Q 360 450 380 540 Q 310 590 250 520 Z" />
            </g>
          </g>

          {/* Glowing 3D Ballistic Money Arcs leaping OVER the curved globe! */}
          {/* Vietnam (470, 415) -> Singapore (430, 500) & Ireland/US (215, 255) */}
          <path
            d="M 475 420 Q 330 160 205 265"
            fill="none"
            stroke={ACCENT}
            strokeWidth="9"
            strokeLinecap="round"
            strokeDasharray="420"
            strokeDashoffset={arc1}
            style={{ filter: 'drop-shadow(0 6px 14px rgba(204,107,73,0.45))' }}
          />
          <path
            d="M 475 420 Q 585 300 545 215"
            fill="none"
            stroke={INK}
            strokeWidth="7"
            strokeDasharray="16 10"
            strokeDashoffset={arc2}
            strokeLinecap="round"
          />

          {/* Pulsing Origin Pin: VIỆT NAM */}
          <g transform="translate(475, 420)">
            <circle r={24 * pulse} fill="rgba(204,107,73,0.22)" />
            <circle r="12" fill={ACCENT} stroke="#FFF" strokeWidth="4" />
            <rect x="20" y="-22" width="160" height="44" rx="10" fill={INK} />
            <text x="100" y="8" textAnchor="middle" fill={GOLD} fontSize="22" fontWeight="900" fontFamily={FONT}>
              VIỆT NAM
            </text>
          </g>

          {/* Destination Pin 1: IRELAND / META */}
          <g transform="translate(205, 265)" opacity={interpolate(f, [36, 48], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' })}>
            <circle r="11" fill={INK} stroke={GOLD} strokeWidth="4" />
            <rect x="-125" y="-58" width="210" height="44" rx="10" fill={ACCENT} />
            <text x="-20" y="-28" textAnchor="middle" fill="#FFF" fontSize="20" fontWeight="900" fontFamily={FONT}>
              META · IRELAND
            </text>
          </g>

          {/* Destination Pin 2: SINGAPORE / TIKTOK */}
          <g transform="translate(545, 215)" opacity={interpolate(f, [48, 60], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' })}>
            <circle r="11" fill={INK} stroke={GOLD} strokeWidth="4" />
            <rect x="-80" y="-58" width="210" height="44" rx="10" fill={INK} />
            <text x="25" y="-28" textAnchor="middle" fill="#FFF" fontSize="20" fontWeight="900" fontFamily={FONT}>
              TIKTOK · SING
            </text>
          </g>
        </svg>
      </AbsoluteFill>
      <Caption text="Quả địa cầu 3D xoay + vòng cung dòng tiền chuẩn Bloomberg!" />
    </PaperBase>
  );
};

/* ================= #23 (0:12-0:15): MECHANICAL RISK GAUGE ================= */
const Fx23RiskGauge: React.FC<{ f: number; fps: number }> = ({ f, fps }) => {
  const sweep = spring({ frame: Math.max(0, f - 10), fps, config: { damping: 10, stiffness: 75 } });
  const baseAngle = interpolate(sweep, [0, 1], [-82, 74]);
  // Realistic tiny mechanical needle vibration once it hits the red zone!
  const jitter = f > 42 ? Math.sin(f * 2.1) * 1.8 : 0;
  const needleAngle = baseAngle + jitter;
  const isDanger = needleAngle > 35;

  return (
    <PaperBase>
      <Badge num="23" title="ĐỒNG HỒ CƠ ĐO RỦI RO KỊCH KIM ĐỎ" />
      <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center' }}>
        <div
          style={{
            width: 880,
            background: '#FFF',
            border: `4px solid ${INK}`,
            borderRadius: 36,
            padding: '48px 44px 44px 44px',
            boxShadow: '0 26px 64px rgba(24,24,27,0.16)',
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
          }}
        >
          <div style={{ fontSize: 24, fontWeight: 900, color: '#71717A', letterSpacing: 2, marginBottom: 14 }}>
            CHỈ SỐ RỦI RO KHI QUÊN NỘP THUẾ NHÀ THẦU
          </div>

          <svg viewBox="0 0 600 340" width="660" height="370">
            {/* Background Track */}
            <path d="M 60 290 A 240 240 0 0 1 540 290" fill="none" stroke="#E4E4E7" strokeWidth="44" strokeLinecap="round" />
            {/* Safe Green Arc (-90 to -30) */}
            <path d="M 60 290 A 240 240 0 0 1 180 82" fill="none" stroke="#16A34A" strokeWidth="44" strokeLinecap="round" />
            {/* Warning Gold Arc (-30 to +30) */}
            <path d="M 180 82 A 240 240 0 0 1 420 82" fill="none" stroke={GOLD} strokeWidth="44" />
            {/* Danger Terracotta Red Arc (+30 to +90) */}
            <path d="M 420 82 A 240 240 0 0 1 540 290" fill="none" stroke={ACCENT} strokeWidth="44" strokeLinecap="round" />

            {/* Crisp Mechanical Tick Marks */}
            {[-80, -60, -40, -20, 0, 20, 40, 60, 80].map((deg) => {
              const rad = ((deg - 90) * Math.PI) / 180;
              const x1 = 300 + Math.cos(rad) * 195;
              const y1 = 290 + Math.sin(rad) * 195;
              const x2 = 300 + Math.cos(rad) * 212;
              const y2 = 290 + Math.sin(rad) * 212;
              return <line key={deg} x1={x1} y1={y1} x2={x2} y2={y2} stroke={INK} strokeWidth="4" strokeLinecap="round" />;
            })}

            {/* Labels */}
            <text x="86" y="328" fill="#16A34A" fontSize="20" fontWeight="900" fontFamily={FONT}>AN TOÀN</text>
            <text x="248" y="34" fill="#B45309" fontSize="20" fontWeight="900" fontFamily={FONT}>CẢNH BÁO</text>
            <text x="444" y="328" fill={ACCENT} fontSize="20" fontWeight="900" fontFamily={FONT}>NGUY HIỂM</text>

            {/* Mechanical Needle */}
            <g transform={`translate(300, 290) rotate(${needleAngle})`}>
              <polygon points="-10,0 10,0 2,-206 -2,-206" fill={INK} />
              <circle cx="0" cy="0" r="24" fill={INK} stroke={ACCENT} strokeWidth="6" />
              <circle cx="0" cy="0" r="8" fill="#FFF" />
            </g>
          </svg>

          <div
            style={{
              marginTop: 18,
              width: '100%',
              background: isDanger ? INK : '#F4F4F5',
              color: isDanger ? '#FFF' : INK,
              borderRadius: 20,
              padding: '22px 30px',
              border: `3px solid ${isDanger ? ACCENT : '#D4D4D8'}`,
              textAlign: 'center',
            }}
          >
            <div style={{ fontSize: 30, fontWeight: 900, color: isDanger ? GOLD : INK }}>
              {isDanger ? 'BÁO ĐỘNG ĐỎ: TRUY THU + PHẠT 20%' : 'ĐANG ĐO MỨC ĐỘ RỦI RO...'}
            </div>
          </div>
        </div>
      </AbsoluteFill>
      <Caption text="Kim đồng hồ cơ đập kịch vùng đỏ — chốt mức độ rủi ro!" />
    </PaperBase>
  );
};

/* ================= #24 (0:15-0:18): MASCOT FOURTH-WALL INTERACTION ================= */
const Fx24MascotFourthWall: React.FC<{ f: number; fps: number }> = ({ f, fps }) => {
  // Phase 1 (0..14): Myth card sits in center
  // Phase 2 (14..38): Owl lunges in from RIGHT edge & physically SHOVES myth card off to the LEFT!
  const shoveP = spring({ frame: Math.max(0, f - 16), fps, config: { damping: 12, stiffness: 120 } });
  const mythX = interpolate(shoveP, [0, 1], [0, -1150]);
  const mythRot = interpolate(shoveP, [0, 1], [0, -18]);

  // Owl pops in from right edge to shove, then pulls the new Truth Card into center!
  const owlX =
    f < 42
      ? interpolate(shoveP, [0, 0.55, 1], [480, 110, 240])
      : interpolate(
          spring({ frame: Math.max(0, f - 42), fps, config: { damping: 14, stiffness: 110 } }),
          [0, 1],
          [240, 285]
        );
  const owlRot = f < 42 ? interpolate(shoveP, [0, 0.5, 1], [-18, -10, -4]) : -6;

  // Phase 3 (40..89): Truth Card glides in right beside the owl
  const truthP = spring({ frame: Math.max(0, f - 40), fps, config: { damping: 13, stiffness: 120 } });
  const truthX = interpolate(truthP, [0, 1], [1080, 0]);

  return (
    <PaperBase>
      <Badge num="24" title="CHÚ CÚ PHÁ VỠ KHUNG HÌNH — TƯƠNG TÁC THẬT" />

      {/* OLD MYTH CARD getting shoved flying off to the left */}
      <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center' }}>
        <div
          style={{
            width: 820,
            background: '#ECE8DF',
            border: '4px solid #71717A',
            borderRadius: 30,
            padding: '54px 48px',
            textAlign: 'center',
            transform: `translateX(${mythX}px) rotate(${mythRot}deg)`,
            boxShadow: '0 20px 50px rgba(0,0,0,0.12)',
          }}
        >
          <div style={{ fontSize: 24, fontWeight: 900, color: '#71717A', marginBottom: 18 }}>LẦM TƯỞNG CŨ</div>
          <div style={{ fontSize: 52, fontWeight: 900, color: '#3F3F46', lineHeight: 1.25 }}>
            “Chạy Ads Facebook không cần đóng thuế!”
          </div>
        </div>
      </AbsoluteFill>

      {/* NEW TRUTH CARD pulled cleanly into center */}
      <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center', zIndex: 20 }}>
        <div
          style={{
            width: 820,
            background: INK,
            border: `5px solid ${ACCENT}`,
            borderRadius: 30,
            padding: '54px 48px',
            textAlign: 'center',
            transform: `translateX(${truthX}px)`,
            boxShadow: '0 26px 64px rgba(204,107,73,0.28)',
          }}
        >
          <div style={{ background: ACCENT, color: '#FFF', display: 'inline-block', fontSize: 22, fontWeight: 900, padding: '8px 22px', borderRadius: 99, marginBottom: 22 }}>
            CHÚ CÚ CHỐT SỰ THẬT
          </div>
          <div style={{ fontSize: 56, fontWeight: 900, color: GOLD, lineHeight: 1.2 }}>
            VẪN PHẢI NỘP 15%!
          </div>
          <div style={{ fontSize: 28, fontWeight: 700, color: '#E4E4E7', marginTop: 14 }}>
            Thuế nhà thầu = 10% GTGT + 5% TNDN
          </div>
        </div>
      </AbsoluteFill>

      {/* LAWYER OWL physically peeking/interacting from the right edge! */}
      <div
        style={{
          position: 'absolute',
          right: 0,
          bottom: 340,
          transform: `translateX(${owlX}px) rotate(${owlRot}deg)`,
          zIndex: 35,
          filter: 'drop-shadow(-14px 16px 26px rgba(24,24,27,0.3))',
        }}
      >
        <Img src={staticFile('mascot/mascot_2_shocked_open.png')} style={{ height: 470, width: 'auto' }} />
      </div>

      <Caption text="Chú Cú lao ra đẩy bay thẻ sai — kéo thẳng sự thật vào khung!" />
    </PaperBase>
  );
};

export const SixFxDemoWave4: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  return (
    <AbsoluteFill>
      <link rel="stylesheet" href={staticFile('fonts/be-vietnam-pro.css')} />
      <Audio src={staticFile('bgm/bgm_o5_modern_lofi_89bpm_cc0.mp3')} volume={0.28} />

      {/* Synced crisp SFX */}
      <Sequence from={10} durationInFrames={45}><Audio src={staticFile('sfx/move-zoom-in.wav')} volume={0.62} /></Sequence>
      {/* Rapid match-cut paper ticks */}
      {[90, 103, 116, 129, 142, 155].map((fr) => (
        <Sequence key={fr} from={fr} durationInFrames={12}>
          <Audio src={staticFile('sfx/data-tick.wav')} volume={0.68} />
        </Sequence>
      ))}
      {/* Receipt printer mechanical clicks + tear */}
      {[186, 198, 210, 224].map((fr) => (
        <Sequence key={fr} from={fr} durationInFrames={12}>
          <Audio src={staticFile('sfx/click-button-firm.wav')} volume={0.6} />
        </Sequence>
      ))}
      <Sequence from={246} durationInFrames={25}><Audio src={staticFile('sfx/appear-burst.wav')} volume={0.7} /></Sequence>
      {/* Globe arc swoop */}
      <Sequence from={284} durationInFrames={35}><Audio src={staticFile('sfx/move-spring.wav')} volume={0.62} /></Sequence>
      {/* Gauge slam ding */}
      <Sequence from={394} durationInFrames={35}><Audio src={staticFile('sfx/sfx_ding.wav')} volume={0.72} /></Sequence>
      {/* Mascot shove & pull */}
      <Sequence from={466} durationInFrames={28}><Audio src={staticFile('sfx/appear-poof.wav')} volume={0.7} /></Sequence>
      <Sequence from={490} durationInFrames={30}><Audio src={staticFile('sfx/move-spring.wav')} volume={0.68} /></Sequence>

      {frame < 90 && <Fx19XRayScanner f={frame} />}
      {frame >= 90 && frame < 180 && <Fx20KeywordMatchCut f={frame - 90} />}
      {frame >= 180 && frame < 270 && <Fx21ReceiptPrinter f={frame - 180} fps={fps} />}
      {frame >= 270 && frame < 360 && <Fx22Globe3DArc f={frame - 270} />}
      {frame >= 360 && frame < 450 && <Fx23RiskGauge f={frame - 360} fps={fps} />}
      {frame >= 450 && <Fx24MascotFourthWall f={frame - 450} fps={fps} />}
    </AbsoluteFill>
  );
};
