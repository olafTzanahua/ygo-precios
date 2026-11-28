const IMG="https://images.ygoprodeck.com/images/cards_small/"; // cambia esta URL si alojas las imágenes tú
const SEC=["main","extra","side"],NAMES={main:"Main Deck",extra:"Extra Deck",side:"Side Deck"},LIM={main:60,extra:15,side:15},PAGE=36;
const AB={"Common":"C","Short Print":"SP","Super Short Print":"SSP","Rare":"R","Super Rare":"SR","Ultra Rare":"UR","Secret Rare":"ScR","Ultimate Rare":"UtR","Ghost Rare":"GR","Gold Rare":"GLR","Premium Gold Rare":"PGR","Gold Secret Rare":"GScR","Platinum Rare":"PlR","Platinum Secret Rare":"PScR","Prismatic Secret Rare":"PSR","Quarter Century Secret Rare":"QCSR","Starlight Rare":"StR","Collector's Rare":"CR","Extra Secret Rare":"ExScR","Mosaic Rare":"MR","Shatterfoil Rare":"SfR","Starfoil Rare":"SfoR","Ghost/Gold Rare":"GGR","10000 Secret Rare":"10KScR","Sin impresiones":"—"};
const $=id=>document.getElementById(id);
const esc=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const usd=n=>n.toLocaleString("en-US",{style:"currency",currency:"USD"});
const ic=(n,c)=>`<svg class="i${c?" "+c:""}" aria-hidden="true"><use href="#i-${n}"/></svg>`;
const norm=s=>s.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().replace(/&/g,"and").replace(/[^a-z0-9]+/g,"");
const ab=r=>AB[r]||r.split(/[\s\/]+/).map(w=>w[0]).join("").toUpperCase();
let CS=[],byId={},byName={},decks=[],cur=0,res=[],shown=0;
const newDeck=n=>({name:n,main:[],extra:[],side:[]});
const D=()=>decks[cur],modo=()=>$("bmodo").value;
const pk=(c,m)=>m==="caro"?c.c:c.r,pr=(c,m)=>pk(c,m).price;
const fm=b=>b.price?(b.gen?"~":"")+usd(b.price):"s/p";
const srt=(a,b)=>CS[a].kind-CS[b].kind||CS[a].name.localeCompare(CS[b].name);
const say=t=>{$("msg").textContent=t};
function dl(name,text){try{const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([text],{type:"text/plain"}));a.download=name;a.click()}catch(e){}}

function index(d){CS=d.c.map((r,i)=>({i,name:r[0],r:{code:r[1],rar:r[2],price:r[3],gen:!!r[11]},c:{code:r[4],rar:r[5],price:r[6],gen:!!r[12]},id:r[8],kind:r[9],arch:r[10]||"",lc:(r[0]+" "+(r[10]||"")).toLowerCase(),nk:norm(r[0]+r[10])}));
 byId={};byName={};CS.forEach(c=>{byId[c.id]=c;byName[norm(c.name)]=c});for(const k in d.i)byId[k]=CS[d.i[k]];
 $("dbs").textContent=(d.v===2?"● ":"▲ Datos desactualizados (build antiguo): vuelve a correr “Actualizar precios y publicar”. ")+CS.length.toLocaleString()+" cartas · precios del "+d.updated;loadAll();drawDeck()}
async function auto(){try{const r=await fetch("data.json");if(!r.ok)throw 0;index(await r.json())}catch(e){$("dbs").textContent="No se pudieron cargar los precios. Intenta de nuevo en unos minutos."}}

/* ---------- Buscar ---------- */
const tile=(c,m,act)=>{const b=pk(c,m);return`<div class="cd" data-i="${c.i}" title="${esc(c.name+" · "+b.rar)}"><img src="${IMG}${c.id}.jpg" alt="${esc(c.name)}" loading="lazy"><span class="rb">${esc(ab(b.rar))}</span><span class="pr">${fm(b)}</span><button class="qa" data-i="${c.i}" data-a="${act}" title="${act==="add"?"Agregar":"Quitar 1"}">${ic(act==="add"?"plus":"minus")}</button></div>`};
function search(){const q=$("q").value.trim().toLowerCase(),nq=norm(q),k=$("kind").value,m=modo();
 if(!q&&k===""){res=[];shown=0;$("grid").innerHTML='<div class="empty">'+ic("cardback","big")+'<p class="mut">Escribe un nombre o arquetipo, o elige un tipo.</p></div>';$("more").hidden=true;return}
 res=CS.filter(c=>(k===""||c.kind===+k)&&(!q||c.lc.includes(q)||(nq&&c.nk.includes(nq))));
 if($("sort").value==="p")res.sort((a,b)=>pr(b,m)-pr(a,m));else res.sort((a,b)=>(b.lc.startsWith(q)-a.lc.startsWith(q))||a.name.localeCompare(b.name));
 shown=0;$("grid").innerHTML=res.length?"":'<div class="empty">'+ic("search","mid")+'<p class="mut">Sin resultados.</p></div>';more()}
