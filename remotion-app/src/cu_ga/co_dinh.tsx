// Khuôn cu_ga: các cảnh máy tự đặt. Mở màn: cú gõ búa, nhân vật chính (nếu dàn có) giật mình, một vật rơi xuống. Kết: xem KET ở cuối file; mặc định cú cốc búa lên đầu gà đúng chữ cuối.
import React from 'react';
import { Img, staticFile } from 'remotion';
import { A, abs, bo, eo, lerp, mid, P, ring, Spark } from '../khuon6/nen';
import { Ban, Bang, Bong, Canh, Cap, Con, Do, K, KEM, May, nhay, pic, Quang, rung, San, sin, Tien, V, ViDu } from './hinh';

/** vật chính nằm sẵn trên bàn từ khung 0; búa gõ thì nảy theo mặt bàn */
const VatSan: React.FC<{ s: number; go: number; v: any; x: number; chan: number; j: number }> = ({ s, go, v, x, chan, j }) => <div style={{ ...abs(x - v.w / 2, chan - v.h + j - 60 * nhay(s, go + 0.02, 0.24), v.w, v.h), transformOrigin: '50% 100%', transform: `rotate(${(-2 + 4 * ring(s - go, 0.12, 30)).toFixed(2)}deg)`, ...(v.k === 'anh' ? { border: `9px solid ${K}`, borderRadius: 24, boxSizing: 'border-box' as const, overflow: 'hidden', background: KEM } : {}) }}><Img src={staticFile(pic(v.n).src)} style={{ width: '100%', height: '100%', objectFit: 'cover' }} /></div>;

export const BuaMo: React.FC<{ s: number; c: Canh }> = ({ s, c }) => {
  const { nang: NANG, gio: GIO, go: GO, roi: ROI } = V.bua, ROT = 0.2, BY = 1165, v = c.roi || {}, cd = c.chuDe, vat = c.vat;
  const n = s < NANG ? 'bua_nghi' : s < GIO ? 'bua_giua' : s < GO - 0.05 ? 'bua_cao' : s < GO - 0.015 ? 'bua_giua' : 'bua_go', da = eo(P(s, NANG, 0.2)) * (1 - P(s, GO - 0.06, 0.04)), dap = s >= GO - 0.015;
  const j = Math.abs(ring(s - GO, 0.13, 38)) * -26 + (v.k === 'bang' ? 0 : ring(s - ROI, 0.1, 40) * 12), r = rung(s, GO, 1.9) + rung(s, ROI, 1.0), giat = s >= GO + 0.02;
  const u = P(s, ROI - ROT, ROT), yb = s < ROI ? -760 * (1 - u * u) : -46 * nhay(s, ROI, 0.2) - 12 * nhay(s, ROI + 0.2, 0.12);
  return <May z={lerp(1.0, 1.025, eo(P(s, GO, 0.1)))} fx={600} fy={1165} dx={r * 7} dy={r * 20}>
    <San y={1270} /><Quang x={560} y={890} r={450} />{c.ban && <Bong x={850} y={1376} w={440} />}
    {!c.ban ? null : giat ? <Con n={c.giat} H={c.giatCao} x={842} chan={1362} s={s} t={s < ROI ? GO + 0.02 : ROI} dy={-96 * nhay(s, GO + 0.02, Math.min(0.34, ROI - GO - 0.02)) - 50 * nhay(s, ROI, 0.3)} r={3 * sin((s - GO) * 40) * Math.max(0, 1 - (s - GO) / 0.8)} />
      : <Con n={c.ban} H={c.banCao} x={842} chan={1362} s={s} r={1.2 * sin(s * 12)} />}
    <Ban x={839} y={BY} w={454} j={j} r={2.2 * ring(s - GO, 0.13, 38)} />
    {v.k === 'tien' && s > GO && <Tien s={s} t={ROI} x={880} chan={BY + 18} n={v.n} w={190} />}
    {(v.k === 'do' || v.k === 'anh') && s > ROI - ROT && <Do n={v.n} x={870} y={BY + 14 - v.h / 2 + yb} w={v.w} r={3 * ring(s - ROI, 0.12, 30)} />}
    <Bong x={290} y={1376} w={440} />
    <Con n={`cu:${n}`} H={760} x={292 + 22 * da} chan={1374} s={s} tho={0} dy={dap ? 0 : -16 * da} r={dap ? 4 * Math.exp(-(s - GO + 0.015) / 0.16) : -4 * da} />
    {v.k === 'bang' && s > ROI - ROT && <div style={{ position: 'absolute', inset: 0, transform: `translateY(${yb.toFixed(1)}px)` }}><Bang s={s} t={-9} x={540} y={284} w={920} h={206} co={v.co} mau={v.mau} treo dong={[v.chu]} />{c.viDu && <ViDu y={506} />}</div>}
    {vat && <VatSan s={s} go={GO} v={vat} x={c.ban ? 938 : 895} chan={BY + 8} j={j} />}
    {cd && <div style={{ position: 'absolute', inset: 0, transformOrigin: '540px -200px', transform: `translateY(${(-9 * ring(s - GO, 0.16, 30)).toFixed(1)}px) rotate(${(1.1 * ring(s - GO, 0.28, 15)).toFixed(2)}deg)` }}><Bang s={s} t={-9} x={540} y={cd.y} w={cd.w} h={cd.h} co={cd.co} mau={cd.mau} treo dong={cd.dong} />{c.viDu && <ViDu />}</div>}
    <Spark s={s} t={GO} x={700} y={BY - 6} dirs={[182, 215, 250, 290, 325, 358]} />{v.k && v.k !== 'bang' && <Spark s={s} t={ROI + 0.02} x={880} y={BY} dirs={[182, 200, 335, 355]} />}
  </May>;
};

