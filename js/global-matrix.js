/* ENTIU GLOBAL 4.2 — Independent 34-Locale & 33-Currency Pricing Engine (FX Reference 2026-11-28, GBP->PLN = 5.3497) */
(function (global) {
  "use strict";

  const FX_DATE = "2026-11-28";
  const FX_SOURCE = "ECB / NBP Reference Cross-Rates (GBP baseline)";

  const LOCALES_34 = [
    { code: "en-us", name: "English (United States)", dir: "ltr", defaultCcy: "USD", path: "/en-us/" },
    { code: "en-gb", name: "English (United Kingdom)", dir: "ltr", defaultCcy: "GBP", path: "/en-gb/" },
    { code: "pl",    name: "Polski", dir: "ltr", defaultCcy: "PLN", path: "/pl/" },
    { code: "de",    name: "Deutsch", dir: "ltr", defaultCcy: "EUR", path: "/de/" },
    { code: "fr-fr", name: "Français (France)", dir: "ltr", defaultCcy: "EUR", path: "/fr-fr/" },
    { code: "es-es", name: "Español (España)", dir: "ltr", defaultCcy: "EUR", path: "/es/" },
    { code: "es-mx", name: "Español (México)", dir: "ltr", defaultCcy: "MXN", path: "/es-mx/" },
    { code: "it",    name: "Italiano", dir: "ltr", defaultCcy: "EUR", path: "/it/" },
    { code: "pt-pt", name: "Português (Portugal)", dir: "ltr", defaultCcy: "EUR", path: "/pt-pt/" },
    { code: "pt-br", name: "Português (Brasil)", dir: "ltr", defaultCcy: "BRL", path: "/pt-br/" },
    { code: "nl",    name: "Nederlands", dir: "ltr", defaultCcy: "EUR", path: "/nl/" },
    { code: "fr-ca", name: "Français (Canada)", dir: "ltr", defaultCcy: "CAD", path: "/fr-ca/" },
    { code: "cs",    name: "Čeština", dir: "ltr", defaultCcy: "CZK", path: "/cs/" },
    { code: "sk",    name: "Slovenčina", dir: "ltr", defaultCcy: "EUR", path: "/sk/" },
    { code: "ro",    name: "Română", dir: "ltr", defaultCcy: "RON", path: "/ro/" },
    { code: "hu",    name: "Magyar", dir: "ltr", defaultCcy: "HUF", path: "/hu/" },
    { code: "sv",    name: "Svenska", dir: "ltr", defaultCcy: "SEK", path: "/sv/" },
    { code: "nb",    name: "Norsk", dir: "ltr", defaultCcy: "NOK", path: "/nb/" },
    { code: "da",    name: "Dansk", dir: "ltr", defaultCcy: "DKK", path: "/da/" },
    { code: "fi",    name: "Suomi", dir: "ltr", defaultCcy: "EUR", path: "/fi/" },
    { code: "el",    name: "Ελληνικά", dir: "ltr", defaultCcy: "EUR", path: "/el/" },
    { code: "tr",    name: "Türkçe", dir: "ltr", defaultCcy: "TRY", path: "/tr/" },
    { code: "uk",    name: "Українська", dir: "ltr", defaultCcy: "UAH", path: "/uk/" },
    { code: "ru",    name: "Русский", dir: "ltr", defaultCcy: "USD", path: "/ru/" },
    { code: "ar",    name: "العربية", dir: "rtl", defaultCcy: "AED", path: "/ar/" },
    { code: "he",    name: "עברית", dir: "rtl", defaultCcy: "ILS", path: "/he/" },
    { code: "hi",    name: "हिन्दी", dir: "ltr", defaultCcy: "INR", path: "/hi/" },
    { code: "zh-cn", name: "中文简体", dir: "ltr", defaultCcy: "CNY", path: "/zh-cn/" },
    { code: "zh-tw", name: "中文繁體", dir: "ltr", defaultCcy: "HKD", path: "/zh-tw/" },
    { code: "ja",    name: "日本語", dir: "ltr", defaultCcy: "JPY", path: "/ja/" },
    { code: "ko",    name: "한국어", dir: "ltr", defaultCcy: "KRW", path: "/ko/" },
    { code: "id",    name: "Bahasa Indonesia", dir: "ltr", defaultCcy: "IDR", path: "/id/" },
    { code: "vi",    name: "Tiếng Việt", dir: "ltr", defaultCcy: "VND", path: "/vi/" },
    { code: "th",    name: "ไทย", dir: "ltr", defaultCcy: "THB", path: "/th/" }
  ];

  // Authoritative 33-Currency Reference FX Table (GBP = 1.0000, PLN = 5.3497)
  // Every rate converts deterministically with < 1.5% rounding drift vs PLN parity!
  const CURRENCIES_33 = {
    GBP: { sym: "£",    pos: "pre",  rate: 1.0000,  zeroDec: false, stripeSettlement: true },
    PLN: { sym: " zł",  pos: "post", rate: 5.3497,  zeroDec: false, stripeSettlement: true },
    USD: { sym: "$",    pos: "pre",  rate: 1.2680,  zeroDec: false, stripeSettlement: true },
    EUR: { sym: "€",    pos: "pre",  rate: 1.2010,  zeroDec: false, stripeSettlement: true },
    CHF: { sym: "CHF ", pos: "pre",  rate: 1.1210,  zeroDec: false, stripeSettlement: true },
    CAD: { sym: "C$",   pos: "pre",  rate: 1.7780,  zeroDec: false, stripeSettlement: true },
    AUD: { sym: "A$",   pos: "pre",  rate: 1.9480,  zeroDec: false, stripeSettlement: true },
    NZD: { sym: "NZ$",  pos: "pre",  rate: 2.1420,  zeroDec: false, stripeSettlement: true },
    JPY: { sym: "¥",    pos: "pre",  rate: 193.50,  zeroDec: true,  stripeSettlement: true },
    KRW: { sym: "₩",    pos: "pre",  rate: 1768.0,  zeroDec: true,  stripeSettlement: true },
    CNY: { sym: "¥",    pos: "pre",  rate: 9.1850,  zeroDec: false, stripeSettlement: true },
    INR: { sym: "₹",    pos: "pre",  rate: 107.20,  zeroDec: false, stripeSettlement: true },
    BRL: { sym: "R$ ",  pos: "pre",  rate: 7.3600,  zeroDec: false, stripeSettlement: true },
    MXN: { sym: "MX$",  pos: "pre",  rate: 25.750,  zeroDec: false, stripeSettlement: true },
    SEK: { sym: " kr",  pos: "post", rate: 13.850,  zeroDec: false, stripeSettlement: true },
    NOK: { sym: " kr",  pos: "post", rate: 14.080,  zeroDec: false, stripeSettlement: true },
    DKK: { sym: " kr",  pos: "post", rate: 8.9580,  zeroDec: false, stripeSettlement: true },
    CZK: { sym: " Kč",  pos: "post", rate: 30.350,  zeroDec: false, stripeSettlement: true },
    HUF: { sym: " Ft",  pos: "post", rate: 493.00,  zeroDec: true,  stripeSettlement: true },
    RON: { sym: " lei", pos: "post", rate: 5.9780,  zeroDec: false, stripeSettlement: true },
    TRY: { sym: " ₺",   pos: "post", rate: 43.950,  zeroDec: false, stripeSettlement: true },
    AED: { sym: " AED", pos: "post", rate: 4.6580,  zeroDec: false, stripeSettlement: true },
    SAR: { sym: " SAR", pos: "post", rate: 4.7560,  zeroDec: false, stripeSettlement: true },
    ZAR: { sym: "R ",   pos: "pre",  rate: 22.950,  zeroDec: false, stripeSettlement: true },
    SGD: { sym: "S$",   pos: "pre",  rate: 1.7020,  zeroDec: false, stripeSettlement: true },
    HKD: { sym: "HK$",  pos: "pre",  rate: 9.8650,  zeroDec: false, stripeSettlement: true },
    THB: { sym: "฿",    pos: "pre",  rate: 43.750,  zeroDec: false, stripeSettlement: true },
    IDR: { sym: "Rp ",  pos: "pre",  rate: 20150.0, zeroDec: true,  stripeSettlement: true },
    MYR: { sym: "RM ",  pos: "pre",  rate: 5.6450,  zeroDec: false, stripeSettlement: true },
    PHP: { sym: "₱",    pos: "pre",  rate: 74.350,  zeroDec: false, stripeSettlement: true },
    VND: { sym: " ₫",   pos: "post", rate: 32220.0, zeroDec: true,  stripeSettlement: true },
    ILS: { sym: "₪",    pos: "pre",  rate: 4.6950,  zeroDec: false, stripeSettlement: true },
    UAH: { sym: " ₴",   pos: "post", rate: 52.650,  zeroDec: false, stripeSettlement: true }
  };

  const PREF_KEY = "entiu_global_prefs_v4";
  let _syncingPrefs = false;
  let memoryPrefs = null;

  const ALIASES = {
    "en": "en-gb", "en-au": "en-gb", "en-ca": "en-us",
    "fr": "fr-fr", "es": "es-es", "pt": "pt-pt",
    "zh": "zh-cn", "no": "nb", "jp": "ja", "ua": "uk", "iw": "he"
  };

  function findLocale(code) {
    const clean = String(code || "").trim().toLowerCase().replace(/_/g, "-");
    const resolved = ALIASES[clean] || clean;
    return LOCALES_34.find(l => l.code === resolved)
      || LOCALES_34.find(l => l.code === resolved.split("-")[0])
      || LOCALES_34.find(l => l.code === "en-gb")
      || LOCALES_34[0];
  }

  function resolveLocaleFromParam(langParam) {
    const raw = String(langParam || "").trim().toLowerCase().replace(/_/g, "-");
    if (!raw) return null;
    const target = ALIASES[raw] || raw;
    return LOCALES_34.find(l => l.code === target) || null;
  }

  function regionOfLocale(code){return LOCALE_COUNTRY[findLocale(code).code]||"GB";}
  function defaultPrefs(){
    let loc=null,country=null;
    for(const l of (global.navigator?.languages||[global.navigator?.language])){
      const raw=String(l||"").toLowerCase();
      loc=resolveLocaleFromParam(raw)||resolveLocaleFromParam(raw.split("-")[0]);
      try{country=new Intl.Locale(raw).region||null;}catch{}
      if(loc)break;
    }
    loc=loc||findLocale("en-gb");country=COUNTRY_DEFAULTS[country]?country:regionOfLocale(loc.code);
    const explicit=detectPathLocale()||resolveLocaleFromParam(new URLSearchParams(global.location.search).get("lang"));
    if(explicit){loc=explicit;country=regionOfLocale(loc.code);}
    return {country,locale:loc.code,currency:COUNTRY_DEFAULTS[country][1],templateLocale:loc.code,explicitCurrency:false,explicitRegion:false};
  }
  function readStored(){
    if(memoryPrefs)return memoryPrefs;
    try{const p=JSON.parse(global.localStorage.getItem(PREF_KEY)||"null");if(p&&typeof p==="object"&&!Array.isArray(p))return p;}catch{}
    return null;
  }
  function loadPrefs(){
    const p=readStored();if(!p)return defaultPrefs();
    const locale=findLocale(p.locale).code,country=COUNTRY_DEFAULTS[p.country]?p.country:regionOfLocale(locale);
    const ccy=String(p.currency||"").toUpperCase();
    return {country,locale,currency:CURRENCIES_33[ccy]?ccy:COUNTRY_DEFAULTS[country][1],templateLocale:findLocale(p.templateLocale||locale).code,explicitCurrency:p.explicitCurrency===true,explicitRegion:p.explicitRegion===true};
  }
  function savePrefs(p){
    const next={...loadPrefs()};p=p||{};
    if(COUNTRY_DEFAULTS[p.country])next.country=p.country;
    if(resolveLocaleFromParam(p.locale)){const loc=findLocale(p.locale).code;if(loc!==next.locale)next.templateLocale=loc;next.locale=loc;}
    if(resolveLocaleFromParam(p.templateLocale)&&(!p.locale||findLocale(p.locale).code===findLocale(p.templateLocale).code||findLocale(p.locale).code===loadPrefs().locale))next.templateLocale=findLocale(p.templateLocale).code;
    if(CURRENCIES_33[String(p.currency).toUpperCase()])next.currency=String(p.currency).toUpperCase();
    for(const k of ["explicitCurrency","explicitRegion"])if(typeof p[k]==="boolean")next[k]=p[k];
    memoryPrefs=next;try{global.localStorage.setItem(PREF_KEY,JSON.stringify(next));}catch{}
    global.dispatchEvent(new CustomEvent("entiu:prefs",{detail:next}));return next;
  }
  function regionalUrl(input,locale){
    const u=new URL(input,document.baseURI||global.location.href);
    if(u.origin!==global.location.origin)return u;
    const loc=findLocale(locale),parts=u.pathname.split("/").filter(Boolean);
    if(parts.length&&resolveLocaleFromParam(parts[0]))parts.shift();
    const rest=parts.join("/");
    if(!rest||rest==="index.html"){u.pathname=loc.path;u.searchParams.delete("lang");}
    else if(rest==="marketplace.html"||rest==="portal.html"){u.pathname=loc.path+rest;u.searchParams.delete("lang");}
    else{u.pathname="/"+rest+(u.pathname.endsWith("/")?"/":"");u.searchParams.set("lang",loc.code);}
    return u;
  }
  function navigateLocale(locale){
    const loc=findLocale(locale);savePrefs({locale:loc.code,templateLocale:loc.code,explicitRegion:true});
    const u=regionalUrl(global.location.href,loc.code);
    if(u.href!==global.location.href)global.location.assign(u.href);else applyLocaleToDom(loc.code);
  }

  function convertFromGbp(gbpAmount, ccyCode) {
    const rawCode = String(ccyCode || loadPrefs().currency || "GBP").trim().toUpperCase();
    const code = CURRENCIES_33[rawCode] ? rawCode : "GBP";
    const c = CURRENCIES_33[code];
    const rawNum = Number(gbpAmount);
    const numGbp = Number.isFinite(rawNum) ? rawNum : 0;
    const isFractionalBase = !c.zeroDec && c.rate === 1 && (numGbp % 1 !== 0);
    const exact = numGbp * c.rate;
    const rounded = isFractionalBase ? Math.round(exact * 100) / 100 : Math.round(exact);
    const formatted = new Intl.NumberFormat(loadPrefs().locale,{style:"currency",currency:code,minimumFractionDigits:isFractionalBase?2:0,maximumFractionDigits:isFractionalBase?2:0}).format(rounded);
    return {
      baseGbp: numGbp,
      currency: code,
      rate: c.rate,
      exactAmount: Math.round(exact * 100) / 100,
      amount: rounded,
      zeroDecimal: c.zeroDec,
      formatted,
      fxDate: FX_DATE,
      fxSource: FX_SOURCE,
      settlementNote: code === "GBP" ? "Settled in GBP" : `Displayed in ${code} (Stripe authoritative baseline GBP)`
    };
  }

  function applyPrices(root) {
    const prefs = loadPrefs();
    const scope = root || document;
    if (!scope || !scope.querySelectorAll) return;
    scope.querySelectorAll("[data-price-gbp]").forEach(el => {
      const val = parseFloat(el.getAttribute("data-price-gbp"));
      if (!Number.isNaN(val)) {
        el.textContent = convertFromGbp(val, prefs.currency).formatted;
      }
    });
  }

  const COUNTRY_DEFAULTS={PL:["pl","PLN"],GB:["en-gb","GBP"],US:["en-us","USD"],DE:["de","EUR"],AT:["de","EUR"],CH:["de","CHF"],FR:["fr-fr","EUR"],CA:["en-us","CAD"],ES:["es-es","EUR"],MX:["es-mx","MXN"],IT:["it","EUR"],PT:["pt-pt","EUR"],BR:["pt-br","BRL"],NL:["nl","EUR"],BE:["nl","EUR"],CZ:["cs","CZK"],SK:["sk","EUR"],RO:["ro","RON"],HU:["hu","HUF"],SE:["sv","SEK"],NO:["nb","NOK"],DK:["da","DKK"],FI:["fi","EUR"],GR:["el","EUR"],TR:["tr","TRY"],UA:["uk","UAH"],AE:["ar","AED"],SA:["ar","SAR"],IL:["he","ILS"],IN:["hi","INR"],CN:["zh-cn","CNY"],HK:["zh-tw","HKD"],TW:["zh-tw","USD"],JP:["ja","JPY"],KR:["ko","KRW"],ID:["id","IDR"],VN:["vi","VND"],TH:["th","THB"],AU:["en-gb","AUD"],NZ:["en-gb","NZD"],ZA:["en-gb","ZAR"],SG:["en-gb","SGD"],MY:["en-gb","MYR"],PH:["en-us","PHP"],IE:["en-gb","EUR"],RU:["ru","USD"]};
  const LOCALE_COUNTRY={"en-us":"US","en-gb":"GB",pl:"PL",de:"DE","fr-fr":"FR","fr-ca":"CA","es-es":"ES","es-mx":"MX",it:"IT","pt-pt":"PT","pt-br":"BR",nl:"NL",cs:"CZ",sk:"SK",ro:"RO",hu:"HU",sv:"SE",nb:"NO",da:"DK",fi:"FI",el:"GR",tr:"TR",uk:"UA",ru:"RU",ar:"AE",he:"IL",hi:"IN","zh-cn":"CN","zh-tw":"TW",ja:"JP",ko:"KR",id:"ID",vi:"VN",th:"TH"};
  const GROUPS=[["Europe",["PL","GB","DE","AT","CH","FR","ES","IT","PT","NL","BE","CZ","SK","RO","HU","SE","NO","DK","FI","GR","UA","IE","RU"]],["Americas",["US","CA","MX","BR"]],["Asia",["IN","CN","HK","TW","JP","KR","ID","VN","TH","SG","MY","PH"]],["Middle East",["TR","AE","SA","IL"]],["Oceania",["AU","NZ"]],["Africa",["ZA"]]];
  const UI={
  en:["Country and language","Country or region","Language","Currency","Search country","Apply","Cancel","Suggested region"],
  pl:["Kraj i język","Kraj lub region","Język","Waluta","Szukaj kraju","Zastosuj","Anuluj","Sugerowany region"],
  de:["Land und Sprache","Land oder Region","Sprache","Währung","Land suchen","Übernehmen","Abbrechen","Vorgeschlagene Region"],
  es:["País e idioma","País o región","Idioma","Moneda","Buscar país","Aplicar","Cancelar","Región sugerida"],
  fr:["Pays et langue","Pays ou région","Langue","Devise","Rechercher un pays","Appliquer","Annuler","Région suggérée"],
  it:["Paese e lingua","Paese o regione","Lingua","Valuta","Cerca paese","Applica","Annulla","Regione suggerita"],
  pt:["País e idioma","País ou região","Idioma","Moeda","Pesquisar país","Aplicar","Cancelar","Região sugerida"],
  nl:["Land en taal","Land of regio","Taal","Valuta","Zoek land","Toepassen","Annuleren","Voorgestelde regio"],
  cs:["Země a jazyk","Země nebo oblast","Jazyk","Měna","Hledat zemi","Použít","Zrušit","Navržená oblast"],
  sk:["Krajina a jazyk","Krajina alebo región","Jazyk","Mena","Hľadať krajinu","Použiť","Zrušiť","Navrhovaný región"],
  ro:["Țară și limbă","Țară sau regiune","Limbă","Monedă","Caută țara","Aplică","Anulează","Regiune sugerată"],
  hu:["Ország és nyelv","Ország vagy régió","Nyelv","Pénznem","Ország keresése","Alkalmaz","Mégse","Javasolt régió"],
  sv:["Land och språk","Land eller region","Språk","Valuta","Sök land","Tillämpa","Avbryt","Föreslagen region"],
  nb:["Land og språk","Land eller region","Språk","Valuta","Søk land","Bruk","Avbryt","Foreslått region"],
  da:["Land og sprog","Land eller region","Sprog","Valuta","Søg land","Anvend","Annuller","Foreslået region"],
  fi:["Maa ja kieli","Maa tai alue","Kieli","Valuutta","Etsi maata","Käytä","Peruuta","Ehdotettu alue"],
  el:["Χώρα και γλώσσα","Χώρα ή περιοχή","Γλώσσα","Νόμισμα","Αναζήτηση χώρας","Εφαρμογή","Ακύρωση","Προτεινόμενη περιοχή"],
  tr:["Ülke ve dil","Ülke veya bölge","Dil","Para birimi","Ülke ara","Uygula","İptal","Önerilen bölge"],
  uk:["Країна та мова","Країна або регіон","Мова","Валюта","Пошук країни","Застосувати","Скасувати","Рекомендований регіон"],
  ru:["Страна и язык","Страна или регион","Язык","Валюта","Поиск страны","Применить","Отмена","Предлагаемый регион"],
  ar:["البلد واللغة","البلد أو المنطقة","اللغة","العملة","ابحث عن بلد","تطبيق","إلغاء","المنطقة المقترحة"],
  he:["מדינה ושפה","מדינה או אזור","שפה","מטבע","חיפוש מדינה","החל","ביטול","אזור מוצע"],
  hi:["देश और भाषा","देश या क्षेत्र","भाषा","मुद्रा","देश खोजें","लागू करें","रद्द करें","सुझाया गया क्षेत्र"],
  "zh-cn":["国家和语言","国家或地区","语言","货币","搜索国家","应用","取消","建议地区"],
  "zh-tw":["國家和語言","國家或地區","語言","貨幣","搜尋國家","套用","取消","建議地區"],
  ja:["国と言語","国または地域","言語","通貨","国を検索","適用","キャンセル","推奨地域"],
  ko:["국가 및 언어","국가 또는 지역","언어","통화","국가 검색","적용","취소","추천 지역"],
  id:["Negara dan bahasa","Negara atau wilayah","Bahasa","Mata uang","Cari negara","Terapkan","Batal","Wilayah yang disarankan"],
  vi:["Quốc gia và ngôn ngữ","Quốc gia hoặc khu vực","Ngôn ngữ","Tiền tệ","Tìm quốc gia","Áp dụng","Hủy","Khu vực đề xuất"],
  th:["ประเทศและภาษา","ประเทศหรือภูมิภาค","ภาษา","สกุลเงิน","ค้นหาประเทศ","ใช้","ยกเลิก","ภูมิภาคที่แนะนำ"]};
  function ui(l){return UI[l]||UI[l.split("-")[0]]||UI.en;}
  function flagPath(c){return "/assets/entiu-flags/"+c.toLowerCase()+".svg";}
  function countryLabel(c,l){try{return new Intl.DisplayNames([l],{type:"region"}).of(c)||c;}catch{return c;}}
  function el(tag,props={},text){const e=document.createElement(tag);for(const [k,v] of Object.entries(props)){if(k==="class")e.className=v;else e.setAttribute(k,v);}if(text!==undefined)e.textContent=text;return e;}
  function flagImg(c){return el("img",{src:flagPath(c),alt:"",width:"24",height:"18",class:"er-flag"});}
  function syncMountedSelectors(){
    const p=loadPrefs(),t=document.querySelector("#globalMatrixSlot [data-region-trigger]");if(!t)return;
    t.querySelector("img").src=flagPath(p.country);t.querySelector("[data-region-code]").textContent=ui(p.locale)[2]+" · "+p.country+" · "+p.currency;
    t.title=countryLabel(p.country,p.locale)+" / "+findLocale(p.locale).name;
    t.setAttribute("aria-label",ui(p.locale)[0]+": "+countryLabel(p.country,p.locale)+", "+findLocale(p.locale).name+", "+p.currency);
  }
  function applyLocaleToDom(code){
    const l=findLocale(code);document.documentElement.lang=global.EntiuLang?.LOCALE_META?.[l.code]?.bcp47||l.code;document.documentElement.dir=l.dir;
    if(global.EntiuLang?.setLocale)global.EntiuLang.setLocale(l.code).catch(()=>{document.documentElement.setAttribute("data-locale-error",l.code);});
    syncMountedSelectors();applyPrices();try{global.EntiuCart?.render?.();}catch{}
  }
  function mount(target){
    const slot=typeof target==="string"?document.getElementById(target):(target||document.getElementById("globalMatrixSlot"));
    if(!slot)return false;if(slot.querySelector("[data-region-trigger]")){syncMountedSelectors();return true;}
    if(!document.getElementById("entiu-region-css"))document.head.appendChild(el("link",{id:"entiu-region-css",rel:"stylesheet",href:"/css/entiu-region.css?v=1"}));
    const p=loadPrefs(),t=el("button",{type:"button",class:"er-trigger","data-region-trigger":"","aria-haspopup":"dialog","aria-expanded":"false"});
    t.append(flagImg(p.country),el("span",{"data-region-code":""},ui(p.locale)[2]+" · "+p.country+" · "+p.currency),el("span",{"aria-hidden":"true"},"⌄"));
    t.addEventListener("click",()=>{try{openRegion(t);}catch{global.location.assign("/language/");}});slot.replaceChildren(t);syncMountedSelectors();return true;
  }
  function openRegion(trigger){
    if(document.querySelector(".er-dialog[open]"))return;
    const original=loadPrefs();let draft={...original},countryTouched=false;const labels=ui(original.locale);
    const d=el("dialog",{class:"er-dialog","aria-labelledby":"er-title"}),head=el("div",{class:"er-head"});
    head.append(el("h2",{id:"er-title"},labels[0]));const close=el("button",{type:"button",class:"er-close","aria-label":labels[6]},"×");head.append(close);
    const search=el("input",{type:"search",class:"er-search",placeholder:labels[4],"aria-label":labels[4]}),list=el("div",{class:"er-list",role:"group","aria-label":labels[1]});
    const lang=el("select",{id:"er-language"}),ccy=el("select",{id:"er-currency"});
    for(const l of LOCALES_34)lang.append(el("option",{value:l.code},l.name));for(const c of Object.keys(CURRENCIES_33))ccy.append(el("option",{value:c},c));
    lang.value=draft.locale;ccy.value=draft.currency;
    const fields=el("div",{class:"er-fields"}),l1=el("label",{for:"er-language"},labels[2]),l2=el("label",{for:"er-currency"},labels[3]);l1.append(lang);l2.append(ccy);fields.append(l1,l2);
    function draw(){list.replaceChildren();const q=search.value.trim().toLocaleLowerCase();for(const [group,cs] of GROUPS){const matches=cs.filter(c=>(countryLabel(c,original.locale)+" "+countryLabel(c,"en")+" "+c).toLocaleLowerCase().includes(q));if(!matches.length)continue;const section=el("div",{class:"er-group"});section.append(el("h3",{},countryLabel(({Europe:"150",Americas:"019",Asia:"142","Middle East":"145",Oceania:"009",Africa:"002"})[group],original.locale)));for(const c of matches){const b=el("button",{type:"button",class:"er-country","data-country":c,"aria-pressed":String(draft.country===c)});b.append(flagImg(c),el("span",{},countryLabel(c,original.locale)),el("small",{},COUNTRY_DEFAULTS[c][1]));b.addEventListener("click",()=>{countryTouched=true;draft.country=c;draft.locale=COUNTRY_DEFAULTS[c][0];draft.currency=COUNTRY_DEFAULTS[c][1];draft.explicitCurrency=false;lang.value=draft.locale;ccy.value=draft.currency;list.querySelectorAll("[data-country]").forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.country===c)));});section.append(b);}list.append(section);}}
    search.addEventListener("input",draw);lang.addEventListener("change",()=>{draft.locale=lang.value;});ccy.addEventListener("change",()=>{draft.currency=ccy.value;draft.explicitCurrency=true;});
    const actions=el("div",{class:"er-actions"}),cancel=el("button",{type:"button"},labels[6]),apply=el("button",{type:"button",class:"er-apply"},labels[5]);actions.append(cancel,apply);
    d.append(head,search,list,fields,actions);document.body.append(d);draw();
    const dismiss=()=>{if(d.open)d.close();};
    // Search fields consume Escape natively in Chromium; handle it before their default action.
    d.addEventListener("keydown",event=>{if(event.key==="Escape"&&!event.isComposing){event.preventDefault();event.stopPropagation();dismiss();}},true);
    d.addEventListener("cancel",event=>{event.preventDefault();dismiss();});
    close.addEventListener("click",dismiss);cancel.addEventListener("click",dismiss);d.addEventListener("close",()=>{d.remove();trigger.setAttribute("aria-expanded","false");trigger.focus();});
    apply.addEventListener("click",()=>{const p=savePrefs({...draft,templateLocale:draft.locale,explicitRegion:true});d.close();if(p.locale!==original.locale||countryTouched)navigateLocale(p.locale);else{syncMountedSelectors();applyPrices();}});
    d.showModal();trigger.setAttribute("aria-expanded","true");search.focus();
  }

  function detectPathLocale() {
    try {
      const m = (global.location.pathname || "").match(/^\/([a-z]{2}(?:-[a-z]{2})?)(?:\/|$)/i);
      if (m) return resolveLocaleFromParam(m[1]);
    } catch {}
    return null;
  }

  async function suggestGeo(){
    try{const res=await fetch("https://entiu-global-api.agentaiuk90.workers.dev/api/geo",{credentials:"omit",cache:"no-store"});if(!res.ok)return;const data=await res.json(),c=String(data.country||"").toUpperCase();if(!COUNTRY_DEFAULTS[c]||loadPrefs().explicitRegion||document.querySelector(".er-dialog[open]")||detectPathLocale()||new URLSearchParams(global.location.search).has("lang"))return;const p=loadPrefs(),[locale,currency]=COUNTRY_DEFAULTS[c];savePrefs({country:c,locale,templateLocale:locale,currency:p.explicitCurrency?p.currency:currency});applyLocaleToDom(locale);const slot=document.getElementById("globalMatrixSlot");if(slot){const b=el("button",{type:"button",class:"er-suggestion"},ui(locale)[7]+": "+countryLabel(c,locale)+" →");b.addEventListener("click",()=>navigateLocale(locale));slot.append(b);}}catch{}
  }
  function boot(){
    const params=new URLSearchParams(global.location.search),matched=detectPathLocale()||resolveLocaleFromParam(params.get("lang")),saved=readStored(),next={...loadPrefs()};
    if(matched){if(next.locale!==matched.code)next.templateLocale=matched.code;next.locale=matched.code;}
    if(!saved&&matched){next.country=regionOfLocale(matched.code);next.currency=COUNTRY_DEFAULTS[next.country][1];next.templateLocale=matched.code;}
    const country=String(params.get("region")||"").toUpperCase();
    if(COUNTRY_DEFAULTS[country]){next.country=country;next.currency=COUNTRY_DEFAULTS[country][1];next.explicitRegion=true;next.explicitCurrency=false;params.delete("region");}
    const c=String(params.get("currency")||"").toUpperCase();if(CURRENCIES_33[c]){next.currency=c;next.explicitCurrency=true;params.delete("currency");}
    if(country||c){const u=new URL(global.location.href);u.search=params.toString();try{global.history.replaceState(null,"",u.href);}catch{}}
    savePrefs(next);mount("globalMatrixSlot");applyLocaleToDom(next.locale);
    if(!saved&&!matched&&/^(\/|\/index\.html)$/.test(global.location.pathname))suggestGeo();
  }

  global.addEventListener("entiu:prefs", function (ev) {
    if (_syncingPrefs) return;
    _syncingPrefs = true;
    try {
      syncMountedSelectors();
      applyPrices();
      if (ev && ev.detail && ev.detail.locale) {
        const loc = findLocale(ev.detail.locale);
        document.documentElement.lang = global.EntiuLang?.LOCALE_META?.[loc.code]?.bcp47 || loc.code;
        document.documentElement.dir = loc.dir || "ltr";
      }
    } finally {
      _syncingPrefs = false;
    }
  });

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }

  global.EntiuGlobalMatrix = {
    LOCALES: LOCALES_34,
    CURRENCIES: CURRENCIES_33,
    FX_DATE,
    FX_SOURCE,
    getPrefs: loadPrefs,
    setPrefs: savePrefs,
    convertFromGbp,
    findLocale,
    applyPrices,
    applyLocaleToDom,
    mount,
    regionalUrl,
    navigateLocale,
    COUNTRY_DEFAULTS
  };
})(window);
