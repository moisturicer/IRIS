const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];
/* k: which example. sel: what the summary is about ("me", "t0", "p1"). left: whose text is on the left. */
const S={k:"mango",state:"done",sel:"me",left:"me",way:"upload",read:false,form:{},open:null,step:0};let timer=0;
const D=()=>DATA[S.k],bare=t=>t.replace(/^(an?|the) /,"");
/** One shape for your proposal, another team's and a published paper. */
function docOf(d,w){if(w==="me")return {who:"me",title:nameOf(d),authors:d.authors,adviser:d.adviser,tags:[d.area,...(d.keywords||"").split(", ")].filter(Boolean),label:"Your proposal",text:d.abstract,have:d.have,need:d.need};
 if(w[0]==="t"){const p=d.matches[+w.slice(1)].proposal;return {who:w,title:p.title,authors:p.authors,adviser:p.adviser,tags:[p.classification_name],label:p.status_label,text:p.abstract};}
 const p=d.papers[+w.slice(1)].paper;return {who:w,title:p.title,authors:p.authors,tags:[String(p.year)],label:"Published paper",text:p.abstract};}

/* Citations: the same small maroon numbers as Ask IRIS. One sentence keeps one number. */
let cites=[],hot=0;
const cite=(w,q)=>{let n=cites.findIndex(c=>c.w===w&&c.q===q)+1;if(!n)n=cites.push({w,q});return `<button class="cite" data-cite="${n}" aria-label="Source ${n}, ${w==="me"?"your proposal":w[0]==="p"?"the paper":"their proposal"}: ${esc(q)}">${n}</button>`;};
/** Keeps the numbers on the same line as the last word. */
const end=(t,...c)=>{const i=t.lastIndexOf(" ")+1;return `${t.slice(0,i)}<span class="nb">${t.slice(i)}${c.join("")}</span>`;};
/* Left: the proposal, as a paper's page shows it. */
const face=n=>n.split(" ").map(x=>x[0]).join("").slice(0,2);
const person=(n,adv)=>`<li class="who ${adv?"adv":""}"><i aria-hidden="true">${esc(face(n))}</i><span>${esc(n)}${adv?` <em>· Adviser</em>`:""}</span></li>`;
const NOW={wait:()=>["Waiting to start","Reading your proposal","Finding teams"][S.step],none:()=>"No team fits yet",stop:()=>"Search stopped"};
const top_=o=>`<div class="head"><p class="kind" ${o.who==="me"?`role="status"`:""}>${esc(o.label)}${o.who==="me"&&NOW[S.state]?` · <b>${NOW[S.state]()}</b>`:""}</p><h1 tabindex="-1">${esc(o.title)}</h1><ul class="people" aria-label="People">${o.authors.map(n=>person(n)).join("")}${o.adviser?person(o.adviser,1):""}</ul><ul class="tags" aria-label="Keywords">${o.tags.map(t=>`<li>${esc(t)}</li>`).join("")}</ul></div>`;
const lit=t=>{const q=hot&&cites[hot-1].w===S.left?cites[hot-1].q:"",e=esc(t),k=esc(q);return q&&e.includes(k)?e.replace(k,`<mark tabindex="-1">${k}</mark><button class="ret" data-ret>Back to the summary</button>`):e;};
const paras=t=>t.split("\n\n").map(p=>`<p class="abs">${lit(p)}</p>`).join("");
const text=o=>`<section class="sect"><h2>Abstract</h2>${paras(o.text)}</section>${o.who==="me"?`<section class="sect two"><div><h2>What you have</h2>${o.have?`<p>${lit(o.have)}</p>`:`<p class="q">You didn't say.</p>`}</div><div><h2>What you need</h2>${o.need?`<p>${lit(o.need)}</p>`:`<p class="q">You didn't say.</p>`}</div></section>`:""}`;
const fits=(d,m)=>{const n=new Set(m.pairs.filter(p=>p.direction==="they_offer").map(p=>p.item)).size;return n?`May have ${n} of the ${d.gaps.length} things you need`:`May want your ${listed(wants(d,m))}`;};
const wants=(d,m)=>[...new Set(m.pairs.filter(p=>p.direction==="they_need").map(p=>bare(topicOf(d,p).text)))];
const who_=p=>p.authors.join(", ");
const about=f=>f.label==="builds_on"?"You could build on this":"Related work";
/** Discover's own result card (`ResearchCard`): Area, title, authors, two lines of the abstract. The reason is its "For you" tag. */
const card=(id,{area,meta="",title,by,abs,why,status=""})=>`<li><article class="card"><div class="eye"><span>${area?`<b>${esc(area)}</b>`:""}<i>${esc(why)}</i></span>${meta?`<span>${esc(meta)}</span>`:""}</div><h3><a href="#p/${S.k}/${id}">${esc(title)}</a></h3><p class="by">${esc(by)}</p><p class="clamp">${esc(abs)}</p>${status?`<p class="st">${icon("glass")}${esc(status)}</p>`:""}</article></li>`;
const STOP={busy:["The AI service didn't answer","Nothing is wrong with what you sent.",1],long:["This is too long to read","Shorten your text, then send it again.",0],spend:["UniLink has reached its spending limit","Nothing is wrong with what you sent. Search again later.",1],gone:["UniLink can't read this proposal any more","Check that it's still in review, Discoverable and released.",1]};
function found(d){const k=S.state,t=k==="done"?d.matches:[],p=k==="done"||k==="none"?d.papers:[];let b="";
 if(k==="wait")b=`<p class="busy">${icon("ring","spin")}<span>${NOW.wait()}. You can leave this page and come back.</span></p>`;
 else if(k==="none")b=`<p class="q">No open proposal fits yet. New ones open over time.</p><p class="do"><button class="btn" data-edit>Edit your proposal</button></p>`;
 else if(k==="stop"){const [h,x,again]=STOP[S.why];b=`<p class="q"><b>${h}.</b> ${x}</p><p class="do">${again?`<a class="btn main" href="#wait/${S.k}">Search again</a>`:`<button class="btn main" data-edit>Edit your proposal</button>`}</p>`;}
 else b=`<ul class="cards">${t.map((m,i)=>card("t"+i,{area:m.proposal.classification_name,title:m.proposal.title,by:who_(m.proposal),abs:m.proposal.abstract,why:fits(d,m),status:m.proposal.status_label})).join("")}</ul>`;
 return `<section class="sect found"><h2>Teams that may fit</h2>${b}</section>${p.length?`<section class="sect found"><h2>Published papers</h2><ul class="cards">${p.map((f,i)=>card("p"+i,{why:about(f),meta:"Published "+f.paper.year,title:f.paper.title,by:who_(f.paper),abs:f.paper.abstract})).join("")}</ul></section>`:""}`;}

