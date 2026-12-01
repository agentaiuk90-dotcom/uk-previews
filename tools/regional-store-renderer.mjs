// Pure renderer. Root storefront files are the source of truth.
export function renderRegional(source,dict,hub,route,kind){
const escape=s=>String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
const desc=hub.match(/<meta name="description" content="([^"]*)"/)?.[1]||"",title=hub.match(/<title>(.*?)<\/title>/s)?.[1]||"ENTIU";
const price=n=>hub.match(new RegExp('data-price-gbp="'+n+'">([^<]+)<'))?.[1]||null;
const vars={zip:price(15),turnkey:price(60),count:60,currency:hub.match(/· ([A-Z]{3})<\/span>/)?.[1]};
const tr=k=>{const t=dict[k];if(typeof t!=="string")return null;const s=t.replace(/\{(\w+)\}/g,(m,k)=>vars[k]??m);return /\{\w+\}/.test(s)?null:escape(s);};
const page=kind==="home"?"":kind==="market"?"marketplace.html":"portal.html",url="https://entiu.store/"+route+"/"+page;
const pageTitle=kind==="home"?title:escape(dict[kind==="market"?"mkt_h1":"nav_portal"]+" — ENTIU");
let h=source.replace(/<html\b[^>]*>/,'<html lang="'+dict._meta.bcp47+'" dir="'+dict._meta.dir+'">').replace("<head>",'<head>\n  <base href="/" />\n  <!-- Generated regional storefront; untranslated text remains a release review item. -->');
h=h.replace(/<title>.*?<\/title>/s,'<title>'+pageTitle+'</title>').replace(/<meta name="description" content="[^"]*"[^>]*>/,'<meta name="description" content="'+desc+'" />');
h=h.replace(/<link rel="canonical" href="[^"]*"[^>]*>/,'<link rel="canonical" href="'+url+'" />').replace(/<script type="application\/ld\+json">[\s\S]*?<\/script>/g,"").replace(/<meta name="keywords"[^>]*>/g,"");
h=h.replace(/(<meta (?:property|name)="(?:og|twitter):title" content=")[^"]*"/g,'$1'+pageTitle+'"').replace(/(<meta (?:property|name)="(?:og|twitter):description" content=")[^"]*"/g,'$1'+desc+'"').replace(/(<meta property="og:url" content=")[^"]*"/g,'$1'+url+'"');
if(kind==="market")h=h.replace("</head>",'  <meta name="robots" content="noindex, follow" />\n</head>');
h=h.replace(/<([a-z][\w-]*)([^>]*\bdata-t="([^"]+)"[^>]*)>([^<]*)<\/\1>/gi,(m,tag,attrs,key)=>{const s=tr(key);return s===null?m:'<'+tag+attrs+'>'+s+'</'+tag+'>';});
h=h.replace(/<[^>]*\bdata-t-(placeholder|aria|title)="([^"]+)"[^>]*>/gi,(m,type,k)=>{const s=tr(k);const attr=type==="aria"?"aria-label":type;if(s===null)return m;const re=new RegExp('\\b'+attr+'="[^"]*"');return re.test(m)?m.replace(re,attr+'="'+s+'"'):m;});
h=h.replace(/href="(index\.html|marketplace\.html|portal\.html)([?#][^"]*)?"/g,(m,p,s="")=>'href="/'+route+'/'+(p==="index.html"?"":p)+s+'"');
h=h.replace(/href="#([^"]*)"/g,(m,s)=>'href="/'+route+'/'+page+'#'+s+'"');
h=h.replace(/(js\/(?:global-matrix|lang-engine|portal|cart)\.js)\?v=[^"]+/g,"$1?v=4.3-region2");
return h;
}
