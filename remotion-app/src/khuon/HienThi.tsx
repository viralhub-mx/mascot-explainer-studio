// 8 kiểu hiển thị ảnh / logo (Đợt 2, mục 2.1) + 3 khung cuối (2.5). Thẻ type "hienThi" / "khungCuoi", chọn bằng "kieu".
// Vật chính của mỗi kiểu do tacDong.vatCua() định chỗ, để cú chạm đúng vào nó.
import React from 'react';
import { Img, staticFile } from 'remotion';
import { abs, BONG, bo, cl, CS, eio, eo, INK, lerp, MAU, mid, ngang, Nghia, P, Rect, ring, SO, SUB, vua, WH } from './kit';
import { DAU_H, dich, HET_CHE, rectHT, theKhuon, vatCua, Viec } from './tacDong';

type Ctx = { sec: number; debugSlot?: string };
const DAM = 900;
const chuC = (n?: Nghia) => MAU[n || 'thuong'];

/* ------------------------------------------------------------ mảnh dùng chung */
const Anh: React.FC<{ a: any; slot: string; ctx: Ctx; t: number; st: CS; tu?: number; den?: number }> = ({ a, slot, ctx, t, st, tu = 1.03, den = 1.1 }) => (
  <div style={{ overflow: 'hidden', background: '#EFE6D6', ...st }}>
    {ctx.debugSlot === slot ? (
      <div style={{ width: '100%', height: '100%', background: '#FF00FF' }} />
    ) : (
      <Img src={staticFile(a.src)} style={{ width: '100%', height: '100%', objectFit: 'cover', objectPosition: a.pos || '50% 50%', transform: `scale(${lerp(tu, den, P(ctx.sec, t, 5)).toFixed(4)})` }} />
    )}
  </div>
);
export const Nhan: React.FC<{ text: string; nghia?: Nghia; co?: number; st?: CS }> = ({ text, nghia, co = 34, st }) => {
  const m = chuC(nghia);
  const tr = !nghia || nghia === 'thuong';
  return <div style={{ display: 'inline-block', background: tr ? WH : m.c, color: tr ? INK : m.chu, border: `3px solid ${tr ? '#D8CDBB' : m.c}`, borderRadius: 999, padding: '6px 22px 8px', fontSize: co, fontWeight: DAM, lineHeight: 1.15, whiteSpace: 'nowrap', ...st }}>{text}</div>;
};
const Logo: React.FC<{ src: string; w: number; h: number }> = ({ src, w, h }) => <Img src={staticFile(src)} style={{ width: w, height: h, objectFit: 'contain' }} />;
const len = (s: number, t: number, dy = 26): CS => {
  const k = bo(P(s, t, 0.42));
  return s < t ? { opacity: 0 } : { opacity: cl((s - t) / 0.1), transform: `translateY(${((1 - k) * dy).toFixed(1)}px) scale(${(0.9 + 0.1 * k).toFixed(4)})` };
};
const Tich: React.FC<{ s: number; t: number; co?: number; m?: string }> = ({ s, t, co = 58, m = MAU.da_kiem.c }) => (
  <svg width={co} height={co} viewBox="0 0 60 60" style={{ flexShrink: 0, ...len(s, t, 0) }}>
    <circle cx="30" cy="30" r="28" fill={m} />
    <path d="M17 31 L27 41 L44 21" fill="none" stroke="#FFF" strokeWidth="7" strokeLinecap="round" strokeLinejoin="round" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - eo(P(s, t + 0.08, 0.3))} />
  </svg>
);
const Xu: React.FC<{ co: number; ky?: string }> = ({ co, ky = '$' }) => (
  <div style={{ width: co, height: co, borderRadius: co, background: 'radial-gradient(circle at 35% 30%, #FCE3A2, #E3AC45 62%, #B97E1C)', border: `${co * 0.05}px solid #A66F14`, boxSizing: 'border-box', boxShadow: BONG, ...mid, fontSize: co * 0.52, fontWeight: DAM, color: '#7A5410' }}>{ky}</div>
);
/** con dấu nổ ra đúng lúc cú chạm */
const Dau: React.FC<{ text: string; s: number; t: number; nghia?: Nghia; st: CS }> = ({ text, s, t, nghia, st }) => {
  if (s < t) return null;
  const k = P(s, t, 0.16);
  return <div style={{ position: 'absolute', background: WH, color: chuC(nghia || 'da_kiem').c, border: `6px solid ${chuC(nghia || 'da_kiem').c}`, borderRadius: 16, padding: '4px 20px 8px', fontSize: 42, fontWeight: DAM, whiteSpace: 'nowrap', transform: `rotate(-6deg) scale(${lerp(1.7, 1, eo(k)).toFixed(3)})`, opacity: cl(k * 3), boxShadow: BONG, ...st }}>{text}</div>;
};

