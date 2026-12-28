import m from '@/data/manicule.json';
export const manicule = m;
const svg = `<svg xmlns='http://www.w3.org/2000/svg' viewBox='${m.viewBox}'><path d='${m.d}'/></svg>`;
export const maniculeCss = `url("data:image/svg+xml,${encodeURIComponent(svg).replace(/'/g, '%27')}")`;