function more(){const m=modo(),s=res.slice(shown,shown+PAGE);shown+=s.length;$("grid").insertAdjacentHTML("beforeend",s.map(c=>tile(c,m,"add")).join(""));$("more").hidden=shown>=res.length}

/* ---------- Decks ---------- */
const cnt=c=>SEC.reduce((t,s)=>t+D()[s].filter(x=>x===c.i).length,0);
function add(c,sec){const d=D(),s=sec||($("toside").checked?"side":c.kind===3?"extra":"main");
 if(cnt(c)>=3)return say("Máximo 3 copias de “"+c.name+"”.");
 if(d[s].length>=LIM[s])return say(NAMES[s]+" lleno ("+LIM[s]+").");
 say("");d[s].push(c.i);drawDeck()}
function stats(d,m){let total=0,est=false,n=0;for(const s of SEC)for(const i of d[s]){const b=pk(CS[i],m);total+=b.price;est=est||b.gen;n++}return{total,est,n}}
function drawDeck(){const m=modo(),d=D(),list=$("view").value==="list";$("dname").value=d.name;let h="";
 for(const s of SEC){const L=d[s].slice().sort(srt),sub=L.reduce((t,i)=>t+pr(CS[i],m),0);
  h+=`<h3>${ic(s)}${NAMES[s]} <span class="mut">${L.length}/${LIM[s]}${s==="main"&&L.length&&L.length<40?" · mínimo 40":""} · ${usd(sub)}</span></h3>`;
  if(!L.length){h+='<div class="empty sm">'+ic("cardback","mid")+'<span class="mut">Vacío</span></div>';continue}
  if(!list)h+=`<div class="grid sm" data-s="${s}">`+L.map(i=>tile(CS[i],m,"rm")).join("")+"</div>";
  else{const g=new Map();L.forEach(i=>g.set(i,(g.get(i)||0)+1));
   h+=`<div class="wrap" data-s="${s}"><table><tr><th></th><th>Carta</th><th>Rareza</th><th class="n">Unit.</th><th class="n">Subt.</th></tr>`
   +[...g].map(([i,q])=>{const b=pk(CS[i],m);return`<tr><td class="n"><button class="g sb" data-i="${i}" data-a="rm" title="Quitar 1">${ic("minus")}</button> ${q} <button class="g sb" data-i="${i}" data-a="add" title="Agregar 1">${ic("plus")}</button></td><td class="nm" data-i="${i}">${esc(CS[i].name)}</td><td>${esc(b.rar)}</td><td class="n">${fm(b)}</td><td class="n">${usd(b.price*q)}</td></tr>`}).join("")+"</table></div>"}}
 const st=stats(d,m);$("tot").textContent=(st.est?"~":"")+usd(st.total);$("deck").innerHTML=h;drawRank();saveAll()}
function drawRank(){const m=modo();
 $("rank").innerHTML=decks.map((d,k)=>({k,d,...stats(d,m)})).sort((a,b)=>b.total-a.total).map((x,j)=>`<button class="rk${x.k===cur?" on":""}" data-k="${x.k}"><span>${ic("cards")}${j+1}. ${esc(x.d.name||"Sin nombre")} <span class="mut">(${x.n})</span></span><span>${x.est?"~":""}${usd(x.total)}</span></button>`).join("")}