/* ------------------------------------------------------------ tờ che: hất bay hoặc xé đôi */
const RANG = [0, 9, -7, 11, -4, 8, -10, 6, -8, 10, 0];
const TeChe: React.FC<{ viec: Viec; s: number; t: number; r: Rect; goc: [number, number]; chu: string; cat: number }> = ({ viec, s, t, r, goc, chu, cat }) => {
  if (s > t + HET_CHE) return null;
  const d = dich(viec, s, t, 0);
  const mep = RANG.map((v, i) => [cat + v * 1.6, (i / (RANG.length - 1)) * r.h] as const);
  const trai = `polygon(0px 0px, ${mep.map((p) => `${p[0]}px ${p[1].toFixed(1)}px`).join(', ')}, 0px ${r.h}px)`;
  const phai = `polygon(${r.w}px 0px, ${mep.map((p) => `${p[0]}px ${p[1].toFixed(1)}px`).join(', ')}, ${r.w}px ${r.h}px)`;
  const giay = (
    <div style={{ width: r.w, height: r.h, background: 'repeating-linear-gradient(92deg, rgba(120,80,35,0.07) 0 3px, transparent 3px 9px), linear-gradient(165deg, #DDBB8C, #C99F68)', ...mid, padding: '0 40px', boxSizing: 'border-box' }}>
      <div style={{ fontSize: Math.min(96, Math.floor(r.h / 2.7), Math.max(44, ...[Math.floor((r.w - 80) / Math.max(...chu.split(/\n|\s(?=\S+$)/).map((q) => ngang(q))))])), fontWeight: DAM, color: '#4A2E10', textAlign: 'center', lineHeight: 1.12 }}>{chu}</div>
    </div>
  );
  const goc0 = `${goc[0] - r.x}px ${goc[1] - r.y}px`;
  const bay = `translate(${d.dx.toFixed(2)}px, ${d.dy.toFixed(2)}px) rotate(${d.rot.toFixed(3)}deg)`;
  if (viec === 'hat') return <div style={{ ...abs(r), transform: bay, transformOrigin: goc0, zIndex: 5, boxShadow: BONG, borderRadius: 18, overflow: 'hidden' }}>{giay}</div>;
  const f = Math.max(0, s - t - 0.05);
  return (
    <>
      <div style={{ ...abs(r), clipPath: phai, zIndex: 5, transform: `translate(${(1300 * f * f).toFixed(1)}px, ${(900 * f * f).toFixed(1)}px) rotate(${(26 * f).toFixed(2)}deg)`, transformOrigin: '100% 100%' }}>{giay}</div>
      <div style={{ ...abs(r), clipPath: trai, zIndex: 6, transform: bay, transformOrigin: goc0 }}>{giay}</div>
    </>
  );
};

/** bọc vật chính: dịch theo tay cú, đổi sang màu có nghĩa khi được chạm, tờ che nếu việc là hất / xé */
type VP = { c: any; beat: any; R: Rect; ctx: Ctx; ve: (dc: boolean, r: Rect) => React.ReactNode };
const VatChinh: React.FC<VP> = ({ c, beat, R, ctx, ve }) => {
  const v = vatCua(c, R);
  const L = beat.cuLam as { viec: Viec; t: number } | undefined;
  const s = ctx.sec;
  const che = L && (L.viec === 'hat' || L.viec === 'xe');
  const d = L && !che ? dich(L.viec, s, L.t, v.quang) : { dx: 0, dy: 0, rot: 0 };
  const dc = !L || s >= L.t;
  const nay = L ? Math.max(0, ring(s - L.t, 0.16, 16)) * 0.025 : 0;
  return (
    <>
      <div style={{ ...abs(v.r), transform: `translate(${d.dx.toFixed(2)}px, ${d.dy.toFixed(2)}px) rotate(${d.rot.toFixed(3)}deg)`, transformOrigin: `${v.goc[0] - v.r.x}px ${v.goc[1] - v.r.y}px`, zIndex: 4 }}>
        <div style={{ width: '100%', height: '100%', transform: L && che ? `scale(${(1 + nay).toFixed(4)})` : undefined }}>{ve(dc, v.r)}</div>
      </div>
      {che && <TeChe viec={L!.viec} s={s} t={L!.t} r={v.r} goc={v.goc} chu={c.che || ''} cat={v.cham[0] - v.r.x + 26} />}
    </>
  );
};

const Khung: React.FC<{ R: Rect; nghia?: Nghia; st?: CS; children: React.ReactNode }> = ({ R, nghia, st, children }) => (
  <div style={{ ...abs(R), borderRadius: 30, overflow: 'hidden', boxShadow: BONG, background: `linear-gradient(170deg, #FFFCF6, ${chuC(nghia).nen})`, ...st }}>
    {children}
    <div style={{ position: 'absolute', inset: 0, borderRadius: 30, border: `6px solid ${chuC(nghia).c}`, boxSizing: 'border-box', pointerEvents: 'none', zIndex: 7 }} />
  </div>
);
/** bảng chữ đặc nền (không để chữ trần trên ảnh) */
const Bang: React.FC<{ c: any; r: Rect; dc: boolean; to?: number }> = ({ c, r, dc, to = 62 }) => {
  const m = dc ? chuC(c.nghia) : MAU.thuong;
  const tr = !dc || !c.nghia || c.nghia === 'thuong';
  const dong = String(c.chu || '').split('\n');
  return (
    <div style={{ width: r.w, height: r.h, background: tr ? WH : m.c, borderRadius: 24, border: `5px solid ${tr ? '#D8CDBB' : m.c}`, boxSizing: 'border-box', boxShadow: BONG, display: 'flex', flexDirection: 'column', justifyContent: 'center', padding: '8px 28px' }}>
      {dong.map((x, i) => (
        <div key={i} style={{ fontSize: Math.min(...dong.map((q) => vua(to, q, r.w - 66))), fontWeight: DAM, color: tr ? INK : m.chu, lineHeight: 1.16, whiteSpace: 'nowrap' }}>{x}</div>
      ))}
      {c.phu && <div style={{ fontSize: vua(38, c.phu, r.w - 66, 32), fontWeight: 800, color: tr ? SUB : m.chu, lineHeight: 1.2, marginTop: 4, whiteSpace: 'nowrap' }}>{c.phu}</div>}
    </div>
  );
};

