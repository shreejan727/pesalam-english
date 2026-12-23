const questions=[
["Past tense","நேத்து போனியா?","Did you ___ yesterday?","go","went","Did ஏற்கனவே கடந்த காலத்தைக் காட்டும். அடுத்து go, eat, see மாதிரி அடிப்படை வினைச்சொல் வரும்.","Did you ___ lunch?","eat","ate"],
["Time","ரெண்டு வருஷமா இங்க வேலை செய்றேன்.","I've worked here ___ two years.","for","since","எவ்வளவு காலம் என்றால் for. எப்போ ஆரம்பிச்சது என்றால் since.","I've lived here ___ 2022.","since","for"],
["Asking politely","எனக்கு உதவி செய்ய முடியுமா?","Could you ___ me?","help","to help","Could you அடுத்து நேரடியாகச் செயலைச் சொல்லலாம். நடுவில் to தேவையில்லை.","Could you ___ that again?","say","to say"],
["Word order","பஸ் எப்போ வரும்னு தெரியுமா?","Do you know when ___?","the bus arrives","does the bus arrive","Do you know என்று ஆரம்பித்தால் உள்ளே சாதாரண வாக்கிய வரிசை வரும். முதலில் the bus, பிறகு arrives.","Can you tell me where ___?","the office is","is the office"],
["Uncountable nouns","ஒரு ஆலோசனை வேணும்.","I need ___.","some advice","an advice","Advice என்பதை ஆங்கிலத்தில் எண்ண முடியாது. ஒரு யோசனைக்கு a piece of advice என்றும் சொல்லலாம்.","She gave me ___.","some information","an information"],
["Everyday verbs","எனக்கு உங்க பேனா கொஞ்ச நேரம் கிடைக்குமா?","Can I ___ your pen?","borrow","lend","வாங்கிப் பயன்படுத்துவது borrow. இரவல் கொடுப்பது lend.","Could you ___ me your charger?","lend","borrow"],
["Subject agreement","அவளுக்கு காபி பிடிக்காது.","She ___ like coffee.","doesn't","don't","He, she, it உடன் doesn't. I, you, we, they உடன் don't.","My parents ___ drink tea.","don't","doesn't"],
["Prepositions","நான் வழியில் இருக்கேன்.","I'm ___ my way.","on","in","கிளம்பி வந்துகிட்டு இருக்கேன் என்றால் on my way. வழியில் தடையாக இருப்பது in the way.","Please move the bag. It's ___ the way.","in","on"]
];
const card=document.querySelector('#card');
function openTool(html){
 card.innerHTML=html;
 if(!modal.open)modal.showModal();
 modal.scrollTop=0;
}
function quiz(ids=questions.map((_,i)=>i),review=false){
 let n=0, missed=[];
 function step(){
  if(n===ids.length){
   openTool(`<small>YOUR RESULT</small><h3>${n-missed.length} / ${n} correct</h3>
   ${missed.length?'<p>Practise these patterns aloud, then try a different sentence.</p>':'<p>Nice work. Try saying each answer without looking.</p>'}
   ${(missed.length?missed:ids).map(i=>{const q=questions[i],k=review?6:2;return '<p><b>'+q[0]+'</b><br>'+q[k].replace('___',q[k+1])+'</p>'}).join('')}
   <button>${missed.length&&!review?'Retry my mistakes':'Start again'} →</button>`);
   card.querySelector('button').onclick=()=>missed.length&&!review?quiz(missed,true):quiz();
   return;
  }
  const id=ids[n],q=questions[id],k=review?6:2;
  openTool(`<small>${review?'RETRY':'ENGLISH CHECK'}　 ${n+1} / ${ids.length}</small>
  <progress max="${ids.length}" value="${n+1}"></progress>
  <p lang="ta">${review?'வேறொரு வாக்கியத்தில் முயற்சி பண்ணுங்க.':q[1]}</p>
  <blockquote>${q[k]}</blockquote><div id="answers"></div><div role="status"></div>`);
  const answers=card.querySelector('#answers');
  for(const choice of Math.random()<.5?[1,2]:[2,1]){
   const b=document.createElement('button');b.textContent=q[k+choice];answers.append(b);
   b.onclick=()=>{
    if(choice!==1)missed.push(id);
    for(const a of answers.children)a.disabled=true;
    b.style.background=choice===1?'#09694d':'#a62d25';
    const out=card.querySelector('[role=status]');
    out.innerHTML=`<p><b>${choice===1?'Correct!':'Try saying this instead'}</b><br>${q[k].replace('___',q[k+1])}</p><p lang="ta">${q[5]}</p><button>${n+1===ids.length?'See results':'Next'} →</button>`;
    out.querySelector('button').onclick=()=>{n++;step()};
    out.scrollIntoView({block:'nearest'});
   };
  }
 }
 step();
}
function intro(){
 openTool(`<small>YOUR INTRODUCTION</small><h3>Tell me about yourself.</h3>
 <p lang="ta">உங்க உண்மையான விவரங்களை ஆங்கிலத்தில் எழுதுங்க. உதாரணத்துக்கு கீழே ஒரு மாதிரி இருக்கு.</p>
 <button id="example">Try an example</button>
 <form id="builder"><label>Experience<select><option>Student / fresher</option><option>Working professional</option></select></label>
 ${['First name','Subject you studied','One thing you did','What changed as a result','Role you want'].map((l,i)=>`<label><span>${l}</span><input required maxlength="160" placeholder="${['Meena','commerce','organised a college book drive','we collected 120 books','sales assistant'][i]}"></label>`).join('')}
 <button>Build my answer →</button></form><div id="result" role="status"></div>`);
 const form=card.querySelector('#builder'),fields=[...form.querySelectorAll('input')],sel=form.querySelector('select');
 sel.onchange=()=>{
  fields[1].previousElementSibling.textContent=sel.selectedIndex?'Current role with a / an':'Subject you studied';
  fields[1].placeholder=sel.selectedIndex?'a store assistant':'commerce';
  fields[1].value='';
 };
 const result=card.querySelector('#result');
 form.oninput=()=>result.replaceChildren();
 card.querySelector('#example').onclick=()=>{fields.forEach(f=>f.value=f.placeholder);form.requestSubmit()};
 form.onsubmit=e=>{
  e.preventDefault();
  let [name,job,act,impact,role]=fields.map(f=>f.value.trim().replace(/[.!?]+$/,'').trim());
  if(![name,job,act,impact,role].every(Boolean)){result.textContent='Please fill in all five details.';return}
  const line=`Hi, I'm ${name}. I ${sel.selectedIndex?'work as':'studied'} ${job}. I ${act.replace(/^I /i,'')}. ${impact.charAt(0).toUpperCase()+impact.slice(1)}. I'm applying for the ${role} position.`;
  result.innerHTML='<blockquote></blockquote><p></p><button>Save my script ↓</button>';
  result.firstChild.textContent=line;
  const count=line.split(/\s+/).length;
  result.children[1].textContent=count+' words · About '+Math.ceil(count/2)+' seconds. '+(count>65?'Cut one detail and try again.':/\d/.test(impact)?'Be ready to explain how you measured the result.':'Can you add a real number or a specific outcome?');
  result.lastChild.onclick=()=>{const a=document.createElement('a');a.download='my-introduction.txt';a.href='data:text/plain;charset=utf-8,'+encodeURIComponent(line);a.click()};
  result.scrollIntoView({block:'nearest'});
 };
}
