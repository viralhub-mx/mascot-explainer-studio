// Khuôn the_ke: 13 kiểu cảnh. Mỗi kiểu lấp gần hết vùng thẻ; vật chính có mặt ngay khung đầu của cảnh, phần còn lại hiện đúng lúc đọc ("luc").
import React from 'react';
import { Img, staticFile } from 'remotion';
import { A, abs, Anh, Bang, card, CH, Chu, cl, dam, dap, eio, eo, Ico, INK, KP, lerp, LogoVuong, mid, NEN_SAM, NenTren, NHAN, NHAN_DAY, nhip, NUT, P, PHAI, RONG_DUOI, rung, SH, SUB, T, The, Tone, vaoTu, vien, Vong, VU, vua, WH, XANH } from './chung';

const D = VU.day, X = VU.x, Y = VU.y, W = VU.w;
const tone = (c: any, m: Tone = 'A'): Tone => c.mau || m;

const GOC_ANH = NHAN ? `50% ${NHAN_DAY + 30}px` : undefined; // có nhãn tên kênh: ảnh phóng dần từ ngay dưới nhãn, vật dưới nhãn không trồi lên sau nhãn
/** ảnh thật tràn khung + thẻ chữ to chồng lên. dong: 1-2 dòng, doi: {dong, luc} thay chữ lúc đọc tới · logo: hàng logo · tem: {chu, luc, doi?: {chu, luc}} · so: {gia_tri, don_vi, luc} */
const AnhTran: React.FC<KP> = ({ s, c }) => {
  const k = (s - c.t) / (c.het - c.t), day = c.logo ? 764 : 860, h = D - day, m = tone(c);
  const tem = c.tem?.doi && s >= c.tem.doi.luc - 0.13 ? c.tem.doi : c.tem, r = tem ? rung(s, tem.luc) : 0, temSan = tem && (tem !== c.tem || tem.luc - c.t < 0.5); // tem mở cảnh thì có mặt từ khung đầu, tem về sau thì đợi đọc tới
  const da = c.doi && s >= c.doi.luc - 0.13, dong: string[] = da ? c.doi.dong : c.dong, co = Math.min(...dong.map((x) => vua(c.logo ? CH.hero - 16 : CH.hero, x, W - 90)));
  return (
    <div style={{ position: 'absolute', inset: 0, transform: `translate(${r}px,${-r * 0.6}px)` }}>
      <Anh src={c.anh} k={k} pos={c.pos} goc={GOC_ANH} z={NHAN ? [1, 1.07] : undefined} style={{ left: -20, top: -20, width: 1120, height: day + 130 }} />
      {c.so && <div style={{ ...abs(X, 330, W, 440), ...mid, justifyContent: c.so.ben === 'phai' ? 'flex-end' : c.so.ben === 'trai' ? 'flex-start' : 'center' }}><div style={{ ...card(m, 8), padding: '4px 56px 14px', borderRadius: 48, textAlign: 'center', ...dap(s, c.so.luc, NHAN ? 1.3 : undefined) }}><Chu co={250} mau={dam(m)} style={{ lineHeight: 1.1, letterSpacing: -8 }}>{c.so.gia_tri}</Chu><Chu co={CH.to} style={{ marginTop: -14 }}>{c.so.don_vi}</Chu></div></div>}
      <The x={X} y={day} w={W} h={h} t={m} b={6} style={{ display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: c.logo ? 'flex-start' : 'center', padding: '0 42px', gap: c.logo ? 24 : 12 }}>
        <div style={da ? { textAlign: 'center', ...dap(s, c.doi.luc, 1.35), opacity: 1 } : { textAlign: c.logo ? 'left' : 'center' }}>{dong.map((x, i) => <Chu key={i} co={co} mau={da ? dam(m) : INK} style={{ whiteSpace: 'nowrap', lineHeight: 1.12 }}>{x}</Chu>)}</div>
        {c.logo && <div style={{ display: 'flex', gap: 26 }}>{c.logo.map((l: string, i: number) => <LogoVuong key={i} src={l} s={172} style={{ transform: `scale(${nhip(s, c.logoLuc?.luc !== undefined ? c.logoLuc.luc + i * 0.09 : -9, 0.13)})` }} />)}</div>}
      </The>
      {tem && <div style={{ ...abs(X, 420, W, 300), ...mid }}><div style={{ transform: 'rotate(-5deg)' }}><div style={{ background: T[m].c, border: `10px solid ${WH}`, borderRadius: 40, padding: '6px 60px 16px', boxShadow: '0 20px 50px rgba(40,20,10,0.42)', ...dap(s, tem.luc, temSan ? 1.05 : 1.5), ...(temSan ? { opacity: 1 } : {}) }}><Chu co={vua(200, tem.chu, W - 180)} mau={T[m].on} style={{ whiteSpace: 'nowrap' }}>{tem.chu}</Chu></div></div></div>}
    </div>
  );
};

/** 4 logo có thật, ô nào được đọc tới thì sáng lên. tieu_de, o: [{logo, ten, luc}], doi: {chu, luc, mau} thay tiêu đề */
const LuoiLogo: React.FC<KP> = ({ s, c }) => {
  const g = 26, y0 = Y + 226, h = (D - y0 - g) / 2, w = (W - g) / 2, q = c.doi ? eio(P(s, c.doi.luc - 0.08, 0.2)) : 0;
  return (
    <>
      <NenTren s={s} c={c} t="B" day={740} />
      <div style={{ ...abs(X, Y, W, 200), overflow: 'hidden', borderRadius: 40 }}>
        <Bang x={0} y={-220 * q} w={W} h={200} t="B" chu={c.tieu_de} co={CH.to} hinh="globe" style={{ boxShadow: 'none' }} />
        {c.doi && <Bang x={0} y={220 * (1 - q)} w={W} h={200} t={tone(c.doi, 'G')} chu={c.doi.chu} co={CH.hero + 20} style={{ boxShadow: 'none' }} />}
      </div>
      {c.o.map((o: any, i: number) => {
        const k = eo(P(s, o.luc - 0.05, 0.22));
        return (
          <The key={i} x={X + (i % 2) * (w + g)} y={y0 + (i >> 1) * (h + g)} w={w} h={h} t={k > 0.5 ? 'A' : 'N'} b={k > 0.5 ? 9 : 5} style={{ transform: `scale(${nhip(s, o.luc, 0.07) * nhip(s, c.t + 0.5 + i * 0.16, 0.05)})`, ...mid, flexDirection: 'column' }}>
            <LogoVuong src={o.logo} s={lerp(230, 210, k)} />
            <div style={{ height: 92 * k, overflow: 'hidden', ...mid }}><Chu co={CH.than + 6}>{o.ten}</Chu></div>
          </The>
        );
      })}
    </>
  );
};

