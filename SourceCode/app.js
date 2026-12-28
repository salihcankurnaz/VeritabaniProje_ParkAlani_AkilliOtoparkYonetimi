"use strict";
const $=s=>document.querySelector(s),main=$("main"),dlg=$("dialog"), {queries:Q,tables:T,params:P}=catalog;
const esc=x=>String(x??"").replace(/[&<>"']/g,k=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[k]));
const tr=n=>Number(n).toLocaleString("tr-TR"), pad=n=>String(n).padStart(2,"0");
const bytes=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0));
let SQL,db,charts=[],tab=0,num=1,tbl="park",page=0,result=[],active="",timer,values={...P};
const storeKey="parkalani-2026-1";
function openDB(binary){
 db=new SQL.Database(binary);db.run("PRAGMA foreign_keys=ON");
}
function backup(){
 const data=db.export(); db.run("PRAGMA foreign_keys=ON");return data;
}
function persist(){
 const data=backup();let raw="";
 for(let i=0;i<data.length;i+=8192)raw+=String.fromCharCode(...data.subarray(i,i+8192));
 try{localStorage.setItem(storeKey,btoa(raw));$("#storage").textContent="Değişiklikler bu tarayıcıya kaydedildi."}
 catch{$("#storage").textContent="Geçici oturum. Değişiklikler için yedek indirin."}
}
function download(data,name,type){
 const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([data],{type}));a.download=name;
 a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000);
}
function run(n,p=values){
 const query=Q[n-1].sql,stmt=db.prepare(query),out=[];
 try{stmt.bind(Object.fromEntries(Object.entries(p).map(([k,v])=>[":"+k,v])));
 while(stmt.step())out.push(stmt.getAsObject());return out}finally{stmt.free()}
}
function notify(msg){const el=$("aside");el.textContent=msg;el.hidden=false;clearTimeout(timer);timer=setTimeout(()=>el.hidden=true,3500)}
function options(items,v){return items.map(([id,label])=>`<option value="${esc(id)}" ${String(id)===String(v)?"selected":""}>${esc(label)}</option>`).join("")}
const titles=["Genel bakış","Park planı","Giriş ve çıkış","Kayıt yönetimi","SQL ve raporlar"];
function nav(i){
 tab=i;page=0;charts.forEach(x=>x.destroy());charts=[];
 $("nav").innerHTML=titles.map((s,j)=>`<button class="${j===i?"on":""}" onclick="nav(${j})">${s}</button>`).join("");
 [dashboard,plan,movement,manage,sqlPanel][i]();
}
function head(title,info,right=""){return `<div class="row"><div><h1>${title}</h1><p>${info}</p></div>${right}</div>`}
function fields(sql){
 const lot=[[0,"Tüm otoparklar"],...run(T.otopark.no,P).reverse().map(x=>[x.id,x.ad])];
 const types={sube:["Otopark",lot],ilk:["Başlangıç","date"],son:["Bitiş","date"],ara:["Arama","search"],durum:["Durum",["Tümü","İçeride","Abone","Ödendi","Bekliyor"].map(s=>[s,s])],esik:["En az giriş","number"]};
 return Object.entries(types).filter(([k])=>sql.includes(":"+k)).map(([k,[label,t]])=>`<label>${label}${Array.isArray(t)?`<select data-key="${k}">${options(t,values[k])}</select>`:`<input data-key="${k}" type="${t}" value="${esc(values[k])}" ${k=="esik"?'min="1"':""}>`}</label>`).join("");
}
function filterBar(sql,label="Uygula"){return `<div class="filters">${fields(sql)}<button class="main" onclick="apply()">${label}</button><button onclick="values={...P};nav(tab)">Sıfırla</button></div>`}
function apply(){
 const next={...values};
 for(let el of document.querySelectorAll("[data-key]")){
 const k=el.dataset.key;if(k!="ara"&&(!el.value||!el.checkValidity()))return notify("Filtre değerini kontrol edin.");
 next[k]=["sube","esik"].includes(k)?Number(el.value):el.value.trim()
 }
 if(next.son<next.ilk)return notify("Bitiş tarihi başlangıçtan önce olamaz.");
 values=next;page=0;if(tab==4)execute();else nav(tab);
}
function dashboard(){
 const {kapasite,dolu,bos,oran}=run(17)[0],{girisler,tahsilat}=run(18)[0];
 const items=[["Kapasite",tr(kapasite)],["Dolu yer",tr(dolu)],["Boş yer",tr(bos)],["Doluluk","%"+tr(oran)],["Dönem girişi",tr(girisler)],["Tahsilat",tr(tahsilat)+" ₺"]];
 main.innerHTML=head("Otopark özeti","Kapasite ve doluluk anlık durumu gösterir. Dönem filtresi giriş tarihine göre çalışır.",'<button class="main" onclick="edit(0,{},\'park\')">+ Araç girişi</button>')+filterBar(Q[17].sql)+
 `<div class="metrics">${items.map(([k,v])=>`<article><small>${k}</small><strong>${v}</strong></article>`).join("")}</div><div class="charts">${["Günlük giriş sayısı","Ödeme yöntemleri","Saate göre girişler","Kat doluluğu (%)","Park süresi (saat)","Gün ve saate göre giriş sayısı"].map((s,i)=>`<article><h3>${s}</h3>${i==5?'<div class="heatwrap"></div>':`<div class="canvas"><canvas id="c${i}"></canvas></div>`}</article>`).join("")}</div>`;
 const colors=["#087f74","#406fc1","#edaa49","#a05bab","#e46b69"];
 [19,20,21,25,22].forEach((q,i)=>{
 const rows=run(q),canvas=$("#c"+i);
 if(!rows.length){canvas.parentNode.innerHTML='<p class="empty">Bu dönemde kayıt yok.</p>';return}
 const pie=i==1,h=i==3;
 const labels=rows.map(r=>i===0?r.gun.slice(5).split("-").reverse().join("."):Object.values(r)[0]);
 const data=rows.map(r=>Object.values(r)[1]);
 charts.push(new Chart(canvas,{type:pie?"doughnut":i===0?"line":"bar",data:{labels,datasets:[{data,
 backgroundColor:pie?labels.map((_,j)=>colors[j%5]):i===0?"#0a968521":h?"#4378c4":i==4?"#d79232":"#139788",
 borderColor:i===0?"#0b8879":"#fff",borderWidth:i===0?2:0,pointRadius:1.3,fill:true,tension:.23,borderRadius:pie?0:4}]},
 options:{animation:false,responsive:true,maintainAspectRatio:false,locale:"tr-TR",indexAxis:h?"y":"x",
 plugins:{legend:{display:pie,position:"right",labels:{usePointStyle:true,boxWidth:9,font:{size:13}}}},
 scales:pie?{}:{x:{beginAtZero:true,max:h?100:undefined,grid:{display:false},ticks:{maxRotation:0,maxTicksLimit:10}},y:{beginAtZero:true,ticks:{precision:0},grid:{color:"#edf1f5"}}}}}));
 });
 const rows=run(23),peak=Math.max(1,...rows.map(r=>r.adet)),hrs=[...new Set(rows.map(r=>r.saat))].sort((a,b)=>a-b);
 $(".heatwrap").innerHTML=hrs.length?`<div class="heat" style="min-width:${hrs.length*31+40}px;grid-template-columns:36px repeat(${hrs.length},1fr)"><span></span>${hrs.map(i=>`<span>${pad(i)}</span>`).join("")}${["Pzt","Sal","Çar","Per","Cum","Cmt","Paz"].map((d,j)=>`<span>${d}</span>`+hrs.map(i=>{
 const count=rows.find(r=>r.gun==j&&r.saat==i)?.adet||0;return `<div style="background:rgba(0,108,100,${.05+.95*count/peak});color:${count/peak>.53?"white":"#142c42"}">${count}</div>`}).join("")).join("")}</div>`:'<p class="empty">Bu dönemde kayıt yok.</p>';
}
function plan(){
 const rows=run(24),groups=new Map();
 for(const r of rows){let label=r.otopark+" / "+r.kat;if(!groups.has(label))groups.set(label,[]);groups.get(label).push(r)}
 main.innerHTML=head("Park planı","Boş yere tıklayarak giriş yapın. Dolu yerden çıkış kaydına ulaşabilirsiniz.")+filterBar(":sube")+
 `<div class="grid">${[...groups].map(([name,list])=>`<article><div class="row"><h2>${esc(name)}</h2><small>${list.filter(r=>r.durum=="Boş").length} boş yer</small></div><div class="plan">${list.map(r=>`<button title="${esc(r.tur)}" class="${r.park_id?'full':r.aktif?'':'closed'}" ${!r.aktif?'disabled':''} onclick="edit(${r.park_id||0},{yer_id:${r.id}},'park')"><b>${esc(r.kod)}</b><span>${esc(r.plaka||r.durum)}</span><span>${esc(r.tur)}</span></button>`).join("")}</div></article>`).join("")}</div>`;
}
function movement(){
 main.innerHTML=head("Giriş ve çıkış","Giriş tarihine, plakaya veya ödeme durumuna göre arayın.",`<button class="main" onclick="edit(0,{},'park')">+ Araç girişi</button>`)+filterBar(Q[15].sql)+'<article id="out"></article>';show(16)
}
function manage(){
 main.innerHTML=head("Kayıt yönetimi","Bağlantılı kayıtlar silinmeye karşı korunur.",`<button class="main" onclick="edit()">+ Kayıt ekle</button>`)+`<div class="filters"><label>Tablo<select id="table" onchange="tbl=this.value;values.ara='';nav(3)">${options(Object.entries(T).map(([k,t])=>[k,t.label]),tbl)}</select></label>${fields(":ara")}<button onclick="apply()">Ara</button><button onclick="values.ara='';nav(3)">Temizle</button></div><article id="out"></article>`;show(T[tbl].no)
}
function sqlPanel(){
 const q=Q[num-1];
 const code=esc(q.sql).replace(/\b(SELECT|WHERE|BETWEEN|ORDER BY|GROUP BY|HAVING|JOIN|LEFT|INNER|WITH|FROM|AS|CASE|WHEN|END|AND|OR|DESC|LIMIT|OVER|PARTITION BY|THEN|ELSE|IN|IS|NULL)\b/g,"<b>$1</b>").replace(/(:[a-z]+)/g,"<i>$1</i>");
 main.innerHTML=head("SQL ve raporlar","Bir sorgu seçin, varsa filtreleri belirleyin ve güncel sonuçları görüntüleyin.")+
 `<div class="sql"><section class="box menu">${["Analiz","Panel","Yönetim"].map(g=>`<h3>${g}</h3>`+Q.filter(s=>s.group==g).map(s=>`<button class="${num==s.n?'on':''}" onclick="num=${s.n};nav(4)">${pad(s.n)} &nbsp; ${s.name}</button>`).join("")).join("")}</section>
 <article><div class="row"><h2>${pad(num)} &nbsp; ${q.name}</h2><span class="pill">${q.tech}</span></div><p>${q.goal}</p><pre>${code};</pre>${filterBar(q.sql,"Sorguyu çalıştır")}<div id="out"><p>Sonuç tablosu sorgu çalıştırıldığında açılır.</p></div></article></div>`;
 const menu=$(".menu");menu.scrollTop=$(".menu .on").offsetTop-menu.offsetTop-155;
}
function execute(){show(num)}
function show(n){active=n;result=run(n);page=0;draw()}
function csv(){
 const clean=x=>{let s=String(x??"");if(/^[=+@\-\t\r]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"'};
 const rows=[Object.keys(result[0]),...result.map(Object.values)];
 download("\ufeff"+rows.map(r=>r.map(clean).join(";")).join("\r\n"),"S"+pad(active)+".csv","text/csv;charset=utf-8")
}
function draw(){
 const size=10,total=result.length,cols=Object.keys(result[0]||{});
 const actions=r=>tab==3?`<button onclick="edit(${r.id})">Düzenle</button><button class="bad" onclick="removeRow(${r.id})">Sil</button>`:tab==2?(r.durum=="İçeride"?`<button onclick="edit(${r.id},{},'park')">Çıkış</button>`:r.durum=="Bekliyor"?`<button onclick="edit(0,{park_id:${r.id}},'odeme')">Tahsil et</button>`:""):"";
 $("#out").innerHTML=`<div class="row"><h3>${tr(total)} kayıt</h3>${total?'<button onclick="csv()">CSV indir</button>':''}</div>`+
 (total?`<div class="scroll"><table><thead><tr>${cols.map(k=>`<th>${esc(k)}</th>`).join("")}${tab!=4?"<th>İşlem</th>":""}</tr></thead><tbody>${result.slice(page*size,(page+1)*size).map(r=>`<tr>${cols.map(k=>`<td>${esc(r[k]??"—")}</td>`).join("")}${tab!=4?`<td>${actions(r)}</td>`:""}</tr>`).join("")}</tbody></table></div>`:'<p class="empty">Eşleşen kayıt bulunamadı.</p>')+
 (total>size?`<div class="row pager"><button ${page?"":"disabled"} onclick="page--;draw()">Önceki</button><small>${page+1} / ${Math.ceil(total/size)}</small><button ${(page+1)*size>=total?"disabled":""} onclick="page++;draw()">Sonraki</button></div>`:"")
}
const labels={ad:"Ad",semt:"Semt",kod:"Kod",aktif:"Kullanım",plaka:"Plaka kodu",vardiya:"Vardiya",saatlik:"Saatlik ücret (TL)",tavan:"Oturum tavanı (TL)",baslangic:"Başlangıç",bitis:"Bitiş",giris:"Giriş",cikis:"Çıkış (açık oturumda boş)",zaman:"Ödeme zamanı",arac_id:"Araç",yer_id:"Park yeri",kat_id:"Kat",otopark_id:"Otopark",personel_id:"Giriş görevlisi",tarife_id:"Tarife",tur_id:"Tür",park_id:"Park işlemi",yontem_id:"Yöntem"};
function edit(id=0,initial={},table=tbl){
 const conf=T[table],record=id?run(conf.no,P).find(r=>r.id==id):initial;
 const form=conf.fields.map(k=>{
 let v=record[k]??"",target=conf.targets[k],items;
 if(k=="aktif"){items=[[1,"Açık"],[0,"Kapalı"]];if(v==="")v=1}
 if(k=="vardiya")items=["Sabah","Akşam","Gece"].map(x=>[x,x]);
 if(target){
 let entries=run(T[target].no,P);
 if(target=="park")entries=run(16,{...P,ilk:"0001-01-01",son:"9999-12-31"}).filter(x=>x.durum=="Bekliyor"||x.id==v);
 if(target=="yer")entries=run(24,P).filter(x=>x.durum=="Boş"||x.id==v||id);
 const lots=target=="kat"?run(T.otopark.no,P):[];
 items=[["","Seçin"],...entries.map(r=>[r.id,r.id+" · "+[r.plaka||r.kod||r.ad,r.otopark,r.kat,r.vardiya,r.cikis,r.ucret!=null?r.ucret+" TL":null,lots.find(x=>x.id==r.otopark_id)?.ad].filter(Boolean).join(" / ")])];
 }
 const type=["giris","cikis","zaman"].includes(k)?"datetime-local":["baslangic","bitis"].includes(k)?"date":["saatlik","tavan"].includes(k)?"number":"text";
 return `<label>${labels[k]}${items?`<select required name="${k}">${options(items,v)}</select>`:`<input type="${type}" name="${k}" ${k=="cikis"?"":"required"} ${type=="number"?'min="1"':""} value="${esc(type=="datetime-local"?v.replace(" ","T"):v)}">`}</label>`;
 }).join("");
 $("#modal").innerHTML=`<div class="row"><h2>${conf.label} / ${id?"Düzenle #"+id:"Yeni kayıt"}</h2></div><form>${form}<p class="err" role="alert"></p><div class="line"><button class="main">Kaydet</button><button type="button" onclick="dlg.close()">Vazgeç</button></div></form>`;
 dlg.showModal();$("form").onsubmit=e=>{
 e.preventDefault();const data={};
 for(let [k,v] of new FormData(e.target)){
 v=v.trim();if(k=="plaka")v=v.toUpperCase().replace(/\s/g,"");
 if(["giris","cikis","zaman"].includes(k))v=v.replace("T"," ");
 data[":"+k]=v||null;
 }
 if(id)data[":id"]=id;
 try{save(id?conf.update:conf.insert,data);dlg.close()}catch(err){$(".err").textContent=message(err)}
 };
}
function message(err){
 const s=err.message||String(err);
 if(s.includes("FOREIGN KEY"))return "İlişkili kayıt var veya seçilen bağlantı geçersiz.";
 if(s.includes("UNIQUE"))return "Bu kayıt zaten mevcut. Benzersiz alanları kontrol edin.";
 if(s.includes("NOT NULL"))return "Zorunlu alan boş bırakılamaz.";
 if(s.includes("CHECK"))return "Biçim, tutar veya tarih sırası geçersiz.";
 return s;
}
function save(statement,params){
 db.run(statement,params);persist();nav(tab);notify("Kayıt işlemi tamamlandı.");
}
function removeRow(id){
 if(confirm("#"+id+" numaralı kayıt silinsin mi?")){
 try{save(T[tbl].delete,{":id":id})}catch(err){notify(message(err))}
 }
}
async function boot(){
 SQL=await initSqlJs({wasmBinary:bytes(wasm)});
 let saved;try{saved=localStorage.getItem(storeKey)}catch{}
 openDB(bytes(saved||seed));$("#storage").textContent=saved?"Kayıtlı tarayıcı kopyası":"SQLite · Yerel veritabanı";
 $("#backup").onclick=()=>download(backup(),"ParkAlani.sqlite","application/octet-stream");
 $("#reset").onclick=()=>{if(confirm("Bu tarayıcıdaki değişiklikler silinecek. Örnek veriler geri yüklensin mi?")){
 db.close();openDB(bytes(seed));persist();values={...P};nav(0)}};
 nav(0)
}
boot().catch(e=>{main.textContent="Açılış hatası: "+e.message});
