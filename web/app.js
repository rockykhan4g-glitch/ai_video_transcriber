const input=document.getElementById('videoInput'), drop=document.getElementById('dropzone');
const btn=document.getElementById('transcribeBtn'), info=document.getElementById('fileInfo');
const progress=document.getElementById('progress'), errorBox=document.getElementById('error');
const result=document.getElementById('result');
let selected=null, latest=null, deferredPrompt=null;
const fmt=s=>{s=Math.max(0,Math.floor(s||0));return `${String(Math.floor(s/60)).padStart(2,'0')}:${String(s%60).padStart(2,'0')}`};
function choose(file){selected=file;errorBox.classList.add('hidden');if(!file){btn.disabled=true;info.classList.add('hidden');return}
 info.textContent=`${file.name} · ${(file.size/1024/1024).toFixed(1)} MB`;info.classList.remove('hidden');btn.disabled=false;}
input.addEventListener('change',()=>choose(input.files[0]));
['dragenter','dragover'].forEach(e=>drop.addEventListener(e,x=>{x.preventDefault();drop.classList.add('drag')}));
['dragleave','drop'].forEach(e=>drop.addEventListener(e,x=>{x.preventDefault();drop.classList.remove('drag')}));
drop.addEventListener('drop',e=>{const f=e.dataTransfer.files[0];if(f)choose(f)});
btn.addEventListener('click',async()=>{
 if(!selected)return;
 errorBox.classList.add('hidden');result.classList.add('hidden');progress.classList.remove('hidden');btn.disabled=true;
 const fd=new FormData();fd.append('video',selected);fd.append('mode',document.getElementById('mode').value);
 try{
  const res=await fetch('/api/transcribe',{method:'POST',body:fd});
  const data=await res.json();if(!res.ok)throw new Error(data.error||'Transcription failed');
  latest=data;render(data);result.classList.remove('hidden');result.scrollIntoView({behavior:'smooth',block:'start'});
 }catch(e){errorBox.textContent=e.message;errorBox.classList.remove('hidden')}
 finally{progress.classList.add('hidden');btn.disabled=false}
});
function render(d){
 document.getElementById('language').textContent=d.language||'Auto-detect';
 document.getElementById('duration').textContent=fmt(d.duration);
 const speakers=[...new Set((d.segments||[]).map(s=>s.speaker))];
 document.getElementById('speakerCount').textContent=d.speaker_detection?(speakers.length||'—'):'Off';
 const box=document.getElementById('transcript');box.innerHTML='';
 if(d.segments?.length){d.segments.forEach(s=>{const row=document.createElement('div');row.className='segment';
 const time=document.createElement('span');time.className='time';time.textContent=`${fmt(s.start)} – ${fmt(s.end)}`;
 const sp=document.createElement('span');sp.className='speaker';sp.textContent=s.speaker||'Speaker';
 const txt=document.createElement('span');txt.textContent=s.text||'';row.append(time,sp,txt);box.append(row)})}
 else{box.textContent=d.text||'No speech detected.'}
 document.getElementById('notice').textContent=d.note||'';
}
function download(name,content,type){const a=document.createElement('a');const u=URL.createObjectURL(new Blob([content],{type}));a.href=u;a.download=name;a.click();URL.revokeObjectURL(u)}
document.getElementById('copyBtn').onclick=async()=>{if(latest){await navigator.clipboard.writeText(latest.text||'');document.getElementById('copyBtn').textContent='Copied ✓';setTimeout(()=>document.getElementById('copyBtn').textContent='Copy text',1500)}};
document.getElementById('txtBtn').onclick=()=>latest&&download('transcript.txt',latest.text||'','text/plain;charset=utf-8');
function srtTime(t){const ms=Math.round((t||0)*1000),h=Math.floor(ms/3600000),m=Math.floor(ms%3600000/60000),s=Math.floor(ms%60000/1000),z=ms%1000;return `${String(h).padStart(2,'0')}:${String(m).padStart(2,'0')}:${String(s).padStart(2,'0')},${String(z).padStart(3,'0')}`}
document.getElementById('srtBtn').onclick=()=>{
 if(!latest)return;let seg=latest.segments||[];
 if(!seg.length)seg=[{start:0,end:latest.duration||1,text:latest.text||''}];
 const srt=seg.map((s,i)=>`${i+1}\n${srtTime(s.start)} --> ${srtTime(s.end)}\n${s.speaker?`[${s.speaker}] `:''}${s.text}\n`).join('\n');
 download('transcript.srt',srt,'application/x-subrip;charset=utf-8')
};
window.addEventListener('beforeinstallprompt',e=>{e.preventDefault();deferredPrompt=e;document.getElementById('installBtn').classList.remove('hidden')});
document.getElementById('installBtn').onclick=async()=>{if(deferredPrompt){deferredPrompt.prompt();deferredPrompt=null}};
if('serviceWorker'in navigator)window.addEventListener('load',()=>navigator.serviceWorker.register('/sw.js').catch(()=>{}));