/* Right: the sidebar, in Paper Chat's own frame. One short line each; the rest opens on a click. */
let rid=0;
const row=(t,tag,cs,more)=>{const id="r"+(++rid);return `<li>${more?`<button class="rw" aria-expanded="false" aria-controls="${id}" aria-labelledby="${id}t ${id}u">${icon("chev")}</button>`:""}<p>${`<span id="${id}t">${esc(t.slice(0,t.lastIndexOf(" ")+1))}</span><span class="nb"><span id="${id}u">${esc(t.slice(t.lastIndexOf(" ")+1))}</span>${cs}</span>`}</p>${tag?`<small>${tag}</small>`:""}${more?`<div class="mo" id="${id}" hidden>${more}</div>`:""}</li>`;};
const part=(h,items)=>items.length?`<h3>${h}</h3><ul class="rows">${items.join("")}</ul>`:"";
const uniq=(ps)=>{const seen=new Set();return ps.filter(p=>!seen.has(p.item+p.their_quote)&&seen.add(p.item+p.their_quote));};
const teams=n=>n?`${n} ${plural(n,"team")}`:"";
const links=(d,ms)=>ms.length?`<p>${ms.map(m=>`<a href="#p/${S.k}/t${d.matches.indexOf(m)}">${esc(m.proposal.title)}</a>`).join("<br>")}</p>`:"";
const seenIn=i=>i.seen_in.length?`Seen in ${esc(i.seen_in.map(s=>s.title).join("; "))}`:i.found_by==="similar"?"Similar projects need this":i.quote?"Guessed from your text":"Common to most projects";
const more=d=>`<details class="more"><summary>More to consider (${d.more.length})</summary><ul>${d.more.map(i=>`<li><label class="idea"><input type="checkbox" value="${esc(i.text)}" data-kind="${i.kind}"><span>${esc(i.kind==="offer"?`Could you offer ${i.text}?`:i.question)}<small>${seenIn(i)}</small></span></label>${i.quote?`<span class="cs">${cite("me",i.quote)}</span>`:""}</li>`).join("")}</ul><button class="btn" id="again" data-again disabled>Add to your proposal</button></details>`;
/** What the sidebar says: its name, its lines, and its one action. */
function said(d){const w=S.sel,k=S.state;
 if(w[0]==="t"){const m=d.matches[+w.slice(1)],by=x=>uniq(m.pairs.filter(p=>p.direction===x));
  return ["How you fit",part("They may have",by("they_offer").map(p=>row(cap(topicOf(d,p).text),p.verdict==="full"?"":"Partly",cite(w,p.their_quote)+cite("me",p.your_quote),`<p>${esc(p.reason)}</p>${p.concern?`<p><b>Check first:</b> ${esc(p.concern)}</p>`:""}`)))+part("They may want",by("they_need").map(p=>row(cap(bare(topicOf(d,p).text)),"",cite(w,p.their_quote)+cite("me",p.your_quote)))),`<button class="btn main" data-write="${w.slice(1)}">${icon("pen")}Write to this team</button>`];}
 if(w[0]==="p"){const f=d.papers[+w.slice(1)];return ["Why this paper",`<h3>${about(f)}</h3><p class="one">${end(esc(f.reason),cite(w,f.paper_quote),cite("me",f.project_quote))}</p>`,`<button class="btn main" data-noop>Open the paper</button>`];}
 if(k==="wait"&&S.step<2||k==="stop"&&S.why!=="busy")return null;
 const ms=k==="done"?d.matches:[];
 return ["Your plan",part("You need",d.gaps.map(g=>{const h=ms.filter(m=>helpers(d,g).includes(m));return row(cap(g.text),k==="done"?teams(h.length)||"No team":"",cite("me",g.quote),`<p>${esc(g.plain)}</p>${links(d,h)}`);}))
  +part("You can offer",d.offers.map(o=>{const h=ms.filter(m=>m.pairs.some(p=>p.direction==="they_need"&&p.item===o.id));return row(cap(bare(o.text)),teams(h.length),cite("me",o.quote),links(d,h));}))+(k==="done"||k==="none"?more(d):""),""];}