/* ------------------------------------------------------------ các kiểu */
type KP = { c: any; beat: any; R: Rect; ctx: Ctx };
const vaoThe = (kieu: string, s: number, t: number): CS => {
  const d = s - t;
  if (d >= 0.45) return {};
  const k = eo(P(s, t, 0.4));
  const b = bo(P(s, t, 0.42));
  switch (kieu) {
    case 'go_bua': // cắt thẳng: đế gỗ phải đứng yên lúc búa xuống
      return {};
    case 'anh_tran':
      return { transform: `translateX(${((1 - k) * 150).toFixed(1)}px)` };
    case 'anh_so':
      return { transform: `translateY(${((1 - k) * -90).toFixed(1)}px)` };
    case 'khung_may':
      return { transform: `perspective(1400px) rotateX(${((1 - b) * 24).toFixed(2)}deg) translateY(${((1 - b) * 60).toFixed(1)}px)` };
    case 'logo_vat':
      return { transform: `scale(${(0.93 + 0.07 * b).toFixed(4)})` };
    case 'dong_tien':
      return { transform: `translateX(${((1 - k) * -150).toFixed(1)}px)` };
    case 'lo_ra':
      return { transform: `translateY(${((1 - b) * 80).toFixed(1)}px) rotate(${((1 - b) * 2.5).toFixed(2)}deg)` };
    case 'anh_nen_cu':
      return { transform: `scale(${(1.06 - 0.06 * k).toFixed(4)})` };
    default:
      return { transform: `translateY(${((1 - b) * 50).toFixed(1)}px)` };
  }
};

const AnhTran: React.FC<KP> = (p) => (
  <Khung R={{ ...p.R, x: 0, y: 0 }} nghia={p.c.nghia}>
    <Anh a={p.c.image} slot={p.c.key} ctx={p.ctx} t={p.c.t} st={{ position: 'absolute', inset: 0 }} />
    <VatChinh {...p} ve={(dc, r) => <Bang c={p.c} r={r} dc={dc} />} />
    {p.c.tem && <Dau text={p.c.tem} s={p.ctx.sec} t={p.c.temT} nghia={p.c.temNghia || p.c.nghia} st={{ left: 60, top: 226, zIndex: 6 }} />}
  </Khung>
);

const AnhNenCu: React.FC<KP> = (p) => (
  <Khung R={{ ...p.R, x: 0, y: 0 }} nghia={p.c.nghia}>
    <Anh a={p.c.image} slot={p.c.key} ctx={p.ctx} t={p.c.t} st={{ position: 'absolute', inset: 0 }} tu={1.14} den={1.02} />
    <VatChinh {...p} ve={(dc, r) => <Bang c={p.c} r={r} dc={dc} to={84} />} />
    {p.c.tem && <Dau text={p.c.tem} s={p.ctx.sec} t={p.c.temT} nghia={p.c.temNghia || p.c.nghia} st={{ left: 60, top: 306, zIndex: 6 }} />}
  </Khung>
);

const AnhSo: React.FC<KP> = (p) => {
  const { c, R, ctx } = p;
  const s = ctx.sec;
  const tS = c.soT ?? c.t;
  return (
    <Khung R={{ ...R, x: 0, y: 0 }} nghia={c.nghia}>
      <Anh a={c.image} slot={c.key} ctx={ctx} t={c.t} st={{ position: 'absolute', left: 480, top: 0, right: 0, bottom: 0 }} />
      <VatChinh
        {...p}
        ve={(dc, r) => {
          const m = dc ? chuC(c.nghia) : MAU.thuong;
          return (
            <div style={{ width: r.w, height: r.h, borderRadius: 26, background: WH, border: `5px solid ${m.c}`, boxSizing: 'border-box', boxShadow: BONG, display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 16, padding: '0 28px' }}>
              {c.nhan && (
                // chưa tới số thì nhãn to nằm giữa ô (ô không trống); tới số thì nhãn thu nhỏ nhường chỗ
                <div style={{ transform: `translateY(${lerp(90, 0, eo(P(s, tS - 0.12, 0.2))).toFixed(1)}px) scale(${lerp(1.16, 1, eo(P(s, tS - 0.12, 0.2))).toFixed(3)})`, transformOrigin: '0% 50%' }}><Nhan text={c.nhan} nghia={c.nhanNghia || c.nghia} co={vua(38, c.nhan, r.w - 110, 32)} /></div>
              )}
              <div style={{ ...len(s, tS, 40), fontSize: vua(170, c.so, (r.w - 66) * 0.98, 60), fontWeight: DAM, color: dc ? m.dam : INK, lineHeight: 1, letterSpacing: -3, whiteSpace: 'nowrap' }}>{c.so}</div>
              {c.donVi && <div style={{ ...len(s, tS + 0.08, 20), fontSize: vua(60, c.donVi, r.w - 66, 36), fontWeight: DAM, color: INK, lineHeight: 1 }}>{c.donVi}</div>}
              {c.phu && <div style={{ ...len(s, c.phuT ?? tS + 0.3, 20), fontSize: vua(42, c.phu, r.w - 66, 32), fontWeight: 800, color: SUB, lineHeight: 1.2 }}>{c.phu}</div>}
            </div>
          );
        }}
      />
    </Khung>
  );
};

