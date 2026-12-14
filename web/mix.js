"use strict";
const $=id=>document.getElementById(id);
const names=["lead","pulse","bass","drums"], labels=["Chant","Guitare","Basse","Batterie"];
const colors=["#8fd4ff","#ffac78","#c2a2ff","#76e1bc"];
const profiles=["awe32","snes","nes","gb","amiga","opl3"];
const clock=new AudioContext({sampleRate:32000});
let buffers=[], ref=null, score, key, title, profile, lengthSec=0, busy=false, aborter;
let sources=[], playing=false, offset=0, origin=0, compare=false, historyStack=[];
const clean=()=>({tracks:names.map(()=>({gain:100,pan:0,mute:false,solo:false})),master:100,a:0,b:lengthSec,loop:false});
let state=clean(), snapshot=null;
const statusLine=msg=>$("status").textContent=msg;
const stamp=t=>Math.floor(t/60).toString().padStart(2,"0")+":"+Math.floor(t%60).toString().padStart(2,"0")+"."+Math.floor(t*10%10);
function remember(){
  historyStack.push(structuredClone(state));
  if(historyStack.length>40)historyStack.shift();
}
function graph(ctx,meters){
  const master=ctx.createGain(), channels=[];
  function meter(node){
    if(!meters)return null;
    const analyser=ctx.createAnalyser();
    analyser.fftSize=1024;
    node.connect(analyser);
    return analyser;
  }
  master.connect(ctx.destination);
  for(let i=0;i<5;i++){
    const gain=ctx.createGain(), pan=ctx.createStereoPanner();
    gain.connect(pan).connect(master);
    channels.push({gain,pan,meter:meter(pan)});
  }
  return {master,channels,meter:meter(master)};
}
const live=graph(clock,true);
function apply(g=live,listen=compare){
  const any=state.tracks.some(t=>t.solo);
  function set(param,v){
    if(g===live)param.setTargetAtTime(v,clock.currentTime,.009);
    else param.value=v;
  }
  set(g.master.gain,state.master/100);
  state.tracks.forEach((t,i)=>{
    set(g.channels[i].gain.gain,listen||t.mute||(any&&!t.solo)?0:t.gain/100);
    set(g.channels[i].pan.pan,t.pan/100);
  });
  set(g.channels[4].gain.gain,listen?1:0);
}
function connect(ctx,g,buffer,i,when,from,loop){
  const s=ctx.createBufferSource();
  s.buffer=buffer;
  s.connect(g.channels[i].gain);
  if(loop){s.loop=true;s.loopStart=state.a;s.loopEnd=state.b}
  s.start(when,from);
  return s;
}
function position(){
  if(!playing)return offset;
  const t=offset+Math.max(0,clock.currentTime-origin);
  return state.loop&&t>=state.b ? state.a+(t-state.a)%(state.b-state.a) : Math.min(t,lengthSec);
}
function pause(){
  offset=position(); playing=false;
  sources.forEach(s=>{s.stop();s.disconnect()});sources=[];
  $("play").textContent="▶ Lecture";
}
function start(){
  if(!buffers.length||busy)return;
  clock.resume();
  if(playing)pause();
  if(state.loop&&(offset<state.a||offset>=state.b))offset=state.a;
  if(offset>=lengthSec)offset=0;
  origin=clock.currentTime+.035;
  sources=buffers.map((b,i)=>connect(clock,live,b,i,origin,offset,state.loop));
  if(ref)sources.push(connect(clock,live,ref,4,origin,offset,state.loop));
  playing=true;
  $("play").textContent="Ⅱ Pause";
}
function seek(t){
  const resume=playing;
  pause();offset=Math.min(lengthSec,Math.max(0,t));
  if(resume)start();
}
function refresh(){
  state.tracks.forEach((t,i)=>{
    for(const k of ["gain","pan"]){
      $(k+i).value=t[k];
      $(k+"V"+i).textContent=k==="gain"?t[k]+" %":t[k]===0?"Centre":Math.abs(t[k])+(t[k]<0?" G":" D");
    }
    for(const k of ["mute","solo"]){
      $(k+i).classList.toggle("on",t[k]);
      $(k+i).setAttribute("aria-pressed",t[k]);
    }
    $("region"+i).style.left=(100*state.a/lengthSec)+"%";
    $("region"+i).style.width=(100*(state.b-state.a)/lengthSec)+"%";
    $("region"+i).style.background=state.loop?"#beef8324":"transparent";
  });
  $("main").value=state.master;$("level").textContent=state.master+" %";
  $("loop").classList.toggle("on",state.loop);
  $("a").textContent="A  "+stamp(state.a);$("b").textContent="B  "+stamp(state.b);
  $("reference").textContent=compare?"Original actif":"Original";
  $("reference").classList.toggle("on",compare);
  $("swap").disabled=!snapshot;
  $("undo").disabled=!historyStack.length;
  apply();
}
function change(fn,restart=false){
  if(!lengthSec)return;
  remember();const pos=position();fn();refresh();
  if(restart)seek(pos);
}
function slider(el,callback){
  el.onpointerdown=remember;
  el.onkeydown=e=>{if(!e.repeat)remember()};
  el.oninput=()=>{callback(+el.value);refresh()};
}
function draw(i){
  const c=$("wave"+i), ctx=c.getContext("2d"), samples=buffers[i].getChannelData(0);
  c.width=1800;c.height=160;
  ctx.fillStyle="#ffffff12";
  for(let x=0;x<c.width;x+=75)ctx.fillRect(x,0,1,160);
  ctx.fillStyle=colors[i];
  const stride=samples.length/c.width;
  for(let x=0;x<c.width;x+=3){
    let peak=0;
    for(let n=Math.floor(x*stride);n<Math.floor((x+3)*stride);n++)peak=Math.max(peak,Math.abs(samples[n]));
    const h=Math.min(77,Math.sqrt(peak)*91);
    ctx.fillRect(x,80-h,2,Math.max(1,2*h));
  }
}
function lanes(){
  $("lanes").replaceChildren();
  names.forEach((name,i)=>{
    const row=document.createElement("div");row.className="lane";row.style.setProperty("--c",colors[i]);
    row.innerHTML=`<div><em>0${i+1}</em><b>${labels[i]}</b><div class="meter"><div id="meter${i}"></div></div></div>
    <div class="wave"><canvas id="wave${i}"></canvas><div class="region" id="region${i}"></div><div class="cursor" id="cursor${i}"></div></div>
    <div><button id="solo${i}" aria-label="Solo ${labels[i]}">S</button><button id="mute${i}" aria-label="Muet ${labels[i]}">M</button></div>
    <div><input id="gain${i}" aria-label="Volume ${labels[i]}" type="range" min="0" max="150"><output id="gainV${i}"></output></div>
    <div><input id="pan${i}" aria-label="Panoramique ${labels[i]}" type="range" min="-100" max="100"><output id="panV${i}"></output></div>`;
    $("lanes").append(row);
    for(const k of ["solo","mute"])$(k+i).onclick=()=>change(()=>state.tracks[i][k]=!state.tracks[i][k]);
    for(const k of ["gain","pan"])slider($(k+i),v=>state.tracks[i][k]=v);
    $("wave"+i).onclick=e=>seek(e.offsetX/e.target.clientWidth*lengthSec);
    draw(i);
  });
  $("ruler").innerHTML=Array.from({length:5},(_,i)=>"<span>"+stamp(lengthSec*i/4).slice(0,-2)+"</span>").join("");
}
const data=new Float32Array(1024);
function meter(node,bar){
  node.getFloatTimeDomainData(data);
  let p=0;for(const x of data)p=Math.max(p,Math.abs(x));
  const db=20*Math.log10(p);
  bar.style.width=Math.max(0,Math.min(100,(db+48)*100/48))+"%";
  return db;
}
function paint(){
  requestAnimationFrame(paint);
  if(!lengthSec)return;
  const p=position();
  if(playing&&!state.loop&&p>=lengthSec)pause();
  $("time").textContent=stamp(p);
  names.forEach((_,i)=>{
    $("cursor"+i).style.left=p*100/lengthSec+"%";
    meter(live.channels[i].meter,$("meter"+i));
  });
  const db=meter(live.meter,$("mainmeter"));
  $("peak").textContent=db < -80?"−∞ dB":db.toFixed(1)+" dB";
  $("peak").style.color=db>=0?"#ff8b79":"";
}
function allowed(){
  for(const id of ["snapshot","open","profile","play","export","save","reference","back","main","loop","a","b","reset"])
    $(id).disabled=busy||(!lengthSec&&id!=="open");
  $("cancel").hidden=!busy;
}
async function request(path,opts={}){
  const r=await fetch(path,{...opts,signal:aborter?.signal});
  if(!r.ok)throw Error((await r.json()).error||r.status);
  return r;
}
function sessionValid(s){
  const inRange=(v,lo,hi)=>Number.isFinite(v)&&v>=lo&&v<=hi;
  if(s.snapshot&&!sessionValid({...s,snapshot:null,mix:s.snapshot}))return false;
  const m=s.mix;
  return s.studio===1&&profiles.includes(s.profile)&&typeof s.title==="string"&&inRange(s.position,0,901)
    &&m&&inRange(m.master,0,130)&&inRange(m.a,0,900)&&inRange(m.b,m.a+.04,901)
    &&typeof m.loop==="boolean"&&Array.isArray(m.tracks)&&m.tracks.length===4
    &&m.tracks.every(t=>inRange(t.gain,0,150)&&inRange(t.pan,-100,100)&&typeof t.mute==="boolean"&&typeof t.solo==="boolean");
}
async function build(files,opts,label,saved=null,original=null){
  pause();busy=true;allowed();statusLine("Import en cours…");aborter=new AbortController();
  try{
    const sizes=Object.fromEntries(Object.entries(files).map(([k,v])=>[k,v.size]));
    const job=await (await request("/build",{method:"POST",headers:{"X-Chip":JSON.stringify({...opts,files:sizes})},body:new Blob(Object.values(files))})).json();
    const base="/"+job.key+"/";
    for(;;){
      const res=await (await request(base+"status")).json();
      if(res.error)throw Error(res.error);
      if(res.ready)break;
      statusLine(res.stage+"…");
      await new Promise(resolve=>setTimeout(resolve,300));
    }
    statusLine("Chargement des pistes…");
    const info=await (await request(base+"info.json")).json();
    const next=await Promise.all(names.map(async n=>clock.decodeAudioData(await (await request(base+n+".wav")).arrayBuffer())));
    const nextScore=await (await request(base+"score.chip")).blob();
    let nextRef=null;
    if(original){
      try{nextRef=original instanceof AudioBuffer?original:await clock.decodeAudioData(await original.arrayBuffer())}
      catch{nextRef=null}
    }
    aborter.signal.throwIfAborted();
    if(saved&&Math.max(saved.mix.b,saved.snapshot?.b||0)>next[0].duration+.01)throw Error("Boucle hors du morceau");
    buffers=next;ref=nextRef;compare=false;score=nextScore;key=base;title=label;profile=info.profile;
    lengthSec=buffers[0].duration;
    snapshot=saved?.snapshot||null;state=saved?.mix||clean();offset=Math.min(lengthSec,saved?.position||0);historyStack=[];
    $("title").textContent=title;$("profile").value=profile;
    $("duration").textContent="/ "+stamp(lengthSec);
    $("meta").textContent=`CHIP V${info.version}   ·   ${info.bpm} BPM   ·   ${info.size.toLocaleString("fr-FR")} OCTETS`;
    lanes();refresh();
    statusLine(ref?"Clique sur une onde pour déplacer la lecture. Original permet de comparer le mix.":"Original permet de rattacher le fichier audio de référence.");
  }catch(e){statusLine(e.name==="AbortError"?"Import annulé":e.message)}
  finally{busy=false;allowed();$("profile").value=profile||"awe32"}
}
async function demo(initial=false){
  if(initial){
    const info=await (await fetch("/initial")).json();
    if(info.title)return build({score:await (await fetch("/demo")).blob()},{profile:"awe32"},info.title);
  }
  await build({score:await (await fetch("/example")).blob()},{profile:"awe32"},"Démo · 32 notes",null,await (await fetch("/original")).blob());
}
function download(blob,name){
  const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download=name;a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),30000);
}
function session(){
  return {studio:1,title,profile,snapshot:structuredClone(snapshot),position:position(),mix:structuredClone(state)};
}
$("save").onclick=async()=>{
  const s=session(), reader=new FileReader();
  reader.onload=()=>{s.chip=reader.result.split(",")[1];download(new Blob([JSON.stringify(s)]),title+".session.json")};
  reader.readAsDataURL(score);
};
$("form").onsubmit=async e=>{
  e.preventDefault();
  const file=$("input").files[0], label=file.name.replace(/\.[^.]+$/,"");
  const opts={profile:$("sound").value,compact:$("compact").checked};
  $("importer").close();
  try{
    if(/\.json$/i.test(file.name)){
      const s=JSON.parse(await file.text());
      if(s.studio){
        if(!sessionValid(s))throw Error("Session invalide");
        return build({score:new Blob([Uint8Array.from(atob(s.chip),c=>c.charCodeAt(0))])},{profile:s.profile},s.title,s);
      }
    }
    if(/\.(chip|json)$/i.test(file.name))return build({score:file},opts,label);
    const files={audio:file};
    for(const f of $("folder").files){
      if(/^(vocals|guitar|other|bass|drums)\.wav$/.test(f.name))files[f.name.split(".")[0]]=f;
    }
    if($("folder").files.length&&(!files.vocals||!files.drums||!files.bass||!(files.guitar||files.other)))throw Error("Choisir le dossier Demucs complet.");
    Object.assign(opts,{bpm:$("bpm").value,demucs:$("demucs").checked,segment:$("segment").value,device:$("device").value,fidelity:$("fidelity").checked});
    await build(files,opts,label,null,file);
  }catch(err){statusLine(err.message)}
};
$("cancel").onclick=()=>{aborter?.abort();fetch("/cancel",{method:"POST",headers:{"X-Chip":"1"}})};
$("profile").onchange=()=>{
  const s=session();s.profile=$("profile").value;
  build({score},{profile:s.profile},title,s,ref);
};
$("reference").onclick=()=>{
  if(!ref)return $("refFile").click();
  compare=!compare;refresh();
};
$("refFile").onchange=async()=>{
  try{
    const file=$("refFile").files[0];
    const decoded=await clock.decodeAudioData(await file.arrayBuffer());
    if(Math.abs(decoded.duration-lengthSec)>1)throw Error("Durée de référence incompatible");
    ref=decoded;compare=true;refresh();seek(position());
  }catch(e){statusLine(e.message)}
};
function wav(buffer){
  const n=buffer.length, bytes=new ArrayBuffer(44+n*4), view=new DataView(bytes);
  const write=(offset,s)=>[...s].forEach((ch,i)=>view.setUint8(offset+i,ch.charCodeAt(0)));
  const u32=(i,v)=>view.setUint32(i,v,true),u16=(i,v)=>view.setUint16(i,v,true);
  write(0,"RIFF");u32(4,36+n*4);write(8,"WAVEfmt ");u32(16,16);u16(20,1);u16(22,2);
  u32(24,buffer.sampleRate);u32(28,buffer.sampleRate*4);u16(32,4);u16(34,16);write(36,"data");u32(40,n*4);
  let clip=false;
  for(let ch=0;ch<2;ch++){
    const samples=buffer.getChannelData(ch);
    for(let i=0;i<n;i++){
      const v=Math.round(samples[i]*32768);
      if(v>32767||v< -32768)clip=true;
      view.setInt16(44+4*i+2*ch,Math.max(-32768,Math.min(32767,v)),true);
    }
  }
  statusLine(clip?"Écrêtage au rendu. Diminue le master et réexporte.":"Mix WAV exporté.");
  return new Blob([bytes],{type:"audio/wav"});
}
async function renderMix(){
  const ctx=new OfflineAudioContext(2,buffers[0].length,clock.sampleRate), g=graph(ctx,false);
  apply(g,false);
  buffers.forEach((b,i)=>connect(ctx,g,b,i,0,0,false));
  return wav(await ctx.startRendering());
}
for(const [label,path] of [["Mix WAV",null],["MIDI","song.mid"],["CHIP","score.chip"],...names.map((n,i)=>[labels[i],n+".wav"])]){
  const b=document.createElement("button");b.textContent=label;
  b.onclick=async()=>{
    $("downloads").close();
    const filename=title+"-"+(path||"mix.wav");
    try{download(path?await (await request(key+path)).blob():await renderMix(),filename)}
    catch(e){statusLine(e.message)}
  };
  $("exports").append(b);
}
$("open").onclick=()=>{$("form").reset();$("sound").value=profile||"awe32";$("importer").showModal()};
$("demo").onclick=()=>{$("importer").close();demo()};
$("export").onclick=()=>$("downloads").showModal();
document.querySelectorAll(".close").forEach(el=>el.onclick=()=>el.closest("dialog").close());
$("play").onclick=()=>playing?pause():start();
$("back").onclick=()=>seek(state.loop?state.a:0);
$("a").onclick=()=>change(()=>state.a=Math.min(position(),state.b-.05),true);
$("b").onclick=()=>change(()=>state.b=Math.max(position(),state.a+.05),true);
$("loop").onclick=()=>change(()=>state.loop=!state.loop,true);
$("snapshot").onclick=()=>{
  snapshot=structuredClone(state);refresh();statusLine("Mix mémorisé. Modifie les réglages puis utilise Comparer.");
};
$("swap").onclick=()=>{
  if(!snapshot)return;
  const previous=structuredClone(state);
  state.tracks=snapshot.tracks;state.master=snapshot.master;
  snapshot=previous;compare=false;refresh();
};
$("reset").onclick=()=>change(()=>state=clean(),true);
$("undo").onclick=()=>{
  if(historyStack.length){const p=position();state=historyStack.pop();refresh();seek(p)}
};
slider($("main"),v=>state.master=v);
document.onkeydown=e=>{
  if(document.querySelector("dialog[open]")||e.target.matches("input:not([type=range]),select")||e.ctrlKey||e.altKey||e.metaKey)return;
  const id={" ":"play",a:"a",b:"b",l:"loop"}[e.key.toLowerCase()];
  if(id){e.preventDefault();if(!e.repeat)$(id).click()}
};
for(const id of ["profile","sound"])for(const p of profiles)$(id).add(new Option(p.toUpperCase(),p));
allowed();paint();demo(true).catch(e=>statusLine(e.message));