/* Beside the page when there is room, as Paper Chat is; over it on a small screen, and closed there until asked for. */
const roomy=matchMedia("(min-width:900px)"),shown=()=>S.open??roomy.matches;
const width=()=>{try{return Math.max(300,Math.min(+localStorage.getItem("unilink-width")||340,520));}catch{return 340;}};
function dock(d){const p=said(d);if(!p)return "";const [h,body,act]=p,sub=S.sel==="me"?"":docOf(d,S.sel).title;
 return `<aside class="dock" aria-labelledby="sh" style="--w:${width()}px" ${shown()?"":"hidden"}><div class="grip" role="separator" aria-orientation="vertical" aria-label="Resize the sidebar" aria-valuemin="300" aria-valuemax="520" aria-valuenow="${width()}" tabindex="0"></div>
 <header><button class="lnk to" data-shut>${icon("back")}Back to the proposal</button><div>${MARK}<h2 id="sh" tabindex="-1">${h}</h2><span class="ai">AI</span><button class="ib" data-shut aria-label="Close the sidebar">${icon("x")}</button></div>${sub?`<p>${esc(sub)}</p>`:""}</header><div class="sb">${body}</div><footer>${act}<p>AI can be wrong. Check the sources.</p></footer></aside>
 <button class="fab" data-open aria-label="${h}" title="${h}" ${shown()?"hidden":""}>${MARK}</button><button class="mini" data-open hidden>${MARK}<span><b>${h}</b><small>Back to the summary</small></span>${icon("chev")}</button>`;}