/** một cái tên thật to: logo, tên, nhãn tên trang; nhan đổi chữ "Trang web", để "" thì chỉ còn dia_chi (nhãn thường, không giả thanh địa chỉ của trình duyệt). anh: ảnh thật tràn từ mép trên, logo chồng lên mép thẻ */
const TenLon: React.FC<KP> = ({ s, c }) => {
  const k = P(s, c.t, 0.42), y = c.anh ? 700 : Y, lo = c.anh ? 330 : 440, cho = c.anh ? 0 : 1 - eio(P(s, c.luc - 0.3, 0.26)), nhan = c.dia_chi ? [c.nhan ?? 'Trang web', c.dia_chi].filter(Boolean).join(' · ') : '';
  return (
    <>
      {c.anh ? <Anh src={c.anh} k={(s - c.t) / (c.het - c.t)} pos={c.pos} style={{ left: 0, top: 0, width: 1080, height: y + 90 }} /> : <NenTren s={s} c={c} t="A" day={900} />}
      <The x={X} y={y} w={W} h={D - y} t="A" b={6} />
      <div style={{ ...abs(X, c.anh ? y - 190 : y + 70, W, lo), ...mid }}><LogoVuong src={c.logo} s={lo} style={{ transform: `translateY(${(cho * 230).toFixed(1)}px) scale(${(lerp(0.72, 1, eo(k)) * nhip(s, c.luc, 0.06) * (1 + 0.3 * cho)).toFixed(4)}) rotate(${((1 - eo(k)) * -10).toFixed(2)}deg)` }} /></div>
      <div style={{ ...abs(X, c.anh ? 870 : y + 560, W, 220), ...mid }}><Chu co={vua(170, c.ten, RONG_DUOI - 60)} mau={A} style={dap(s, c.luc, 1.12)}>{c.ten}</Chu></div>
      {nhan && <div style={{ ...abs(X, c.anh ? 1120 : y + 830, RONG_DUOI, 120), ...mid }}><div style={{ display: 'flex', alignItems: 'center', gap: 20, background: T.B.tint, border: `5px solid ${T.B.c}`, borderRadius: 999, padding: '10px 36px 14px 28px' }}><Ico k="globe" s={62} col={T.B.c} /><Chu co={vua(CH.than, nhan, RONG_DUOI - 160)} mau={T.B.dk} style={{ whiteSpace: 'nowrap' }}>{nhan}</Chu></div></div>}
    </>
  );
};

/** chạm ngón tay: chấm tròn ấn xuống rồi loé vòng, không vẽ bàn tay */
const Cham: React.FC<{ x: number; y: number; k: number; nhan: number }> = ({ x, y, k, nhan }) => { const v = (r: number): React.CSSProperties => ({ ...abs(x - r, y - r, 2 * r, 2 * r), borderRadius: 9999, boxSizing: 'border-box' }); return <>
  {nhan > 0 && nhan < 1 && <div style={{ ...v(48 + 62 * eo(nhan)), border: `10px solid ${T.Y.c}`, opacity: 1 - nhan }} />}
  <div style={{ ...v(46), background: 'rgba(255,255,255,0.72)', border: `8px solid ${INK}`, boxShadow: '0 10px 22px rgba(0,0,0,0.45)', opacity: cl(k * 2), transform: `scale(${(lerp(1.5, 1, eo(k)) * (nhan > 0 && nhan < 0.4 ? 0.88 : 1)).toFixed(3)})` }} /></>; };
/** con_tro: cham (màn hình điện thoại) | chuot (màn hình máy tính) | tat · o_khoa: dia_chi là tên trang web thì có ổ khoá
    ảnh màn hình thật trong khung trình duyệt, phóng tới đúng nút và khoanh. anh: {src, w, h} · dia_chi · buoc: [{so, chu, luc?}] · xem: [x,y,rộng] lúc đầu, phong: {x,y,rong,luc} · nut: {x,y,w,h,luc}: khoanh nút rồi phóng to chính nút đó (đều là phần của bề ngang/dọc ảnh) */
