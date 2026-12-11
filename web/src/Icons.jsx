// Small hand-set line icons, one stroke weight, so nothing relies on emoji.
const P = { fill: "none", stroke: "currentColor", strokeWidth: 1.6, strokeLinecap: "round", strokeLinejoin: "round" };
const Svg = ({ size = 18, children, ...rest }) => <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true" {...P} {...rest}>{children}</svg>;

export const Mark = ({ size = 30 }) => (
  <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden="true">
    <rect width="32" height="32" rx="6" fill="var(--green)" />
    <path d="M16 26V15M16 15c-5 0-7-4-7-8 5 0 7 3 7 8Zm0 4c4 0 6-3 6-6.500-4 0-6 2.500-6 6.500Z" fill="none" stroke="var(--on-green)" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);
export const Camera = (p) => <Svg {...p}><path d="M4 8h3l1.500-2h7L17 8h3v11H4Z" /><circle cx="12" cy="13" r="3.200" /></Svg>;
export const Pin = (p) => <Svg {...p}><path d="M12 21s-6-5.500-6-11a6 6 0 1 1 12 0c0 5.500-6 11-6 11Z" /><circle cx="12" cy="10" r="2.200" /></Svg>;
export const Moon = (p) => <Svg {...p}><path d="M20 14.500A8 8 0 0 1 9.500 4 8 8 0 1 0 20 14.500Z" /></Svg>;
export const Sun = (p) => <Svg {...p}><circle cx="12" cy="12" r="4" /><path d="M12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.400 1.400M17.600 17.600 19 19M19 5l-1.400 1.400M6.400 17.600 5 19" /></Svg>;
export const Star = ({ filled, ...p }) => <Svg {...p} fill={filled ? "currentColor" : "none"}><path d="m12 3 2.700 5.600 6.100.9-4.400 4.300 1 6.100L12 17l-5.400 2.900 1-6.100L3.200 9.500l6.100-.9Z" /></Svg>;
export const Link = (p) => <Svg {...p}><path d="M10 14a4 4 0 0 0 5.700 0l3-3a4 4 0 0 0-5.700-5.700l-1 1M14 10a4 4 0 0 0-5.700 0l-3 3a4 4 0 0 0 5.700 5.700l1-1" /></Svg>;
export const Back = (p) => <Svg {...p}><path d="M15 5 8 12l7 7" /></Svg>;
