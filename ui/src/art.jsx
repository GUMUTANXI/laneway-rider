import React from "react";
const paths = {
  next: "M9 5l7 7-7 7",
  back: "M15 5l-7 7 7 7",
  arrow: "M4 12h16m-6-6 6 6-6 6",
  check: "m4 12 5 5L20 6",
  close: "M5 5l14 14M5 19 19 5",
  call: "M6 3h3l1 5-2 2c1 3 3 5 6 6l2-2 5 1v3a3 3 0 0 1-3 3C10 21 3 14 3 6a3 3 0 0 1 3-3",
  human:
    "M4 12a8 8 0 1 1 16 0M6 11H4a1 1 0 0 0-1 1v4a1 1 0 0 0 1 1h3v-6Zm12 0h2a1 1 0 0 1 1 1v4a1 1 0 0 1-1 1h-3v-6Zm1 6a4 4 0 0 1-4 4h-3",
  send: "M12 19V5m-6 6 6-6 6 6",
  person: "M16 8a4 4 0 1 1-8 0 4 4 0 0 1 8 0ZM4 21a8 7 0 1 1 16 0",
  flag: "M5 21V4c4-4 9 4 15 0v10c-6 4-11-4-15 0",
  mic: "M9 6a3 3 0 0 1 6 0v6a3 3 0 0 1-6 0Zm-4 5a7 7 0 1 0 14 0m-7 7v3",
  time: "M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM12 7v5l3 2",
  location: "M12 22S4 15 4 10a8 8 0 0 1 16 0c0 5-8 12-8 12Zm2.5-12a2.5 2.5 0 1 1-5 0 2.5 2.5 0 0 1 5 0Z",
  safe: "M12 2 4 5v6c0 6 8 11 8 11s8-5 8-11V5Zm-4 10 3 3 5-6",
  calendar: "M5 5h14q2 0 2 2v12q0 2-2 2H5q-2 0-2-2V7q0-2 2-2ZM7 3v4m10-4v4M3 10h18m-13 5 3 3 5-5",
  book: "M12 6C10 4 6 4 3 5v14c3-1 7-1 9 1 2-2 6-2 9-1V5c-3-1-7-1-9 1Zm0 0v14",
  tune: "M3 7h4m4 0h10M3 17h10m4 0h4M7 5h4v4H7zM13 15h4v4h-4z",
  copy: "M12 3v12m-5-5 5 5 5-5M4 16v3q0 2 2 2h12q2 0 2-2v-3",
  map: "M3 6l6-3 6 3 6-3v15l-6 3-6-3-6 3zm6-3v15m6-12v15",
  turn: "M4 17V9q0-3 3-3h12m-5-4 5 4-5 4M20 17H7m4-4-4 4 4 4",
  lock: "M6 10h12a2 2 0 0 1 2 2v7q0 2-2 2H6q-2 0-2-2v-7q0-2 2-2Zm1 0V7a5 5 0 0 1 10 0v3m-5 4v3",
  paper: "M5 3h10l4 4v14H5zM15 3v5h4M8 12h8m-8 4h5",
  spark: "M10 3c0 5-3 8-8 8 5 0 8 3 8 8 0-5 3-8 8-8-5 0-8-3-8-8Zm9 0v4m-2-2h4",
  message: "M4 4h16q1 0 1 2v10q0 2-2 2H9l-6 4V6q0-2 1-2Zm3 5h10m-10 4h6",
  signal: "M4 19v-2m5 2v-5m5 5v-8m5 8V5",
  edit: "m5 14 11-11 5 5-11 11-7 2zm9-9 5 5",
};
export function Icon({ name, size = 20 }) {
  return (
    <svg
      className="icon"
      aria-hidden="true"
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d={paths[name]} />
    </svg>
  );
}
function Wheel({ x }) {
  return (
    <g transform={"translate(" + x + " 130)"}>
      <circle r="30" fill="#fffdf2" stroke="#123c35" strokeWidth="6" />
      <circle r="24" fill="none" stroke="#81ae96" strokeWidth="1.3" />
      {[0, 30, 60, 90, 120, 150].map((a) => (
        <path key={a} d="M0-24V24" stroke="#a0b5a1" strokeWidth=".9" transform={"rotate(" + a + ")"} />
      ))}
      <circle r="4.8" fill="#0e4534" />
    </g>
  );
}
export function Rider() {
  return (
    <svg className="rider" viewBox="0 0 250 178" aria-hidden="true">
      <circle cx="172" cy="76" r="63" fill="#ffcb74" />
      <path
        d="M65 46h34q-1-9-11-9-5-14-18-3-10-1-12 7h7m122 14h48q0-12-15-10-3-13-14-10-9 2-10 11-9 0-9 9"
        fill="#fffced"
      />
      <path d="M25 130q40-26 60-17l22-26 20 6 27-17 25 25 23-8 33-20 20 15v68H25" fill="#a3c8a0" />
      <path d="M200 129h55V65h-20v19h-15v21h-20z" fill="#64a993" />
      <path d="M228 90v6m0 6v6m15-32v7m0 10v7" stroke="#d4efc6" strokeWidth="4" />
      <path
        d="M20 163h221M31 170h26m25-1h95m24 0h24"
        fill="none"
        stroke="#6ea287"
        strokeWidth="2.4"
        strokeLinecap="round"
      />
      <ellipse cx="127" cy="161" rx="105" ry="3" fill="#6a977d" opacity=".35" />
      <Wheel x="73" />
      <Wheel x="185" />
      <g strokeLinecap="round" strokeLinejoin="round">
        <path
          d="M103 85 73 130h49l44-39-58 5 14 34m-17-46 18 46m62 0-21-53 14-5"
          fill="none"
          stroke="#154940"
          strokeWidth="5.3"
        />
        <path d="M151 101 124 124M104 87l16 39" stroke="#f37d4c" strokeWidth="7" />
        <path d="M91 84h21M45 91h42l12 14" stroke="#0c342d" strokeWidth="5" fill="none" />
        <path d="M112 84l19 23-1 31" fill="none" stroke="#1c6953" strokeWidth="14" />
        <path d="M126 140h16" stroke="#16443c" strokeWidth="6" />
        <path d="M116 129h14m-8 0-16-16" fill="none" stroke="#123b37" strokeWidth="4" />
        <path d="M110 83 143 95l-30 25" fill="none" stroke="#112f31" strokeWidth="15" />
        <path d="M117 116l-6 5" stroke="#fff5d7" strokeWidth="7" />
        <path d="M109 120l10 10m-13-7 12 10" stroke="#f07d48" strokeWidth="5" />
        <path
          d="M142 30q5-6 14-2l4 13 5 3-3 3q3 8-8 8l-4 7-14-8 6-8Z"
          fill="#d47e50"
          stroke="#133f36"
          strokeWidth="1.8"
        />
        <path d="M139 20q-19 12-2 29l7 1 4-13 11-3-4-13Z" fill="#1b473a" />
        <path d="M145 40q-6-3-4 4l3 2" stroke="#193a33" strokeWidth="1.4" fill="#fca878" />
        <circle cx="156" cy="39" r="1.5" fill="#173831" />
        <path d="M131 38c-5-20 24-29 30-11l7-2 2 4-37 10Z" fill="#fe7a42" stroke="#193d37" strokeWidth="2" />
        <path d="m140 25 9-3" stroke="#ffedc4" strokeWidth="3" />
        <path
          d="M152 58q-4-8-18-13-10-6-19 2L95 72l11 13 21 4 10-17 10 3Z"
          fill="#0e6a52"
          stroke="#143d36"
          strokeWidth="2"
        />
        <path d="M105 58 85 46 71 50l20 5-23 7 27 1 8 7 15-16" fill="#f7834a" />
        <path d="M121 50q-17 19-14 35" stroke="#0c382f" strokeWidth="5" fill="none" />
        <path d="m141 62 10 14 22 0" fill="none" stroke="#da8255" strokeWidth="9" />
        <path d="m136 56 11 15" stroke="#c9ee7a" strokeWidth="13" />
        <path d="M170 77h8" stroke="#163d35" strokeWidth="6" />
        <rect x="40" y="61" width="47" height="30" rx="4" fill="#ff9355" stroke="#184538" strokeWidth="2" />
        <path d="M40 70h47M52 62v28" stroke="#184538" strokeWidth="2" />
        <path d="M61 83l5-8h11l-7 9-3-5-3 5Z" fill="#fffddc" />
        <path d="M35 75H8m21 12H18m13 14H2" stroke="#5f967a" strokeWidth="2" />
      </g>
    </svg>
  );
}
export function MapArt({ index = 0 }) {
  return (
    <svg className="mapArt" viewBox="0 0 338 124" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
      <rect width="338" height="124" fill="#e3e8d7" />
      <path d="M-10 38 46 56 86 7 16-9ZM199 82l49-22 28 59h-83Z" fill="#bfdcaa" />
      <path
        d="M-9 78C40 113 61 112 96 102S175 16 225 19 274 55 356 25"
        stroke="#9cd6d3"
        strokeWidth="21"
        fill="none"
      />
      <g fill="none" stroke="#fffcf1" strokeWidth="7">
        <path d="M-11 34 170 89 340 23M-5 110 72-4m8 135 36-142m46 8 11 129m65 0L211-8m73 4 21 138M130 21l18 37 183 40" />
      </g>
      <path
        d="M50 88 84 62 146 81 183 66 216 74 265 51"
        stroke="#135f48"
        strokeDasharray="4 7"
        strokeWidth="4"
        fill="none"
        strokeLinecap="round"
      />
      <circle cx="50" cy="88" r="8" fill="#126a55" stroke="#fff" strokeWidth="4" />
      <g transform={"translate(" + (265 - index * 7) + " 26)"}>
        <path
          d="M0 28C-8 19-16 13-16 2a16 16 0 1 1 32 0c0 10-10 20-16 26"
          fill="#ec723d"
          stroke="#fffef6"
          strokeWidth="3"
        />
        <circle cy="2" r="6.5" fill="white" />
      </g>
    </svg>
  );
}