const ManHinh: React.FC<KP> = ({ s, c }) => {
  const y0 = Y + 196, thanh = 104, w = W - 16, h = D - y0 - thanh - 16, z = eio(P(s, c.phong.luc, 0.5));
  const x = lerp(c.xem[0], c.phong.x, z), y = lerp(c.xem[1], c.phong.y, z), r = lerp(c.xem[2], c.phong.rong, z), px = w / r, py = (px * c.anh.h) / c.anh.w, n = c.nut, q = P(s, n.luc - 0.1, 0.24), q2 = P(s, n.luc + 0.16, 0.24);
  const le = 0.012, ti = c.anh.w / c.anh.h, lw = 640, lp = lw / (n.w + 2 * le), lh = (n.h / ti + 2 * le) * lp; // kính phóng: cắt đúng nút từ ảnh thật, không vẽ lại
  let b = 0; c.buoc.forEach((m: any, i: number) => { if (m.luc === undefined || s >= m.luc - 0.08) b = i; });
  const B = c.buoc[b], bt = B.luc === undefined ? -9 : B.luc;
  return (
    <>
      <NenTren s={s} c={c} t="B" day={760} />
      <div style={{ ...abs(X, Y, W, 172), background: WH, border: `6px solid ${A}`, borderRadius: 40, boxSizing: 'border-box', boxShadow: SH, overflow: 'hidden' }}>
        <div style={{ height: '100%', display: 'flex', alignItems: 'center', gap: 30, padding: '0 28px', ...(bt < 0 ? {} : vaoTu(s, bt, 0, 130)) }}><Vong so={B.so} s={122} /><Chu co={vua(CH.to, B.chu, W - 230)} style={{ whiteSpace: 'nowrap' }}>{B.chu}</Chu></div>
      </div>
      <div style={{ ...abs(X, y0, W, D - y0), background: INK, borderRadius: 40, border: `8px solid ${INK}`, boxSizing: 'border-box', overflow: 'hidden', boxShadow: SH }}>
        <div style={{ height: thanh, background: '#EFE6D6', display: 'flex', alignItems: 'center', gap: 18, padding: '0 28px' }}>{c.o_khoa && <Ico k="lock" s={46} col={T.G.c} />}<Chu co={vua(CH.nhan, c.dia_chi, w - 130)} style={{ whiteSpace: 'nowrap', fontWeight: 800 }}>{c.dia_chi}</Chu></div>
        <div style={{ position: 'relative', height: h, overflow: 'hidden' }}>
          <Img src={staticFile(c.anh.src)} style={{ position: 'absolute', left: -x * px, top: -y * py, width: px, height: py }} />
          {q > 0 && <div style={{ ...abs((n.x - x) * px - 20, (n.y - y) * py - 20, n.w * px + 40, n.h * py + 40), border: `12px solid ${T.Y.c}`, borderRadius: 34, boxSizing: 'border-box', boxShadow: '0 0 0 2000px rgba(0,0,0,0.38)', opacity: cl(q * 2), transform: `scale(${(lerp(1.5, 1, eo(q)) * nhip(s, n.luc + 0.3, 0.07)).toFixed(4)})` }} />}
          {q2 > 0 && <div style={{ ...abs((w - lw) / 2, h - lh - 150), width: lw, height: lh, borderRadius: 44, border: `12px solid ${T.Y.c}`, boxSizing: 'content-box', marginLeft: -12, overflow: 'hidden', boxShadow: '0 26px 60px rgba(0,0,0,0.6)', ...vaoTu(s, n.luc + 0.22, 0, -170) }}>
            <Img src={staticFile(c.anh.src)} style={{ position: 'absolute', left: -(n.x - le) * lp, top: -(n.y - le * ti) * lp * c.anh.h / c.anh.w, width: lp, height: (lp * c.anh.h) / c.anh.w, maxWidth: 'none' }} /></div>}
          {q2 > 0 && c.con_tro === 'cham' && <Cham x={w / 2 + lw * 0.2} y={h - lh / 2 - 138} k={q2} nhan={P(s, n.luc + 0.42, 0.45)} />}
          {q2 > 0 && c.con_tro === 'chuot' && <svg width={170} height={170} viewBox="0 0 48 48" style={{ ...abs(w / 2 + lw * 0.2, h - 262 + 70 * (1 - eo(q2))), overflow: 'visible', filter: 'drop-shadow(0 8px 12px rgba(0,0,0,0.5))', opacity: cl(q2 * 2) }}><path d="M8 4 L8 38 L17 30 L23 44 L30 41 L24 28 L36 27 Z" fill="#FFF" stroke={INK} strokeWidth={3} strokeLinejoin="round" /></svg>}
        </div>
      </div>
    </>
  );
};

/** các bước đánh số; bước đang nói mở to. o: [{chu, luc?, logo?: [..], bam?: {i, luc}}] ; xong: số bước đã làm lúc vào cảnh */
const Buoc: React.FC<KP> = ({ s, c }) => {
  const n = c.o.length, g = 24, q = c.o.map((o: any, i: number) => { const a = o.luc === undefined ? (i === Math.min(c.xong || 0, n - 1) ? 1 : 0) : eio(P(s, o.luc - 0.05, 0.26)), sau = c.o[i + 1]; return a * (sau?.luc !== undefined ? 1 - eio(P(s, sau.luc - 0.05, 0.26)) : 1); });
  const goc = 196, tong = D - Y - g * (n - 1), mo = tong - goc * (n - 1);
  let y = Y;
  return (
    <>
      <NenTren s={s} c={c} t="A" day={800} />
      {c.o.map((o: any, i: number) => {
        const h = lerp(goc, mo, q[i]), yy = y, xong = i < (c.xong || 0) || (c.o[i + 1]?.luc !== undefined && s > c.o[i + 1].luc), t: Tone = xong && q[i] < 0.5 ? 'G' : q[i] > 0.5 ? 'A' : 'N'; y += h + g;
        return (
          <The key={i} x={X} y={yy} w={W} h={h} t={t} b={q[i] > 0.5 ? 9 : 5} style={{ overflow: 'hidden' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 32, padding: '0 34px', height: lerp(goc - 10, 214, q[i]) }}>
              <Vong so={xong && q[i] < 0.5 ? <Ico k="check" s={84} col={T.G.on} /> : i + 1} s={lerp(116, 140, q[i])} t={t === 'N' ? 'A' : t} mo={t === 'N'} />
              <Chu co={vua(lerp(CH.tieu_de - 6, CH.to, q[i]), o.chu, W - 260)} style={{ whiteSpace: 'nowrap' }}>{o.chu}</Chu>
            </div>
            {o.anh && <Anh src={o.anh} k={(s - (o.luc ?? c.t)) / Math.max(1, c.het - (o.luc ?? c.t))} pos={o.pos} style={{ left: 34, top: 214, width: W - 86, height: mo - 262, borderRadius: 30, opacity: cl(q[i] * 3 - 2) }} />}
            {o.logo && <div style={{ ...abs(34, 214, W - 90, mo - 262), display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 22, opacity: cl(q[i] * 3 - 2) }}>
              {o.logo.map((l: any, j: number) => { const chon = o.bam && o.bam.i === j && s >= o.bam.luc; return (
                <div key={j} style={{ background: chon ? T.G.tint : WH, border: `${chon ? 9 : 4}px solid ${chon ? T.G.c : T.N.c}`, borderRadius: 30, display: 'flex', alignItems: 'center', gap: 22, padding: '0 20px', transform: `scale(${chon ? nhip(s, o.bam.luc, 0.09) : 1})`, position: 'relative' }}>
                  <LogoVuong src={l.logo} s={104} /><Chu co={Math.min(...o.logo.map((z: any) => vua(CH.than, z.ten, 226)))}>{l.ten}</Chu>
                  {chon && <div style={{ position: 'absolute', right: j % 2 ? 60 : -16, top: -26, ...dap(s, o.bam.luc + 0.04, 1.5) }}><Vong so={<Ico k="check" s={56} col={T.G.on} />} s={78} t="G" /></div>}
                </div>); })}
            </div>}
          </The>
        );
      })}
    </>
  );
};

