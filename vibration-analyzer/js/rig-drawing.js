/* The example's "setup photo": a side view of a bracket and a lidded box on a shaker, drawn here so the page needs no picture file. */
(function (root) {
root.VA.rigDrawing = () => {
  const bolt = (x, y) => `<circle cx="${x}" cy="${y}" r="5" fill="#5c6166"/><circle cx="${x}" cy="${y}" r="2.4" fill="#2f3337"/>`;
  const sensor = (x, y) => `<rect x="${x - 11}" y="${y - 20}" width="22" height="20" rx="2" fill="url(#brass)"/><rect x="${x - 11}" y="${y - 20}" width="22" height="5" fill="#fff" opacity=".35"/><rect x="${x + 11}" y="${y - 14}" width="8" height="7" fill="#7d6a2c"/>`;
  const cable = d => `<path d="${d}" fill="none" stroke="#23272b" stroke-width="4" stroke-linecap="round"/><path d="${d}" fill="none" stroke="#6b7279" stroke-width="1" transform="translate(-1 -1)"/>`;
  return 'data:image/svg+xml,' + encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 600" width="1600" height="1200"><defs>
<linearGradient id="wall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#dfe1df"/><stop offset="1" stop-color="#c6c9c7"/></linearGradient>
<linearGradient id="body" x1="0" x2="1"><stop offset="0" stop-color="#6f787f"/><stop offset=".28" stop-color="#aab3b9"/><stop offset=".62" stop-color="#7b858c"/><stop offset="1" stop-color="#3f474d"/></linearGradient>
<linearGradient id="alu" x1="0" x2="1"><stop offset="0" stop-color="#e9ecec"/><stop offset=".5" stop-color="#cfd4d5"/><stop offset="1" stop-color="#9ea6a9"/></linearGradient>
<linearGradient id="steel" x1="0" x2="1"><stop offset="0" stop-color="#b7c0c6"/><stop offset="1" stop-color="#7b868d"/></linearGradient>
<linearGradient id="brass" x1="0" x2="1"><stop offset="0" stop-color="#f1d873"/><stop offset="1" stop-color="#b08d2b"/></linearGradient></defs>
<rect width="800" height="600" fill="url(#wall)"/><path d="M0 90H800M0 210H800M0 330H800M130 0V90M430 0V90M690 0V90M280 90V210M580 90V210M110 210V330M720 210V330" stroke="#b9bdbb" stroke-width="2"/><rect y="452" width="800" height="148" fill="#8f9492"/><rect y="452" width="800" height="7" fill="#a9aeac"/><ellipse cx="420" cy="572" rx="300" ry="20" fill="#5f6462" opacity=".55"/>
<path d="M150 566h96l22-126h-52zM650 566h-96l-22-126h52z" fill="#3b4247"/><path d="M150 566h96l3-14h-94zM650 566h-96l-3-14h94z" fill="#23282c"/><circle cx="240" cy="470" r="22" fill="#59626a"/><circle cx="560" cy="470" r="22" fill="#2f363b"/>
<rect x="246" y="372" width="308" height="190" rx="14" fill="url(#body)"/><rect x="246" y="372" width="308" height="16" rx="8" fill="#d3d9dd" opacity=".5"/><path d="M246 420H554M246 516H554" stroke="#4a5359" stroke-width="3"/><g fill="#343c42">${[0, 1, 2, 3, 4, 5].map(i => `<rect x="${330 + i * 25}" y="444" width="13" height="50" rx="3"/>`).join('')}</g>
<rect x="352" y="346" width="96" height="28" fill="#4f585f"/><path d="M344 350L236 300H564L456 350z" fill="url(#alu)"/><path d="M344 350L300 330H500L456 350z" fill="#8d969a" opacity=".55"/><path d="M400 300v50M320 300l40 50M480 300l-40 50" stroke="#99a2a6" stroke-width="3"/>
<rect x="186" y="274" width="428" height="28" rx="3" fill="url(#alu)"/><rect x="186" y="274" width="428" height="5" fill="#fff" opacity=".7"/>${[206, 250, 552, 596].map(x => bolt(x, 289)).join('')}
<rect x="236" y="240" width="330" height="34" fill="url(#steel)"/><rect x="236" y="240" width="330" height="5" fill="#dfe5e8"/>${[254, 400, 548].map(x => bolt(x, 258)).join('')}
<path d="M262 240V104q0-14 14-14H392v20H292q-8 0-8 8V222h66v18z" fill="#d8692c"/><path d="M262 240V104q0-14 14-14H392v5H278q-10 0-10 12V240z" fill="#f29a5e"/><path d="M284 222V164l50 58z" fill="#b4521d"/>${bolt(332, 231)}<rect x="368" y="110" width="26" height="30" rx="2" fill="#59626a"/>
<rect x="430" y="158" width="114" height="82" rx="4" fill="#38679a"/><rect x="430" y="158" width="30" height="82" fill="#4d80b6"/><path d="M448 182h60M448 198h60M448 214h36" stroke="#254a72" stroke-width="4"/><rect x="420" y="144" width="134" height="15" rx="3" fill="#ccd6dd"/><rect x="420" y="144" width="134" height="4" fill="#fff"/><circle cx="430" cy="152" r="3" fill="#55616a"/><circle cx="544" cy="152" r="3" fill="#55616a"/>
${cable('M399 76C470 40 640 60 690 180S700 420 800 440')}${cable('M506 130C590 100 660 150 676 230S690 440 800 470')}${cable('M576 230C640 214 654 280 660 340S690 480 800 500')}${cable('M230 264C160 236 128 300 120 380S90 500 0 510')}
${sensor(380, 90)}${sensor(487, 144)}${sensor(557, 240)}${sensor(211, 274)}
<g fill="none" stroke="#101418" stroke-width="5"><path d="M72 150V270"/><path d="M58 168L72 148L86 168M58 252L72 272L86 252" stroke-linejoin="round" stroke-linecap="round"/></g><text x="98" y="221" font-family="Arial,sans-serif" font-weight="700" font-size="30" fill="#101418">Z</text></svg>`);
};
root.VA.rigPins = [[.264, .44], [.696, .383], [.475, .133], [.609, .223]];
})(typeof globalThis !== 'undefined' ? globalThis : this);