const ChongAnh: React.FC<KP> = (p) => {
  const { c, R, ctx } = p;
  const s = ctx.sec;
  const v = vatCua(c, R).r;
  const X = [14, v.x, 626];
  const Q = [-3, 1.5, 3.5];
  const the = (it: any, i: number, st?: CS, dc = true) => {
    const m = dc ? chuC(it.nghia || c.nghia) : MAU.thuong;
    const nay = 1 + 0.04 * Math.sin(Math.PI * P(s, it.sangT, 0.35));
    return (
      <div style={{ width: v.w, height: v.h, transform: `scale(${nay.toFixed(4)})`, background: dc && m !== MAU.thuong ? m.nen : WH, borderRadius: 20, padding: 14, boxSizing: 'border-box', boxShadow: BONG, border: `6px solid ${m.c}`, display: 'flex', flexDirection: 'column', gap: 10, ...st }}>
        <Anh a={it.image} slot={`${c.key}.${i}`} ctx={ctx} t={it.t} st={{ flex: 1, minHeight: 0, borderRadius: 12 }} />
        <div style={{ fontSize: vua(44, it.nhan, v.w - 50, 34), fontWeight: DAM, color: dc && m !== MAU.thuong ? m.dam : INK, textAlign: 'center', lineHeight: 1.2, whiteSpace: 'nowrap' }}>{it.nhan}</div>
      </div>
    );
  };
  const roi = (t: number, i: number): CS => {
    if (s < t) return { opacity: 0 };
    const k = eo(P(s, t, 0.3));
    const q = ring(s - t - 0.22, 0.1, 22);
    return { opacity: 1, transform: `translateY(${((1 - k) * -260).toFixed(1)}px) rotate(${(Q[i] + (1 - k) * 12 + q * 1.2).toFixed(2)}deg)` };
  };
  return (
    <div style={{ position: 'absolute', inset: 0 }}>
      {c.items.map((it: any, i: number) => {
        const y = v.y + (i === 1 ? 0 : 24);
        if (i !== 1) return <div key={i} style={{ position: 'absolute', left: X[i], top: y, zIndex: i === 2 ? 5 : 3, ...roi(it.t, i) }}>{the(it, i, undefined, s >= it.sangT)}</div>;
        return (
          <div key={i} style={{ position: 'absolute', inset: 0, zIndex: 4, ...roi(it.t, 1), transformOrigin: `${v.x + v.w / 2}px ${v.y + v.h}px`, ...(s > it.t + 0.8 ? { transform: 'none' } : {}) }}>
            <VatChinh {...p} ve={(dc) => the(it, 1, undefined, dc && s >= it.sangT)} />
          </div>
        );
      })}
    </div>
  );
};