/** hàng thẻ bị khoá. tieu_de, o: [{logo, ten}], khoa: {luc}, bang: {chu, luc} */
const HangKhoa: React.FC<KP> = ({ s, c }) => {
  const y0 = Y + 176, hb = 148, g = 22, n = c.o.length, q = c.bang ? eio(P(s, c.bang.luc - 0.2, 0.3)) : 0, h = lerp((D - y0 - g * (n - 1)) / n, (D - hb - y0 - g * n) / n, q), h0 = (D - y0 - g * (n - 1)) / n;
  return (
    <div style={{ position: 'absolute', inset: 0, transform: `translateX(${rung(s, c.khoa.luc, 9)}px)` }}>
      <NenTren s={s} c={c} t="Y" day={760} />
      <Bang x={X} y={Y} w={W} h={154} t="Y" chu={c.tieu_de} co={CH.to} />
      {c.o.map((o: any, i: number) => { const l = c.khoa.luc + i * 0.08, k = P(s, l, 0.1); return (
        <The key={i} x={X} y={y0 + i * (h + g)} w={W} h={h} t={k > 0 ? 'A' : 'N'} b={k > 0 ? 7 : 5} style={{ display: 'flex', alignItems: 'center', gap: 32, padding: '0 34px' }}>
          <LogoVuong src={o.logo} s={h - 62} style={{ filter: k > 0 ? 'grayscale(1)' : undefined, opacity: k > 0 ? 0.5 : 1 }} />
          <Chu co={Math.min(...c.o.map((z: any) => vua(CH.tieu_de, z.ten, W - h0 - 240)))} mau={k > 0 ? SUB : INK} style={{ whiteSpace: 'nowrap' }}>{o.ten}</Chu>
          <div style={{ marginLeft: 'auto', ...(k > 0 ? dap(s, l + 0.05, 1.9) : { opacity: 0 }) }}><div style={{ width: 128, height: 128, borderRadius: 34, background: A, ...mid }}><Ico k="lock" s={92} col={T.A.on} /></div></div>
        </The>); })}
      {c.bang && <div style={{ ...abs(0, 0, 1080, 1920), ...vaoTu(s, c.bang.luc, -260, 0) }}><Bang x={X} y={D - hb} w={RONG_DUOI} h={hb} t="A" chu={c.bang.chu} co={CH.tieu_de} hinh="card" style={c.viDu ? { boxSizing: 'border-box', paddingBottom: 34 } : undefined} /></div>}
    </div>
  );
};

