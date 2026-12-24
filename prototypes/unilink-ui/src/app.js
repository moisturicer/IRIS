const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];
/* k: which example. sel: what the summary is about ("me", "t0", "p1"). left: whose text is on the left. */
const S={k:"mango",state:"done",sel:"me",left:"me",way:"upload",read:false,form:{}};let timer=0;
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
function sources(d){const by=new Map();cites.forEach((c,i)=>by.set(c.w,[...(by.get(c.w)??[]),[i+1,c.q]]));
 return `<details class="src"><summary>${cites.length} ${plural(cites.length,"source")}</summary>${[...by].map(([w,rows])=>`<h4>${esc(docOf(d,w).title)}</h4><ul>${rows.map(([n,q])=>`<li><button data-cite="${n}" class="row"><i>${n}</i><span>“${esc(q)}”</span></button></li>`).join("")}</ul>`).join("")}</details>`;}

/* Left: the proposal, as a paper's page shows it. */
const face=n=>n.split(" ").map(x=>x[0]).join("").slice(0,2);
const person=(n,adv)=>`<li class="who ${adv?"adv":""}"><i aria-hidden="true">${esc(face(n))}</i><span>${esc(n)}${adv?` <em>· Adviser</em>`:""}</span></li>`;
const top_=o=>`<div class="head"><p class="kind">${esc(o.label)}</p><h1 tabindex="-1">${esc(o.title)}</h1><ul class="people" aria-label="People">${o.authors.map(n=>person(n)).join("")}${o.adviser?person(o.adviser,1):""}</ul><ul class="tags" aria-label="Keywords">${o.tags.map(t=>`<li>${esc(t)}</li>`).join("")}</ul></div>`;
const lit=t=>{const q=hot&&cites[hot-1].w===S.left?cites[hot-1].q:"",e=esc(t),k=esc(q);return q&&e.includes(k)?e.replace(k,`<mark tabindex="-1">${k}</mark><button class="ret" data-ret>${icon("back")}Summary</button>`):e;};
const paras=t=>t.split("\n\n").map(p=>`<p class="abs">${lit(p)}</p>`).join("");
const text=o=>`<section class="sect"><h2>Abstract</h2>${paras(o.text)}</section>${o.who==="me"?`<section class="sect two"><div><h2>What you have</h2>${o.have?`<p>${lit(o.have)}</p>`:`<p class="q">You didn't say.</p>`}</div><div><h2>What you need</h2>${o.need?`<p>${lit(o.need)}</p>`:`<p class="q">You didn't say.</p>`}</div></section>`:""}`;
const fits=(d,m)=>{const n=new Set(m.pairs.filter(p=>p.direction==="they_offer").map(p=>p.item)).size;return n?`May have ${n} of the ${d.gaps.length} things you need`:`May want your ${listed(wants(d,m))}`;};
const wants=(d,m)=>[...new Set(m.pairs.filter(p=>p.direction==="they_need").map(p=>bare(topicOf(d,p).text)))];
const about=f=>f.label==="builds_on"?"You could build on this":"Related work";
const chip=(id,i,t,s)=>`<li><a class="chip" href="#p/${S.k}/${id}" ${id===S.sel?'aria-current="true"':""}>${icon(i)}<span><b>${esc(t)}</b><small>${esc(s)}</small></span></a></li>`;
function found(d){const k=S.state,none=t=>`<p class="q">${t}</p>`,t=k==="done"?d.matches:[],p=k==="done"||k==="none"?d.papers:[],empty={wait:"Teams show here when the search finishes.",none:"No open proposal fits yet.",stop:"The search stopped before it found any."}[k];
 return `<section class="sect found"><h2>Teams that may fit</h2>${t.length?`<ul class="chips">${t.map((m,i)=>chip("t"+i,"team",m.proposal.title,fits(d,m))).join("")}</ul>`:none(empty)}${p.length?`<h2>Published papers</h2><ul class="chips">${p.map((f,i)=>chip("p"+i,"file",f.paper.title,about(f))).join("")}</ul>`:""}</section>`;}

