// Hai cảnh tràn khung của Cú Diễn (docs/KHUON_V6.md mục "Cảnh tràn khung"): anh_lon = ảnh thật phủ kín phần trên, ghim_nhom = ô bình luận có link ghim.
// Trong hai cảnh này cú đứng to ở góc dưới, đầu chồng lên góc hình, phụ đề đứng cạnh cú. Số đo ở config/bang_so.json, mục "tran_khung"; chỗ của cú và phụ đề do scripts/khuon6.py tính.
import React from 'react';
import { Img, staticFile } from 'remotion';
import BS from '../../../config/bang_so.json';
import { A, abs, AN_TOAN, Canh, cl, CS, eio, eo, Ico, INK, lerp, LON, mid, Nhan, P, T, Tone, V, vao, vuaCo, WH, nhipAnh } from './nen';
import { GO_LINK, goLink, K, Y0, Y1 } from './cu';

const TK = BS.tran_khung;
export const DAY_HINH = TK.day_hinh;
/** đáy hình tính theo khung gốc của thẻ (trước khi thu K) */
export const DAY_GOC = Y0 + (DAY_HINH - Y1) / K;
/** cảnh có thanh đề mục trên màn không (ảnh màn hình thì giấu, để ảnh đủ rộng; số mục vẫn chạy) */
export const coMuc = (c?: Canh) => !!c?.muc && !c.anMuc;
/** vẽ theo toạ độ màn hình thật 1080×1920 bên trong khối thẻ đang bị thu K */
const Man: React.FC<{ children: React.ReactNode }> = ({ children }) => <div style={{ ...abs(540 - 540 / K, Y0 - Y1 / K, 1080, 1920), transformOrigin: '0 0', transform: `scale(${(1 / K).toFixed(6)})` }}>{children}</div>;

/** chữ ngắn chồng lên chỗ trống của ảnh: mỗi dòng một băng giấy, đọc được trên mọi ảnh */
const Bang: React.FC<{ s: number; c: Canh; tren: number }> = ({ s, c, tren }) => {
  const [doc, ngang] = String(c.cho || 'tren_trai').split('_'), phai = ngang === 'phai', dong: string[] = c.chu.split('\n'), t: number[] = Array.isArray(c.m.chu) ? c.m.chu : dong.map((_, i) => c.m.chu + i * 0.12);
  const rong = doc === 'duoi' ? 520 : 920, co = Math.min(...dong.map((x) => vuaCo(108, x.replace(/\*/g, ''), rong - 60, 54))), m = (c.mau || 'A') as Tone;
  const y: CS = doc === 'duoi' ? { bottom: 1920 - DAY_HINH + (c.nguon ? 88 : 44) + (c.dai ? c.dai - 80 : 0) } : { top: tren };
  return (
    <div style={{ position: 'absolute', ...y, [phai ? 'right' : 'left']: 48, display: 'flex', flexDirection: 'column', gap: 12, alignItems: phai ? 'flex-end' : 'flex-start' }}>
      {c.tem && <div style={{ ...vao(s, t[0], 'no'), background: T.Y.c, color: INK, borderRadius: 999, padding: '6px 26px', fontSize: 38, fontWeight: 900 }}>{c.tem}</div>}
      {dong.map((x, i) => (
        <div key={i} style={{ ...vao(s, t[Math.min(i, t.length - 1)], 'no'), transformOrigin: phai ? '100% 50%' : '0 50%', background: '#FFFDF9', borderRadius: 22, [phai ? 'borderRight' : 'borderLeft']: `14px solid ${T[m].c}`, padding: `${Math.round(co * 0.1)}px 28px ${Math.round(co * 0.14)}px`, fontSize: co, fontWeight: 900, color: INK, lineHeight: 1.22, whiteSpace: 'nowrap', boxShadow: '0 10px 26px rgba(40,25,10,0.28)' }}><Nhan s={x} c={m === 'Y' ? T.Y.dk : T[m].c} /></div>
      ))}
    </div>
  );
};