/** một con số thật to. tren: dòng dẫn · ngay: nhãn các ô nhỏ được tích lần lượt · gia_tri, don_vi, luc */
const SoTo: React.FC<KP> = ({ s, c }) => {
  const m = tone(c, 'G'), k = P(s, c.t + 0.1, Math.max(0.3, c.luc - c.t - 0.3)), n = c.ngay?.length || 0, y1 = Y + 340;
  return (
    <div style={{ position: 'absolute', inset: 0, transform: `translateY(${rung(s, c.luc, 11)}px)` }}>
      <NenTren s={s} c={c} t={m} day={860} />
      <The x={X} y={Y} w={W} h={316} style={{ padding: '30px 34px', display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
        <Chu co={vua(CH.to, c.tren, W - 80)} style={{ whiteSpace: 'nowrap', textAlign: 'center' }}>{c.tren}</Chu>
        <div style={{ display: 'flex', gap: 14 }}>{(c.ngay || []).map((x: string, i: number) => { const on = k * n > i + 0.3; return <div key={i} style={{ flex: 1, height: 118, borderRadius: 24, background: on ? T[m].c : WH, border: `5px solid ${on ? vien(m) : T.N.c}`, boxSizing: 'border-box', ...mid }}>{on ? <Ico k="check" s={78} col={T[m].on} /> : <Chu co={CH.nhan}>{x}</Chu>}</div>; })}</div>
      </The>
      <The x={X} y={y1} w={W} h={D - y1} t={m} b={9} style={{ overflow: 'hidden' }}>
        {c.anh && <Anh src={c.anh} k={(s - c.t) / (c.het - c.t)} pos={c.pos} style={{ inset: 0 }} />}
        {/* có ảnh: tấm số trồi lên phủ phần dưới, ảnh vẫn còn ở phần trên, không thay cả khung một lúc */}
        <div style={{ position: 'absolute', left: 0, right: 0, bottom: 0, top: c.anh ? 262 : 0, ...mid, paddingBottom: c.anh ? 24 : 64, ...(c.anh ? { background: `linear-gradient(170deg, #FFFCF6 0%, ${T[m].tint} 100%)`, borderTop: `9px solid ${vien(m)}`, transform: `translateY(${((1 - eo(P(s, c.luc - 0.24, 0.24))) * 440).toFixed(1)}px)` } : {}) }}>
          <div style={{ textAlign: 'center', ...dap(s, c.luc, 1.6) }}><Chu co={vua(c.anh ? 270 : 400, c.gia_tri, W - 150)} mau={dam(m)} style={{ lineHeight: c.anh ? 0.94 : 0.98, letterSpacing: c.anh ? -9 : -14, whiteSpace: 'nowrap' }}>{c.gia_tri}</Chu><Chu co={vua(c.anh ? 100 : CH.hero - 14, c.don_vi, 2 * (PHAI - 540) - 20)} style={{ whiteSpace: 'nowrap' }}>{c.don_vi}</Chu></div>
        </div>
      </The>
    </div>
  );
};

/** hoá đơn dài. tieu_de, dong: [{ten, gia, mau, luc?}], tong: {ten, gia, luc} */
const HoaDon: React.FC<KP> = ({ s, c }) => {
  const ho = 'polygon(0 0,100% 0,100% 97%,' + Array.from({ length: 24 }, (_, i) => `${(100 - ((i + 0.5) / 24) * 100).toFixed(2)}% ${i % 2 ? 97 : 100}%`).join(',') + ',0 97%)';
  const h = (D - Y - 190 - 40) / c.dong.length;
  return (
    <>
      <NenTren s={s} c={c} t="B" day={980} />
      <div style={{ ...abs(X, Y, W, D - Y), filter: 'drop-shadow(0 16px 26px rgba(70,45,20,0.24))' }}>
        <div style={{ width: '100%', height: '100%', background: WH, clipPath: ho }}>
          <div style={{ height: 180, background: T.B.c, ...mid, gap: 26 }}><Ico k="doc" s={104} col={T.B.on} /><Chu co={vua(CH.to, c.tieu_de, W - 220)} mau={T.B.on}>{c.tieu_de}</Chu></div>
          {c.dong.map((d: any, i: number) => (
            <div key={i} style={{ height: h, margin: '0 40px', borderBottom: i < c.dong.length - 1 ? `5px dashed ${T.N.c}` : 'none', display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 20, paddingRight: i === c.dong.length - 1 ? 1032 - PHAI - 40 : 0 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 28 }}>{d.logo && <LogoVuong src={d.logo} s={132} />}<Chu co={Math.min(...c.dong.map((z: any) => vua(CH.tieu_de, z.ten, 430)))} style={{ whiteSpace: 'nowrap' }}>{d.ten}</Chu></div>
              {s < (d.luc ?? -9) - 0.13 ? <div style={{ background: T.N.tint, borderRadius: 26, padding: '8px 40px 14px' }}><Chu co={CH.tieu_de} mau={T.N.dk} style={{ opacity: 0.55 }}>?</Chu></div> : <div style={{ background: T[d.mau as Tone].tint, borderRadius: 26, padding: '8px 26px 14px', transformOrigin: 'right center', ...(d.luc === undefined ? {} : dap(s, d.luc, 1.18)) }}><Chu co={CH.tieu_de} mau={T[d.mau as Tone].dk} style={{ whiteSpace: 'nowrap' }}>{d.gia}</Chu></div>}
            </div>
          ))}
        </div>
      </div>
    </>
  );
};

/** ô câu lệnh để chép: chữ gõ dần. nhan, lenh, go: {luc, giay} · the: [{anh|hinh, chu, luc?, mau}] 1–2 thẻ dưới, thẻ sau vào thì thẻ trước thu lại */
const Lenh: React.FC<KP> = ({ s, c }) => {
  const h = 560, y2 = Y + h + 26, n = Math.round(c.lenh.length * P(s, c.go.luc, c.go.giay)), q = c.the[1] ? eio(P(s, c.the[1].luc - 0.12, 0.3)) : 0, w1 = lerp(W, (W - 26) / 2, q), xong = s >= c.go.luc + c.go.giay;
  return (
    <>
      <NenTren s={s} c={c} t="G" day={780} />
      <div style={{ ...abs(X, Y, W, h), background: WH, border: `7px solid ${INK}`, borderRadius: 40, boxSizing: 'border-box', boxShadow: SH, overflow: 'hidden' }}>
        <div style={{ height: 124, background: INK, display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '0 22px 0 38px' }}>
          <Chu co={CH.than} mau="#FFF">{c.nhan}</Chu>
          <div style={{ visibility: c.nut === '' ? 'hidden' : undefined, background: xong ? T.G.c : A, borderRadius: 22, padding: '8px 28px 14px', transform: `scale(${nhip(s, c.go.luc + c.go.giay, 0.12)})` }}><Chu co={CH.nhan} mau={xong ? T.G.on : T.A.on}>{c.nut ?? 'Chép'}</Chu></div>
        </div>
        <Chu co={c.co || CH.tieu_de} style={{ padding: '32px 38px', lineHeight: 1.32, textWrap: 'wrap' as any }}><span>{c.lenh.slice(0, n)}</span><span style={{ color: A, opacity: xong && Math.floor(s * 2) % 2 ? 0 : 1 }}>|</span><span style={{ color: '#CFC5B4' }}>{c.lenh.slice(n)}</span></Chu>
      </div>
      {c.the.map((x: any, i: number) => (i === 1 && q <= 0 ? null : (
        <div key={i} style={{ ...abs(i ? X + W - (W - 26) / 2 + (1 - q) * 560 : X, y2, i ? (W - 26) / 2 : w1, D - y2), borderRadius: 40, overflow: 'hidden', border: `7px solid ${vien(x.mau)}`, boxSizing: 'border-box', background: T[x.mau as Tone].tint, boxShadow: SH }}>
          {x.anh ? <Anh src={x.anh} k={(s - c.t) / (c.het - c.t)} pos={x.pos} style={{ inset: 0 }} /> : <div style={{ ...abs(0, 120, (W - 26) / 2 - 14, D - y2 - 134), ...mid }}><SlideMau s={s} luc={x.luc} /></div>}
          <div style={{ ...abs(0, 0, '100%' as any, 124), background: T[x.mau as Tone].c, ...mid }}><Chu co={vua(lerp(CH.tieu_de, CH.than, q), x.chu, (W - 26) / 2 - 50)} mau={T[x.mau as Tone].on} style={{ whiteSpace: 'nowrap' }}>{x.chu}</Chu></div>
        </div>
      )))}
    </>
  );
};
const SlideMau: React.FC<{ s: number; luc: number }> = ({ s, luc }) => <div style={{ width: 340, height: 226, background: WH, borderRadius: 18, border: `6px solid ${INK}`, padding: 24, boxSizing: 'border-box' }}>
  <div style={{ height: 30, width: 190 * eo(P(s, luc, 0.4)), background: A, borderRadius: 9 }} /><div style={{ display: 'flex', gap: 18, alignItems: 'flex-end', height: 118, marginTop: 16 }}>{[0.45, 0.7, 1].map((h, i) => <div key={i} style={{ flex: 1, height: `${h * 100 * eo(P(s, luc + 0.1 + i * 0.1, 0.4))}%`, background: [T.B.c, T.Y.c, T.G.c][i], borderRadius: 8 }} />)}</div></div>;

const Hinh: React.FC<{ k: string; s: number; col: string }> = ({ k, s, col }) => (k === 'tai' ? <svg width={s} height={s} viewBox="0 0 48 48"><path d="M24 6 V30 M13 20 L24 31 L35 20 M7 34 V41 H41 V34" fill="none" stroke={col} strokeWidth={4} strokeLinecap="round" strokeLinejoin="round" /></svg> : <Ico k={k} s={s} col={col} />);
/** hai cột được / không được. Cột có luc thì trước lúc đọc tới chỉ là dấu hỏi, không lộ câu trả lời. tieu_de, trai, phai: {ten, mau, o: [{hinh, chu, luc?}]} */
const HaiCot: React.FC<KP> = ({ s, c }) => {
  const g = 26, w = (W - g) / 2, y0 = Y + 176;
  const cot = (k: any, x: number, dau: string) => { const no = k.o.length === 1, bat = k.luc === undefined ? 1 : P(s, k.luc - 0.08, 0.14); return s < (k.luc ?? -9) - 0.08 ? <The key={x} x={x} y={y0} w={w} h={D - y0} t="N" b={5} style={mid}><Chu co={300} mau={T.N.dk} style={{ opacity: 0.55 }}>?</Chu></The> : (
    <The x={x} y={y0} w={w} h={D - y0} t={k.mau} b={bat ? 8 : 4} style={{ overflow: 'hidden', transform: `translateX(${k.luc === undefined ? 0 : rung(s, k.luc, 10)}px)` }}>
      <div style={{ height: 150, background: T[k.mau as Tone].c, ...mid, gap: 16 }}><Chu co={vua(CH.tieu_de, k.ten, w - 60)} mau={T[k.mau as Tone].on} style={{ whiteSpace: 'nowrap' }}>{k.ten}</Chu></div>
      <div style={{ height: D - y0 - 150 - 90, display: 'flex', flexDirection: 'column', justifyContent: 'space-evenly', padding: '16px 0' }}>
        {k.o.map((o: any, i: number) => <div key={i} style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 6, transform: `scale(${o.luc === undefined ? 1 : nhip(s, o.luc, 0.12)})` }}>
          <div style={{ position: 'relative' }}>{o.anh ? <Anh src={o.anh} k={(s - c.t) / (c.het - c.t)} pos={o.pos} style={{ position: 'relative', width: w - 60, height: no ? 480 : c.viDu ? 215 : 235, borderRadius: 28, border: `5px solid ${vien(k.mau)}`, boxSizing: 'border-box' }} /> : <Hinh k={o.hinh} s={no ? 290 : 180} col={T[k.mau as Tone].dk} />}{o.luc !== undefined && s >= o.luc - 0.13 && <div style={{ position: 'absolute', right: o.anh ? 12 : no ? -30 : -52, bottom: o.anh ? 12 : -4, ...dap(s, o.luc, 1.8) }}><Vong so={dau === 'x' ? <svg width={80} height={80} viewBox="0 0 48 48"><path d="M10 10 L38 38 M38 10 L10 38" stroke={T[k.mau as Tone].on} strokeWidth={9} strokeLinecap="round" /></svg> : <Ico k="check" s={66} col={T[k.mau as Tone].on} />} s={no ? 130 : 92} t={k.mau} /></div>}</div>
          <Chu co={vua(CH.tieu_de, o.chu, w - 50)} style={{ whiteSpace: 'nowrap' }}>{o.chu}</Chu></div>)}
      </div>
    </The>); };
  return <><NenTren s={s} c={c} t="Y" day={760} /><Bang x={X} y={Y} w={W} h={150} t="Y" chu={c.tieu_de} co={CH.to} />{cot(c.trai, X, 'v')}{cot(c.phai, X + w + g, 'x')}</>;
};