/** khung ảnh của chuỗi cốc đầu (102 khung, 30 khung/giây, búa chạm mào ở khung 55). Giọng mỗi tập dài ngắn khác nhau nên khung 9..55 kéo đều từ đầu câu tới đầu chữ cuối */
const CHAM = 55;
export const khungCoc = (s: number, cap: Cap): number => {
  const a = cap.start, z = cap.words[cap.words.length - 1].start;
  const f = s < a ? 9 + (s - a) * 30 : s < z ? 9 + ((s - a) / Math.max(0.1, z - a)) * (CHAM - 9) : CHAM + (s - z) * 30;
  return Math.max(0, Math.min(101, Math.floor(f + 0.5)));
};
const CocDau: React.FC<{ s: number; cap: Cap; trui: boolean }> = ({ s, cap, trui }) => {
  const f = khungCoc(s, cap), so = String(f).padStart(3, '0'), d = s - cap.words[cap.words.length - 1].start, v = P(d, 0.2, 1.1), len = eo(P(d, 0, 0.2)), nhun = f >= CHAM && f < CHAM + 5 ? [0, 7, 4, 2, 1][f - CHAM] : 0;
  const lx = 826 + 142 * len + 34 * sin((d - 0.2) * 6) * v * (1 - v) * 3 + 10 * v, ly = 1112 - 96 * len + 334 * v * (0.75 + 0.25 * v), w = trui ? 104 : 70;
  // bộ đủ lông chỉ lưu nửa phải (từ cột 400): nửa trái giống hệt bộ trụi lông
  return <div style={{ position: 'absolute', inset: 0, transform: `translateY(${nhun}px)` }}><Bong x={350} y={1370} w={330} /><Bong x={705} y={1370} w={340} />
    <Img src={staticFile(`cu_ga/coc_dau/trui_${so}.webp`)} style={{ ...abs(105, 402, 915, 998), clipPath: trui ? undefined : 'inset(0 515px 0 0)' }} />
    {!trui && <Img src={staticFile(`cu_ga/coc_dau/du_${so}.webp`)} style={abs(505, 402, 515, 998)} />}
    {d >= 0 && <Img src={staticFile(pic('do:long').src)} style={{ position: 'absolute', left: lx - w / 2, top: ly - w * 0.58, width: w, transform: `rotate(${(-40 + 130 * len + 36 * sin((d - 0.2) * 6 + 1.2) * (1 - v) - 28 * v).toFixed(1)}deg)` }} />}
  </div>;
};
const KetCocDau: React.FC<{ s: number; c: Canh }> = ({ s, c }) => {
  const cap = V.caps[c.cau[0] - 1], t = cap.start - 0.06;
  return <>
    <div style={{ ...abs(0, 0, 1080, 1574), background: 'linear-gradient(#F3B48F 0, #F6CDB0 62%, rgba(246,205,176,0) 88%)' }} />
    <div style={{ ...abs(0, 0, 1080, 1366), overflow: 'hidden' }}>{[...Array(16)].map((_, i) => <div key={i} style={{ ...abs(540, 900, 1400, 110), transformOrigin: '0 50%', transform: `rotate(${(i * 22.5 + (s - c.t) * 5).toFixed(2)}deg)`, background: 'rgba(255,238,220,0.5)', clipPath: 'polygon(0 50%,100% 0,100% 100%)' }} />)}</div>
    <San y={1262} c="#F1C9A4" /><CocDau s={s} cap={cap} trui={c.trui} />
    {s >= t && <div style={{ ...abs(70, 290, 940, 262), transform: `scale(${lerp(0.86, 1, bo(P(s, t, 0.18), 1.6)).toFixed(3)}) rotate(${(1.2 * ring(s - t - 0.12, 0.22, 14)).toFixed(2)}deg)` }}>
      <div style={{ position: 'absolute', inset: 0, background: KEM, border: `10px solid ${K}`, borderRadius: 40, boxSizing: 'border-box', boxShadow: '0 14px 0 rgba(90,50,24,0.35)', ...mid, fontWeight: 900, letterSpacing: -2, fontSize: c.co, color: A, whiteSpace: 'nowrap', paddingBottom: 10 }}>{c.bang}</div>
    </div>}
  </>;
};
/** cảnh kết theo tên ("ket" ở scripts/khuon_cu_ga.py KET) */
export const KET: Record<string, React.FC<{ s: number; c: Canh }>> = { coc_dau: KetCocDau };
