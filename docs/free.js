const messages=[
 ['Leave • விடுப்பு','Date|Reason','tomorrow|a medical appointment','Could I take leave on @0 for @1?','I’d like to request leave on @0 for @1. Please let me know if you need any further details.','Could I …? என்பது அனுமதி கேட்க உதவும்.'],
 ['Running late • தாமதம்','Arrival time|Reason','10.30 am|heavy traffic','Sorry, I’m running late because of @1. I’ll be there by @0.','I apologise for the delay due to @1. I expect to arrive by @0. Thank you for understanding.','By என்றால் அந்த நேரத்துக்குள்.'],
 ['Interview change • நேரம் மாற்ற','Original slot|New slot','Monday at 10 am|Tuesday at 2 pm','Could we move my interview from @0 to @1?','Thank you for the invitation. Would it be possible to reschedule my interview from @0 to @1? I’m happy to discuss other times.','From பழைய நேரம், to புதிய நேரம்.'],
 ['Application update • வேலை நிலவரம்','Job title|Application date','support associate|5 June','Is there an update on my application for the @0 role? I applied on @1.','I applied for the @0 position on @1. Could you please share an update on the next steps? Thank you for your time.','Follow up செய்ய விண்ணப்பித்த தேதியைக் குறிப்பிடுங்கள்.'],
 ['Payment reminder • பணம் கேட்க','Amount in rupees|Due date','2500|10 June','Just checking on the ₹@0 payment due on @1. When can I expect it?','I’m following up on the payment of ₹@0 due on @1. Could you please confirm when it will be processed?','Following up என்பது மரியாதையாக நினைவூட்ட உதவும்.'],
 ['College extension • கூடுதல் அவகாசம்','Assignment|New deadline','lab report|Friday','Could I submit my @0 by @1 instead?','Would it be possible to extend the deadline for my @0 until @1? I appreciate your consideration.','Until என்றால் அந்த நேரம் வரை.'],
 ['Work from home • வீட்டிலிருந்து வேலை','Date|Contact method','Friday|Teams','Could I work from home on @0? I’ll be available on @1.','I’d like to request permission to work from home on @0. You can reach me on @1 during work hours.','எப்படித் தொடர்பு கொள்ளலாம் என்பதையும் சொல்லுங்கள்.'],
 ['Class notes • பாடக் குறிப்புகள்','Subject|Class date','maths|Monday','Could you send me the @0 notes from @1?','I missed the @0 class on @1. Could you please share your notes when you have time?','When you have time என்றால் அவசரமில்லை.'],
 ['Callback • திரும்ப அழைக்க','Time|Topic','5 pm|the project','Can I call you back at @0 about @1?','I’m sorry I missed your call. Would @0 be a convenient time to discuss @1?','Discuss அடுத்து about தேவையில்லை.'],
 ['Refund • பணம் திரும்ப','Order number|Issue','B142|the item arrived damaged','Could I get a refund for order @0? The problem is that @1.','I’m requesting a refund for order @0 because @1. Could you confirm the process and expected timeline?','என்ன பிரச்சினை என்பதை because பிறகு சொல்லுங்கள்.'],
 ['Project update • வேலை நிலை','Finished task|Next task','the outline|the slides','I’ve finished @0. I’m working on @1 now.','I’ve completed @0 and am now working on @1. Please let me know if the priorities have changed.','முடிந்த வேலைக்கு completed, நடக்கும் வேலைக்கு working on.'],
 ['Ask for clarification • சந்தேகம்','Option one|Option two','the monthly report|the weekly summary','Did you mean @0 or @1?','Just to confirm, would you like me to send @0 or @1?','இரண்டு வாய்ப்புகளை or மூலம் தெளிவாகக் கேளுங்கள்.']
];
function frame(name,text,content){
 return `<div class="narrow"><a class="back" href="index.html#free">← Free tools</a><br><small>FREE　 /　 NO SIGN-UP</small><h1>${name}</h1><p>${text}</p><section class="panel">${content}</section>`;
}
function writer(){
 return frame('English message writer','Choose a situation, replace the example details and edit your message before sending.',`
 <label>Situation<select id="scenario">${messages.map((r,i)=>`<option value="${i}">${r[0]}</option>`).join('')}</select></label>
 <label>Tone<select id="tone"><option>Short & friendly</option><option>Formal</option></select></label>
 <label>Recipient name (optional)<input id="recipient" placeholder="Priya" maxlength="50"></label>
 <div id="fields"></div><aside id="hint" lang="ta"></aside>
 <label>Editable draft<textarea rows="6" id="draft"></textarea></label>
 <div class="actions"><button id="copy">Copy message</button><button class="light" id="share">Share…</button></div><p role="status" id="status"></p>
 <p class="muted">Changing the fields rebuilds the draft. Your details stay in this tab unless you share them.</p>`) + '<p><a href="everyday.pdf" download>Free 7-day workbook ↓</a></p><p><a href="spoken.html">Practise these conversations aloud →</a></p></div>';
}
function initWriter(){
 const show=()=>{
  const row=messages[$('#scenario').value];
  $('#fields').innerHTML=row[1].split('|').map((x,i)=>`<label>${x}<input maxlength="90" placeholder="${row[2].split('|')[i]}"></label>`).join('');
  $('#hint').textContent=row[5];
  update();
 };
 function update(){
  const row=messages[$('#scenario').value],formal=$('#tone').selectedIndex;
  const name=$('#recipient').value.trim();
  const values=[...document.querySelectorAll('#fields input')].map(f=>f.value.trim()||f.placeholder);
  const body=row[3+formal].replace(/@(\d)/g,(_,n)=>values[n]).replace(/\bon (today|tomorrow|yesterday)\b/gi,'$1');
  $('#draft').value=(formal?'Hello':'Hi')+(name?' '+name:'')+',\n'+body;
  $('#status').textContent=[...document.querySelectorAll('#fields input')].some(f=>!f.value.trim())?'Example details in use. Replace them before sharing.':'';
 }
 $('#scenario').onchange=show;
 $('#tone').onchange=update;
 $('#recipient').oninput=$('#fields').oninput=update;
 $('#copy').onclick=async()=>{
  try{await navigator.clipboard.writeText($('#draft').value);$('#status').textContent='Copied.'}
  catch{$('#draft').select();$('#status').textContent='Select Copy from your device menu.'}
 };
 $('#share').onclick=async()=>{
  try{await navigator.share({text:$('#draft').value})}
  catch(e){if(e.name!=='AbortError')$('#copy').click()}
 };
 if(!navigator.share)$('#share').hidden=true;
 show();
}
const scenes=packs.flatMap(p=>p.lessons);
function studio(){
 return frame('Speaking studio','Listen to a model, then try the same idea in your own words.',`
 <label>Choose a scene<select id="scene">${scenes.map(([title],i)=>`<option value="${i}">${i+1}. ${title}</option>`).join('')}</select></label>
 <div id="exchange"></div>
 <div class="actions"><button id="listen">Listen</button><button class="light" id="slow">Slow replay</button></div>
 <p role="status" id="voice"></p>
 <h3>Try two takes</h3><p>Say the model line once. Then answer the new prompt without reading the sample.</p>
 <aside id="challenge"></aside><button id="record">Record take 1</button><p role="status" id="mic"></p>
 <div id="clips"></div><details><summary>Compare with a sample reply</summary><p id="sample"></p></details>
 <p class="muted">Listen for clear words and pauses. This is self-review. Recordings stay in this tab and clear when you switch scenes. Audio features depend on your device. Microphone access needs a secure browser.</p>
 <button id="next">Next scene →</button>`)+'<p><a href="interview.pdf" download>Free interview workbook ↓</a></p><p><a href="interview.html">Explore interview practice →</a></p></div>';
}
function initStudio(){
 const scene=$('#scene'),btn=$('#record');
 let recorder,urls=[],timer,version=0;
 const supported=navigator.mediaDevices?.getUserMedia && window.MediaRecorder;
 function stop(){if(recorder?.state==='recording')recorder.stop();clearTimeout(timer)}
 function clean(){
  version++;stop();window.speechSynthesis?.cancel();urls.forEach(url=>URL.revokeObjectURL(url));urls=[];
 }
 function render(){
  clean();
  const [,q,a,ta,task,answer]=scenes[scene.selectedIndex];
  $('#exchange').innerHTML=`<b>${q}</b><blockquote>${a}</blockquote><p lang="ta">${ta}</p>`;
  $('#challenge').textContent=task;$('#sample').textContent=answer;
  $('details').open=false;
  $('#clips').replaceChildren();btn.textContent='Record take 1';btn.disabled=!supported;
  $('#mic').textContent=supported?'Up to 30 seconds each.':'Use your phone’s voice recorder for both takes.';
  $('#voice').textContent='';
  function play(rate){
   if(!window.speechSynthesis){$('#voice').textContent='Read the model aloud. Playback is unavailable here.';return}
   speechSynthesis.cancel();
   const u=new SpeechSynthesisUtterance(q+' '+a);u.lang='en-IN';u.rate=rate;
   const current=version;u.onerror=()=>{if(current===version)$('#voice').textContent='Your device could not play this line. Try reading it aloud.'};
   speechSynthesis.speak(u);
  }
  $('#listen').onclick=()=>play(1);$('#slow').onclick=()=>play(.72);
 }
 btn.onclick=async()=>{
  if(recorder?.state==='recording'){stop();return}
  if(urls.length===2){render();return}
  window.speechSynthesis?.cancel();
  const current=version;let stream;
  btn.disabled=true;
  try{
   stream=await navigator.mediaDevices.getUserMedia({audio:true});
   if(version!==current){stream.getTracks().forEach(t=>t.stop());return}
   const chunks=[],r=recorder=new MediaRecorder(stream);
   r.ondataavailable=e=>chunks.push(e.data);
   r.onstop=()=>{
    stream.getTracks().forEach(t=>t.stop());
    if(current!==version)return;
    clearTimeout(timer);
    const url=URL.createObjectURL(new Blob(chunks,{type:r.mimeType}));urls.push(url);
    const audio=document.createElement('audio');audio.controls=true;audio.src=url;
    $('#clips').append('Take '+urls.length,audio);
    btn.textContent=urls.length===1?'Record take 2':'Clear & retry';
    $('#mic').textContent=urls.length===1?'Try the new prompt now.':'Play both takes back. Which sounded clearer?';
   };
   r.start();btn.textContent='Stop recording';$('#mic').textContent='Recording…';timer=setTimeout(stop,30000);
  }catch{stream?.getTracks().forEach(t=>t.stop());$('#mic').textContent='Mic unavailable. Use your phone’s recorder or practise aloud.'}
  finally{btn.disabled=false}
 };
 scene.onchange=render;$('#next').onclick=()=>{scene.selectedIndex=(scene.selectedIndex+1)%scenes.length;render();scene.focus()};
 window.addEventListener('pagehide',clean);render();
}