/** đồng hồ mức: thanh đầy dần tới vạch rồi ngưng. tieu_de, vach: {chu, luc}, ngung: {chu, luc} */
const ThanhMuc: React.FC<KP> = ({ s, c }) => {
  const k = P(s, c.t + 0.1, c.ngung.luc - c.t - 0.1), d = 0.3 + 0.46 * k, y0 = Y + 176, h = D - y0, het = s >= c.ngung.luc;
  return (
    <div style={{ position: 'absolute', inset: 0, transform: `translateX(${rung(s, c.ngung.luc, 10)}px)` }}>
      <NenTren s={s} c={c} t="A" day={800} />
      <Bang x={X} y={Y} w={W} h={150} t="G" chu={c.tieu_de} co={CH.to} />
      <The x={X} y={y0} w={W} h={h} t={het ? 'A' : 'G'} b={9} style={{ overflow: 'hidden' }}>
        <div style={{ ...abs(0, 0, W, h), top: `${(1 - d) * 100}%`, background: het ? T.A.mid : `linear-gradient(180deg, ${T.G.mid} 0%, ${XANH} 100%)`, borderTop: `10px solid ${het ? T.A.c : T.G.dk}` }} />
        <div style={{ ...abs(0, h * 0.24 - 8, W, 0), borderTop: `10px dashed ${A}` }} />
        <div style={{ ...abs(34, 34), transformOrigin: 'left top', ...dap(s, c.vach.luc, 1.4) }}><Chu co={CH.tieu_de} mau={T.A.dk}>{c.vach.chu}</Chu></div>
        <div style={{ ...abs(0, h * (het ? 0.3 : 0.72), W - 18, h * (het ? 0.44 : 0.22)), ...mid }}>{het ? <div style={dap(s, c.ngung.luc, 1.6)}><Chu co={vua(150, c.ngung.chu, W - 130)} mau={A}>{c.ngung.chu}</Chu></div> : <Chu co={vua(150, c.dang, 2 * (PHAI - 540) - 20)} mau={T.G.dk}>{c.dang}</Chu>}</div>
      </The>
    </div>
  );
};