/** Over the page, the sidebar is the only thing that can be used. */
const seal=()=>{const on=!!$(".dock")&&!$(".dock").hidden&&!roomy.matches;$$(".read,.rbar,.side,.top,#proto").forEach(x=>x.inert=on);document.documentElement.classList.toggle("lock",on);};
function setOpen(on,{mini=false}={}){const d=$(".dock");if(!d)return;S.open=on;d.hidden=!on;d.classList.toggle("in",on);$(".fab").hidden=on||mini;$(".mini").hidden=on||!mini;seal();}
roomy.addEventListener("change",()=>{S.open=null;if($(".dock"))setOpen(shown());S.open=null;});

/* The one page. */
const bar=(back,to,right="")=>`<div class="rbar"><a class="back" href="${to}">${icon("back")}<span>${back}</span></a><div>${right}</div></div>`;
const left=d=>{const o=docOf(d,S.left);return (S.left!==S.sel?`<p class="away"><button class="lnk" data-ret>${icon("back")}Back to ${esc(docOf(d,S.sel).title)}</button></p>`:"")+top_(o)+text(o)+(S.sel==="me"?found(d):"");};
function page(step=0){const d=D(),me=S.sel==="me";cites=[];rid=0;S.step=step;const side=dock(d),keep=cites;
 const all=[...d.matches.map((_,i)=>"t"+i),...d.papers.map((_,i)=>"p"+i)],at=all.indexOf(S.sel),to=(n,i,t)=>all[n]?`<a class="ib" href="#p/${S.k}/${all[n]}" aria-label="${t}">${icon(i)}</a>`:`<span class="ib off">${icon(i)}</span>`;
 const right=me?`<button class="btn bare" data-edit>${icon("pen")}Edit</button><button class="btn bare" data-noop aria-label="Delete this proposal from UniLink">${icon("trash")}</button>`:`${to(at-1,"prev","Previous result")}<span class="q">${at+1} of ${all.length}</span>${to(at+1,"next","Next result")}`;
 shell(bar(me?"UniLink":"Your proposal",me?"#start":`#p/${S.k}`,right)+`<div class="work"><div class="read"><div class="col">${left(d)}</div></div>${side}</div>`);cites=keep;seal();}
/** Turns the page to the cited sentence. The sidebar stays; on a small screen it tucks into a bar, as Paper Chat does. */
function show(n){const c=cites[n-1];S.left=c.w;hot=n;S.from=n;$(".col").innerHTML=left(D());if(!roomy.matches){setOpen(false,{mini:true});}
 $$("[data-cite]").forEach(b=>b.classList.toggle("on",+b.dataset.cite===n));const m=$("mark");if(m){m.focus({preventScroll:true});const r=m.getBoundingClientRect();if(r.top<110||r.bottom>innerHeight-90)m.scrollIntoView({block:"center"});}}
function back(){S.left=S.sel;hot=0;$(".col").innerHTML=left(D());$$("[data-cite]").forEach(b=>b.classList.remove("on"));setOpen(true);const b=$$(`.cite[data-cite="${S.from}"]`).find(x=>x.offsetParent);if(b)b.focus();}