/** ảnh chụp trang web có kèm chỗ từng dòng chữ: đường máy quay, khung tô do scripts/khuon6.py (canh_trang) tính, mép không cắt ngang chữ */
const HinhTrang: React.FC<{ s: number; c: Canh; h: number }> = ({ s, c, h }) => {
  let [, k, ox, oy] = c.cam[0] as number[];
  (c.cam as number[][]).slice(1).forEach(([t, k1, x1, y1]) => { const u = eio(P(s, t, c.di ?? 0.5)); if (u > 0) { k = lerp(k, k1, u); ox = lerp(ox, x1, u); oy = lerp(oy, y1, u); } });
  const z = 1 + c.troi * cl((s - c.t) / Math.max(0.5, c.het - c.t)), q = c.khungTrang as number[] | undefined, n = (c.nhinTrang as number[][] | undefined)?.filter((d) => s >= d[0]).pop();
  return (
    <div style={{ ...abs(0, 0, 1080, h), overflow: 'hidden', background: '#E9DFD0' }}>
      <div style={{ ...abs(0, 0, 1080, h), transformOrigin: '50% 45%', transform: `scale(${z.toFixed(4)})` }}>
        <Img src={staticFile(c.anh)} style={{ ...abs(ox, oy, c.iw * k, c.ih * k), maxWidth: 'none' }} />
        {q && s >= c.m.khung && <div style={{ ...abs(ox + q[0] * k, oy + q[1] * k, q[2] * k * eo(P(s, c.m.khung, 0.35)), q[3] * k), border: `${q[4]}px solid ${A}`, borderRadius: 14, boxSizing: 'border-box', background: 'rgba(204,107,73,0.12)' }} />}
        {n && <div style={{ ...abs(ox + n[1] * k, oy + n[2] * k, n[3] * k * eo(P(s, n[0], 0.35)), n[4] * k), border: `${n[5]}px solid ${A}`, borderRadius: 14, boxSizing: 'border-box', boxShadow: '0 0 0 2400px rgba(245,241,232,0.42)' }} />}
      </div>
    </div>
  );
};

/** ảnh phủ kín bề ngang; phóng dần, và phóng hẳn vào chỗ đang nói nếu khai "soi" */
const Hinh: React.FC<{ s: number; c: Canh; h: number }> = ({ s, c, h }) => {
  const so = c.soi, k = so ? eio(P(s, c.m.soi, 0.5)) : 0, z = lerp(c.man_hinh ? 1 : 1.02, c.man_hinh ? 1.03 : 1.09, cl((s - c.t) / Math.max(0.5, c.het - c.t))) * (c.man_hinh ? 1 + (nhipAnh(s) - 1) / 4 : nhipAnh(s)) * lerp(1, so?.to ?? 1, k), q = c.khung as number[] | undefined;
  return (
    <div style={{ ...abs(0, 0, 1080, h), overflow: 'hidden', background: '#E9DFD0' }}>
      <div style={{ position: 'absolute', inset: 0, transformOrigin: so ? `${so.x}% ${so.y}%` : '50% 45%', transform: `scale(${z.toFixed(4)})` }}>
        <Img src={staticFile(c.anh)} style={{ width: '100%', height: '100%', objectFit: 'cover', objectPosition: c.pos || 'center' }} />
        {q && s >= c.m.khung && <div style={{ position: 'absolute', left: `${q[0]}%`, top: `${q[1]}%`, width: `${q[2] * eo(P(s, c.m.khung, 0.35))}%`, height: `${q[3]}%`, border: `7px solid ${A}`, borderRadius: 14, boxSizing: 'border-box', background: 'rgba(204,107,73,0.12)' }} />}
      </div>
    </div>
  );
};