/** sơ đồ đi từ trên xuống. o: [{chu, hinh, mau, luc?}] (3 ô), mũi tên chạy theo lời */
const SoDo: React.FC<KP> = ({ s, c }) => {
  const n = c.o.length, g = 84, h = (D - Y - g * (n - 1)) / n;
  return (
    <>
      <NenTren s={s} c={c} t="G" day={840} />
      {c.o.map((o: any, i: number) => { const w = [W, W - 70, RONG_DUOI - 20][i] ?? RONG_DUOI, y = Y + i * (h + g), on = o.luc === undefined ? 1 : eo(P(s, o.luc - 0.06, 0.2)), t = o.mau as Tone, sau = c.o[i + 1], m = sau ? eo(P(s, sau.luc - 0.35, 0.3)) : 0, net = NEN_SAM && y + h + g <= 840 ? T.Y.c : INK; return (
        <React.Fragment key={i}>
          <div style={{ ...abs(X, y, w, h), borderRadius: 40, boxSizing: 'border-box', border: `8px solid ${vien(t)}`, background: on > 0.5 ? T[t].c : WH, boxShadow: SH, overflow: 'hidden', display: 'flex', alignItems: 'center', gap: 38, padding: o.anh ? '0 30px 0 0' : '0 46px', transform: `scale(${o.luc === undefined ? 1 : nhip(s, o.luc, 0.06)})` }}>
            {o.anh ? <Anh src={o.anh} k={(s - c.t) / (c.het - c.t)} pos={o.pos} style={{ position: 'relative', width: Math.min(h, 340), height: '100%', flex: 'none' }} /> : <Hinh k={o.hinh} s={150} col={on > 0.5 ? T[t].on : dam(t)} />}<Chu co={vua(CH.hero - 14, o.chu, w - (o.anh ? 430 : 310))} mau={on > 0.5 ? T[t].on : INK} style={{ whiteSpace: 'nowrap' }}>{o.chu}</Chu>
          </div>
          {sau && <svg style={{ ...abs(X + 80, y + h + 4), overflow: 'visible' }} width={90} height={g - 8} viewBox="0 0 90 76">{m > 0 && <path d={`M45 0 V${(50 * m).toFixed(1)}`} stroke={net} strokeWidth={16} strokeLinecap="round" />}{m > 0.6 && <path d="M16 40 L45 72 L74 40" fill="none" stroke={net} strokeWidth={16} strokeLinecap="round" strokeLinejoin="round" />}</svg>}
        </React.Fragment>); })}
    </>
  );
};

/** điện thoại đang mở nhóm hỏi đáp, vẽ bằng màu của kênh: chỉ là hình minh hoạ, không giống ứng dụng nào */
const DienThoai: React.FC<{ h: number; chu: string }> = ({ h, chu }) => {
  const w = h * 0.62, u = h / 470, o = (i: number, ben: 'left' | 'right', nen: string, dau: React.ReactNode, vach: string) => (
    <div style={{ position: 'absolute', [ben]: 16 * u, top: (chu ? 100 + i * 108 : 38 + i * 132) * u, width: 218 * u, height: 88 * u, background: nen, border: `${5 * u}px solid ${INK}`, borderRadius: 22 * u, boxSizing: 'border-box', display: 'flex', alignItems: 'center', gap: 14 * u, padding: `0 ${16 * u}px` }}>
      {dau}<div style={{ flex: 1 }}><div style={{ height: 11 * u, borderRadius: 9, background: vach }} /><div style={{ height: 11 * u, width: '64%', marginTop: 12 * u, borderRadius: 9, background: vach }} /></div>
    </div>);
  const hoi = <div style={{ fontSize: 58 * u, lineHeight: 1, fontWeight: 900, color: A }}>?</div>;
  return <div style={{ position: 'relative', width: w, height: h, borderRadius: 48 * u, background: T.N.tint, border: `${10 * u}px solid ${INK}`, boxSizing: 'border-box', overflow: 'hidden' }}>
    {chu && <div style={{ height: 78 * u, background: T.B.c, ...mid }}><Chu co={44 * u} mau={T.B.on}>{chu}</Chu></div>}
    {o(0, 'left', WH, hoi, T.N.c)}{o(1, 'right', T.G.c, <Ico k="check" s={48 * u} col={T.G.on} />, T.G.on)}{o(2, 'left', WH, hoi, T.N.c)}
  </div>;
};
/** chữ dài thì xếp hai dòng dài gần bằng nhau để được to hơn */
const haiDong = (chu: string, co: number, w: number): [string[], number] => {
  const t = chu.split(' '), cat = t.slice(1).map((_, i) => [t.slice(0, i + 1).join(' '), t.slice(i + 1).join(' ')]), do2 = (d: string[]) => Math.min(...d.map((x) => vua(co, x, w)));
  const tot = cat.reduce((a, b) => (do2(b) > do2(a) ? b : a), [chu]);
  return do2(tot) > do2([chu]) * 1.15 ? [tot, do2(tot)] : [[chu], do2([chu])];
};
/** cảnh mời: thẻ nhóm (tiêu đề, tên nhóm, ảnh) và khung bình luận có dòng ghim, mũi tên chỉ xuống. ben: ảnh nằm bên nào · dang: khung bình luận ở dưới hay ở trên.
    tieu_de, nhom, anh?, ghim: {chu, luc}, mui: {luc}. nhom, khung, nhan, ghim.chu, chu_may để "" thì tắt, chữ còn lại phóng to cho đầy thẻ. Khung nào nằm dưới thì hẹp lại để chừa cột nút */