/* Start: upload a sheet, type it, or use one already in IRIS. All three ask what you have and need. */
const MINE=[{id:22,t:"Day-ahead flood warnings for riverside barangays"},{id:23,t:"Cistern sensors for school rainwater",s:["Ask your Adviser or RDCO to release it.","Make it Discoverable, so other teams can find it."]},{id:24,t:"A folding rescue raft from recycled bottles",s:["It's marked for IP protection. ITSO has to release it first."]}];
const WAYS=[["upload","up","Upload a PDF"],["type","pen","Type it"],["iris","file","Use one in IRIS"]];
const PAST=[["#p/mango","Phone check for sick mango leaves","Finished"],["#p/flood","Day-ahead flood warnings for riverside barangays","Finished"],["#wait/mango","Fish kill alerts for pond owners","Searching"],["#stopped","Notes from a community garden","Stopped"]];
const fill=d=>({title:nameOf(d),abstract:d.abstract,keywords:d.keywords,authors:d.authors.join(", "),adviser:d.adviser,have:d.have,need:d.need});
const fld=(k,l,{opt=1,area=0,ph="",hint="",err=""}={})=>`<div class="fld"><label for="f-${k}">${l}${opt?` <i>(optional)</i>`:""}</label>${hint?`<p class="hint" id="h-${k}">${hint}</p>`:""}${area?`<textarea id="f-${k}" data-f="${k}" rows="${area}" placeholder="${ph}" ${hint?`aria-describedby="h-${k}"`:""}>${esc(S.form[k])}</textarea>`:`<input id="f-${k}" data-f="${k}" value="${esc(S.form[k])}" placeholder="${ph}" ${hint?`aria-describedby="h-${k}"`:""}>`}${err?`<p class="err" id="e-${k}" role="alert" hidden>${icon("warn")}${err}</p>`:""}</div>`;
const details_=()=>`${fld("title","Title of the research project")}${fld("abstract","Abstract or brief description",{opt:0,area:6,err:"Add the abstract first."})}${fld("keywords","Keywords")}<div class="pair">${fld("authors","Proponents",{ph:"Names, with commas"})}${fld("adviser","Adviser")}</div>`;
const both=()=>`<section class="sect"><h2>What you have and need</h2><p class="q">A proposal sheet doesn't ask for these, and they help most in finding a team. Write full sentences.</p>${fld("have","What do you have that could help another team?",{area:2,ph:"We have hourly rainfall records."})}${fld("need","What do you need?",{area:2,ph:"We need observed water levels."})}</section>`;
function start(scan){const w=S.way,sheet=S.read&&w==="upload";
 const drop=`<div class="drop" id="drop">${icon("up")}<p><b>Drop your proposal sheet here</b></p><p class="q">IRIS fills in the title, description, keywords, proponents and adviser. You check them before anything is sent.</p><button type="button" class="btn" data-file>Choose a PDF</button>${scan?`<p class="err" role="alert">${icon("warn")}<span>There's no text in this PDF. It may be a scan or a photo. Export the sheet as a PDF again, or type it.</span></p>`:""}<p class="err" id="e-file" role="alert" hidden>${icon("warn")}Choose a PDF first.</p></div><p class="note">Prototype: this loads a made-up sheet. Your own file isn't read.</p>`;
 const got=`<div class="got">${icon("file")}<p><b>${esc(DATA.mango.file)}</b><span>Filled in below. Check it against your sheet.</span></p><button type="button" class="btn bare" data-unfile>Replace</button></div>`;
 const pick=`<fieldset class="own"><legend class="sr">Your proposals in IRIS</legend>${MINE.map((p,i)=>`<label class="opt"><input type="radio" name="mine" value="${p.id}" ${i?"":"checked"}><span id="m${p.id}"><b>${p.t}</b></span></label>`).join("")}</fieldset><p class="q">Its title and abstract come from IRIS.</p>`;
 shell(`<div class="pg st"><form class="ha" novalidate><div class="head"><h1 tabindex="-1">Find a team</h1><p class="lead">Add your proposal. UniLink looks for teams that have what you need, or want what you have.</p></div>
 <fieldset class="seg"><legend class="sr">How do you want to add your proposal?</legend>${WAYS.map(([v,i,t])=>`<label><input type="radio" name="way" value="${v}" ${v===w?"checked":""}><span>${icon(i)}${t}</span></label>`).join("")}</fieldset>
 <section class="sect first"><h2 class="${w==="upload"&&!sheet?"sr":""}">${w==="iris"?"Your proposals in IRIS":w==="upload"&&!sheet?"Upload a PDF":"Your proposal"}</h2>${w==="iris"?pick:w==="type"?details_():sheet?got+details_():drop}</section>${both()}
 <div class="send"><p><b>This sends your ${w==="iris"?"proposal's title and abstract":"title, description and keywords"}, and what you have and need, to an outside AI service.</b> ${w==="iris"?"":"The proponents' and adviser's names stay in IRIS. "}Leave out anything secret, such as an invention you haven't protected. ${w==="iris"?"Only you can see the results.":"Only you can see this. Other teams can find only proposals submitted in IRIS."}</p><button class="btn main">Find teams</button></div></form>
 <aside class="past" aria-labelledby="ys"><h2 id="ys">Your searches</h2><ul>${PAST.map(([h,t,s])=>`<li><a href="${h}"><b>${t}</b><span class="pill ${s==="Finished"?"yes":""}">${s}</span></a></li>`).join("")}</ul></aside></div>`);
 $$("[name=way]").forEach(r=>r.onchange=()=>{S.way=r.value;start();$("[name=way]:checked").focus();});
 $$("[data-f]").forEach(t=>t.oninput=()=>{S.form[t.dataset.f]=t.value;t.classList.remove("bad");const e=$("#e-"+t.dataset.f);if(e)e.hidden=true;});
 const z=$("#drop");if(z){z.ondragover=e=>{e.preventDefault();z.classList.add("over");};z.ondragleave=()=>z.classList.remove("over");z.ondrop=e=>{e.preventDefault();readSheet();};}
 $("form").onsubmit=e=>{e.preventDefault();if(w==="iris"){const p=MINE.find(x=>x.id==$("[name=mine]:checked").value);$$(".no2").forEach(x=>x.remove());if(!p.s){go("flood");return;}$("#m"+p.id).insertAdjacentHTML("beforeend",`<div class="no2" role="alert"><strong>UniLink can't read this one yet.</strong><ul>${p.s.map(x=>`<li>${x}</li>`).join("")}</ul></div>`);return;}
  if(w==="upload"&&!S.read){$("#e-file").hidden=false;$("[data-file]").focus();return;}
  if(!(S.form.abstract||"").trim()){$("#e-abstract").hidden=false;$("#f-abstract").classList.add("bad");$("#f-abstract").focus();return;}go("mango");};}
