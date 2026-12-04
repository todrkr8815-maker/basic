// 돼지 옆모습 부위 지도 (머리 왼쪽). pigSVG({highlight:['moksal'], labels:true, specials:true})
const PIG_PARTS = {
  moksal:   { name: "목살",   color: "#E07A5F", poly: "200,0 400,0 400,262 200,262" , lx: 318, ly: 215 },
  apdari:   { name: "앞다리", color: "#E9B04A", poly: "200,262 400,262 400,600 200,600", lx: 330, ly: 350 },
  deungsim: { name: "등심",   color: "#C44536", poly: "400,0 770,0 770,240 400,240", lx: 585, ly: 200 },
  ansim:    { name: "안심",   color: "#7B2D26", poly: "560,240 770,240 770,286 560,286", lx: 665, ly: 272, small: true },
  galbi:    { name: "갈비",   color: "#9C6644", poly: "400,240 560,240 560,345 400,345", lx: 480, ly: 305 },
  samgyeop: { name: "삼겹살", color: "#EE9A8F", poly: "400,345 560,345 560,286 770,286 770,600 400,600", lx: 590, ly: 395 },
  dwitdari: { name: "뒷다리", color: "#81A88B", poly: "770,0 1000,0 1000,600 770,600", lx: 850, ly: 310 },
};

const PIG_BODY = "M 236 196 C 300 146 450 132 610 134 C 760 136 858 142 902 212 C 934 266 928 352 884 404 L 862 418 L 864 512 L 798 512 L 792 432 C 700 446 480 450 368 434 L 360 512 L 294 512 L 288 420 C 252 398 236 356 232 314 Z";
const PIG_HEAD = "M 262 206 C 236 168 196 162 160 184 C 128 204 102 232 80 246 L 58 254 C 48 278 50 304 62 318 L 84 322 C 122 348 186 372 250 360 C 276 330 282 250 262 206 Z";
const PIG_EAR = "M 196 176 L 214 118 L 250 186 Z";

function pigSVG(opt = {}) {
  const hl = opt.highlight || null;          // null = 전부 색칠
  const showLabels = opt.labels !== false;
  const specials = opt.specials !== false;
  const id = "pc" + Math.random().toString(36).slice(2, 7);
  let s = `<svg viewBox="40 100 900 430" xmlns="http://www.w3.org/2000/svg" style="width:100%;height:auto;display:block">
  <defs><clipPath id="${id}"><path d="${PIG_BODY}"/></clipPath></defs>`;
  // 꼬리
  s += `<path d="M 904 222 c 22 -6 30 -30 14 -40 c -14 -8 -26 8 -12 18 c 10 7 24 0 30 -10" fill="none" stroke="#5B524A" stroke-width="7" stroke-linecap="round"/>`;
  // 머리·귀 (부위 아님)
  s += `<path d="${PIG_HEAD}" fill="#D8CEC2" stroke="#5B524A" stroke-width="5" stroke-linejoin="round"/>`;
  s += `<path d="${PIG_EAR}" fill="#CBBFB1" stroke="#5B524A" stroke-width="5" stroke-linejoin="round"/>`;
  s += `<circle cx="168" cy="226" r="9" fill="#3A332D"/>`;
  s += `<ellipse cx="66" cy="286" rx="9" ry="16" fill="#B7A999" stroke="#5B524A" stroke-width="4"/>`;
  // 부위
  s += `<g clip-path="url(#${id})">`;
  for (const [k, p] of Object.entries(PIG_PARTS)) {
    const on = !hl || hl.includes(k);
    s += `<polygon points="${p.poly}" fill="${on ? p.color : "#E7DFD5"}" stroke="#FFFDF9" stroke-width="5"/>`;
  }
  // 족 (발끝)
  s += `<rect x="280" y="488" width="100" height="40" fill="#BDB1A4"/><rect x="785" y="488" width="100" height="40" fill="#BDB1A4"/>`;
  s += `</g>`;
  s += `<path d="${PIG_BODY}" fill="none" stroke="#5B524A" stroke-width="6" stroke-linejoin="round"/>`;
  if (opt.spine) {
    s += `<path d="M 262 200 C 320 168 450 160 610 162 C 740 164 840 170 884 222" fill="none" stroke="#231F1C" stroke-width="14" stroke-dasharray="20 10" stroke-linecap="round"/>`;
  }
  if (showLabels) {
    for (const [k, p] of Object.entries(PIG_PARTS)) {
      const on = !hl || hl.includes(k);
      if (!on && hl) continue;
      const ts = opt.textScale || 1;
      const fs = (p.small ? 22 : 34) * ts;
      const fill = (k === "samgyeop" || k === "apdari" || k === "dwitdari") ? "#231F1C" : "#FFFDF9";
      s += `<text x="${p.lx}" y="${p.ly}" text-anchor="middle" font-family="Pretendard" font-weight="800" font-size="${fs}" fill="${fill}">${p.name}</text>`;
    }
  }
  if (specials) {
    const sp = opt.specialList || [
      { t: "항정살", x: 274, y: 300, tx: 150, ty: 420, anchor: "middle" },
      { t: "가브리살", x: 402, y: 160, tx: 402, ty: 122, anchor: "middle" },
      { t: "갈매기살", x: 540, y: 352, tx: 500, ty: 482, anchor: "middle" },
      { t: "등뼈", x: 700, y: 150, tx: 740, ty: 122, anchor: "middle" },
    ];
    for (const d of sp) {
      s += `<line x1="${d.x}" y1="${d.y}" x2="${d.tx}" y2="${d.ty + (d.ty > d.y ? -24 : 8)}" stroke="#231F1C" stroke-width="3"/>`;
      s += `<circle cx="${d.x}" cy="${d.y}" r="${11 * (opt.textScale || 1)}" fill="${opt.textScale ? "#B8402C" : "#FFFDF9"}" stroke="#231F1C" stroke-width="4"/>`;
      s += `<text x="${d.tx}" y="${d.ty}" text-anchor="${d.anchor}" font-family="Pretendard" font-weight="700" font-size="${25 * (opt.textScale || 1)}" fill="#231F1C">${d.t}</text>`;
    }
  }
  s += `</svg>`;
  return s;
}