const MoiNhom: React.FC<KP> = ({ s, c }) => {
  const tren = c.dang === 'tren', hb = tren ? 430 : 449, hn = D - Y - 24 - hb, yn = tren ? Y + hb + 24 : Y, yb = tren ? Y : Y + hn + 24;
  const wn = tren ? RONG_DUOI : W, q = P(s, c.mui.luc, 0.2), nh = Math.sin(Math.max(0, s - c.mui.luc) * 9) * 12, trai = c.ben === 'trai', ha = hn - 66, wa = c.anh ? Math.round(ha * 0.72) : Math.round(ha * 0.62), wc = wn - wa - 104;
  const khung = c.khung ?? 'Bình luận', nhan = c.nhan ?? 'Dòng ghim đầu tiên', coHop = !!(nhan || c.ghim.chu);
  const dong = (chu: string, co: number, w: number, mau: string) => { const [d, to] = haiDong(chu, co, w); return d.map((x, i) => <Chu key={i} co={to} mau={mau} style={{ whiteSpace: 'nowrap' }}>{x}</Chu>); };
  const hinh = <div style={{ flex: 'none', transform: `rotate(${((trai ? -4 : 4) * (1 - eo(P(s, c.t, 0.5)))).toFixed(2)}deg) scale(${nhip(s, c.ghim.luc, 0.05)})` }}>{c.anh ? <Anh src={c.anh} k={(s - c.t) / (c.het - c.t)} pos={c.pos} style={{ position: 'relative', width: wa, height: ha, borderRadius: 34, border: `6px solid ${A}`, boxSizing: 'border-box' }} /> : <DienThoai h={ha} chu={c.chu_may ?? 'Hỏi đáp'} />}</div>;
  return (
    <>
      <NenTren s={s} c={c} t="A" day={NEN_SAM && !tren ? yb + 8 : 980} />
      <The x={X} y={yn} w={wn} h={hn} t="A" b={8} style={{ overflow: 'hidden', display: 'flex', flexDirection: trai ? 'row-reverse' : 'row', alignItems: 'center', justifyContent: 'space-between', padding: '0 34px', gap: 20 }}>
        <div style={{ width: wc }}>
          {c.tieu_de.map((d: string, i: number) => <Chu key={i} co={Math.min(...c.tieu_de.map((z: string) => vua(CH.hero, z, wc)))} mau={i ? A : INK} style={{ whiteSpace: 'nowrap' }}>{d}</Chu>)}
          {c.nhom && <Chu co={CH.nhan} mau={SUB} style={{ marginTop: 18, lineHeight: 1.22 }}>{c.nhom}</Chu>}
        </div>
        {hinh}
      </The>
      <div style={{ ...abs(X, yb, RONG_DUOI, hb), ...card('B', 7), borderRadius: 40, padding: '26px 34px', display: 'flex', flexDirection: 'column', gap: 18, transform: `scale(${nhip(s, c.ghim.luc, 0.05)})` }}>
        {!coHop ? <div style={{ flex: 1, ...mid, flexDirection: 'column', gap: 14 }}><Ico k="chat" s={104} col={T.B.c} />{dong(khung, 100, RONG_DUOI - 90, A)}</div> : <>
          {khung && <div style={{ display: 'flex', alignItems: 'center', gap: 20 }}><Ico k="chat" s={84} col={T.B.c} /><Chu co={vua(CH.than, khung, RONG_DUOI - 200)} style={{ whiteSpace: 'nowrap' }}>{khung}</Chu></div>}
          <div style={{ flex: 1, background: WH, border: `6px solid ${A}`, borderRadius: 30, display: 'flex', flexDirection: 'column', justifyContent: 'center', padding: '0 30px', gap: 8 }}>
            {nhan && <Chu co={c.ghim.chu ? CH.nhan : CH.tieu_de} mau={SUB}>{nhan}</Chu>}
            {c.ghim.chu && <div style={{ display: 'flex', alignItems: 'center', gap: 22 }}><Ico k="link" s={nhan ? 90 : 120} col={A} /><div>{nhan ? <Chu co={vua(CH.to, c.ghim.chu, 560)} mau={A} style={{ whiteSpace: 'nowrap' }}>{c.ghim.chu}</Chu> : dong(c.ghim.chu, 104, 530, A)}</div></div>}
          </div></>}
      </div>
      <svg width={116} height={230} viewBox="0 0 116 230" style={{ ...abs(PHAI + 14, (tren ? yb + 90 : NUT.y - 262) + nh), overflow: 'visible', opacity: cl(q * 3) }}><path d="M58 8 V196 M14 148 L58 204 L102 148" fill="none" stroke={NEN_SAM && tren ? T.Y.c : A} strokeWidth={26} strokeLinecap="round" strokeLinejoin="round" /></svg>
    </>
  );
};

export const KIEU: Record<string, React.FC<KP>> = { anh_tran: AnhTran, luoi_logo: LuoiLogo, ten_lon: TenLon, man_hinh: ManHinh, buoc: Buoc, hang_khoa: HangKhoa, so_to: SoTo, hoa_don: HoaDon, lenh: Lenh, hai_cot: HaiCot, thanh_muc: ThanhMuc, so_do: SoDo, moi_nhom: MoiNhom };
