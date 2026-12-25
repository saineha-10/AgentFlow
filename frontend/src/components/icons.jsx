import React from 'react'
const paths={
  dashboard:<><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/></>,
  plus:<><rect x="3" y="3" width="18" height="18" rx="4"/><path d="M12 7v10M7 12h10"/></>,
  bot:<><rect x="4" y="7" width="16" height="13" rx="4"/><path d="M12 7V3M9 16h6M2 12v4M22 12v4"/><circle cx="9" cy="11" r=".7"/><circle cx="15" cy="11" r=".7"/></>,
  file:<><path d="M14 2H5v20h14V7zM14 2v5h5M8 12h8M8 16h8"/></>,
  chat:<path d="M21 3H3v14h5v4l5-4h8zM7 8h10M7 12h6"/>,
  history:<path d="M3 11a9 9 0 1 1 2 6M3 11V5M3 11h6M12 7v5l4 2"/>,
  chart:<path d="M3 3v18h18M7 16l4-5 4 2 6-7"/>,
  settings:<><circle cx="12" cy="12" r="3"/><path d="M12 2v4M12 18v4M2 12h4M18 12h4M5 5l3 3M16 16l3 3M19 5l-3 3M8 16l-3 3"/></>,
  branch:<><circle cx="6" cy="4" r="2"/><circle cx="6" cy="20" r="2"/><circle cx="18" cy="6" r="2"/><path d="M6 6v12M6 12c8 0 12 0 12-4"/></>,
  search:<><circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 5 5"/></>,
  bolt:<path d="m13 2-9 12h7l-1 8 10-13h-7z"/>,
  shield:<><path d="M12 2 21 6v6c0 5-9 10-9 10S3 17 3 12V6z"/><path d="m8 12 3 3 5-6"/></>,
  check:<path d="m5 12 4 4L19 6"/>,
  arrow:<path d="M3 12h17m-6-6 6 6-6 6"/>,
  upload:<><path d="M12 16V3M7 8l5-5 5 5M4 16v5h16v-5"/></>,
  play:<path d="m7 3 14 9-14 9z"/>,
  x:<path d="M6 6l12 12M18 6 6 18"/>,
  menu:<path d="M3 5h18M3 12h18M3 19h18"/>,
  refresh:<path d="M20 8A9 9 0 1 0 21 15M20 8V3M20 8h-5"/>,
  logout:<><path d="M10 3H4v18h6M10 12h11m-5-5 5 5-5 5"/></>,
  chevron:<path d="m9 6 6 6-6 6"/>,
  download:<path d="M12 3v13m-5-5 5 5 5-5M4 17v4h16v-4"/>,
  clock:<><circle cx="12" cy="12" r="9"/><path d="M12 7v5l4 2"/></>
}
export function Icon({name,size=18,...props}){return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" {...props}>{paths[name]||paths.file}</svg>}
