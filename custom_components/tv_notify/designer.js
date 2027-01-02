// TV Notify • native Home Assistant panel, also usable as an offline preview.
(() => {
  // Same SVG artwork as the packaged webOS app, available offline.
  const lgIcons = `<svg aria-hidden="true" data-symbol="brand" xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256">
  <rect x="4" y="4" width="248" height="248" rx="66" fill="#00675c"/>
  <path d="M149 63H58a9 9 0 0 0-9 9v82a9 9 0 0 0 9 9h138a9 9 0 0 0 9-9v-40M127 163v30m-34 0h68" fill="none" stroke="#fff" stroke-width="15" stroke-linecap="round" stroke-linejoin="round"/>
  <circle cx="195" cy="65" r="30" fill="#87f3c1"/>
</svg>
<svg aria-hidden="true" data-symbol="washer" width="124" height="124" viewBox="0 0 124 124">
 <rect width="124" height="124" fill="#00655c" rx="26"/>
 <g stroke="#fff" stroke-width="4" fill="none" stroke-linecap="round" stroke-linejoin="round">
 <rect x="30" y="21" width="64" height="82" rx="7"/><path d="M31 42H93 M41 32H54 M82 32H82.5"/>
 <circle cx="62" cy="72" r="20"/>
 <path stroke="#87f6ce" d="M48 72q7-6 14 0t14 0"/>
 </g>
 <circle cx="98" cy="94" r="21" fill="#87f6ce" stroke="#00655c" stroke-width="4"/>
 <path d="M89 94l6 6 12-13" fill="none" stroke="#083c38" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>
</svg><svg data-symbol="door" aria-hidden="true" width="124" height="124" viewBox="0 0 124 124">
  <rect width="124" height="124" fill="#723609" rx="26"/>
  <g stroke="#fff" stroke-width="4" fill="none" stroke-linecap="round" stroke-linejoin="round">
    <path d="M22 96h80M32 96V27h57v69M33 28l39 10v66L33 96" />
    <path stroke="#ffcd91" d="M58 67h5"/>
  </g>
  <circle cx="92" cy="33" r="20" fill="#ffd595" stroke="#723609" stroke-width="4"/>
  <path d="M92 23v12m0 7v1" fill="none" stroke="#713300" stroke-width="5" stroke-linecap="round"/>
</svg>`;
  const icons = {
    tv: "M3 4h18v13H3z M8 21h8 M12 17v4",
    send: "M21 3 3 10l8 3 3 8z M11 13 21 3",
    code: "m8 7-5 5 5 5m8-10 5 5-5 5m-3-13-2 16",
    wash: "M5 2h14v20H5z M5 7h14 M8 4.5h1 M12 4.5h.2 M16 14a4 4 0 1 1-8 0 4 4 0 0 1 8 0 M8 14q2-2 4 0t4 0",
    bell: "M18 9a6 6 0 0 0-12 0q0 5-3 8h18q-3-3-3-8 M10 20q2 2 4 0 M12 3V1",
    clock: "M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0 M12 7v5l3 2",
    text: "M4 8V5h16v3 M12 5v14 M9 19h6",
    photo: "M3 5h18v14H3z M3 16l5-5 5 5 3-3 5 5 M15 9h.01",
    live: "M3 6h12v12H3z M15 10l6-3v10l-6-3",
    close: "M6 6l12 12M6 18 18 6",
    edit: "M15 5l4 4M4 20l5-1L21 7l-4-4L5 15z",
    check: "M5 12l5 5L20 7",
    menu: "M3 6h18M3 12h18M3 18h18",
    plus: "M4 12h16M12 4v16",
    play: "M7 4v16l13-8z",
    save: "M6 3h12v18l-6-4-6 4z",
  };
  const icon = (key, size = 18) =>
    `<svg width="${size}" height="${size}" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="${icons[key]}"/></svg>`;
  const palette = {
    info: "#70d6ff",
    success: "#71edb9",
    warning: "#ffca70",
    error: "#ff8487",
  };
  const names = {
    info: "Hinweis",
    success: "Erfolg",
    warning: "Warnung",
    error: "Fehler",
  };
  const presets = [
    [
      "wash",
      "Waschmaschine",
      {
        title: "Waschmaschine fertig",
        message: "Die Wäsche kann raus.",
        slot: "waesche",
        lg_symbol: "washer",
        level: "success",
      },
    ],
    [
      "bell",
      "Haustür",
      {
        title: "Es klingelt an der Haustür",
        kind: "live",
        duration: 25,
        slot: "haustuer",
        lg_symbol: "door",
      },
    ],
    [
      "clock",
      "Schlaftimer",
      {
        title: "Schlaftimer",
        message: "Der Fernseher schaltet sich in 15 Minuten aus.",
        slot: "timer",
        level: "warning",
      },
    ],
    ["edit", "Eigener Text", { title: "", message: "" }],
  ];
  const platforms = {
    android: "Android TV",
    legacy: "Android · Ereignis",
    tizen: "Samsung · Tizen",
    matter: "Matter",
    webostv: "LG webOS",
  };
  const full = { kinds: ["text", "snapshot", "live"], layout: true };
  const textOnly = { kinds: ["text"], layout: false };
  const content = { text: "Text", snapshot: "Standbild", live: "Livebild" };
  const defaults = {
    kind: "text",
    duration: 8,
    position: "top-right",
    level: "info",
    slot: "standard",
    message: "",
    confirm: false,
    camera: "",
    lg_symbol: "brand",
  };
  const landscape = `<svg class="art" viewBox="0 0 960 540" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
<defs>
<linearGradient id="sky" x2="0" y2="1"><stop stop-color="#324b70"/><stop offset=".48" stop-color="#da9691"/><stop offset=".75" stop-color="#ffce91"/></linearGradient>
<linearGradient id="sea" x2="0" y2="1"><stop stop-color="#eeb193"/><stop offset=".33" stop-color="#977f8c"/><stop offset="1" stop-color="#304c64"/></linearGradient>
<linearGradient id="ridge" x2="0" y2="1"><stop stop-color="#425674"/><stop offset="1" stop-color="#8f7888"/></linearGradient>
<path id="pine" d="M0 0l-7 21h3l-7 16h6l-9 20h12v7h4v-7h12L5 37h6L4 21h3z"/>
<filter id="grain"><feTurbulence type="fractalNoise" baseFrequency=".7" numOctaves="3" stitchTiles="stitch"/></filter>
</defs>
<path fill="url(#sky)" d="M0 0H960V540H0z"/>
<circle cx="303" cy="231" r="52" fill="#ffedbd"/>
<path fill="#fcb99e" opacity=".46" d="M55 196l76-7 23-5 82 1 52 5 117 4zm307-59 82-8 56 1 63 8zm-164 92 131-2 46 7h-103z"/>
<path fill="#ad7783" d="M0 250l74-37 47 25 72-15 115 56 100-39 49 1 124-80 46 19 67-14 129 92 98-30 39 15v126H0z"/>
<path fill="url(#ridge)" d="M0 184l72 21 49 32 26 3 95 43 90 19 94-40 46 9 114-52 90-70 66 40 95 36 123 34v137H0z"/>
<path fill="#f2bcaa" opacity=".82" d="M546 239l40-20 90-70-12 24-37 26-9 15-6-11-27 21zm130-90 66 40 30 12-36-5-20-17-1 10z"/>
<path fill="#384e66" d="M0 225l144 52 83 21 52 26 144 15 115-39 33 4 92-26 89-62 51 9 157-60v230H0z"/>
<path fill="url(#sea)" d="M0 345h960v195H0z"/>
<path fill="#213b51" d="M960 218 809 270 724 310 662 325 470 350 593 351 719 378 960 391zM0 267l136 37 53 24 91 18 42 5-155 6L0 380z"/>
<path fill="#ffe2af" opacity=".8" d="M301 348h50l-25 3 28 3-62 2 38 3-41 2 58 3-69 1 41 5-91 2 127 3-52 3 43 4-77 1 55 5-50 2 94 3-122 2 52 5-29 1 97 6-67-2-29 6 73 4-137 4 86-7 4-11 20-6-63-7 50-7-27-5 34-7-17-7 40-6z"/>
${Array.from({ length: 42 }, (_, i) => `<path stroke="#fdd3be" stroke-opacity=".26" d="M${(i * 349) % 920} ${350 + ((i * 31) % 165)}h${7 + ((i * 23) % 100)}"/>`).join("")}
<g fill="#132e40"><path d="M0 288l138 74 53 13 48 10L0 403zM960 310l-88 38-79 39-116 22-136 17 130 13 289 43z"/>
${Array.from({ length: 85 }, (_, i) => {
  const x = (i * 41) % 350;
  return `<use href="#pine" transform="translate(${960 - x} ${268 + x * 0.43 + Math.sin(i * 42) * 16}) scale(${1.7 - x / 230})"/>`;
}).join("")}
<path d="M0 438l144 32 88 70H0zM960 446l-105 9-147 47-176 38h428z"/></g>
<g fill="#0c2536">${Array.from({ length: 75 }, (_, i) => {
    const x = (i * 89) % 330;
    return `<use href="#pine" transform="translate(${x} ${252 + x * 0.92 + Math.cos(i * 17) * 43}) scale(${4 - x / 100})"/>`;
  }).join("")}
<path d="M0 410l178 52 66 34 148 44H0z"/></g>
<path d="M403 195q9 0 14 7 3-7 13-9m-71-17q7 1 9 6 3-6 10-7m81 20q6 0 10 5 3-5 9-6" fill="none" stroke="#483f55" stroke-width="2.6"/>
<rect width="100%" height="100%" filter="url(#grain)" opacity=".085"/></svg>`;
  const style = `
:host{display:block;color-scheme:light;--green:#00675c;--fg:#172c30;--muted:#556b70;--border:#d9e3e3;color:var(--fg);font:15px/1.45 system-ui,"Segoe UI",Roboto,sans-serif;height:100%;overflow:auto;background:#f3f6f5}
*{box-sizing:border-box}main{max-width:1220px;margin:auto;padding:28px 36px 46px}button,input,textarea,select{font:inherit;color:inherit}button,a{cursor:pointer;display:inline-flex;align-items:center;justify-content:center;gap:8px;font-size:14px;font-weight:600;background:white;color:var(--fg);border:1px solid var(--border);border-radius:10px;padding:10px 14px;min-height:42px;text-decoration:none}
button:hover,a:hover{border-color:var(--green);color:var(--green)}button:disabled{opacity:.55;cursor:default}button svg{flex:none}
[hidden]{display:none!important}input:focus-visible,textarea:focus-visible,button:focus-visible,select:focus-visible,a:focus-visible,summary:focus-visible{outline:3px solid #65cfbf;outline-offset:2px}
header,.row,.bar,nav,.modes,.switch,.actions,.swatches,.caption{display:flex;align-items:center;gap:10px}
header{margin-bottom:26px}header b{font-size:23px;letter-spacing:-.8px}.logo{position:relative;background:var(--green);color:#fff;border-radius:12px;width:42px;height:42px;display:grid;place-items:center}.logo:before{content:"";position:absolute;top:7px;right:6px;border-radius:50%;background:#aaf6bc;width:9px;height:9px;box-shadow:0 0 0 2px var(--green)}
.push{margin-left:auto}.link{color:var(--green);background:transparent;border:none;padding:6px}.demo{border-radius:6px;padding:5px 10px;color:#375667;background:#e2ebef;font-size:13px;font-weight:600}
h1,h2,p{margin:0}h1{font-size:clamp(25px,3vw,34px);line-height:1.15;letter-spacing:-1.3px}h2{font-size:17px;letter-spacing:-.3px}p,small,.muted{color:var(--muted);font-size:13px}
nav{flex-wrap:wrap;margin:17px 0 22px;gap:8px}nav button{font-weight:500;min-height:38px;padding:8px 13px;border-radius:22px}
nav button[aria-pressed=true],.target:has(input:checked){color:var(--green);border-color:#399889;background:#e6f4f0}
.columns{display:grid;grid-template-columns:minmax(330px,.82fr) minmax(390px,1.18fr);gap:22px;align-items:start}
.panel{padding:22px 24px;background:white;border-radius:18px;border:1px solid var(--border);box-shadow:0 3px 6px #19313b03;min-width:0}
form{display:flex;flex-direction:column;gap:16px}.modes{padding:4px;background:#edf2f2;border-radius:12px;gap:3px}.modes button{flex:1;background:transparent;border:none;color:var(--muted);padding:8px 3px;min-height:38px;gap:6px}
.modes [aria-pressed=true]{background:white;color:var(--green);box-shadow:0 1px 5px #1c344b1a}
label,summary,.label{font-weight:600;font-size:14px;display:block}input:not([type=checkbox],[type=range]),textarea,select{display:block;width:100%;font-size:15px;font-weight:400;padding:10px 12px;border:1px solid #cdd9da;border-radius:9px;background:#fff;margin-top:6px}
textarea{resize:vertical;min-height:70px}select{height:44px}
.row>*{flex:1;min-width:0}.row{gap:20px}.swatches{gap:9px;margin-top:6px;height:44px}
.swatches button{width:26px;height:26px;min-height:0;border-radius:50%;border:0;padding:0;color:#142d34}.swatches button[aria-pressed=true]{box-shadow:0 0 0 3px white,0 0 0 5px #334c51}.swatches [aria-pressed=false] svg{visibility:hidden}
input{accent-color:var(--green)}input[type=range]{width:100%;margin:12px 0 0}output{color:var(--green);font-weight:600;font-variant-numeric:tabular-nums}
.switch{cursor:pointer;font-weight:500}.switch input{appearance:none;position:relative;width:38px;height:23px;background:#abbaba;border-radius:14px;margin:0;cursor:pointer}.switch input:checked{background:var(--green)}.switch input:before{content:"";background:white;position:absolute;top:3px;left:3px;width:17px;height:17px;border-radius:99px}.switch input:checked:before{left:18px}
details{border-top:1px solid var(--border);padding-top:14px}summary{cursor:pointer;color:var(--muted)}details label{margin:14px 0 4px}
.screen{position:relative;overflow:hidden;border:5px solid #17282f;border-radius:12px;aspect-ratio:16/9;container-type:inline-size;margin:14px 0 9px;background:#192934}.art{width:100%;height:100%;display:block}
.caption{justify-content:space-between;font-size:12px;color:var(--muted)}.chip{color:var(--green);font-weight:600}.box{position:absolute;background:#101d2af5;border-radius:1cqw;color:#fff;box-shadow:0 3px 14px #0002;width:37%;font-size:1.64cqw;padding:1.25cqw;overflow:hidden}.box b,.box span{display:-webkit-box;overflow:hidden;-webkit-box-orient:vertical;word-break:break-word}.box b{font-size:2cqw;line-height:1.35;-webkit-line-clamp:1}.box span{white-space:pre-line;-webkit-line-clamp:2;margin-top:.4cqw}.progress{height:.34cqw;background:var(--accent);margin-top:1cqw}.box b{color:var(--accent)}.box em{font-size:1.4cqw;display:block;font-style:normal;text-align:center;color:#e3edf8;margin-top:.7cqw}.cam{margin-top:1cqw;display:grid;place-items:center;aspect-ratio:16/9;background:#253846;color:#bad7d4}
.dest>.bar{flex-wrap:wrap}.dest .bar h2{flex:1}.scenario{display:flex;align-items:center;color:var(--muted);gap:10px;font-size:13px;margin:9px 0}.scenario select{width:auto;min-width:0;flex:1;margin:0;padding:5px 10px;height:36px;font-size:14px}.target[data-paused] small{color:#7b5018}
.dest{margin-top:20px;border-top:1px solid var(--border);padding-top:18px}.targets{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(174px,100%),1fr));gap:10px;margin:12px 0 16px}.targets:where(:has(>.target:nth-child(4):last-child)){grid-template-columns:repeat(auto-fit,minmax(min(220px,100%),1fr))}.target{border:1px solid var(--border);border-radius:11px;padding:12px;display:flex;align-items:center;gap:10px;cursor:pointer;overflow-wrap:anywhere;line-height:1.4}.target small{font-weight:400;display:block;font-size:12px}.target input{width:17px;height:17px;flex-shrink:0;margin:0}
.actions{flex-wrap:wrap}.primary{background:var(--green);color:white;border-color:var(--green);flex:1}.primary:hover{color:white;background:#07554e}.bar{justify-content:space-between}.bar button{min-height:26px;padding:2px}.results{margin-top:10px;font-size:13px;white-space:pre-line;color:var(--green)}.results.error{color:#ab3037}pre{padding:14px;background:#172b32;color:#e3f7ef;border-radius:10px;white-space:pre-wrap;overflow-wrap:anywhere;font:13px/1.65 ui-monospace,monospace}
.compat{font-size:13px;line-height:1.55;color:var(--muted);white-space:pre-line;overflow-wrap:anywhere;margin:-3px 0 15px}
.compat.caution{color:#754214;border-left:3px solid #d59b48;padding-left:10px}
.renewal{border:1px solid var(--border);background:#f7faf9;border-radius:12px;padding:14px 16px;margin-top:16px;overflow-wrap:anywhere}
.renewal .bar{flex-wrap:wrap;gap:5px;font-size:14px}
.renewal .badge{color:var(--green);font-size:12px;font-weight:600;background:#e1f3ed;padding:3px 8px;border-radius:12px}
.renewal[data-warning]{background:#fffaef;border-color:#e9c987}
.renewal[data-warning] .badge{color:#754214;background:#ffe9bc}
.renewal .badge{margin-left:auto}
.renewal dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(158px,100%),1fr));gap:10px 12px;border-block:1px solid var(--border);padding:12px 0;margin:10px 0 8px;font-variant-numeric:tabular-nums}
.renewal dt{font-size:12px;color:var(--muted)}
.renewal dd{margin:2px 0 0;font-size:14px;font-weight:600;line-height:1.55}
.renewal #lgRemaining{color:var(--green);font-size:18px;line-height:1.2}
.renewal[data-warning] #lgRemaining{color:#914400}
.renewal .controls{display:flex;flex-wrap:wrap;gap:0 6px}
.renewal .controls button{white-space:normal;max-width:100%}
.renewal p{margin:6px 0;white-space:pre-line}.renewal button{margin-top:5px;min-height:36px;font-size:13px;padding:7px 12px;color:var(--green)}
#bytes{font-variant-numeric:tabular-nums;margin-top:-9px}#bytes.over{color:#ab3037}
.target small:last-child{font-size:11.5px;margin-top:3px}.target[data-excluded]{background:#fff8ec;border-color:#e5b772;color:#754214}
.caption{flex-wrap:wrap;gap:4px}
.lg-mark,.lg-heading{display:none}
.box.lg{background:#eef7ff;--lg-color:#16598c;color:#395364;width:37.5%;padding:1.45cqw 1.65cqw 1.65cqw 8.95cqw;min-height:9.6cqw;border-radius:1.35cqw;font-size:1.46cqw;line-height:1.18}
.box.lg[data-tone=success]{background:#f3fbfa;--lg-color:#00665b}.box.lg[data-tone=warning]{background:#fff3da;--lg-color:#914400}.box.lg[data-tone=error]{background:#ffefee;--lg-color:#a82631}
.box.lg b{color:#0c2430;line-height:1.18;-webkit-line-clamp:3}.box.lg span{-webkit-line-clamp:6;margin-top:.2cqw}.box.lg .progress{height:0;margin:0}
.box.lg .lg-heading{display:block;color:var(--lg-color);font-weight:700;font-size:1.1cqw;letter-spacing:.1cqw;margin-bottom:.45cqw}
.lg .lg-mark,.box.lg .cam{display:grid;place-items:center;position:absolute;left:1.46cqw;top:50%;transform:translateY(-50%);margin:0;border-radius:.75cqw}
.lg .lg-mark{width:6cqw;height:6cqw}.lg-mark svg{width:100%;height:100%}
.box.lg.has-image{width:42%;min-height:11.25cqw;padding-left:17.92cqw}.box.lg .cam{width:15cqw;font-size:1.05cqw;text-align:center;padding:1cqw;gap:.45cqw}.box.lg .cam svg{width:3cqw;height:3cqw}
@media(max-width:900px){main{padding:20px 16px}.columns{grid-template-columns:1fr;gap:16px}.panel{padding:18px}header{margin-bottom:18px}.modes button{font-size:13px}nav{gap:6px}nav button{font-size:13px;padding:7px 10px}.row{gap:14px}.swatches{gap:8px}.swatches button{width:23px;height:23px}header b{font-size:20px}.actions{gap:6px}.actions button{padding:10px}.demo{font-size:12px}main{max-width:690px}}
@media(max-width:420px){main{padding:16px 10px}.panel{padding:14px}.modes button{gap:4px}.targets{grid-template-columns:1fr}.actions .primary{flex-basis:100%}.actions button:not(.primary){flex:1}.logo{width:36px;height:36px}.row{flex-wrap:wrap}.row>*{min-width:130px}}
`;

  class Designer extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({ mode: "open" });
      this.$ = (s) => this.shadowRoot.querySelector(s);
      this.all = (s) => Array.from(this.shadowRoot.querySelectorAll(s));
      this.choice = 0;
    }
    set hass(v) {
      this.ha = v;
      if (this.ready) this.refresh();
    }
    connectedCallback() {
      this.countdown = setInterval(() => {
        if (
          this.ready &&
          !this.$("#lgTimes").hidden &&
          !this.$(".renewal").hidden
        )
          this.showRenewal(this.targets());
      }, 60000);
      if (this.ready) {
        this.refresh();
        return;
      }
      this.demo = this.hasAttribute("demo");
      this.shadowRoot.innerHTML = `<style>${style}</style><main>
      <header>${this.demo ? "" : `<button class="link" id="menu" aria-label="Menü">${icon("menu")}</button>`}
        <span class="logo">${icon("tv", 24)}</span><b>TV Notify</b>
        ${this.demo ? '<span class="demo push">Lokale Demo</span>' : '<a class="push link" href="/config/integrations/integration/tv_notify">Fernseher verwalten</a>'}
      </header>
      <h1>Nachricht gestalten</h1>
      <nav aria-label="Vorlagen">${presets.map(([ic, name], i) => `<button data-index="${i}">${icon(ic, 17)}${name}</button>`).join("")}</nav>
      <div class="columns">
        <form class="panel">
          <div class="bar"><h2>Inhalt</h2><button class="link" id="save" type="button">${icon("save", 16)} Vorlage sichern</button></div>
          <div class="modes">${[
            ["text", "Text", "text"],
            ["snapshot", "Standbild", "photo"],
            ["live", "Livebild", "live"],
          ]
            .map(
              ([value, label, i]) =>
                `<button type="button" data-kind="${value}">${icon(i, 16)}${label}</button>`,
            )
            .join("")}</div>
          <label>Titel<input id="title" maxlength="60" placeholder="Was möchtest du anzeigen?" required></label>
          <label id="bodyLabel">Nachricht<textarea id="message" rows="2" maxlength="180" placeholder="Optionaler Text"></textarea></label>
          <small id="bytes" hidden></small>
          <label id="camLabel">Kamera<select id="camera"></select></label>
          <label id="lgSymbolLabel" hidden>Symbol auf LG<select id="lg_symbol"><option value="brand">TV Notify</option><option value="washer">Waschmaschine</option><option value="door">Haustür</option></select></label>
          <div class="row" id="layout">
            <label>Position<select id="position"><option value="top-right">Oben rechts</option><option value="top-left">Oben links</option><option value="bottom-right">Unten rechts</option><option value="bottom-left">Unten links</option></select></label>
            <div><div class="label">Akzent</div><div class="swatches">${Object.entries(
              palette,
            )
              .map(
                ([v, c]) =>
                  `<button aria-label="${names[v]}" title="${names[v]}" type="button" data-level="${v}" style="background:${c}">${icon("check", 15)}</button>`,
              )
              .join("")}</div></div>
          </div>
          <label id="durationLabel"><div class="bar"><span id="durationTitle">Anzeigedauer</span><output for="duration"></output></div><input id="duration" type="range" min="1" max="120" step="1"></label>
          <label class="switch"><input id="confirm" type="checkbox">Mit OK oder Zurück bestätigen</label>
          <details><summary>Kennung &amp; Vorlagen</summary><div id="slotFields"><label>Kennung<input id="slot" required maxlength="48" pattern="[a-z0-9][a-z0-9_\\-]{0,47}"></label>
          <small>Meldungen mit derselben Kennung ersetzen sich auf dem gewählten TV.</small></div>
          <label>Eigene Vorlage<select id="saved"><option value="">Vorlage auswählen</option></select></label><div class="bar"><small>Nur in diesem Browser gespeichert.</small><button class="link" type="button" id="delete">Löschen</button></div>
          </details>
        </form>
        <section class="panel">
          <div class="bar"><h2>TV-Vorschau</h2><button class="link" id="play">${icon("play", 15)} Abspielen</button></div>
          <div class="screen">${landscape}<div class="box"><div class="lg-mark" aria-hidden="true">${lgIcons}</div><div class="lg-heading">● TV NOTIFY</div><b></b><span></span><div class="cam">${icon("live")}<div></div></div><em>OK oder Zurück zum Bestätigen</em><div class="progress"></div></div></div>
          <div class="caption"><span>Beispielansicht · 16∶9</span><span class="chip"></span></div>
          <div class="dest">
            <div class="bar"><h2>Fernseher</h2><button class="link" id="check" title="Verbindung ohne Meldung oder App-Start prüfen">Status prüfen</button><button class="link" id="selectAll">Alle wählen</button></div>
            ${this.demo ? '<label class="scenario">Simulation<select id="scenario"><option value="all">Alle an</option><option value="lg">LG-Grafikmodus im Studio</option><option value="off">Alle aus</option><option value="wohnzimmer">Nur Wohnzimmer an</option><option value="schlafzimmer">Nur Schlafzimmer an</option></select></label>' : ""}
            <div class="targets"></div>
            <div class="compat" role="status" hidden></div>
            <div class="actions">
              <button class="primary" id="send">${icon("send")}${this.demo ? "Simulieren" : "Senden"}</button>
              <button id="dismiss" title="Aktuelle Kennung auf den gewählten Fernsehern schließen">${icon("close", 16)} Schließen</button>
              <button id="code" title="Aktion für Automationen">${icon("code")} YAML</button>
            </div>
            <div role="status" aria-live="polite" class="results"></div>
            <div id="yaml" hidden><pre></pre><button id="copy">Aktion kopieren</button></div>
            <div class="renewal" hidden role="group" aria-labelledby="lgModeName">
              <div class="bar"><strong id="lgModeName">LG Developer Mode</strong><span class="badge"></span></div>
              <dl id="lgTimes" hidden>
                <div><dt>Restlaufzeit</dt><dd id="lgRemaining"></dd></div>
                <div><dt>Ablaufdatum</dt><dd id="lgExpiry"></dd></div>
                <div><dt>Letzte Bestätigung</dt><dd id="lgConfirmed"></dd></div>
                <div><dt>Zuletzt abgerufen</dt><dd id="lgChecked"></dd></div>
              </dl>
              <p id="lgSchedule" role="status"></p>
              <p id="lgHint">Der App-Start kann das Bild unterbrechen. Prüfe „Remain Session“ am LG vor und nach der Anfrage.</p>
              <div class="controls">
              <button id="lgRefresh" hidden>Restlaufzeit abrufen</button>
              <button id="lgExtend">Einmalige Verlängerung anfordern</button>
              </div>
            </div>
          </div>
        </section>
      </div>
    </main>`;
      this.$("form").onsubmit = (e) => e.preventDefault();
      this.$("form").oninput = (e) => {
        if (e.target.id !== "saved") {
          this.choice = -1;
          this.paint();
        }
      };
      this.all("[data-index]").forEach(
        (el, i) =>
          (el.onclick = () => {
            this.choice = i;
            const preset = presets[i][2];
            const selected = this.targets().map(
              (id) => this.devices.get(id).caps,
            );
            // The door preset must never implicitly choose a still camera.
            const textDoor =
              preset.kind === "live" &&
              selected.some((caps) => caps.lg_graphics) &&
              !selected.some((caps) => caps.kinds.includes("live"));
            this.fill(textDoor ? { ...preset, kind: "text" } : preset);
          }),
      );
      this.all("[data-kind]").forEach(
        (el) =>
          (el.onclick = () => {
            this.choice = -1;
            this.kind = el.dataset.kind;
            this.paint();
          }),
      );
      this.all("[data-level]").forEach(
        (el) =>
          (el.onclick = () => {
            this.choice = -1;
            this.level = el.dataset.level;
            this.paint();
          }),
      );
      if (this.demo)
        this.$("#scenario").onchange = () => {
          this.refresh();
          if (this.$("#scenario").value === "lg") {
            this.all(".targets input").forEach(
              (el) => (el.checked = el.value === "notify.studio"),
            );
            this.choice = 0;
            this.fill(presets[0][2]);
          }
        };
      this.$("#check").onclick = () => this.dispatch("check");
      this.$("#lgExtend").onclick = () => this.lgAction(true);
      this.$("#lgRefresh").onclick = () => this.lgAction(false);
      this.$("#selectAll").onclick = () => {
        const boxes = this.all(".targets input");
        const value = boxes.some((e) => !e.checked);
        boxes.forEach((e) => (e.checked = value));
        this.paint();
      };
      this.$("#send").onclick = () => this.dispatch("send");
      this.$("#dismiss").onclick = () => this.dispatch("dismiss");
      this.$("#play").onclick = () => this.play();
      this.$("#code").onclick = () => {
        this.$("#yaml").hidden = !this.$("#yaml").hidden;
        this.paint();
      };
      this.$("#copy").onclick = async () => {
        try {
          await navigator.clipboard.writeText(this.$("pre").textContent);
          this.report("Aktion kopiert.");
        } catch {
          const sel = getSelection(),
            range = document.createRange();
          range.selectNodeContents(this.$("pre"));
          sel.removeAllRanges();
          sel.addRange(range);
          this.report("Zum Kopieren Strg+C oder ⌘C drücken.");
        }
      };
      this.$("#save").onclick = () => this.store(false);
      this.$("#delete").onclick = () => this.store(true);
      this.$("#saved").onchange = (e) => {
        const d = this.saved.get(e.target.value);
        if (d) {
          this.choice = -1;
          this.fill(d);
        }
      };
      if (this.$("#menu"))
        this.$("#menu").onclick = () =>
          this.dispatchEvent(
            new CustomEvent("hass-toggle-menu", {
              bubbles: true,
              composed: true,
            }),
          );
      this.ready = true;
      this.fill(presets[0][2]);
      this.refresh();
    }
    disconnectedCallback() {
      clearInterval(this.countdown);
    }
    refresh() {
      if (!this.ha && !this.demo) return;
      const user = this.demo ? "demo" : this.ha.user?.id;
      if (!user) return;
      const key = "tv-notify.1." + user;
      if (key !== this.storage) {
        this.storage = key;
        this.saved = new Map();
        try {
          this.saved = new Map(JSON.parse(localStorage.getItem(key) || "[]"));
        } catch {}
        this.savedMenu();
      }
      const scenario = this.$("#scenario")?.value;
      const power = (room) =>
        scenario === "all" || scenario === "lg" || scenario === room
          ? "on"
          : "off";
      this.demoTime ??= Date.now();
      const demoDate = (hours) =>
        new Date(this.demoTime + hours * 3600000).toISOString();
      const demoDevice = (room, platform, capabilities) => ({
        attributes: {
          friendly_name: room,
          tv_notify: platform,
          capabilities,
          lg_developer_mode: capabilities.lg_graphics
            ? {
                automatic: true,
                status: "waiting_home",
                online: {
                  available: true,
                  expires_at: demoDate(137.5),
                  checked_at: demoDate(0),
                  last_confirmed: demoDate(-862.5),
                  next_check: demoDate(6),
                },
              }
            : null,
          player: "media_player." + platform,
        },
      });
      const states = this.demo
        ? {
            "notify.wohnzimmer": {
              attributes: {
                tv_notify: "android",
                friendly_name: "Wohnzimmer",
                connected: power("wohnzimmer") === "on",
                player: "media_player.wohnzimmer",
              },
            },
            "notify.schlafzimmer": {
              attributes: {
                tv_notify: "tizen",
                friendly_name: "Schlafzimmer",
                player: "media_player.schlafzimmer",
              },
            },
            "media_player.wohnzimmer": {
              state: power("wohnzimmer"),
              attributes: {},
            },
            "media_player.schlafzimmer": {
              state: power("schlafzimmer"),
              attributes: {},
            },
            "notify.kueche": demoDevice("Küche", "matter", {
              ...textOnly,
              max_bytes: 256,
            }),
            "notify.studio": demoDevice(
              "Studio",
              "webostv",
              scenario === "lg"
                ? {
                    kinds: ["text", "snapshot"],
                    layout: true,
                    confirm: false,
                    lg_graphics: true,
                  }
                : textOnly,
            ),
            "media_player.matter": { state: power("matter"), attributes: {} },
            "media_player.webostv": { state: power("webostv"), attributes: {} },
            "camera.haustuer": { attributes: { friendly_name: "Haustür" } },
            "camera.garten": { attributes: { friendly_name: "Garten" } },
          }
        : this.ha.states;
      const tvs = [],
        cams = [];
      for (const [id, state] of Object.entries(states)) {
        const a = state.attributes;
        if (
          id.startsWith("notify.") &&
          !a.restored &&
          Object.hasOwn(platforms, a.tv_notify)
        )
          tvs.push([
            id,
            a.friendly_name || id,
            a.tv_notify,
            a.connected,
            a.player ? states[a.player]?.state || "unknown" : null,
            a.capabilities ||
              (["tizen", "android", "legacy"].includes(a.tv_notify)
                ? full
                : textOnly),
            a.lg_developer_mode,
          ]);
        if (id.startsWith("camera.") && !a.restored)
          cams.push([id, a.friendly_name || id]);
      }
      const fingerprint = JSON.stringify([tvs, cams]);
      if (fingerprint === this.fingerprint) return;
      const selected = new Set(this.targets());
      const container = this.$(".targets");
      container.replaceChildren();
      this.devices = new Map();
      tvs.forEach(
        ([id, name, platform, connected, status, caps, renewal], i) => {
          const label = document.createElement("label");
          label.className = "target";
          const choice = document.createElement("input");
          choice.type = "checkbox";
          choice.value = id;
          choice.checked = selected.has(id) || (!this.fingerprint && i === 0);
          choice.onchange = () => this.paint();
          const text = document.createElement("div");
          text.textContent = name;
          const sub = document.createElement("small");
          const off = ["off", "standby"].includes(status);
          const unknown = ["unavailable", "unknown"].includes(status);
          const detail = off
            ? "aus"
            : unknown
              ? "Status unbekannt"
              : platform === "android"
                ? connected
                  ? "verbunden"
                  : "getrennt"
                : status
                  ? "eingeschaltet"
                  : "ohne TV-Status";
          sub.textContent =
            platforms[platform] +
            (caps.lg_graphics ? " · Grafik" : "") +
            " · " +
            detail;
          const support = document.createElement("small");
          support.textContent = caps.kinds.map((k) => content[k]).join(" · ");
          label.toggleAttribute(
            "data-paused",
            off || unknown || (platform === "android" && !connected),
          );
          this.devices.set(id, { name, off, caps, label, renewal, status });
          text.append(sub, support);
          label.append(choice, text);
          container.append(label);
        },
      );
      if (!tvs.length)
        container.textContent =
          "Füge zuerst einen Fernseher in der Integration TV Notify hinzu.";
      const cam = this.$("#camera"),
        current = cam.value;
      cam.replaceChildren(
        new Option(
          cams.length ? "Kamera wählen" : "Keine Kamera verfügbar",
          "",
        ),
      );
      cams.forEach(([id, name]) => cam.add(new Option(name, id)));
      if (cams.some(([id]) => current === id)) cam.value = current;
      else if (this.demo) cam.selectedIndex = 1;
      const updating = !!this.fingerprint;
      this.fingerprint = fingerprint;
      this.paint(updating);
    }
    targets() {
      return this.all(".targets input:checked").map((e) => e.value);
    }
    fill(data) {
      const d = { ...defaults, ...data };
      this.kind = d.kind;
      this.level = d.level;
      for (const key of ["title", "message", "slot", "position", "duration"])
        this.$("#" + key).value = d[key];
      this.$("#confirm").checked = d.confirm;
      this.$("#lg_symbol").value = ["brand", "door", "washer"].includes(
        d.lg_symbol,
      )
        ? d.lg_symbol
        : "brand";
      if (d.camera) this.$("#camera").value = d.camera;
      this.paint();
    }
    values() {
      const val = (k) => this.$("#" + k).value.trim();
      const d = {
        skip_offline: true,
        kind: this.kind,
        title: val("title"),
        position: val("position"),
        level: this.level,
        slot: val("slot"),
        duration: Number(val("duration")),
      };
      if (d.kind === "text") {
        d.message = val("message");
        d.confirm = this.$("#confirm").checked;
        d.lg_symbol = val("lg_symbol");
      } else d.camera = val("camera");
      return d;
    }
    routing(d) {
      const ids = this.targets(),
        send = [],
        dismiss = [],
        excluded = [],
        notices = [];
      let bytes = null,
        max = null,
        native = false;
      for (const id of ids) {
        const { caps, name } = this.devices.get(id);
        if (caps.layout) dismiss.push(id);
        if (
          !caps.kinds.includes(d.kind) ||
          (d.confirm && !(caps.confirm ?? caps.layout))
        ) {
          excluded.push(name);
          continue;
        }
        if (caps.max_bytes) {
          max = caps.max_bytes;
          const text = !d.message
            ? d.title
            : d.title === "Home Assistant"
              ? d.message
              : d.title + "\n" + d.message;
          bytes = new TextEncoder().encode(text).length;
          if (bytes > max) {
            excluded.push(name);
            continue;
          }
        }
        if (!caps.layout) native = true;
        send.push(id);
      }
      const layout = !ids.length || !!dismiss.length;
      const lg = send.some((id) => this.devices.get(id).caps.lg_graphics);
      if (lg)
        notices.push(
          "LG-Grafikmodus · experimentell. Eine neue Karte ersetzt die vorherige. " +
            (d.kind === "text"
              ? "Lehnt der TV den Start ab, versucht TV Notify die native Textanzeige."
              : "Das Standbild ist für alle Zuschauer sichtbar. Bei einem Fehler wird kein Ersatztext gesendet."),
        );
      if (excluded.length) {
        const reason = d.confirm
          ? "Keine Bestätigung"
          : d.kind === "text"
            ? "Text zu lang"
            : "Kein " + content[d.kind];
        notices.push(reason + " · " + excluded.join(", ") + " übersprungen");
      }
      if (bytes !== null && bytes > max)
        notices.push(
          "Für Matter den Text kürzen. Die Nachricht wird nicht abgeschnitten.",
        );
      if (native)
        notices.push(
          layout
            ? "Position, Akzent, Dauer und Schließen gelten nur für Ziele mit TV-App."
            : "Die Plattform bestimmt Aussehen und Anzeigedauer.",
        );
      return {
        ids,
        send,
        dismiss,
        layout,
        lg,
        bytes,
        max,
        excluded,
        notices,
      };
    }
    payload(d, layout, lg) {
      if (layout) {
        const data = { ...d };
        if (!lg) delete data.lg_symbol;
        return data;
      }
      const { kind, title, message, skip_offline } = d;
      return { kind, title, message, skip_offline };
    }
    valid(d, close = false, layout = true) {
      return (
        (!layout || /^[a-z0-9][a-z0-9_-]{0,47}$/.test(d.slot)) &&
        (close || !!(d.title && (d.kind === "text" || d.camera)))
      );
    }
    paint(keepResult = false) {
      const d = this.values(),
        cam = d.kind !== "text";
      this.all("[data-index]").forEach((el, i) =>
        el.setAttribute("aria-pressed", String(i === this.choice)),
      );
      for (const key of ["kind", "level"])
        this.all("[data-" + key + "]").forEach((el) =>
          el.setAttribute("aria-pressed", String(el.dataset[key] === d[key])),
        );
      const { ids, send, dismiss, layout, lg, bytes, max, excluded, notices } =
        this.routing(d);
      this.all("[data-kind]").forEach((el) => {
        el.disabled =
          !!ids.length &&
          !ids.some((id) =>
            this.devices.get(id).caps.kinds.includes(el.dataset.kind),
          );
      });
      this.devices?.forEach(({ label }, id) =>
        label.toggleAttribute(
          "data-excluded",
          ids.includes(id) && !send.includes(id),
        ),
      );
      const info = this.$(".compat");
      info.hidden = !notices.length;
      info.classList.toggle("caution", !!excluded.length);
      info.textContent = notices.join("\n");
      const counter = this.$("#bytes");
      counter.hidden = bytes === null;
      counter.classList.toggle("over", bytes > max);
      counter.textContent =
        bytes === null
          ? ""
          : "Matter · " + bytes + " / " + max + " UTF-8-Bytes mit Titel";
      this.$("#bodyLabel").hidden = cam;
      const canConfirm =
        !ids.length ||
        ids.some((id) => {
          const { caps } = this.devices.get(id);
          return caps.confirm ?? caps.layout;
        });
      this.$(".switch").hidden = cam || (!canConfirm && !d.confirm);
      this.$("#lgSymbolLabel").hidden = cam || !lg;
      this.$("#layout").hidden = this.$("#slotFields").hidden = !layout;
      this.$("#camLabel").hidden = !cam;
      this.$("#durationLabel").hidden = !layout || !!d.confirm;
      this.$("output").textContent = d.duration + " s";
      this.$(".chip").textContent = !layout
        ? "Systemanzeige"
        : d.confirm
          ? "Bis zur Bestätigung"
          : d.duration + " Sekunden";
      const box = this.$(".box");
      box.classList.toggle("lg", lg);
      box.classList.toggle("has-image", cam);
      box.dataset.tone = d.level;
      this.$(".lg-mark").hidden = !lg || cam;
      this.all(".lg-mark svg").forEach((el) =>
        el.toggleAttribute("hidden", el.dataset.symbol !== d.lg_symbol),
      );
      box.getAnimations({ subtree: true }).forEach((a) => a.cancel());
      box.hidden = false;
      box.style.cssText =
        "--accent:" +
        palette[layout ? d.level : "info"] +
        ";" +
        (layout ? d.position : "top-right")
          .split("-")
          .map(
            (k) =>
              k +
              (lg ? (["top", "bottom"].includes(k) ? ":6%" : ":4%") : ":3.8%"),
          )
          .join(";");
      this.$(".box b").textContent = d.title || "Titel";
      this.$(".box span").hidden = cam || !d.message;
      this.$(".box span").textContent = d.message || "";
      this.$(".box em").hidden = !d.confirm;
      this.$(".progress").hidden = !layout || !!d.confirm;
      this.$(".cam").hidden = !cam;
      this.$(".cam div").textContent =
        (d.kind === "live" ? "Livebild" : "Standbild") + " · Platzhalter";
      const ready = send.length > 0 && this.valid(d, false, layout);
      this.$("#check").disabled = !ids.length || this.busy;
      this.showRenewal(ids);
      this.$("#send").disabled = !ready || this.busy;
      this.$("#dismiss").disabled =
        !dismiss.length || !this.valid(d, true) || this.busy;
      this.$("#selectAll").textContent =
        ids.length && ids.length === this.all(".targets input").length
          ? "Auswahl aufheben"
          : "Alle wählen";
      this.$("pre").textContent = ready
        ? [
            "action: tv_notify.send",
            "target:",
            "  entity_id:",
            ...send.map((id) => "    - " + id),
            "data:",
            ...Object.entries(this.payload(d, layout, lg)).map(
              ([k, v]) => "  " + k + ": " + JSON.stringify(v),
            ),
          ].join("\n")
        : excluded.length && !send.length
          ? "Kein passendes Ziel für diese Meldung."
          : "Ziel und vollständige Meldung auswählen.";
      this.$("#copy").disabled = !ready;
      if (!this.busy && !keepResult)
        this.report(
          !this.valid(d, true, layout)
            ? "Kennung prüfen. Erlaubt sind Kleinbuchstaben, Zahlen, - und _."
            : this.demo
              ? "Simulation ohne Verbindung zu echten Fernsehern."
              : "",
        );
    }
    play() {
      const box = this.$(".box"),
        d = this.values();
      box.hidden = false;
      box.getAnimations({ subtree: true }).forEach((a) => a.cancel());
      if (!matchMedia("(prefers-reduced-motion: reduce)").matches)
        box.animate(
          [
            {
              transform:
                "translateX(" +
                (d.position.includes("right") ? "" : "-") +
                "120%)",
              opacity: 0,
            },
            { transform: "translateX(0)", opacity: 1 },
          ],
          { duration: 260, easing: "ease-out" },
        );
      if (!this.$(".progress").hidden)
        this.$(".progress").animate(
          [{ transform: "scaleX(1)" }, { transform: "scaleX(0)" }],
          { duration: d.duration * 1000, fill: "forwards" },
        ).onfinish = () => (box.hidden = true);
    }
    showRenewal(ids) {
      const device = ids.length === 1 && this.devices.get(ids[0]);
      const info = device?.caps?.lg_graphics && device.renewal;
      const area = this.$(".renewal");
      area.hidden = !info;
      if (!info) return;
      const online = info.online;
      area.toggleAttribute("data-warning", !!info.warning);
      this.$(".renewal .badge").textContent = info.warning
        ? "Prüfung nötig"
        : info.automatic
          ? online
            ? "Automatik unter 168 h"
            : "Wöchentlich"
          : "Manuell";
      const format = (stamp) =>
        !stamp
          ? "–"
          : new Date(stamp).toLocaleString("de-DE", {
              day: "2-digit",
              month: "2-digit",
              year: "numeric",
              hour: "2-digit",
              minute: "2-digit",
            });
      this.$("#lgTimes").hidden = !online;
      this.$("#lgRefresh").hidden = !online;
      this.$("#lgRefresh").disabled =
        !!this.busy ||
        !!online?.checking ||
        ["requesting", "verifying", "missing_target"].includes(info.status);
      if (online) {
        const minutes = Math.max(
          0,
          Math.ceil((Date.parse(online.expires_at) - Date.now()) / 60000),
        );
        this.$("#lgRemaining").textContent =
          online.available && Number.isFinite(minutes)
            ? Math.floor(minutes / 60) +
              " h " +
              String(minutes % 60).padStart(2, "0") +
              " min"
            : "Nicht verfügbar";
        this.$("#lgExpiry").textContent = format(online.expires_at);
        this.$("#lgConfirmed").textContent = online.last_confirmed
          ? format(online.last_confirmed)
          : "Noch keine";
        this.$("#lgChecked").textContent = format(online.checked_at);
      }
      this.$("#lgHint").textContent = online
        ? online.checking
          ? "Restlaufzeit wird abgerufen …"
          : "Nächste Abfrage bei LG am " + format(online.next_check) + "."
        : "Der App-Start kann das Bild unterbrechen. Prüfe „Remain Session“ am LG vor und nach der Anfrage.";
      const states = {
        monitoring:
          "Nur Restlaufzeit überwachen. Die Verlängerung ist ausgeschaltet.",
        verifying:
          "App-Start angenommen. TV Notify prüft das neue Ablaufdatum.",
        missing_reading: this.renewalResult(
          online?.error || "invalid_response",
        ),
        expired:
          "Laufzeit abgelaufen. Developer Mode am LG prüfen und erneut aktivieren.",
        manual: "Automatik aus. Zum Aktivieren das LG-Ziel neu konfigurieren.",
        off: "Wartet, bis der TV wieder eingeschaltet ist.",
        busy: "Wartet auf das Ende der Wiedergabe.",
        unknown: "Wartet auf eine Verbindung zum TV.",
        missing_target: "LG-Verknüpfung prüfen.",
        waiting_home: "Wartet auf die LG-Startseite.",
        pending: "Prüft, ob die LG-Startseite geöffnet bleibt.",
        requesting: "Anfrage läuft …",
        retry: "Neuer Versuch ab ",
        scheduled: "Nächste Anfrage ab ",
      };
      const lines = [states[info.status] || "Status unbekannt"];
      if (["scheduled", "retry"].includes(info.status) && info.next_attempt)
        lines[0] += format(info.next_attempt);
      const verification = {
        confirmed: "Verlängerung bestätigt.",
        unchanged: "Laufzeit nicht verlängert. Am TV prüfen.",
        unverified: "Neue Laufzeit nicht bestätigt.",
        no_baseline: "Kein Vergleichswert vor der Anfrage.",
      };
      if (
        this.lgResult?.id === ids[0] &&
        info.last_accepted !== this.lgResult.previous &&
        info.last_result === "requested" &&
        verification[online?.verification]
      ) {
        this.report(
          device.name + " · " + verification[online.verification],
          online.verification !== "confirmed",
        );
      }
      if (info.last_attempt && info.status !== "verifying")
        lines.push(
          "Letzter Versuch am " +
            format(info.last_attempt) +
            " · " +
            ((info.last_result === "requested" &&
              verification[online?.verification]) ||
              this.renewalResult(info.last_result)),
        );
      if (info.failures) lines.push("Fehlversuche in Folge · " + info.failures);
      if (info.warning && info.status !== "expired")
        lines.unshift(
          info.warning_reason === "urgent"
            ? "Unter 72 Stunden. „Remain Session“ am LG prüfen und rechtzeitig „EXTEND“ wählen."
            : "Bitte die verbleibende Zeit am TV prüfen.",
        );
      this.$("#lgSchedule").textContent = lines.join("\n");
      const button = this.$("#lgExtend");
      button.disabled =
        !!this.busy ||
        !!online?.checking ||
        ["requesting", "verifying", "expired", "missing_target"].includes(
          info.status,
        ) ||
        !["on", "idle"].includes(device.status);
      button.textContent = this.demo
        ? "Anfrage simulieren"
        : online
          ? "Verlängerung anfordern"
          : "Einmalige Verlängerung anfordern";
    }
    renewalResult(status) {
      return (
        {
          requested: "App-Start angenommen. Restlaufzeit unbestätigt.",
          updated: "Restlaufzeit abgerufen.",
          denied:
            "LG bestätigt die Sitzung nicht. Developer Mode und Sitzungstoken prüfen.",
          invalid_response: "Keine gültige Restlaufzeit von LG.",
          unreachable: "LG ist gerade nicht erreichbar.",
          verifying: "Die Verlängerung wird noch geprüft.",
          expired: "Laufzeit abgelaufen. Developer Mode am LG prüfen.",
          rejected: "Start abgelehnt. Developer Mode prüfen.",
          uncertain: "Keine eindeutige Antwort vom TV.",
          unverified_home: "Startseite nicht bestätigt. Kein App-Start.",
          no_command: "LG-Befehlsaktion fehlt.",
          missing_target: "LG-Verknüpfung prüfen.",
          busy: "TV ist beschäftigt. Wiedergabe zuerst beenden.",
          off: "TV ausgeschaltet.",
          unknown: "TV-Status unbekannt.",
          recent: "Bitte eine Minute bis zur nächsten Anfrage warten.",
          in_progress: "Eine Anfrage läuft bereits.",
        }[status] || "Keine Rückmeldung."
      );
    }
    async lgAction(extend) {
      const ids = this.targets();
      const device = ids.length === 1 && this.devices.get(ids[0]);
      if (
        !device?.renewal ||
        (!extend && !device.renewal.online) ||
        this.$(extend ? "#lgExtend" : "#lgRefresh").disabled
      )
        return;
      if (this.demo) {
        this.report(
          "Simulation · " +
            this.renewalResult(extend ? "requested" : "updated"),
        );
        return;
      }
      if (
        extend &&
        !window.confirm(
          "Developer Mode auf „" +
            device.name +
            "“ zur Verlängerung öffnen? Die App kann das laufende Bild unterbrechen.",
        )
      )
        return;
      this.busy = true;
      this.paint();
      this.report(
        extend
          ? "Verlängerung wird angefordert …"
          : "Restlaufzeit wird abgerufen …",
      );
      try {
        const { response } = await this.ha.callWS({
          type: "call_service",
          domain: "tv_notify",
          service: extend ? "extend_lg" : "refresh_lg",
          return_response: true,
          service_data: extend ? { confirm: true } : {},
          target: { entity_id: ids[0] },
        });
        const status = response?.[ids[0]]?.status;
        this.report(
          device.name + " · " + this.renewalResult(status),
          !["requested", "updated"].includes(status),
        );
        if (status === "requested" && device.renewal.online) {
          this.lgResult = {
            id: ids[0],
            previous: device.renewal.last_accepted,
          };
        }
      } catch {
        this.report(
          "Anfrage fehlgeschlagen. LG-Ziel und Berechtigungen prüfen.",
          true,
        );
      } finally {
        this.busy = false;
        this.paint(true);
      }
    }
    report(text, error = false) {
      this.lgResult = null;
      const r = this.$(".results");
      r.classList.toggle("error", error);
      r.textContent = text;
    }
    async dispatch(op) {
      const d = this.values(),
        route = this.routing(d),
        checking = op === "check",
        closing = op === "dismiss",
        ids = checking ? route.ids : closing ? route.dismiss : route.send;
      if (
        this.busy ||
        !ids.length ||
        (!checking && !this.valid(d, closing, route.layout))
      )
        return;
      if (closing) this.$(".box").hidden = true;
      else if (!checking) this.play();
      if (this.demo) {
        const results = ids.map((id) => {
          const { name, off, caps } = this.devices.get(id);
          const status = off
            ? checking
              ? "aus"
              : "übersprungen (aus)"
            : checking
              ? caps.layout
                ? "bereit"
                : "HA-Ziel verfügbar"
              : closing
                ? "geschlossen"
                : caps.layout
                  ? "angezeigt"
                  : "weitergeleitet";
          return name + " · " + status;
        });
        this.report(
          "Simuliert · " +
            ids.length +
            " Ziel" +
            (ids.length > 1 ? "e" : "") +
            " · keine Übertragung\n" +
            results.join("\n"),
        );
        return;
      }
      this.busy = true;
      this.$("#check").disabled =
        this.$("#send").disabled =
        this.$("#dismiss").disabled =
          true;
      this.report("Anfrage läuft …");
      const labels = {
        accepted: "angenommen",
        sent: "übermittelt",
        event: "Ereignis ausgelöst",
        warning: "mit Warnung angenommen",
        ready: "Empfänger bereit",
        forwarded: "an die Integration übergeben",
        lg_ready: "LG-Grafik-App installiert",
        lg_missing: "LG-Grafik-App fehlt · IPK im Assistenten installieren",
        lg_unverified: "LG-App-Liste nicht prüfbar",
        lg_no_command: "LG-Befehlsaktion fehlt · Integration prüfen",
        lg_requested: "Einblendung angefordert · Sichtbarkeit am TV prüfen",
        lg_fallback: "Start nicht möglich · als LG-Text weitergeleitet",
        lg_closed: "Schließen angefordert",
        lg_not_current: "Kennung ist nicht aktuell · nichts geschlossen",
        configured: "HA-Ziel verfügbar",
        missing_target: "HA-Ziel nicht verfügbar",
        unverified: "App-Status nicht prüfbar",
        off: "TV aus",
        unknown: "TV-Status unbekannt",
        offline: "App getrennt",
        cannot_connect: "Empfänger nicht erreichbar",
        invalid_auth: "TV-Token ungültig",
        rejected: "Anfrage abgelehnt",
      };
      const results = await Promise.all(
        ids.map(async (id) => {
          const device = this.devices.get(id);
          if (!device) return [false, id + " · Ziel fehlt"];
          const name = device.name;
          try {
            const { response } = await this.ha.callWS({
              type: "call_service",
              domain: "tv_notify",
              service: op,
              return_response: true,
              service_data: checking
                ? {}
                : closing
                  ? { slot: d.slot }
                  : this.payload(
                      d,
                      device.caps.layout,
                      device.caps.lg_graphics,
                    ),
              target: { entity_id: id },
            });
            const status = response?.[id]?.status;
            const skipped =
              !checking &&
              ["off", "unknown", "offline", "missing_target"].includes(status);
            const ok =
              status in labels &&
              ![
                "invalid_auth",
                "cannot_connect",
                "rejected",
                "lg_missing",
                "lg_unverified",
                "lg_no_command",
              ].includes(status);
            return [
              ok,
              name +
                " · " +
                (skipped ? "übersprungen · " : "") +
                (labels[status] || "Keine Rückmeldung"),
            ];
          } catch (e) {
            return [
              false,
              name + " · " + (e.message || "Übertragung fehlgeschlagen"),
            ];
          }
        }),
      );
      this.busy = false;
      this.paint();
      if (closing) this.$(".box").hidden = true;
      this.report(
        results.map((r) => r[1]).join("\n"),
        results.some((r) => !r[0]),
      );
    }
    savedMenu() {
      const menu = this.$("#saved");
      menu.length = 1;
      for (const name of this.saved.keys()) menu.add(new Option(name, name));
    }
    store(remove) {
      const menu = this.$("#saved"),
        d = this.values();
      if (!remove && !this.valid(d)) {
        this.report("Titel, Kennung und ggf. Kamera prüfen.", true);
        return;
      }
      const name = remove
        ? menu.value
        : prompt("Name der Vorlage", d.title)?.trim();
      if (!name) return;
      if (
        this.saved.has(name) &&
        !confirm(
          "Vorlage „" + name + "“ " + (remove ? "löschen" : "ersetzen") + "?",
        )
      )
        return;
      const next = new Map(this.saved);
      if (remove) next.delete(name);
      else next.set(name, d);
      try {
        localStorage.setItem(this.storage, JSON.stringify([...next]));
      } catch {
        this.report("Speichern in diesem Browser nicht möglich.", true);
        return;
      }
      this.saved = next;
      this.savedMenu();
      menu.value = remove ? "" : name;
      this.report(
        remove
          ? "Vorlage gelöscht."
          : "Vorlage im Browser gespeichert. Unter „Kennung & Vorlagen“ wieder öffnen.",
      );
    }
  }
  if (!customElements.get("tv-notify-designer"))
    customElements.define("tv-notify-designer", Designer);
})();