const KhungMay: React.FC<KP> = (p) => {
  const { c, R, ctx } = p;
  const s = ctx.sec;
  const m = chuC(c.nghia);
  const nho = !!c.image;
  const rong = nho ? 560 : R.w - 88;
  const nR = (c.items || []).length;
  const top = 104;
  const cao = Math.min(150, (R.h - top - 160) / Math.max(1, nR));
  return (
    <div style={{ position: 'absolute', inset: 0, borderRadius: 34, background: '#26262B', padding: 12, boxSizing: 'border-box', boxShadow: BONG }}>
      <div style={{ position: 'relative', width: '100%', height: '100%', borderRadius: 24, overflow: 'hidden', background: WH }}>
        <div style={{ height: 80, background: m.nen, borderBottom: `4px solid ${m.vua}`, display: 'flex', alignItems: 'center', gap: 14, padding: '0 28px' }}>
          {['#CC6B49', '#E3AC45', '#5F7F48'].map((q) => <div key={q} style={{ width: 20, height: 20, borderRadius: 20, background: q }} />)}
          {c.logo && <div style={{ marginLeft: 12 }}><Logo src={c.logo} w={150} h={54} /></div>}
          {c.tieuDe && <div style={{ fontSize: vua(40, c.tieuDe, 520, 34), fontWeight: DAM, color: INK, marginLeft: 10, whiteSpace: 'nowrap' }}>{c.tieuDe}</div>}
        </div>
      </div>
      {nho && <Anh a={c.image} slot={c.key} ctx={ctx} t={c.t} st={{ position: 'absolute', left: 636, right: 12, top: 96, bottom: 12, borderRadius: '0 0 24px 0' }} />}
      {(c.items || []).map((it: any, i: number) => (
        <div key={i} style={{ position: 'absolute', left: 44, top: top + 8 + i * cao, width: rong, height: cao - 14, display: 'flex', alignItems: 'center', gap: 18, background: chuC(it.nghia || c.nghia).nen, border: `3px solid ${chuC(it.nghia || c.nghia).vua}`, borderRadius: 18, padding: '0 20px', boxSizing: 'border-box', ...len(s, it.t), ...(s < (it.sangT ?? it.t) ? { background: '#F4EFE6', borderColor: '#D8CDBB' } : {}) }}>
          {s < (it.sangT ?? it.t) ? <div style={{ width: 54, height: 54, borderRadius: 54, border: '5px solid #B9AE9C', boxSizing: 'border-box', flexShrink: 0 }} /> : it.nghia === 'canh_bao' ? <div style={{ ...mid, width: 54, height: 54, borderRadius: 54, background: MAU.canh_bao.c, color: '#FFF', fontSize: 40, fontWeight: DAM, flexShrink: 0 }}>!</div> : <Tich s={s} t={(it.sangT ?? it.t) + 0.05} co={54} m={chuC(it.nghia || 'da_kiem').c} />}
          <div style={{ fontSize: vua(46, it.text, rong - 130, 34), fontWeight: DAM, color: INK, whiteSpace: 'nowrap' }}>{it.text}</div>
        </div>
      ))}
      <VatChinh
        {...p}
        ve={(dc, r) => (
          <div style={{ width: r.w, height: r.h, borderRadius: 24, background: dc ? m.c : WH, border: `5px solid ${m.c}`, color: dc ? m.chu : m.dam, boxSizing: 'border-box', ...mid, fontSize: vua(50, c.nut || '', r.w - 90, 36), fontWeight: DAM, boxShadow: dc ? 'none' : '0 8px 0 rgba(60,40,20,0.18)', whiteSpace: 'nowrap' }}>{dc && c.nutXong ? c.nutXong : c.nut}</div>
        )}
      />
    </div>
  );
};

const LogoVat: React.FC<KP> = (p) => {
  const { c, R, ctx } = p;
  const v = vatCua(c, R);
  const lac = 3.2 * ring(ctx.sec - c.t, 0.42, 7);
  return (
    <Khung R={{ ...R, x: 0, y: 0 }} nghia={c.nghia}>
      <Anh a={c.image} slot={c.key} ctx={ctx} t={c.t} st={{ position: 'absolute', inset: 0 }} />
      <div style={{ position: 'absolute', inset: 0, zIndex: 4, transform: `rotate(${lac.toFixed(3)}deg)`, transformOrigin: `${v.goc[0]}px 0px` }}>
        <VatChinh
          {...p}
          ve={(dc, r) => (
            <>
              {[70, r.w - 78].map((x) => <div key={x} style={{ position: 'absolute', left: x, top: -r.y - 20, width: 8, height: r.y + 26, background: '#7A5A36' }} />)}
              <div style={{ width: r.w, height: r.h, borderRadius: 26, background: WH, border: `8px solid ${dc ? chuC(c.nghia).c : '#8A6A44'}`, boxSizing: 'border-box', boxShadow: '0 18px 36px rgba(40,25,10,0.34)', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 16 }}>
                <Logo src={c.logo} w={r.w - 130} h={r.h - (c.nhan ? 170 : 90)} />
                {c.nhan && <Nhan text={c.nhan} nghia={dc ? c.nghia : undefined} co={vua(42, c.nhan, r.w - 120, 34)} />}
              </div>
            </>
          )}
        />
      </div>
      {(c.items || []).map((it: any, i: number) => <Nhan key={i} text={it.text} nghia={it.nghia || 'thuong'} co={40} st={{ position: 'absolute', left: 60, top: v.r.y + v.r.h + 30 + i * 78, zIndex: 5, boxShadow: BONG, ...len(ctx.sec, it.t) }} />)}
    </Khung>
  );
};