const go=k=>{location.hash="wait/"+k;};
/** Keeps what was already typed under "have" and "need". A sheet never fills those. */
function readSheet(){const {have,need}=S.form;S.form={...fill(DATA.mango),have:have||"",need:need||""};S.read=true;start();$("#f-title").focus({preventScroll:true});$(".got").scrollIntoView({block:"nearest"});}
function edit(n=[],o=[]){const f=fill(D()),add=(t,a,v)=>[t,a.length?`We also ${v} ${listed(a)}.`:""].filter(Boolean).join(" ");S.form={...f,need:add(f.need,n,"need"),have:add(f.have,o,"have")};S.way="type";S.read=false;S.keep=true;location.hash="start";}
const ticked=k=>$$(".idea :checked").filter(x=>x.dataset.kind===k).map(x=>x.value);

function message(d,m){const has=m.pairs.filter(p=>p.direction==="they_offer"),get=wants(d,m);return `Hello,\n\nI read your open proposal "${m.proposal.title}" in IRIS.${has[0]?` You wrote: "${has[0].their_quote}"`:""}\n\nWe are working on "${nameOf(d)}"${has.length?` and are looking for ${listed([...new Set(has.map(p=>topicOf(d,p).text))])}`:""}.${get.length?` We have ${listed([...new Set(m.pairs.filter(p=>p.direction==="they_need").map(p=>topicOf(d,p).text))])}, which may be useful to you.`:""}\n\nCould we talk about whether we can help each other?`;}
function write(t){const d=D(),m=d.matches[t],dl=$("#dlg");dl.innerHTML=`<div class="dh"><h2 id="dt">Write to ${esc(listed(m.proposal.authors))}</h2><button class="btn bare" data-close aria-label="Close">${icon("x")}</button></div><div class="db"><div><label for="ms">Your message</label><textarea id="ms">${esc(message(d,m))}</textarea></div><p class="q">${d.proposal?"IRIS doesn't send this. The notice in Notifications names each contact person and their email.":"IRIS doesn't send this, and it hasn't told this team about your proposal."}</p><p class="note">Needs a backend change: show the contact person's email here.</p></div><div class="df"><button class="btn main" data-copy>${icon("copy")}<span role="status">Copy message</span></button></div>`;dl.showModal();$("#ms").focus();$("#ms").setSelectionRange(0,0);}
function shell(html,on="UniLink"){const nav=[["compass","Discover"],["chat","Ask IRIS"],["chain","UniLink"],["book","My Library"],["bell","Notifications"],["horn","Calls & Conferences"],["guide","Guidelines"]];
 $("#app").innerHTML=`<div class="app"><aside class="side"><div class="brand">${LOGO}IRIS</div><nav aria-label="Main"><ul>${nav.map(([i,t])=>`<li><a href="${t==="UniLink"?"#start":"#"}" ${t==="UniLink"?"":"data-noop"} title="${t}" ${t===on?'aria-current="page"':""}>${icon(i)}<span class="w">${t}</span></a></li>`).join("")}</ul></nav></aside><div><header class="top"><span>${icon("menu")}</span><div class="brand">${LOGO}IRIS</div><span>${icon("bell")}</span></header><main>${html}</main></div></div><dialog id="dlg" aria-labelledby="dt"></dialog>`;}
const SCREENS=[["start","Upload"],["start/read","Sheet read"],["start/type","Type"],["start/iris","From IRIS"],["wait/mango","Searching"],["p/mango","Your proposal"],["p/mango/t0","A team"],["p/mango/p0","A paper"],["none","No match"],["stopped","Stopped"]];
function route(first){clearTimeout(timer);if(!roomy.matches||!S.open)S.open=S.open===false&&roomy.matches?false:null;const h=location.hash.slice(1)||"start",[scr,a,b]=h.split("/");hot=0;S.sel=S.left="me";
 $("#proto").innerHTML=`<b>Prototype</b>`+SCREENS.map(([k,t])=>`<a href="#${k}" ${k===h?'aria-current="page"':""}>${t}</a>`).join("");
 if(scr==="start"){if(S.keep)S.keep=false;else{S.form={};S.read=false;S.way=a==="type"||a==="iris"?a:"upload";if(a==="read"){S.read=true;S.form={...fill(DATA.mango),have:"",need:""};}}start(a==="scan");}
 else if(scr==="p"){S.k=DATA[a]?a:"mango";S.state="done";S.sel=S.left=/^(t|p)\d$/.test(b||"")?b:"me";page();}
 else if(scr==="wait"){S.k=DATA[a]?a:"mango";S.state="wait";let i=+b||0;const tick=()=>{page(i);if(b)return;timer=setTimeout(()=>{if(++i<3)tick();else location.hash="p/"+S.k;},[1400,2400,4200][i]);};tick();}
 else{S.state=scr==="none"?"none":"stop";S.why=STOP[a]?a:"busy";S.k=a==="gone"?"flood":"mango";page();}
 if(first!==true){scrollTo(0,0);$("h1")?.focus({preventScroll:true});}}
addEventListener("hashchange",route);
document.addEventListener("click",async e=>{const t=e.target.closest("[data-noop],[data-cite],[data-ret],[data-write],[data-close],[data-copy],[data-again],[data-edit],[data-file],[data-unfile],[data-shut],[data-open],.rw[aria-controls]");if(!t)return;const k=t.dataset;
 if("noop" in k)e.preventDefault();else if(k.cite){e.preventDefault();show(+k.cite);}else if("ret" in k)back();else if("shut" in k){setOpen(false);$(".fab").focus();}
 else if("open" in k){const m=t.matches(".mini");if(m)back();else{setOpen(true);$("#sh").focus();}}
 else if(t.matches(".rw")){const on=t.getAttribute("aria-expanded")!=="true";t.setAttribute("aria-expanded",on);$("#"+t.getAttribute("aria-controls")).hidden=!on;}
 else if(k.write)write(+k.write);else if("close" in k)$("#dlg").close();else if("file" in k)readSheet();else if("unfile" in k){S.read=false;start();$("[data-file]").focus();}
 else if("copy" in k){const m=$("#ms");let ok=true;try{await navigator.clipboard.writeText(m.value)}catch{m.select();ok=document.execCommand("copy")}$("[role=status]",t).textContent=ok?"Copied":"Select the text and copy it";}
 else if("again" in k)edit(ticked("need"),ticked("offer"));else if("edit" in k)edit();});
document.addEventListener("change",e=>{if(e.target.matches(".idea input"))$("#again").disabled=!$(".idea :checked");});
/* The cited words, on hover or focus. */
const tip=document.createElement("div");tip.id="tip";tip.setAttribute("aria-hidden","true");tip.hidden=true;document.body.append(tip);
const peek=e=>{const c=e.target.closest?.(".cite");if(!c){tip.hidden=true;return;}const s=cites[+c.dataset.cite-1];if(!s)return;tip.innerHTML=`<small>${s.w==="me"?"Your proposal":esc(docOf(D(),s.w).title)}</small>“${esc(s.q)}”`;tip.hidden=false;const r=c.getBoundingClientRect(),w=tip.offsetWidth,h=tip.offsetHeight;tip.style.left=Math.max(8,Math.min(r.left-w/2,document.documentElement.clientWidth-w-8))+"px";tip.style.top=(r.top-h-8>8?r.top-h-8:r.bottom+8)+"px";};
["mouseover","focusin"].forEach(n=>document.addEventListener(n,peek));["scroll","click"].forEach(n=>addEventListener(n,()=>{tip.hidden=true;},true));addEventListener("keydown",e=>{if(e.key!=="Escape"||$("dialog[open]"))return;tip.hidden=true;if(hot)back();});
/* The sidebar's edge: drag it, or use the arrow keys. */
const size=n=>{const w=Math.round(Math.max(300,Math.min(n,520)));$(".dock").style.setProperty("--w",w+"px");$(".grip").setAttribute("aria-valuenow",w);try{localStorage.setItem("unilink-width",w)}catch{}};
document.addEventListener("pointerdown",e=>{if(e.target.matches(".grip"))e.target.setPointerCapture(e.pointerId);});document.addEventListener("pointermove",e=>{if(e.target.matches?.(".grip")&&e.target.hasPointerCapture(e.pointerId))size($(".dock").getBoundingClientRect().right-e.clientX);});
document.addEventListener("keydown",e=>{if(e.target.matches(".grip")&&/Arrow(Left|Right)/.test(e.key)){e.preventDefault();size($(".dock").offsetWidth+(e.key==="ArrowLeft"?24:-24));}});
route(true);