/* Right: the summary. */
const pill=v=>`<span class="pill ${v==="full"?"yes":""}">${v==="full"?"May fit":"May partly fit"}</span>`;
const point=(h,tag,...ps)=>`<li><div class="ph3"><h4>${h}</h4>${tag}</div>${ps.filter(Boolean).map(p=>`<p>${p}</p>`).join("")}</li>`;
const part=(h,items)=>items.length?`<h3>${h}</h3><ul class="points">${items.join("")}</ul>`:"";
const panel=(h,sub,body,foot="")=>`<aside class="sum" aria-labelledby="sh"><header><span class="mk">${icon("spark")}</span><div><h2 id="sh" tabindex="-1">${h}</h2>${sub?`<p>${esc(sub)}</p>`:""}</div></header><div class="sb">${body}</div>${foot}${cites.length?`<p class="ft">Written by AI from titles and abstracts. It can be wrong, so check the numbered sources.</p>`:""}</aside>`;
function teamSum(d,w){const m=d.matches[+w.slice(1)],seen=new Set(),has=m.pairs.filter(p=>p.direction==="they_offer"),get=m.pairs.filter(p=>p.direction==="they_need"&&!seen.has(p.item+p.their_quote)&&seen.add(p.item+p.their_quote));
 const lead=[has.length&&`may have ${new Set(has.map(p=>p.item)).size} of the ${d.gaps.length} things you need`,get.length&&`may want your ${listed(wants(d,m))}`].filter(Boolean).join(" and ");
 const body=`<p class="lead">This team ${esc(lead)}. ${m.other_field?"They work in a different field from yours.":"They work in the same field as you."}</p>`
 +part("What they may have for you",has.map(p=>point(esc(cap(topicOf(d,p).text)),pill(p.verdict),end(esc(p.reason),cite(w,p.their_quote),cite("me",p.your_quote)),p.concern&&`<b>Check first:</b> ${esc(p.concern)}`)))
 +part("What they may want from you",get.map(p=>point(esc(cap(bare(topicOf(d,p).text))),"",`${end("You have this,",cite("me",p.your_quote))} and it may help with ${end("something they wrote.",cite(w,p.their_quote))}`)));
 return panel("How you fit together",m.proposal.title,body+sources(d),`<div class="act"><button class="btn main" data-write="${w.slice(1)}">${icon("pen")}Write to this team</button></div>`);}
function paperSum(d,w){const f=d.papers[+w.slice(1)];return panel("How this paper relates",f.paper.title,part("Why it's here",[point(about(f),"",end(esc(f.reason),cite(w,f.paper_quote),cite("me",f.project_quote)))])+sources(d),`<div class="act"><button class="btn main" data-noop>Open the paper</button></div>`);}
const seenIn=i=>i.seen_in.length?`Seen in ${esc(i.seen_in.map(s=>s.title).join("; "))}`:i.found_by==="similar"?"Similar projects usually need this":i.quote?"Guessed from your text":"Common to most projects";
const more=d=>`<details class="more"><summary>More to consider (${d.more.length})</summary><p class="q">Looser ideas that may not apply. Tick the ones that do.</p><ul>${d.more.map(i=>`<li><label class="idea"><input type="checkbox" value="${esc(i.text)}" data-kind="${i.kind}"><span>${esc(i.kind==="offer"?`Could you offer ${i.text}?`:i.question)}<small>${end(seenIn(i),i.quote?cite("me",i.quote):"")}</small></span></label></li>`).join("")}</ul><button class="btn" id="again" data-again disabled>Add to your proposal</button></details>`;
const links=(d,ms,say)=>ms.map(m=>`<a href="#p/${S.k}/t${d.matches.indexOf(m)}">${esc(m.proposal.title)}</a>`).join(" · ")+(ms.length?` ${say}`:"");
function plan(d){const ms=S.state==="done"?d.matches:[];
 return part("What your plan needs",d.gaps.map(g=>{const h=ms.filter(m=>helpers(d,g).includes(m));return point(esc(cap(g.text)),g.importance==="critical"?`<span class="pill yes">Key</span>`:"",end(esc(g.plain),cite("me",g.quote)),h.length?links(d,h,"may have it."):S.state==="done"?`<span class="q">No team yet.</span>`:"");}))
 +part("What you could offer",d.offers.map(o=>{const h=ms.filter(m=>m.pairs.some(p=>p.direction==="they_need"&&p.item===o.id));return point(esc(cap(bare(o.text))),"",end(h.length?`${h.length} ${plural(h.length,"team")} may want this.`:"From your text.",cite("me",o.quote)));}));}