const O: React.FC<{ n: any; slot: string; ctx: Ctx; t: number; x: number; sang: boolean; nghia?: Nghia }> = ({ n, slot, ctx, t, x, sang, nghia }) => (
  <div style={{ position: 'absolute', left: x, top: 40, width: 330, height: 400 }}>
    <div style={{ width: 330, height: 300, borderRadius: 26, background: WH, border: `6px solid ${sang ? chuC(nghia).c : '#D8CDBB'}`, boxSizing: 'border-box', overflow: 'hidden', boxShadow: BONG, ...mid }}>
      {n.image ? <Anh a={n.image} slot={slot} ctx={ctx} t={t} st={{ width: '100%', height: '100%' }} /> : <Logo src={n.logo} w={240} h={180} />}
    </div>
    <div style={{ textAlign: 'center', marginTop: 12, fontSize: vua(42, n.nhan, 330, 34), fontWeight: DAM, color: INK, whiteSpace: 'nowrap' }}>{n.nhan}</div>
  </div>
);
const DongTien: React.FC<KP> = (p) => {
  const { c, R, ctx } = p;
  const s = ctx.sec;
  const L = beatT(p.beat, c);
  const tD = c.den.soT ?? L + 0.42;
  const duoi = Math.max(456, R.h - 146);
  return (
    <Khung R={{ ...R, x: 0, y: 0 }} nghia={c.nghia}>
      <O n={c.tu} slot={`${c.key}.tu`} ctx={ctx} t={c.t} x={34} sang nghia={c.nghia} />
      <O n={c.den} slot={`${c.key}.den`} ctx={ctx} t={c.t} x={R.w - 364} sang={s >= tD} nghia={c.den.nghia || c.nghia} />
      <svg width={R.w} height={320} style={{ position: 'absolute', left: 0, top: 0, zIndex: 2 }}>
        <path d={`M370 238 H ${R.w - 372}`} stroke={chuC(c.nghia).c} strokeWidth="10" strokeDasharray="4 22" strokeLinecap="round" strokeDashoffset={-s * 60} />
      </svg>
      <VatChinh {...p} ve={(_, r) => <Xu co={r.w} ky={c.ky} />} />
      {c.tu.so && <div style={{ position: 'absolute', left: 34, top: duoi, width: 330, textAlign: 'center', fontSize: vua(84, c.tu.so, 330, 50), fontWeight: DAM, color: INK, lineHeight: 1.1, whiteSpace: 'nowrap', ...len(s, c.tu.soT ?? c.t) }}>{c.tu.so}</div>}
      {c.den.so && <div style={{ position: 'absolute', left: R.w - 364, top: duoi, width: 330, textAlign: 'center', fontSize: vua(84, c.den.so, 330, 50), fontWeight: DAM, color: chuC(c.den.nghia || c.nghia).dam, lineHeight: 1.1, whiteSpace: 'nowrap', ...len(s, tD) }}>{c.den.so}</div>}
      {c.mat && <div style={{ position: 'absolute', left: 372, right: 372, top: 356, ...mid, zIndex: 3, ...len(s, c.matT, -60) }}><Nhan text={c.mat} nghia="canh_bao" co={vua(44, c.mat, 210, 32)} /></div>}
    </Khung>
  );
};
const beatT = (beat: any, c: any) => beat.cuLam?.t ?? c.t + 0.6;

const LoRa: React.FC<KP> = (p) => {
  const { c, R, ctx } = p;
  const s = ctx.sec;
  const t = p.beat.cuLam?.t ?? c.loT ?? c.t;
  return (
    <Khung R={{ ...R, x: 0, y: 0 }} nghia={c.nghia}>
      <VatChinh
        {...p}
        ve={(_, r) => (
          <div style={{ position: 'relative', width: r.w, height: r.h }}>
            <Anh a={c.image} slot={c.key} ctx={ctx} t={c.t} st={{ position: 'absolute', inset: 0 }} />
            <div style={{ position: 'absolute', left: 34, top: 34, ...(s > t + 0.1 ? len(s, t + 0.1, 30) : { opacity: ctx.debugSlot ? 0 : 0 }) }}>
              <Bang c={c} r={{ x: 0, y: 0, w: 600, h: c.phu ? 210 : 160 }} dc to={80} />
            </div>
          </div>
        )}
      />
    </Khung>
  );
};

/* ------------------------------------------------------------ 3 khung cuối */
const BinhLuan: React.FC<KP> = (p) => {
  const { c, R, ctx } = p;
  const s = ctx.sec;
  const t = p.beat.cuLam?.viec ? p.beat.cuLam.t : c.guiT;
  const n = Math.floor(cl((s - c.goT) / Math.max(0.3, t - 0.5 - c.goT)) * c.cauHoi.length);
  const gui = s >= t;
  return (
    <Khung R={{ ...R, x: 0, y: 0 }} nghia="thong_tin">
      <div style={{ position: 'absolute', left: 0, right: 0, top: 0, height: 108, background: MAU.thong_tin.c, display: 'flex', alignItems: 'center', padding: '0 34px', fontSize: vua(52, c.tieuDe, 900), fontWeight: DAM, color: '#FFF' }}>{c.tieuDe}</div>
      <div style={{ position: 'absolute', left: 34, top: 138, width: 606, height: 204, borderRadius: 24, background: WH, border: `5px solid ${gui ? MAU.da_kiem.c : MAU.thong_tin.c}`, boxSizing: 'border-box', padding: '0 26px', display: 'flex', alignItems: 'center', fontSize: vua(64, c.cauHoi, 1040, 44), fontWeight: 800, color: INK, lineHeight: 1.2 }}>
        <span>{c.cauHoi.slice(0, gui ? undefined : n)}{!gui && s % 0.8 < 0.45 ? <span style={{ color: MAU.canh_bao.c }}>|</span> : null}</span>
      </div>
      <VatChinh {...p} ve={(dc, r) => <div style={{ width: r.w, height: r.h, borderRadius: 22, background: dc && gui ? MAU.da_kiem.c : MAU.canh_bao.c, color: '#FFF', ...mid, fontSize: 52, fontWeight: DAM }}>{gui ? 'ĐÃ GỬI' : 'GỬI'}</div>} />
      <Anh a={c.image} slot={c.key} ctx={ctx} t={c.t} st={{ position: 'absolute', left: 668, right: 0, top: 108, bottom: 0 }} />
      <div style={{ position: 'absolute', left: 34, bottom: 34, width: 606, ...len(s, c.moiT) }}><Nhan text={c.moi} nghia="da_kiem" co={vua(60, c.moi, 540, 34)} /></div>
    </Khung>
  );
};
const TheNhom: React.FC<KP> = (p) => {
  const { c, R, ctx } = p;
  const s = ctx.sec;
  const caoAnh = Math.max(200, R.h - 360);
  return (
    <Khung R={{ ...R, x: 0, y: 0 }} nghia="da_kiem">
      <Anh a={c.image} slot={c.key} ctx={ctx} t={c.t} st={{ position: 'absolute', left: 0, right: 0, top: 0, height: caoAnh }} />
      <div style={{ position: 'absolute', left: 44, top: caoAnh + 22, fontSize: vua(66, c.tieuDe, 880), fontWeight: DAM, color: INK, whiteSpace: 'nowrap' }}>{c.tieuDe}</div>
      <div style={{ position: 'absolute', left: 44, top: caoAnh + 112, fontSize: vua(42, c.phu, 880, 34), fontWeight: 800, color: SUB, whiteSpace: 'nowrap', ...len(s, c.phuT ?? c.t + 0.4) }}>{c.phu}</div>
      <VatChinh
        {...p}
        ve={(dc, r) => <div style={{ width: r.w, height: r.h, borderRadius: 26, background: dc ? MAU.da_kiem.c : MAU.canh_bao.c, color: '#FFF', ...mid, gap: 16, fontSize: vua(52, dc ? c.nutXong : c.nut, r.w - 130, 38), fontWeight: DAM, boxShadow: dc ? 'none' : '0 9px 0 rgba(90,40,20,0.35)', whiteSpace: 'nowrap' }}>{dc ? c.nutXong : c.nut}</div>}
      />
    </Khung>
  );
};
/* gõ búa kết phiên: cảnh bục gỗ không chữ, một nhát xuống đế; tới chữ mời thì cả bục trượt đi, lộ ảnh và lời mời.
   Búa không làm hiện chữ / thẻ / nhãn nào (Sếp chốt 22/12/2026). */