function saveAll(){try{localStorage.setItem("ygo-decks",JSON.stringify({cur,decks:decks.map(d=>{const o={name:d.name};for(const s of SEC)o[s]=d[s].map(i=>CS[i].id);return o})}))}catch(e){}}
function loadAll(){try{const o=JSON.parse(localStorage.getItem("ygo-decks")||"null");
 if(o&&o.decks&&o.decks.length){decks=o.decks.map(x=>{const d=newDeck(x.name||"Deck");for(const s of SEC)d[s]=(x[s]||[]).map(id=>byId[id]).filter(Boolean).map(c=>c.i);return d});cur=Math.min(o.cur||0,decks.length-1);return}}catch(e){}
 decks=[newDeck("Deck 1")];cur=0}

/* ---------- Importar ---------- */
function parseDeck(text){const d=newDeck(""),miss=[];let sec="main";
 for(const raw of text.split(/\r?\n/)){const l=raw.trim();if(!l)continue;
  if("#!".includes(l[0])){const n=l.replace(/^[#!]+/,"").trim().toLowerCase();if(SEC.includes(n))sec=n;continue}
  let c,q=1,lb=l;if(/^\d+$/.test(l))c=byId[l];else{const m=l.match(/^(\d+)\s*x?\s+(.+)$/i);if(m){q=+m[1];lb=m[2].trim()}c=byName[norm(lb)]}
  if(!c){miss.push(lb);continue}for(let j=0;j<q;j++)d[sec==="side"?"side":c.kind===3?"extra":"main"].push(c.i)}
 return{d,miss}}
function addDecks(items){if(!items.length)return;const miss=[];
 if(decks.length===1&&!stats(decks[0],"rara").n)decks=[];
 for(const it of items){const{d,miss:m}=parseDeck(it.text);d.name=it.name;decks.push(d);miss.push(...m)}
 cur=decks.length-1;say(miss.length?"No reconocidas ("+miss.length+"): "+miss.slice(0,8).join(", ")+(miss.length>8?"…":""):"");drawDeck()}
function splitText(t){const out=[];let cur={name:"Deck pegado",text:""};
 for(const l of t.split(/\r?\n/)){const m=l.match(/^==\s*(.+?)\s*=*\s*$/);if(m){if(cur.text.trim())out.push(cur);cur={name:m[1],text:""}}else cur.text+=l+"\n"}
 if(cur.text.trim())out.push(cur);return out}

/* ---------- Detalle de carta ---------- */
const KINDS=["Monstruo","Hechizo","Trampa","Extra Deck"];
let PD,PDp,openI=-1;
function ensure(){if(!PDp)PDp=fetch("prints.json").then(r=>{if(!r.ok)throw 0;return r.json()}).then(j=>{PD=j.p},()=>{PD=null});return PDp}
document.body.insertAdjacentHTML("beforeend",'<div id="dlg" hidden><div class="dbox"><button class="g dx" id="dclose"><svg class="i" aria-hidden="true"><use href="#i-x"/></svg>Cerrar</button><div id="dbody"></div></div></div>');
const closeCard=()=>{$("dlg").hidden=true;openI=-1};
$("dclose").onclick=closeCard;$("dlg").onclick=e=>{if(e.target.id==="dlg")closeCard()};
document.addEventListener("keydown",e=>{if(e.key==="Escape")closeCard()});
async function openCard(i){openI=i;$("dlg").hidden=false;renderCard();await ensure();if(openI===i)renderCard()}
function renderCard(msg){const c=CS[openI],d=D(),n=s=>d[s].filter(x=>x===c.i).length,ps=PD&&PD[c.i];
 let h=`<div class="dh"><img src="${IMG}${c.id}.jpg" alt="${esc(c.name)}"><div><h2>${esc(c.name)}</h2><p class="mut">${KINDS[c.kind]}${c.arch?" · "+esc(c.arch):""}</p>
<p class="mut">En “${esc(d.name||"deck")}”: Main ${n("main")} · Extra ${n("extra")} · Side ${n("side")}</p>
<div class="row"><button id="dadd">${ic("plus")}Agregar</button><button class="g" id="drm">${ic("minus")}Quitar 1</button></div><p class="warn">${esc(msg||"")}</p></div></div>
<h3>${ic("tag")}Impresiones${ps?" ("+ps.length+")":""}</h3>`;
 if(PD===undefined)h+='<p class="mut">Cargando…</p>';
 else if(!ps)h+='<p class="mut">No hay detalle de impresiones para esta carta.</p>';
 else{const r=c.r,k=c.c;
  h+='<div class="wrap" style="max-height:42vh;overflow:auto"><table><tr><th>Set</th><th>Código</th><th>Rareza</th><th class="n">Precio</th></tr>'+ps.map(x=>{
   const tag=(x[1]===r.code&&x[2]===r.rar&&x[3]===r.price?" ★":"")+(x[1]===k.code&&x[2]===k.rar&&x[3]===k.price?" ◆":"");
   return`<tr><td>${esc(x[0])}${x[4]?` <span class="mut">(${esc(x[4])})</span>`:""}</td><td>${esc(x[1])}</td><td>${esc(x[2])}${tag}</td><td class="n">${x[3]?(x[5]?"~":"")+usd(x[3]):"s/p"}</td></tr>`}).join("")
   +'</table></div><p class="mut">★ = versión usada en “Mayor rareza” · ◆ = versión usada en “Impresión más cara”</p>'}
 $("dbody").innerHTML=h;
 $("dadd").onclick=()=>{add(c);const t=$("msg").textContent;renderCard(t)};
 $("drm").onclick=()=>{for(const s of SEC){const q=D()[s].indexOf(c.i);if(q>=0){D()[s].splice(q,1);break}}say("");drawDeck();renderCard()}}

/* ---------- Eventos ---------- */
let t;$("q").oninput=()=>{clearTimeout(t);t=setTimeout(search,200)};$("kind").onchange=$("sort").onchange=search;$("more").onclick=more;
$("bmodo").onchange=()=>{search();drawDeck()};$("view").onchange=drawDeck;
$("grid").onclick=e=>{const q=e.target.closest(".qa");if(q)return add(CS[q.dataset.i]);const b=e.target.closest(".cd");if(b)openCard(+b.dataset.i)};
$("deck").onclick=e=>{const b=e.target.closest("[data-i]");if(!b)return;const i=+b.dataset.i,a=b.dataset.a;if(!a)return openCard(i);const s=b.closest("[data-s]").dataset.s;
 if(a==="add")return add(CS[i],s);const k=D()[s].indexOf(i);if(k>=0){D()[s].splice(k,1);say("");drawDeck()}};
$("rank").onclick=e=>{const b=e.target.closest("[data-k]");if(b){cur=+b.dataset.k;say("");drawDeck()}};
$("dname").oninput=()=>{D().name=$("dname").value;drawRank();saveAll()};
$("new").onclick=()=>{decks.push(newDeck("Deck "+(decks.length+1)));cur=decks.length-1;say("");drawDeck()};
$("clr").onclick=()=>{const d=D();SEC.forEach(s=>d[s]=[]);say("");drawDeck()};
$("del").onclick=()=>{if(!confirm("¿Eliminar “"+D().name+"”?"))return;decks.splice(cur,1);if(!decks.length)decks=[newDeck("Deck 1")];cur=Math.min(cur,decks.length-1);say("");drawDeck()};
$("imp").onchange=async e=>{const it=[];for(const f of e.target.files)it.push({name:f.name.replace(/\.\w+$/,""),text:await f.text()});addDecks(it);e.target.value=""};
$("ptog").onclick=()=>{$("paste").hidden=!$("paste").hidden};
$("padd").onclick=()=>{addDecks(splitText($("txt").value));$("txt").value=""};
$("exp").onclick=()=>{const L=s=>D()[s].map(i=>CS[i].id).join("\n");dl((D().name||"deck")+".ydk","#created by ygo-precios\n#main\n"+L("main")+"\n#extra\n"+L("extra")+"\n!side\n"+L("side")+"\n")};
$("expcsv").onclick=()=>{const m=modo(),q=v=>'"'+String(v).replace(/"/g,'""')+'"',rows=[];
 for(const d of decks)for(const s of SEC){const g=new Map();d[s].forEach(i=>g.set(i,(g.get(i)||0)+1));
  for(const[i,n]of[...g].sort((a,b)=>srt(a[0],b[0]))){const b=pk(CS[i],m);rows.push([d.name,NAMES[s],CS[i].name,n,b.code,b.rar,b.price,b.price*n,b.gen?"estimado":""])}}
 dl("ygo-precios.csv","deck,seccion,carta,copias,set_code,rareza,precio_unit,subtotal,nota\n"+rows.map(r=>r.map(q).join(",")).join("\n"))};
auto();