/* ---- ảnh lớn: ảnh chụp phủ từ mép trên; ảnh màn hình nằm trong cửa sổ trình duyệt trên nền giấy, nguồn ghi trên một dải đặc ở đáy cửa sổ nên không đè lên chữ của trang */
export const AnhLon: React.FC<{ s: number; c: Canh }> = ({ s, c }) => {
  const may = !!c.man_hinh, dai = c.dai ?? 80, y = may ? TK.man_hinh_tu : 0, tren = coMuc(c) ? (LON ? 458 : 424) : may ? y + 84 : 290;
  return (
    <Man>
      {may && <div style={{ ...abs(0, y - 54, 1080, 58), background: '#E8E2D8', borderRadius: '26px 26px 0 0', display: 'flex', alignItems: 'center', gap: 14, paddingLeft: 34, boxSizing: 'border-box' }}>{[T.A.c, T.Y.c, T.G.c].map((x) => <div key={x} style={{ width: 20, height: 20, borderRadius: 20, background: x }} />)}<div style={{ height: 44, width: 860, marginLeft: 20, borderRadius: 22, background: WH, boxSizing: 'border-box', padding: '0 22px', color: INK, fontSize: vuaCo(32, c.nguon || '', 800, 24), fontWeight: 800, lineHeight: '42px', whiteSpace: 'nowrap', overflow: 'hidden' }}>{AN_TOAN ? null : c.nguon}</div></div>}
      <div style={{ position: 'absolute', left: 0, top: y, width: 1080, height: DAY_HINH - y }}>{c.cam ? <HinhTrang s={s} c={c} h={DAY_HINH - y} /> : <Hinh s={s} c={c} h={DAY_HINH - y} />}</div>
      {may && (c.nguon || c.cam) && <div style={{ ...abs(0, DAY_HINH - dai, 1080, dai), background: '#E8E2D8' }} />}
      <div style={{ ...abs(0, DAY_HINH - 8, 1080, 8), background: T[(c.mau || 'A') as Tone].c }} />
      {!c.boNhan && <Bang s={s} c={c} tren={tren} />}
      {c.nguon && <div style={{ ...abs(c.lon.ben === 'trai' ? 560 : 32, DAY_HINH - 70), background: 'rgba(31,31,31,0.78)', color: '#FFF', borderRadius: 12, padding: '4px 18px', fontSize: 32, fontWeight: 800, whiteSpace: 'nowrap', ...vao(s, c.t + 0.4, 'no') }}>{c.nguon}</div>}
    </Man>
  );
};

