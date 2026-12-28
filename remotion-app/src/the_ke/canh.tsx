// Khuôn the_ke: 13 kiểu cảnh. Mỗi kiểu lấp gần hết vùng thẻ; vật chính có mặt ngay khung đầu của cảnh, phần còn lại hiện đúng lúc đọc ("luc").
import React from 'react';
import { Img, staticFile } from 'remotion';
import { A, abs, Anh, Bang, card, CH, Chu, cl, dap, eio, eo, Ico, INK, KP, lerp, LogoVuong, mid, NenTren, nhip, P, PHAI, RONG_DUOI, rung, SH, SUB, T, The, Tone, vaoTu, Vong, VU, vua, WH } from './chung';

const D = VU.day, X = VU.x, Y = VU.y, W = VU.w;
const tone = (c: any, m: Tone = 'A'): Tone => c.mau || m;

/** ảnh thật tràn khung + thẻ chữ to chồng lên. dong: 1-2 dòng, doi: {dong, luc} thay chữ lúc đọc tới · logo: hàng logo · tem: {chu, luc} · so: {gia_tri, don_vi, luc} */
const AnhTran: React.FC<KP> = ({ s, c }) => {
  const k = (s - c.t) / (c.het - c.t), day = c.logo ? 764 : 860, h = D - day, r = c.tem ? rung(s, c.tem.luc) : 0, m = tone(c);
  const da = c.doi && s >= c.doi.luc - 0.13, dong: string[] = da ? c.doi.dong : c.dong, co = Math.min(...dong.map((x) => vua(c.logo ? CH.hero - 16 : CH.hero, x, W - 90)));
  return (
    <div style={{ position: 'absolute', inset: 0, transform: `translate(${r}px,${-r * 0.6}px)` }}>
      <Anh src={c.anh} k={k} pos={c.pos} style={{ left: -20, top: -20, width: 1120, height: day + 130 }} />
      {c.so && <div style={{ ...abs(X, 330, W, 440), ...mid, justifyContent: c.so.ben === 'phai' ? 'flex-end' : c.so.ben === 'trai' ? 'flex-start' : 'center' }}><div style={{ ...card(m, 8), padding: '4px 56px 14px', borderRadius: 48, textAlign: 'center', ...dap(s, c.so.luc) }}><Chu co={250} mau={T[m].c} style={{ lineHeight: 1.1, letterSpacing: -8 }}>{c.so.gia_tri}</Chu><Chu co={CH.to} style={{ marginTop: -14 }}>{c.so.don_vi}</Chu></div></div>}
      <The x={X} y={day} w={W} h={h} t={m} b={6} style={{ display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: c.logo ? 'flex-start' : 'center', padding: '0 42px', gap: c.logo ? 24 : 12 }}>
        <div style={da ? { textAlign: 'center', ...dap(s, c.doi.luc, 1.35), opacity: 1 } : { textAlign: c.logo ? 'left' : 'center' }}>{dong.map((x, i) => <Chu key={i} co={co} mau={da ? T[m].c : INK} style={{ whiteSpace: 'nowrap', lineHeight: 1.12 }}>{x}</Chu>)}</div>
        {c.logo && <div style={{ display: 'flex', gap: 26 }}>{c.logo.map((l: string, i: number) => <LogoVuong key={i} src={l} s={172} style={{ transform: `scale(${nhip(s, c.logoLuc?.luc !== undefined ? c.logoLuc.luc + i * 0.09 : -9, 0.13)})` }} />)}</div>}
      </The>
      {c.tem && <div style={{ ...abs(X, 420, W, 300), ...mid }}><div style={{ transform: 'rotate(-5deg)' }}><div style={{ background: T[m].c, border: `10px solid ${WH}`, borderRadius: 40, padding: '6px 60px 16px', boxShadow: '0 20px 50px rgba(40,20,10,0.42)', ...dap(s, c.tem.luc, 1.05), opacity: 1 }}><Chu co={vua(200, c.tem.chu, W - 180)} mau="#FFF" style={{ whiteSpace: 'nowrap' }}>{c.tem.chu}</Chu></div></div></div>}
    </div>
  );
};