const GO = { sang: '#D9A066', vua: '#B57A45', dam: '#8A5428', vien: '#5A3417' };
const BucGo: React.FC<{ x: number; y: number; w: number; h: number; d: number }> = ({ x, y, w, h, d }) => {
  const lun = d >= 0 ? 5 * ring(d, 0.08, 34) : 0; // đế lún rồi nảy
  const san = h - 150;
  const vien = `5px solid ${GO.vien}`;
  return (
    <>
      <div style={{ position: 'absolute', inset: 0, background: 'linear-gradient(#F6E9D2, #EBD6B4)' }} />
      {[0, 1, 2, 3].map((i) => (
        <div key={i} style={{ position: 'absolute', left: 36 + (i * (w - 48)) / 4, top: 44, width: (w - 48) / 4 - 24, height: san - 88, borderRadius: 14, border: '5px solid #D9BE94', boxShadow: 'inset 0 0 0 10px #F3E3C8, inset 0 0 0 13px #E2CAA3', boxSizing: 'border-box' }} />
      ))}
      <div style={{ position: 'absolute', left: 0, right: 0, top: san, bottom: 0, background: `linear-gradient(${GO.sang}, ${GO.vua})`, borderTop: vien }} />
      {/* bục */}
      <div style={{ position: 'absolute', left: x - 150, top: y + 104, width: 300, bottom: 34, background: `linear-gradient(90deg, ${GO.dam}, ${GO.vua} 30%, ${GO.vua} 70%, ${GO.dam})`, border: vien, borderRadius: '0 0 12px 12px', boxSizing: 'border-box', boxShadow: '0 16px 20px rgba(60,35,10,0.3)' }}>
        <div style={{ position: 'absolute', left: 36, right: 36, top: 44, bottom: 34, border: `5px solid ${GO.dam}`, borderRadius: 12 }} />
      </div>
      <div style={{ position: 'absolute', left: x - 182, top: y + 68, width: 364, height: 44, background: GO.sang, border: vien, borderRadius: 14, boxSizing: 'border-box' }} />
      {/* đế gõ */}
      <div style={{ position: 'absolute', left: x - 112, top: y + 44 + lun * 0.4, width: 224, height: 32, background: GO.dam, border: vien, borderRadius: 14, boxSizing: 'border-box' }} />
      <div style={{ position: 'absolute', left: x - 88, top: y + lun, width: 176, height: 52, background: `linear-gradient(${GO.vua}, ${GO.dam})`, border: vien, borderRadius: '16px 16px 8px 8px', boxSizing: 'border-box' }}>
        <div style={{ position: 'absolute', left: 0, right: 0, bottom: 8, height: 8, background: '#E3AC45' }} />
      </div>
      {/* lực: vệt toé quanh chỗ chạm */}
      {d >= 0 && d < 0.26 && [-68, -40, 40, 68].map((g) => {
        const k = eo(d / 0.26);
        return <div key={g} style={{ position: 'absolute', left: x - 6, top: y - 34, width: 12, height: 34 + 26 * (1 - k), borderRadius: 6, background: GO.dam, opacity: 1 - k, transformOrigin: '50% 100%', transform: `rotate(${g * 1.25}deg) translateY(${-100 - 70 * k}px)` }} />;
      })}
    </>
  );
};
const GoBua: React.FC<KP> = (p) => {
  const { c, R, ctx } = p;
  const s = ctx.sec;
  const moi = eio(P(s, c.moiT, 0.36));
  const [hx, hy] = diemBua(p.beat);
  const d = s - c.buaT;
  const rung = d >= 0 ? 9 * ring(d, 0.09, 40) : 0;
  return (
    <Khung R={{ ...R, x: 0, y: 0 }} nghia="da_kiem" st={{ transform: `translateY(${rung.toFixed(2)}px)` }}>
      {(moi > 0 || ctx.debugSlot) && <Anh a={c.image} slot={c.key} ctx={ctx} t={c.moiT} st={{ position: 'absolute', inset: 0 }} />}
      {moi < 1 && !ctx.debugSlot && (
        <div style={{ position: 'absolute', inset: 0, transform: `translateY(${(moi * (R.h + 20)).toFixed(1)}px)` }}><BucGo x={hx - R.x} y={hy - R.y} w={R.w} h={R.h} d={d} /></div>
      )}
      {moi > 0 && (
        <div style={{ position: 'absolute', left: 34, right: 34, top: 40, zIndex: 5, transform: `translateY(${((1 - moi) * -340).toFixed(1)}px)`, background: MAU.da_kiem.c, color: '#FFF', borderRadius: 26, padding: '18px 34px 24px', boxShadow: BONG }}>
          {String(c.moi).split('\n').map((x: string, i: number, ds: string[]) => (
            <div key={i} style={{ fontSize: Math.min(...ds.map((q) => vua(124, q, 840, 50))), fontWeight: DAM, lineHeight: 1.12, whiteSpace: 'nowrap' }}>{x}</div>
          ))}
          {c.phu && <div style={{ fontSize: vua(46, c.phu, 850, 36), fontWeight: 800, lineHeight: 1.25, whiteSpace: 'nowrap' }}>{c.phu}</div>}
        </div>
      )}
    </Khung>
  );
};
/* hình học gõ búa: chân đứng ở mép dưới thẻ, mặt búa (pose gavel) chạm mặt đế */
export const BUA = { H: 520, th: 22 };
export const dauBua = (deg: number, ar: number) => {
  const r = (-deg * Math.PI) / 180;
  const hx = (0.06 - 0.5) * ar * BUA.H;
  const hy = -0.62 * BUA.H;
  return { x: hx * Math.cos(r) - hy * Math.sin(r), y: hx * Math.sin(r) + hy * Math.cos(r) };
};
export const AR_BUA = 0.848;
export const choBua = (beat: any) => {
  const R = rectHT(beat);
  return { cx: 800, chan: R.y + Math.min(R.h, 613) - 8 };
};
export const diemBua = (beat: any): [number, number] => {
  const g = choBua(beat);
  const d = dauBua(BUA.th, AR_BUA);
  return [g.cx + d.x, g.chan + d.y];
};

