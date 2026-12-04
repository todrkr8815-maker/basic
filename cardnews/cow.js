// 소 옆모습 부위 지도 (머리 왼쪽). cowSVG({highlight:['deungsim'], labels:true, textScale:1})
// 색은 쓰임새 기준: 구이(빨강 계열) / 국거리(청록) / 찜(갈색) / 불고기·장조림(겨자 계열)
const COW_USE = {
  gui:     { name: "구이",   color: "#C44536" },
  guk:     { name: "국거리", color: "#4E8A8B" },
  jjim:    { name: "찜",     color: "#9C6644" },
  bulgogi: { name: "불고기", color: "#E9B04A" },
};
const COW_PARTS = {
  moksim:   { name: "목심",   use: "bulgogi", color: "#E9B04A", poly: "180,0 372,0 372,282 180,282", lx: 300, ly: 250 },
  apdari:   { name: "앞다리", use: "bulgogi", color: "#F1C978", poly: "180,282 372,282 372,452 180,452", lx: 322, ly: 384 },
  deungsim: { name: "등심",   use: "gui",     color: "#C44536", poly: "372,0 585,0 585,252 372,252", lx: 478, ly: 222 },
  chaekkeut:{ name: "채끝",   use: "gui",     color: "#D9654B", poly: "585,0 725,0 725,252 585,252", lx: 655, ly: 222 },
  udun:     { name: "우둔",   use: "bulgogi", color: "#D99A3A", poly: "725,0 1000,0 1000,292 725,292", lx: 832, ly: 240 },
  seoldo:   { name: "설도",   use: "bulgogi", color: "#EDB95C", poly: "725,292 1000,292 1000,452 725,452", lx: 848, ly: 388 },
  ansim:    { name: "안심",   use: "gui",     color: "#7B2D26", poly: "585,252 760,252 760,292 585,292", lx: 672, ly: 281, small: true },
  galbi:    { name: "갈비",   use: "jjim",    color: "#9C6644", poly: "372,252 585,252 585,292 725,292 725,372 372,372", lx: 520, ly: 330 },
  yangji:   { name: "양지",   use: "guk",     color: "#4E8A8B", poly: "372,372 725,372 725,600 372,600", lx: 548, ly: 422 },
  satae:    { name: "사태",   use: "guk",     color: "#79B0A8", poly: "180,452 372,452 372,600 180,600 M 725,452 1000,452 1000,600 725,600", multi: true },
};

const COW_BODY = "M 246 206 C 320 170 500 160 650 162 C 780 164 860 168 902 206 C 936 244 934 330 906 388 L 892 404 L 892 532 L 842 532 L 834 430 C 720 446 500 450 384 438 L 372 532 L 320 532 L 312 420 C 272 398 252 352 248 300 Z";
const COW_HEAD = "M 272 214 C 244 186 206 180 178 190 L 118 214 C 86 228 72 264 76 300 C 80 330 98 346 124 346 C 160 346 206 352 252 340 C 276 300 284 250 272 214 Z";

function cowSVG(opt = {}) {
  const hl = opt.highlight || null;
  const showLabels = opt.labels !== false;
  const ts = opt.textScale || 1;
  const id = "cc" + Math.random().toString(36).slice(2, 7);
  let s = `<svg viewBox="40 110 920 440" xmlns="http://www.w3.org/2000/svg" style="width:100%;height:auto;display:block">
  <defs><clipPath id="${id}"><path d="${COW_BODY}"/></clipPath></defs>`;
  // 꼬리
  s += `<path d="M 904 214 C 940 250 944 330 930 390" fill="none" stroke="#5B524A" stroke-width="7" stroke-linecap="round"/>`;
  s += `<ellipse cx="930" cy="400" rx="12" ry="20" fill="#5B524A"/>`;
  // 뿔·귀·머리
  s += `<path d="M 214 190 C 206 160 214 136 236 124 C 230 146 232 166 240 184 Z" fill="#EDE4D6" stroke="#5B524A" stroke-width="5" stroke-linejoin="round"/>`;
  s += `<path d="M 250 208 C 280 196 300 200 314 214 C 296 228 272 230 252 222 Z" fill="#CBBFB1" stroke="#5B524A" stroke-width="5" stroke-linejoin="round"/>`;
  s += `<path d="${COW_HEAD}" fill="#D8CEC2" stroke="#5B524A" stroke-width="5" stroke-linejoin="round"/>`;
  s += `<path d="M 76 290 C 78 330 96 346 124 346 C 136 346 140 320 128 300 C 116 284 92 280 76 290 Z" fill="#E7C9BD" stroke="#5B524A" stroke-width="4"/>`;
  s += `<circle cx="174" cy="236" r="9" fill="#3A332D"/>`;
  s += `<ellipse cx="96" cy="312" rx="6" ry="9" fill="#5B524A"/>`;
  // 부위
  s += `<g clip-path="url(#${id})">`;
  const order = ["moksim", "apdari", "deungsim", "chaekkeut", "udun", "seoldo", "galbi", "yangji", "satae", "ansim"];
  for (const k of order) {
    const p = COW_PARTS[k];
    const on = !hl || hl.includes(k);
    const fill = on ? p.color : "#E7DFD5";
    if (p.multi) {
      for (const seg of p.poly.split(" M ")) s += `<polygon points="${seg.replace("M ", "")}" fill="${fill}" stroke="#FFFDF9" stroke-width="5"/>`;
    } else {
      s += `<polygon points="${p.poly}" fill="${fill}" stroke="#FFFDF9" stroke-width="5"/>`;
    }
  }
  s += `<rect x="300" y="514" width="100" height="30" fill="#5B524A"/><rect x="820" y="514" width="100" height="30" fill="#5B524A"/>`;
  s += `</g>`;
  s += `<path d="${COW_BODY}" fill="none" stroke="#5B524A" stroke-width="6" stroke-linejoin="round"/>`;
  if (showLabels) {
    for (const [k, p] of Object.entries(COW_PARTS)) {
      const on = !hl || hl.includes(k);
      if (!on) continue;
      const fs = (p.small ? 22 : 32) * ts;
      const dark = ["apdari", "seoldo", "moksim", "udun", "satae"].includes(k);
      const fill = dark ? "#231F1C" : "#FFFDF9";
      if (k === "satae") {
        s += `<text x="342" y="498" text-anchor="middle" font-family="Pretendard" font-weight="800" font-size="${26 * ts}" fill="${fill}">사태</text>`;
        s += `<text x="864" y="498" text-anchor="middle" font-family="Pretendard" font-weight="800" font-size="${26 * ts}" fill="${fill}">사태</text>`;
        continue;
      }
      s += `<text x="${p.lx}" y="${p.ly}" text-anchor="middle" font-family="Pretendard" font-weight="800" font-size="${fs}" fill="${fill}">${p.name}</text>`;
    }
  }
  s += `</svg>`;
  return s;
}