/** 4 logo có thật, ô nào được đọc tới thì sáng lên. tieu_de, o: [{logo, ten, luc}], doi: {chu, luc, mau} thay tiêu đề */
const LuoiLogo: React.FC<KP> = ({ s, c }) => {
  const g = 26, y0 = Y + 226, h = (D - y0 - g) / 2, w = (W - g) / 2, q = c.doi ? eio(P(s, c.doi.luc - 0.08, 0.2)) : 0;
  return (
    <>
      <NenTren t="B" day={740} />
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

/** một cái tên thật to: logo, tên, địa chỉ trang */
const TenLon: React.FC<KP> = ({ s, c }) => {
  const k = P(s, c.t, 0.42);
  return (
    <>
      <NenTren t="A" day={900} />
      <The x={X} y={Y} w={W} h={D - Y} t="A" b={6} style={{ overflow: 'hidden' }}>
        <div style={{ height: 150, background: WH, borderBottom: `5px solid ${T.A.mid}`, display: 'flex', alignItems: 'center', gap: 24, padding: '0 44px' }}><Ico k="lock" s={62} col={T.G.c} /><Chu co={CH.than + 6}>{c.dia_chi}</Chu></div>
        <div style={{ ...abs(0, 190, W - 12, 480), ...mid }}><LogoVuong src={c.logo} s={440} style={{ transform: `scale(${(lerp(0.72, 1, eo(k)) * nhip(s, c.luc, 0.06)).toFixed(4)}) rotate(${((1 - eo(k)) * -10).toFixed(2)}deg)` }} /></div>
        <div style={{ ...abs(0, 700, RONG_DUOI + 90, 210), ...mid }}><Chu co={vua(170, c.ten, RONG_DUOI - 60)} mau={A} style={{ ...dap(s, c.luc, 1.12) }}>{c.ten}</Chu></div>
      </The>
    </>
  );
};

/** ảnh màn hình thật trong khung trình duyệt, phóng tới đúng nút và khoanh. anh: {src, w, h} · dia_chi · buoc: [{so, chu, luc?}] · xem: [x,y,rộng] lúc đầu, phong: {x,y,rong,luc} · nut: {x,y,w,h,luc}: khoanh nút rồi phóng to chính nút đó (đều là phần của bề ngang/dọc ảnh) */
const ManHinh: React.FC<KP> = ({ s, c }) => {
  const y0 = Y + 196, thanh = 104, w = W - 16, h = D - y0 - thanh - 16, z = eio(P(s, c.phong.luc, 0.5));
  const x = lerp(c.xem[0], c.phong.x, z), y = lerp(c.xem[1], c.phong.y, z), r = lerp(c.xem[2], c.phong.rong, z), px = w / r, py = (px * c.anh.h) / c.anh.w, n = c.nut, q = P(s, n.luc - 0.1, 0.24), q2 = P(s, n.luc + 0.16, 0.24);
  const le = 0.012, ti = c.anh.w / c.anh.h, lw = 640, lp = lw / (n.w + 2 * le), lh = (n.h / ti + 2 * le) * lp; // kính phóng: cắt đúng nút từ ảnh thật, không vẽ lại
  let b = 0; c.buoc.forEach((m: any, i: number) => { if (m.luc === undefined || s >= m.luc - 0.08) b = i; });
  const B = c.buoc[b], bt = B.luc === undefined ? -9 : B.luc;
  return (
    <>
      <NenTren t="B" day={760} />
      <div style={{ ...abs(X, Y, W, 172), background: WH, border: `6px solid ${A}`, borderRadius: 40, boxSizing: 'border-box', boxShadow: SH, overflow: 'hidden' }}>
        <div style={{ height: '100%', display: 'flex', alignItems: 'center', gap: 30, padding: '0 28px', ...(bt < 0 ? {} : vaoTu(s, bt, 0, 130)) }}><Vong so={B.so} s={122} /><Chu co={vua(CH.to, B.chu, W - 230)} style={{ whiteSpace: 'nowrap' }}>{B.chu}</Chu></div>
      </div>
      <div style={{ ...abs(X, y0, W, D - y0), background: INK, borderRadius: 40, border: `8px solid ${INK}`, boxSizing: 'border-box', overflow: 'hidden', boxShadow: SH }}>
        <div style={{ height: thanh, background: '#EFE6D6', display: 'flex', alignItems: 'center', gap: 18, padding: '0 28px' }}><Ico k="lock" s={46} col={T.G.c} /><Chu co={vua(CH.nhan, c.dia_chi, w - 130)} style={{ whiteSpace: 'nowrap', fontWeight: 800 }}>{c.dia_chi}</Chu></div>
        <div style={{ position: 'relative', height: h, overflow: 'hidden' }}>
          <Img src={staticFile(c.anh.src)} style={{ position: 'absolute', left: -x * px, top: -y * py, width: px, height: py }} />
          {q > 0 && <div style={{ ...abs((n.x - x) * px - 20, (n.y - y) * py - 20, n.w * px + 40, n.h * py + 40), border: `12px solid ${T.Y.c}`, borderRadius: 34, boxSizing: 'border-box', boxShadow: '0 0 0 2000px rgba(0,0,0,0.38)', opacity: cl(q * 2), transform: `scale(${(lerp(1.5, 1, eo(q)) * nhip(s, n.luc + 0.3, 0.07)).toFixed(4)})` }} />}
          {q2 > 0 && <div style={{ ...abs((w - lw) / 2, h - lh - 150), width: lw, height: lh, borderRadius: 44, border: `12px solid ${T.Y.c}`, boxSizing: 'content-box', marginLeft: -12, overflow: 'hidden', boxShadow: '0 26px 60px rgba(0,0,0,0.6)', ...vaoTu(s, n.luc + 0.22, 0, -170) }}>
            <Img src={staticFile(c.anh.src)} style={{ position: 'absolute', left: -(n.x - le) * lp, top: -(n.y - le * ti) * lp * c.anh.h / c.anh.w, width: lp, height: (lp * c.anh.h) / c.anh.w, maxWidth: 'none' }} /></div>}
          {q2 > 0 && <svg width={170} height={170} viewBox="0 0 48 48" style={{ ...abs(w / 2 + lw * 0.2, h - 262 + 70 * (1 - eo(q2))), overflow: 'visible', filter: 'drop-shadow(0 8px 12px rgba(0,0,0,0.5))', opacity: cl(q2 * 2) }}><path d="M8 4 L8 38 L17 30 L23 44 L30 41 L24 28 L36 27 Z" fill="#FFF" stroke={INK} strokeWidth={3} strokeLinejoin="round" /></svg>}
        </div>
      </div>
    </>
  );
};

/** các bước đánh số; bước đang nói mở to. o: [{chu, luc?, logo?: [..], bam?: {i, luc}}] ; xong: số bước đã làm lúc vào cảnh */
const Buoc: React.FC<KP> = ({ s, c }) => {
  const n = c.o.length, g = 24, q = c.o.map((o: any, i: number) => { const a = o.luc === undefined ? (i === 0 ? 1 : 0) : eio(P(s, o.luc - 0.05, 0.26)), sau = c.o[i + 1]; return a * (sau?.luc !== undefined ? 1 - eio(P(s, sau.luc - 0.05, 0.26)) : 1); });
  const goc = 196, tong = D - Y - g * (n - 1), mo = tong - goc * (n - 1);
  let y = Y;
  return (
    <>
      <NenTren t="A" day={800} />
      {c.o.map((o: any, i: number) => {
        const h = lerp(goc, mo, q[i]), yy = y, xong = i < (c.xong || 0) || (c.o[i + 1]?.luc !== undefined && s > c.o[i + 1].luc), t: Tone = xong && q[i] < 0.5 ? 'G' : q[i] > 0.5 ? 'A' : 'N'; y += h + g;
        return (
          <The key={i} x={X} y={yy} w={W} h={h} t={t} b={q[i] > 0.5 ? 9 : 5} style={{ overflow: 'hidden' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 32, padding: '0 34px', height: lerp(goc - 10, 214, q[i]) }}>
              <Vong so={xong && q[i] < 0.5 ? <Ico k="check" s={84} col="#FFF" /> : i + 1} s={lerp(116, 140, q[i])} t={t === 'N' ? 'A' : t} mo={t === 'N'} />
              <Chu co={vua(lerp(CH.tieu_de - 6, CH.to, q[i]), o.chu, W - 260)} style={{ whiteSpace: 'nowrap' }}>{o.chu}</Chu>
            </div>
            {o.logo && <div style={{ ...abs(34, 214, W - 90, mo - 262), display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 22, opacity: cl(q[i] * 3 - 2) }}>
              {o.logo.map((l: any, j: number) => { const chon = o.bam && o.bam.i === j && s >= o.bam.luc; return (
                <div key={j} style={{ background: chon ? T.G.tint : WH, border: `${chon ? 9 : 4}px solid ${chon ? T.G.c : T.N.c}`, borderRadius: 30, display: 'flex', alignItems: 'center', gap: 22, padding: '0 20px', transform: `scale(${chon ? nhip(s, o.bam.luc, 0.09) : 1})`, position: 'relative' }}>
                  <LogoVuong src={l.logo} s={104} /><Chu co={Math.min(...o.logo.map((z: any) => vua(CH.than, z.ten, 226)))}>{l.ten}</Chu>
                  {chon && <div style={{ position: 'absolute', right: j % 2 ? 60 : -16, top: -26, ...dap(s, o.bam.luc + 0.04, 1.5) }}><Vong so={<Ico k="check" s={56} col="#FFF" />} s={78} t="G" /></div>}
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
  const y0 = Y + 176, hb = 148, g = 22, h = (D - hb - y0 - g * c.o.length) / c.o.length;
  return (
    <div style={{ position: 'absolute', inset: 0, transform: `translateX(${rung(s, c.khoa.luc, 9)}px)` }}>
      <NenTren t="Y" day={760} />
      <Bang x={X} y={Y} w={W} h={154} t="Y" chu={c.tieu_de} co={CH.to} />
      {c.o.map((o: any, i: number) => { const l = c.khoa.luc + i * 0.08, k = P(s, l, 0.1); return (
        <The key={i} x={X} y={y0 + i * (h + g)} w={W} h={h} t={k > 0 ? 'A' : 'N'} b={k > 0 ? 7 : 5} style={{ display: 'flex', alignItems: 'center', gap: 32, padding: '0 34px' }}>
          <LogoVuong src={o.logo} s={h - 62} style={{ filter: k > 0 ? 'grayscale(1)' : undefined, opacity: k > 0 ? 0.5 : 1 }} />
          <Chu co={Math.min(...c.o.map((z: any) => vua(CH.tieu_de, z.ten, W - h - 240)))} mau={k > 0 ? SUB : INK} style={{ whiteSpace: 'nowrap' }}>{o.ten}</Chu>
          <div style={{ marginLeft: 'auto', ...(k > 0 ? dap(s, l + 0.05, 1.9) : { opacity: 0 }) }}><div style={{ width: 128, height: 128, borderRadius: 34, background: A, ...mid }}><Ico k="lock" s={92} col="#FFF" /></div></div>
        </The>); })}
      {c.bang && <div style={{ ...abs(0, 0, 1080, 1920), ...vaoTu(s, c.bang.luc, -260, 0) }}><Bang x={X} y={D - hb} w={RONG_DUOI} h={hb} t="A" chu={c.bang.chu} co={CH.tieu_de} hinh="card" /></div>}
    </div>
  );
};

/** một con số thật to. tren: dòng dẫn · ngay: nhãn các ô nhỏ được tích lần lượt · gia_tri, don_vi, luc */
const SoTo: React.FC<KP> = ({ s, c }) => {
  const m = tone(c, 'G'), k = P(s, c.t + 0.1, Math.max(0.3, c.luc - c.t - 0.3)), n = c.ngay?.length || 0, y1 = Y + 340;
  return (
    <div style={{ position: 'absolute', inset: 0, transform: `translateY(${rung(s, c.luc, 11)}px)` }}>
      <NenTren t={m} day={860} />
      <The x={X} y={Y} w={W} h={316} style={{ padding: '30px 34px', display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
        <Chu co={vua(CH.to, c.tren, W - 80)} style={{ whiteSpace: 'nowrap', textAlign: 'center' }}>{c.tren}</Chu>
        <div style={{ display: 'flex', gap: 14 }}>{(c.ngay || []).map((x: string, i: number) => { const on = k * n > i + 0.3; return <div key={i} style={{ flex: 1, height: 118, borderRadius: 24, background: on ? T[m].c : WH, border: `5px solid ${on ? T[m].c : T.N.c}`, boxSizing: 'border-box', ...mid }}>{on ? <Ico k="check" s={78} col="#FFF" /> : <Chu co={CH.nhan}>{x}</Chu>}</div>; })}</div>
      </The>
      <The x={X} y={y1} w={W} h={D - y1} t={m} b={9} style={{ overflow: 'hidden' }}>
        {c.anh && <Anh src={c.anh} k={(s - c.t) / (c.het - c.t)} style={{ inset: 0 }} />}
        <div style={{ position: 'absolute', inset: 0, ...mid, paddingBottom: 64, background: c.anh ? `rgba(255,253,249,${(0.9 * P(s, c.luc - 0.1, 0.1)).toFixed(3)})` : undefined }}>
          <div style={{ textAlign: 'center', ...dap(s, c.luc, 1.6) }}><Chu co={vua(400, c.gia_tri, W - 150)} mau={T[m].c} style={{ lineHeight: 0.98, letterSpacing: -14 }}>{c.gia_tri}</Chu><Chu co={vua(CH.hero - 14, c.don_vi, 2 * (PHAI - 540) - 20)}>{c.don_vi}</Chu></div>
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
      <NenTren t="B" day={980} />
      <div style={{ ...abs(X, Y, W, D - Y), filter: 'drop-shadow(0 16px 26px rgba(70,45,20,0.24))' }}>
        <div style={{ width: '100%', height: '100%', background: WH, clipPath: ho }}>
          <div style={{ height: 180, background: T.B.c, ...mid, gap: 26 }}><Ico k="doc" s={104} col="#FFF" /><Chu co={vua(CH.to, c.tieu_de, W - 220)} mau="#FFF">{c.tieu_de}</Chu></div>
          {c.dong.map((d: any, i: number) => (
            <div key={i} style={{ height: h, margin: '0 40px', borderBottom: i < c.dong.length - 1 ? `5px dashed ${T.N.c}` : 'none', display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 20, paddingRight: i === c.dong.length - 1 ? 1032 - PHAI - 40 : 0 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 28 }}>{d.logo && <LogoVuong src={d.logo} s={132} />}<Chu co={Math.min(...c.dong.map((z: any) => vua(CH.tieu_de, z.ten, 430)))} style={{ whiteSpace: 'nowrap' }}>{d.ten}</Chu></div>
              <div style={{ background: T[d.mau as Tone].tint, borderRadius: 26, padding: '8px 26px 14px', ...(d.luc === undefined ? {} : dap(s, d.luc, 1.5)) }}><Chu co={CH.tieu_de} mau={T[d.mau as Tone].dk} style={{ whiteSpace: 'nowrap' }}>{d.gia}</Chu></div>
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
      <NenTren t="G" day={780} />
      <div style={{ ...abs(X, Y, W, h), background: WH, border: `7px solid ${INK}`, borderRadius: 40, boxSizing: 'border-box', boxShadow: SH, overflow: 'hidden' }}>
        <div style={{ height: 124, background: INK, display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '0 22px 0 38px' }}>
          <Chu co={CH.than} mau="#FFF">{c.nhan}</Chu>
          <div style={{ background: xong ? T.G.c : A, borderRadius: 22, padding: '8px 28px 14px', transform: `scale(${nhip(s, c.go.luc + c.go.giay, 0.12)})` }}><Chu co={CH.nhan} mau="#FFF">{c.nut || 'Chép'}</Chu></div>
        </div>
        <Chu co={c.co || CH.tieu_de} style={{ padding: '32px 38px', lineHeight: 1.32, textWrap: 'wrap' as any }}><span>{c.lenh.slice(0, n)}</span><span style={{ color: A, opacity: xong && Math.floor(s * 2) % 2 ? 0 : 1 }}>|</span><span style={{ color: '#CFC5B4' }}>{c.lenh.slice(n)}</span></Chu>
      </div>
      {c.the.map((x: any, i: number) => (i === 1 && q <= 0 ? null : (
        <div key={i} style={{ ...abs(i ? X + W - (W - 26) / 2 + (1 - q) * 560 : X, y2, i ? (W - 26) / 2 : w1, D - y2), borderRadius: 40, overflow: 'hidden', border: `7px solid ${T[x.mau as Tone].c}`, boxSizing: 'border-box', background: T[x.mau as Tone].tint, boxShadow: SH }}>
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
/** hai cột được / không được. tieu_de, trai, phai: {ten, mau, o: [{hinh, chu, luc?}]} */
const HaiCot: React.FC<KP> = ({ s, c }) => {
  const g = 26, w = (W - g) / 2, y0 = Y + 176;
  const cot = (k: any, x: number, dau: string) => { const no = k.o.length === 1, bat = k.luc === undefined ? 1 : P(s, k.luc - 0.08, 0.14); return (
    <The x={x} y={y0} w={w} h={D - y0} t={k.mau} b={bat ? 8 : 4} style={{ overflow: 'hidden', transform: `translateX(${k.luc === undefined ? 0 : rung(s, k.luc, 10)}px)` }}>
      <div style={{ height: 150, background: T[k.mau as Tone].c, ...mid, gap: 16 }}><Chu co={vua(CH.tieu_de, k.ten, w - 60)} mau="#FFF" style={{ whiteSpace: 'nowrap' }}>{k.ten}</Chu></div>
      <div style={{ height: D - y0 - 150 - 90, display: 'flex', flexDirection: 'column', justifyContent: 'space-evenly', padding: '16px 0' }}>
        {k.o.map((o: any, i: number) => <div key={i} style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 6, transform: `scale(${o.luc === undefined ? 1 : nhip(s, o.luc, 0.12)})` }}>
          <div style={{ position: 'relative' }}><Hinh k={o.hinh} s={no ? 290 : 180} col={T[k.mau as Tone].dk} />{o.luc !== undefined && s >= o.luc - 0.13 && <div style={{ position: 'absolute', right: no ? -30 : -52, bottom: -4, ...dap(s, o.luc, 1.8) }}><Vong so={dau === 'x' ? <svg width={80} height={80} viewBox="0 0 48 48"><path d="M10 10 L38 38 M38 10 L10 38" stroke="#FFF" strokeWidth={9} strokeLinecap="round" /></svg> : <Ico k="check" s={66} col="#FFF" />} s={no ? 130 : 92} t={k.mau} /></div>}</div>
          <Chu co={vua(CH.tieu_de, o.chu, w - 50)} style={{ whiteSpace: 'nowrap' }}>{o.chu}</Chu></div>)}
      </div>
    </The>); };
  return <><NenTren t="Y" day={760} /><Bang x={X} y={Y} w={W} h={150} t="Y" chu={c.tieu_de} co={CH.to} />{cot(c.trai, X, 'v')}{cot(c.phai, X + w + g, 'x')}</>;
};

/** đồng hồ mức: thanh đầy dần tới vạch rồi ngưng. tieu_de, vach: {chu, luc}, ngung: {chu, luc} */
const ThanhMuc: React.FC<KP> = ({ s, c }) => {
  const k = P(s, c.t + 0.1, c.ngung.luc - c.t - 0.1), d = 0.3 + 0.46 * k, y0 = Y + 176, h = D - y0, het = s >= c.ngung.luc;
  return (
    <div style={{ position: 'absolute', inset: 0, transform: `translateX(${rung(s, c.ngung.luc, 10)}px)` }}>
      <NenTren t="A" day={800} />
      <Bang x={X} y={Y} w={W} h={150} t="G" chu={c.tieu_de} co={CH.to} />
      <The x={X} y={y0} w={W} h={h} t={het ? 'A' : 'G'} b={9} style={{ overflow: 'hidden' }}>
        <div style={{ ...abs(0, 0, W, h), top: `${(1 - d) * 100}%`, background: het ? T.A.mid : `linear-gradient(180deg, ${T.G.mid} 0%, #B4CB9E 100%)`, borderTop: `10px solid ${het ? T.A.c : T.G.dk}` }} />
        <div style={{ ...abs(0, h * 0.24 - 8, W, 0), borderTop: `10px dashed ${A}` }} />
        <div style={{ ...abs(34, 34), ...dap(s, c.vach.luc, 1.4) }}><Chu co={CH.tieu_de} mau={T.A.dk}>{c.vach.chu}</Chu></div>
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
      <NenTren t="G" day={840} />
      {c.o.map((o: any, i: number) => { const w = [W, W - 70, RONG_DUOI - 20][i] ?? RONG_DUOI, y = Y + i * (h + g), on = o.luc === undefined ? 1 : eo(P(s, o.luc - 0.06, 0.2)), t = o.mau as Tone, sau = c.o[i + 1], m = sau ? eo(P(s, sau.luc - 0.35, 0.3)) : 0; return (
        <React.Fragment key={i}>
          <div style={{ ...abs(X, y, w, h), borderRadius: 40, boxSizing: 'border-box', border: `8px solid ${T[t].c}`, background: on > 0.5 ? T[t].c : WH, boxShadow: SH, display: 'flex', alignItems: 'center', gap: 38, padding: '0 46px', transform: `scale(${o.luc === undefined ? 1 : nhip(s, o.luc, 0.06)})` }}>
            <Ico k={o.hinh} s={150} col={on > 0.5 ? T[t].on : T[t].c} /><Chu co={vua(CH.hero - 14, o.chu, w - 310)} mau={on > 0.5 ? T[t].on : INK} style={{ whiteSpace: 'nowrap' }}>{o.chu}</Chu>
          </div>
          {sau && <svg style={{ ...abs(X + 80, y + h + 4), overflow: 'visible' }} width={90} height={g - 8} viewBox="0 0 90 76">{m > 0 && <path d={`M45 0 V${(50 * m).toFixed(1)}`} stroke={INK} strokeWidth={16} strokeLinecap="round" />}{m > 0.6 && <path d="M16 40 L45 72 L74 40" fill="none" stroke={INK} strokeWidth={16} strokeLinecap="round" strokeLinejoin="round" />}</svg>}
        </React.Fragment>); })}
    </>
  );
};

/** cảnh mời: khung bình luận của kênh, dòng ghim sáng lên, mũi tên chỉ xuống. tieu_de, anh, ghim, chu, luc_ghim: {luc}, mui: {luc} */
const MoiNhom: React.FC<KP> = ({ s, c }) => {
  const y0 = Y + 560, q = P(s, c.mui.luc, 0.2), nh = Math.sin(Math.max(0, s - c.mui.luc) * 9) * 12;
  return (
    <>
      <NenTren t="A" day={980} />
      <The x={X} y={Y} w={W} h={536} t="A" b={8} style={{ overflow: 'hidden', display: 'flex', alignItems: 'center', padding: '0 0 0 44px' }}>
        <div style={{ flex: 1 }}>{c.tieu_de.map((d: string, i: number) => <Chu key={i} co={Math.min(...c.tieu_de.map((z: string) => vua(CH.hero, z, 500)))} mau={i ? A : INK} style={{ whiteSpace: 'nowrap' }}>{d}</Chu>)}</div>
        <Img src={staticFile(c.anh)} style={{ height: 470, flex: 'none', marginRight: 40, transform: `rotate(${(4 - 4 * eo(P(s, c.t, 0.5))).toFixed(2)}deg) scale(${nhip(s, c.ghim.luc, 0.05)})` }} />
      </The>
      <div style={{ ...abs(X, y0, RONG_DUOI, D - y0), ...card('B', 7), borderRadius: 40, padding: '26px 34px', display: 'flex', flexDirection: 'column', gap: 18, transform: `scale(${nhip(s, c.ghim.luc, 0.05)})` }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 20 }}><Ico k="chat" s={84} col={T.B.c} /><Chu co={CH.than}>Bình luận</Chu></div>
        <div style={{ flex: 1, background: WH, border: `6px solid ${A}`, borderRadius: 30, display: 'flex', flexDirection: 'column', justifyContent: 'center', padding: '0 30px', gap: 8 }}>
          <Chu co={CH.nhan} mau={SUB}>{c.nhan}</Chu><div style={{ display: 'flex', alignItems: 'center', gap: 18 }}><Ico k="link" s={90} /><Chu co={vua(CH.to, c.ghim.chu, 560)} mau={A} style={{ whiteSpace: 'nowrap' }}>{c.ghim.chu}</Chu></div>
        </div>
      </div>
      <svg width={116} height={230} viewBox="0 0 116 230" style={{ ...abs(PHAI + 14, y0 + 40 + nh), overflow: 'visible', opacity: cl(q * 3) }}><path d="M58 8 V196 M14 148 L58 204 L102 148" fill="none" stroke={A} strokeWidth={26} strokeLinecap="round" strokeLinejoin="round" /></svg>
    </>
  );
};

export const KIEU: Record<string, React.FC<KP>> = { anh_tran: AnhTran, luoi_logo: LuoiLogo, ten_lon: TenLon, man_hinh: ManHinh, buoc: Buoc, hang_khoa: HangKhoa, so_to: SoTo, hoa_don: HoaDon, lenh: Lenh, hai_cot: HaiCot, thanh_muc: ThanhMuc, so_do: SoDo, moi_nhom: MoiNhom };