/* ---- mời vào nhóm: bình luận ghim có ô link mang tên nhóm; cú to ở góc dưới chỉ đúng ô đó. Không có link trong cấu hình thì ghi chữ chung */
export const GhimNhom: React.FC<{ s: number; c: Canh }> = ({ s, c }) => {
  const G = c.o_link as { x: number; y: number; w: number; h: number; cham: [number, number] }, tG = c.m.ghim, tB = c.m.bam, y0 = c.sheet as number, co = Math.min(...(c.ten as string[]).map((x) => vuaCo(46, x, G.w - 150, 30))), len = eo(P(s, c.t + 0.02, 0.4)), g = goLink(s, tB), sang = s >= tB;
  return (
    <Man>
      <div style={{ ...abs(0, 0, 1080, y0 + 60), overflow: 'hidden', background: `linear-gradient(165deg,${T.B.c},${T.B.dk})` }}>{c.anh && <Img src={staticFile(c.anh)} style={{ width: '100%', height: '100%', objectFit: 'cover', objectPosition: c.pos || 'center', transform: `scale(${(1.03 + 0.014 * Math.max(0, s - c.t)).toFixed(4)})` }} />}</div>
      <div style={{ ...abs(0, y0, 1080, DAY_HINH - y0), background: WH, borderRadius: '44px 44px 0 0', overflow: 'hidden', boxShadow: '0 -14px 30px rgba(40,25,10,0.22)' }} />
      <div style={{ ...abs(0, 0, 1080, DAY_HINH), overflow: 'hidden' }}>
        <div style={{ position: 'absolute', inset: 0, transform: `translateY(${(90 * (1 - len)).toFixed(1)}px)` }}>
          <div style={{ ...abs(48, y0 + 26, 984, 64), display: 'flex', alignItems: 'center', gap: 18 }}><Ico k="chat" s={56} col={INK} /><span style={{ fontSize: 46, fontWeight: 900, color: INK }}>Bình luận</span></div>
          <div style={{ ...abs(0, y0 + 104, 1080, 4), background: '#E9DFD0' }} />
        </div>
        {s >= tG && <>
          <div style={{ position: 'absolute', right: 48, top: y0 + 28, ...vao(s, tG + 0.1, 'nay') }}><div style={{ display: 'flex', alignItems: 'center', gap: 12, background: T.A.tint, border: `4px solid ${A}`, borderRadius: 999, padding: '5px 24px', fontSize: 38, fontWeight: 900, color: T.A.dk }}><svg width={34} height={34} viewBox="0 0 24 24"><path d="M14 3l7 7-3 1-4 4-1 5-4-4-5 5-1-1 5-5-4-4 5-1 4-4z" fill={A} /></svg>Đã ghim</div></div>
          <div style={{ position: 'absolute', inset: 0, ...vao(s, tG, 'no'), transformOrigin: `40% ${y0 + 260}px` }}>
            <div style={{ ...abs(48, y0 + 130, 112, 112), borderRadius: 99, background: T.Y.mid, overflow: 'hidden', ...mid }}><Img src={staticFile(`${V.cu.nguoc_nhin.src}_closed.png`)} style={{ height: 168, marginTop: 40 }} /></div>
            <div style={{ ...abs(184, y0 + 122, 848), display: 'flex', alignItems: 'center', gap: 16, fontSize: 38, fontWeight: 900, color: INK, whiteSpace: 'nowrap' }}>{c.kenh}<span style={{ background: T.B.tint, color: T.B.dk, borderRadius: 10, padding: '0 14px', fontSize: 32 }}>Tác giả</span></div>
            <div style={{ ...abs(184, y0 + 176, 848), fontSize: vuaCo(52, c.loiGhim, 820, 34), fontWeight: 800, color: INK, whiteSpace: 'nowrap', lineHeight: 1.3 }}>{c.loiGhim}</div>
            <div style={{ ...abs(G.x, G.y, G.w, G.h), borderRadius: 26, boxSizing: 'border-box', border: `6px solid ${sang ? A : T.B.c}`, background: sang ? T.A.tint : T.B.tint, overflow: 'hidden', transform: `scale(${(1 - 0.035 * g).toFixed(4)})`, boxShadow: `0 ${(12 - 8 * g).toFixed(1)}px 24px rgba(40,25,10,0.2)` }}>
              <div style={{ ...abs(24, 12, G.w - 48, 66), display: 'flex', alignItems: 'center', gap: 14, fontSize: vuaCo(46, c.lienKet, G.w - 130, 30), fontWeight: 900, color: '#1F5FA8', textDecoration: 'underline', textUnderlineOffset: 7, whiteSpace: 'nowrap' }}><Ico k="link" s={50} col="#1F5FA8" />{c.lienKet}</div>
              <div style={{ ...abs(0, 84, G.w - 12, 3), background: 'rgba(31,31,31,0.12)' }} />
              <div style={{ ...abs(24, 92, G.w - 48, G.h - 108), display: 'flex', alignItems: 'center', gap: 20, fontSize: co, fontWeight: 900, color: INK, lineHeight: 1.2, whiteSpace: 'nowrap' }}><div style={{ width: 88, height: 88, flex: 'none', borderRadius: 24, background: T.G.c, ...mid }}><Ico k="user" s={62} col="#FFF" /></div><div>{(c.ten as string[]).map((x) => <div key={x}>{x}</div>)}</div></div>
            </div>
          </div>
        </>}
        {sang && GO_LINK.map((d) => { const u = (s - tB - d) / 0.7; return u > 0 && u < 1 ? <div key={d} style={{ ...abs(G.cham[0] - 90 * u, G.cham[1] - 90 * u, 180 * u, 180 * u), borderRadius: 999, border: `${(12 * (1 - u) + 2).toFixed(1)}px solid ${A}`, boxSizing: 'border-box', opacity: 1 - u }} /> : null; })}
      </div>
      <div style={{ ...abs(0, DAY_HINH - 8, 1080, 8), background: T.B.c }} />
    </Man>
  );
};