const STOP={busy:["The AI service didn't answer","Nothing is wrong with what you sent. Your needs were found; the search for teams didn't finish.",1],long:["This is too long to read","Shorten your text, then send it again.",0],spend:["UniLink has reached its spending limit","Nothing is wrong with what you sent. Search again later.",1],gone:["UniLink can't read this proposal any more","Check that it's still in review, Discoverable and released.",1]};
const STEPS=[["Waiting to start","Your search is in line."],["Reading your proposal","Listing what your plan needs."],["Finding teams","Comparing it with open proposals and papers."]];
function mySum(d,i){const k=S.state;let b="";
 if(k==="wait")b=`<ol class="prog">${STEPS.map(([t,x],n)=>`<li class="${n<i?"done":n===i?"now":""}" ${n===i?'aria-current="step"':""}>${icon(n<i?"check":n===i?"ring":"dot",n===i?"spin":"")}<div><b>${t}</b>${n===i?`<p>${x}</p>`:""}</div></li>`).join("")}</ol><p class="sr" role="status">${STEPS[i][0]}</p><p class="q">You can leave this page and come back.</p>${i>1?plan(d):""}`;
 else if(k==="none")b=`<p class="lead"><b>No team fits yet.</b> New proposals open over time, and clearer needs are easier to match.</p><p><button class="btn" data-edit>Edit your proposal</button></p>${plan(d)}`;
 else if(k==="stop"){const [t,x,again]=STOP[S.why];b=`<p class="lead"><b>${t}.</b> ${x}</p><p>${again?`<a class="btn main" href="#wait/${S.k}">Search again</a>`:`<button class="btn main" data-edit>Edit your proposal</button>`}</p>${S.why==="busy"?plan(d):""}`;}
 else b=`<p class="lead">${d.matches.length} ${plural(d.matches.length,"team")} and ${d.papers.length} ${plural(d.papers.length,"paper")} may fit your plan.</p>${plan(d)}`;
 if(k==="done"||k==="none")b+=more(d);
 return panel(k==="wait"?"Finding teams":"Your plan","",b+(cites.length?sources(d):""));}

/* The one page. */
const bar=(back,to,right="")=>`<div class="rbar"><a class="back" href="${to}">${icon("back")}<span>${back}</span></a><div>${right}</div></div>`;
function page(step=0){const d=D(),me=S.sel==="me",o=docOf(d,S.left);cites=[];const side=me?mySum(d,step):S.sel[0]==="t"?teamSum(d,S.sel):paperSum(d,S.sel);
 const away=S.left!==S.sel?`<p class="away"><span>${S.left==="me"?"This is your proposal.":""}</span><button class="lnk" data-ret>${icon("back")}Back to ${esc(docOf(d,S.sel).title)}</button></p>`:"";
 const l=`<div class="ha">${away}${top_(o)}</div>`,b=`<div class="bo">${text(o)}${found(d)}</div>`;
 const own=`<button class="btn bare" data-edit>${icon("pen")}Edit</button><button class="btn bare" data-noop aria-label="Delete this proposal from UniLink">${icon("trash")}</button>`;
 shell((me?bar("UniLink","#start",own):bar(`Your proposal: ${esc(nameOf(d))}`,`#p/${S.k}`))+`<div class="pg">${me?l+b+side:l+side+b}</div>`);}
/** Turns the left side to the cited sentence, and keeps the summary where it is. */
function show(n,from){const c=cites[n-1],d=D(),src=$(".src"),open=src&&src.open,sb=$(".sb").scrollTop,keep=cites;S.left=c.w;hot=n;S.from=n;
 const o=docOf(d,c.w);$(".ha").innerHTML=(S.left!==S.sel?`<p class="away"><span>${S.left==="me"?"This is your proposal.":""}</span><button class="lnk" data-ret>${icon("back")}Back to ${esc(docOf(d,S.sel).title)}</button></p>`:"")+top_(o);$(".bo").innerHTML=text(o)+found(d);cites=keep;
 $$("[data-cite]").forEach(b=>b.classList.toggle("on",+b.dataset.cite===n));if(src)src.open=open;$(".sb").scrollTop=sb;const m=$("mark");if(m){m.focus({preventScroll:true});const r=m.getBoundingClientRect();if(r.top<60||r.bottom>innerHeight-20)m.scrollIntoView({block:"center"});}}