/* ------------------------------------------------------------ thanh mục gọn + cổng vào */
const DauMuc: React.FC<{ c: any; w: number }> = ({ c, w }) => {
  const rP = c.pill ? ngang(c.pill) * 33 + 50 : 0;
  const rT = w - 60 - (c.num ? 118 : 0) - (rP ? rP + 24 : 0);
  return (
    <div style={{ width: w, height: DAU_H, boxSizing: 'border-box', borderRadius: 26, background: WH, boxShadow: BONG, display: 'flex', alignItems: 'center', gap: 22, padding: '0 28px' }}>
      {c.num && <div style={{ fontSize: 78, fontWeight: DAM, color: SO.mau.so_muc, lineHeight: 1, letterSpacing: -3 }}>{c.num}</div>}
      <div style={{ flex: 1, fontSize: vua(54, c.title, rT, 36), fontWeight: DAM, color: INK, whiteSpace: 'nowrap' }}>{c.title}</div>
      {c.pill && <Nhan text={c.pill} nghia={c.pillNghia} co={33} />}
    </div>
  );
};
const KIEU: Record<string, React.FC<KP>> = {
  anh_tran: AnhTran, anh_so: AnhSo, chong_anh: ChongAnh, khung_may: KhungMay, logo_vat: LogoVat, dong_tien: DongTien, lo_ra: LoRa, anh_nen_cu: AnhNenCu,
  binh_luan: BinhLuan, the_nhom: TheNhom, go_bua: GoBua,
};
export const VungHienThi: React.FC<{ beat: any; ctx: Ctx }> = ({ beat, ctx }) => {
  const c = theKhuon(beat);
  const h = beat.cards.find((x: any) => x.type === 'header');
  const R = rectHT(beat);
  const K = KIEU[c.kieu];
  if (!K) throw new Error(`khuôn v5: không có kiểu "${c.kieu}"`);
  const vao = beat.enter ? {} : vaoThe(c.kieu, ctx.sec, c.t); // cảnh mới đã có chuyển cảnh chung của khuôn
  return (
    <>
      {h && <div style={{ position: 'absolute', left: R.x, top: R.y - DAU_H - 14 }}><DauMuc c={h} w={R.w} /></div>}
      <div data-card={c.key} style={{ ...abs(R), transformOrigin: '50% 100%', ...vao }}>
        <K c={c} beat={beat} R={R} ctx={ctx} />
      </div>
    </>
  );
};
