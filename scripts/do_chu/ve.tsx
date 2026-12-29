// scripts/do_chu/do.mjs bó file này: vẽ các khung của khuôn v6 ra HTML (không có cú) và trạng thái cú, kể cả khi thử đặt cú chỗ khác
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { Khuon6 } from '../../remotion-app/src/khuon6/Khuon6';
import { owlState } from '../../remotion-app/src/khuon6/cu';
import { V } from '../../remotion-app/src/khuon6/nen';
const g = globalThis as any;
type Viec = { khung: number[]; tro?: number; thu?: Record<string, unknown>[] };
/** mỗi việc: các khung cần đo; tro + thu = thử từng cách đặt cho trò thứ mấy */
g.RA = (viec: Viec[]) => viec.map((v) => ({
  khung: v.khung.map((f) => { g.KHUNG = f; return renderToStaticMarkup(<Khuon6 />); }),
  cu: (v.thu || [{}]).map((o) => {
    if (v.tro === undefined) return v.khung.map((f) => owlState(f / 30));
    const e = V.tro[v.tro] as any, cu = { ...e };
    Object.assign(e, o);
    const ra = v.khung.map((f) => owlState(f / 30));
    Object.keys(e).forEach((k) => delete e[k]); Object.assign(e, cu);
    return ra;
  }),
}));