function back(){const n=S.from;S.left=S.sel;hot=0;const d=D(),keep=cites;$(".ha").innerHTML=top_(docOf(d,S.left));$(".bo").innerHTML=text(docOf(d,S.left))+found(d);cites=keep;$$("[data-cite]").forEach(b=>b.classList.remove("on"));const b=$(`.cite[data-cite="${n}"]`);if(b){b.focus({preventScroll:true});const r=b.getBoundingClientRect();if(r.top<0||r.bottom>innerHeight)b.scrollIntoView({block:"center"});}}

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
 <aside class="past" aria-labelledby="ys"><h2 id="ys">Your proposals here</h2><ul>${PAST.map(([h,t,s])=>`<li><a href="${h}"><b>${t}</b><span class="pill ${s==="Finished"?"yes":""}">${s}</span></a></li>`).join("")}</ul></aside></div>`);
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
function route(first){clearTimeout(timer);const h=location.hash.slice(1)||"start",[scr,a,b]=h.split("/");hot=0;S.sel=S.left="me";
 $("#proto").innerHTML=`<b>Prototype</b>`+SCREENS.map(([k,t])=>`<a href="#${k}" ${k===h?'aria-current="page"':""}>${t}</a>`).join("");
 if(scr==="start"){if(S.keep)S.keep=false;else{S.form={};S.read=false;S.way=a==="type"||a==="iris"?a:"upload";if(a==="read"){S.read=true;S.form={...fill(DATA.mango),have:"",need:""};}}start(a==="scan");}
 else if(scr==="p"){S.k=DATA[a]?a:"mango";S.state="done";S.sel=S.left=/^(t|p)\d$/.test(b||"")?b:"me";page();}
 else if(scr==="wait"){S.k=DATA[a]?a:"mango";S.state="wait";let i=+b||0;const tick=()=>{page(i);if(b)return;timer=setTimeout(()=>{if(++i<3)tick();else location.hash="p/"+S.k;},[1400,2400,4200][i]);};tick();}
 else{S.state=scr==="none"?"none":"stop";S.why=STOP[a]?a:"busy";S.k=a==="gone"?"flood":"mango";page();}
 if(first!==true){scrollTo(0,0);$("h1")?.focus({preventScroll:true});}}
addEventListener("hashchange",route);
document.addEventListener("click",async e=>{const t=e.target.closest("[data-noop],[data-cite],[data-ret],[data-write],[data-close],[data-copy],[data-again],[data-edit],[data-file],[data-unfile]");if(!t)return;const k=t.dataset;
 if("noop" in k)e.preventDefault();else if(k.cite){e.preventDefault();show(+k.cite);}else if("ret" in k)back();
 else if(k.write)write(+k.write);else if("close" in k)$("#dlg").close();else if("file" in k)readSheet();else if("unfile" in k){S.read=false;start();$("[data-file]").focus();}
 else if("copy" in k){const m=$("#ms");let ok=true;try{await navigator.clipboard.writeText(m.value)}catch{m.select();ok=document.execCommand("copy")}$("[role=status]",t).textContent=ok?"Copied":"Select the text and copy it";}
 else if("again" in k)edit(ticked("need"),ticked("offer"));else if("edit" in k)edit();});
document.addEventListener("change",e=>{if(e.target.matches(".idea input"))$("#again").disabled=!$(".idea :checked");});
/* The cited words, on hover or focus. */
const tip=document.createElement("div");tip.id="tip";tip.setAttribute("aria-hidden","true");tip.hidden=true;document.body.append(tip);
const peek=e=>{const c=e.target.closest?.(".cite");if(!c){tip.hidden=true;return;}const s=cites[+c.dataset.cite-1];if(!s)return;tip.innerHTML=`<small>${s.w==="me"?"Your proposal":esc(docOf(D(),s.w).title)}</small>“${esc(s.q)}”`;tip.hidden=false;const r=c.getBoundingClientRect(),w=tip.offsetWidth,h=tip.offsetHeight;tip.style.left=Math.max(8,Math.min(r.left-w/2,document.documentElement.clientWidth-w-8))+"px";tip.style.top=(r.top-h-8>8?r.top-h-8:r.bottom+8)+"px";};
["mouseover","focusin"].forEach(n=>document.addEventListener(n,peek));["scroll","click"].forEach(n=>addEventListener(n,()=>{tip.hidden=true;},true));addEventListener("keydown",e=>{if(e.key==="Escape")tip.hidden=true;});
route(true);
