const $=s=>document.querySelector(s);
const modal=$('dialog');
const kits=[
 ['spoken','Speak Every Day',49,'Ask for a refund, clear up a mix-up or say no politely. Practise what happens after the first reply.',
 ['Finding a train','Fixing an order','Asking for a lift','At the pharmacy','Returning a call','Borrowing things','Exchanging a shirt','Setting boundaries','Making a reservation','Tracking a parcel']],
 ['interview','Interview Ready',99,'Build answers from your own experience. Practise the follow-up questions that can catch you off guard.',
 ['Self-introduction','Why this company?','Owning a mistake','Handling disagreement','Competing deadlines','Improving a skill','Difficult customers','Learning a tool','Why hire you?','Salary conversations']]
];
function cover(i){
 return `<div class="art ${i?'violet':''}" aria-hidden="true"><div class="book"><small>PESALAM / 0${i+1}</small><strong>${kits[i][1]}</strong><i>${i?'Q&A':'Aa'}</i><small>30 PRACTICE ROUNDS</small></div></div>`;
}
function shop(){
 return `<h2 id="kits">Practice kits</h2><section class="grid">${kits.map(([key,title,price,copy],i)=>`<a class="tile product" href="${key}.html">${cover(i)}<span class="tag">PDF + practice lab</span><h3>${title}</h3><p>${copy}</p><div class="row"><b class="price">₹${price}</b><b>See inside →</b></div></a>`).join('')}</section>`;
}
function guide(i){
 const file=i?'Interview-Ready':'Speak-Every-Day';
 return `<details class="guide"><summary>How to open the ZIP and use the HTML lab</summary>
 <p lang="ta">ZIP கோப்பை முதலில் பிரித்தெடுங்கள். பிறகு அதிலுள்ள HTML கோப்பை உலாவியில் திறக்கவும்.</p>
 <ol>
 <li><b>Download</b> the kit from your Topmate purchase. Save <strong>${file}-Kit.zip</strong> in Files or Downloads.</li>
 <li><b>Extract the ZIP.</b> On Android, open Files, select the ZIP and tap Extract. On iPhone, tap the ZIP in Files. On Windows, right-click and select Extract All. On Mac, double-click it.</li>
 <li><b>Open the extracted folder.</b> Read the day’s prompt in ${file}.pdf. Then open <strong>${file}.html</strong> in a browser. No coding or sign-in needed.</li>
 <li><b>Choose a session</b> in the dropdown. Tap <strong>Start ${i?60:25}s rehearsal</strong>. Speak aloud, then type what you said in First attempt. The timer does not record you.</li>
 <li>Open <b>Compare with a model</b>, then <b>${i?'Interviewer follow-up':'Change the situation'}</b>. Try the question before revealing the sample. Write your Second take, tick the self-check boxes and select Next session.</li>
 <li><b>Tap Export notes</b> before closing or refreshing. Save the text file in Downloads. Reopening the lab starts a fresh session.</li>
 </ol><p><b>Buttons not working?</b> A file preview may block scripts. Try Open with → Chrome or Edge if available. If your phone only shows a preview, open the extracted HTML on a computer. The PDF works separately.</p></details>`;
}
function reviews(key){
 const approved=testimonials.filter(t=>!key||t.kit===key);
 const escape=s=>{const node=document.createElement('span');node.textContent=s;return node.innerHTML};
 const examples=[
  ['spoken','At the shop','I want another.','Do you have this shirt in the next size up?','Name the item and say what you want to change.'],
  ['interview','At an interview','I am a hard worker.','I reconciled receipts for five stalls at our college festival.','Use a real example from your own experience.']
 ];
 const samples=examples.filter(e=>!key||e[0]===key).map(([,where,before,after,why])=>
  `<div><small>${where}</small><p>First try · “${before}”</p><blockquote>“${after}”</blockquote><p>${why}</p></div>`).join('');
 return `<section class="reviews">${approved.length?'<h2>Learner testimonials</h2>':`
 <h2>Practice examples</h2><div class="${key?'':'grid'}">${samples}</div>`}
 ${approved.map(t=>`<blockquote>“${escape(t.quote)}”<p class="muted">${escape(t.displayName)} · ${t.kit==='spoken'?'Speak Every Day':'Interview Ready'}</p></blockquote>`).join('')}
 <p>Tried a session? Tell us which line you used in real life and what you found difficult. We only publish feedback with your permission.</p>
 <a href="https://www.instagram.com/pesalam.english/">Share your experience on Instagram →</a></section>`;
}
function faq(i){
 return `<h2>Frequently asked questions</h2>
 <details><summary>Which kit should I choose?</summary><p>Choose Speak Every Day for everyday conversations. Choose Interview Ready to practise answering recruiters. Each kit includes Tamil guidance, English examples, a 32-page PDF and 10 browser sessions.</p></details>
 <details><summary>Can I try a lesson first?</summary><p>Yes. Open either kit and choose Try day 1 or read its three sample pages. No payment is needed for the preview.</p></details>
 <details><summary>Where do I pay and download?</summary><p>Choose Continue to Topmate on the kit page. Check the kit name and total on thewealthaura’s Topmate listing before paying. Use the download link supplied with your purchase. Each kit is a separate one-time purchase.</p></details>
 ${i===undefined?'<details><summary>How do I open my practice lab?</summary><p>Choose your kit for the matching file names and timer.</p>'+kits.map((k,j)=>'<b>'+k[1]+'</b>'+guide(j)).join('')+'</details>':guide(i)}
 <details><summary>Are my answers graded or saved?</summary><p>The lab is self-guided. Use the checklist and sample replies to review your work. Your answers stay in the current tab. Export notes before you leave.</p></details>
 <details><summary>Paid but can’t find the download?</summary><p>Check your Topmate purchase and confirmation email, including spam. If the link is missing, contact Topmate support with the order reference. Never share a password, PIN or OTP.</p></details>`;
}

function home(){
 return `<header class="hero"><div><small>Spoken English for Tamil speakers</small><h1>Find the words.<br><em>Say it out loud.</em></h1><p lang="ta">தமிழில் யோசிச்சதை ஆங்கிலத்தில் சொல்லிப் பழகலாம்.</p><div class="actions"><a class="btn" href="#free">Try for free ↓</a><a href="#kits">Explore kits</a></div></div><figure><img src="cafe.webp" alt="Two friends talking over coffee"><b>How do I say this?</b></figure></header>
 <h2 id="free">What do you need today?</h2><section class="grid">
 <a class="tile mint" href="messages.html"><small>01　 /　 FREE MESSAGE WRITER</small><h3>“Leave epdi kekkuradhu?”</h3><p>Choose a situation in Tamil. Get a polite English message for work, college or an interview. Edit and copy it.</p><strong>Write a message →</strong></a>
 <a class="tile gold" href="practice.html"><small>02　 /　 FREE SPEAKING STUDIO</small><h3>“Pesumbodhu stuck aagudhu.”</h3><p>Hear a line, record your own reply and compare two attempts. Choose from 14 everyday and interview scenes.</p><strong>Try speaking →</strong></a></section>
 ${shop()}<h2>Bonus practice</h2><div class="actions"><button class="light" onclick="quiz()">Find my mistakes</button><button class="light" onclick="intro()">Build my introduction</button></div><div class="narrow">${reviews()}${faq()}</div>`;
}
function product(i){
 const [key,title,price,copy,units]=kits[i];
 const url=checkout[key];
 const valid=/^https:\/\/(?:www\.)?topmate\.io\/[\w-]+\/[\w-]+\/?$/.test(url);
 return `<a class="back" href="index.html#kits">← All kits</a><section class="detail">${cover(i)}
 <div><small>10 DAYS　 /　 ENGLISH + TAMIL</small><h1>${title}</h1><p>${copy}</p><b>₹${price} · One-time purchase</b><p>32-page workbook + 10 timed browser sessions</p><div class="actions"><a class="btn" href="${key}-sample.pdf">Read 3 sample pages</a><button class="light" onclick="trial(${i})">Try day 1</button>${valid?`<a href="${url}">Buy on Topmate →</a>`:""}</div></div></section>
 <div class="narrow"><h2>Inside a session</h2><aside>${i?'“I am a hard worker.” What can you say that an interviewer can verify?':'“I want another.” How can you tell a shop assistant exactly what you need?'}</aside>
 <blockquote>${i?'I studied accounting. During our college festival I reconciled receipts for five stalls. I want to use that attention to detail in billing.':'Do you have this shirt in the next size up?'}</blockquote>
 <p lang="ta">${i?'உங்களுடைய அனுபவத்திலிருந்து ஒரு குறிப்பிட்ட சம்பவத்தைச் சொல்லிப் பழகுங்கள்.':'எந்தப் பொருள், என்ன மாற்றம் என்று தெளிவாகச் சொல்லிப் பழகுங்கள்.'}</p>
 <h2>What you’ll practise</h2>
 <ol><li><b>Speak.</b> Give your answer before reading the example.</li><li><b>Repair.</b> Compare a weak answer with a stronger one and respond to a follow-up.</li><li><b>Try again.</b> Translate a Tamil cue, tackle a new case and check your response against three criteria.</li></ol>
 <details open><summary>All 10 topics</summary><ol>${units.map(x=>'<li>'+x+'</li>').join('')}</ol></details>
 <div class="checkout"><h3>${title} · ₹${price}</h3><p>Workbook and practice lab in one ZIP.</p>${valid?`<a class="btn" href="${url}">Continue to Topmate →</a><p class="muted">Check the final price and delivery details on Topmate before paying.</p>`:'<b>Coming soon on Topmate</b><p>Checkout is closed. Try the first session free.</p><button onclick="trial('+i+')">Start free session</button>'}</div>${faq(i)}${reviews(key)}</div>`;
}
function trial(i){
 openTool('<iframe sandbox="allow-scripts allow-downloads" title="First practice session" style="width:100%;height:70vh;border:0"></iframe>');
 $('#card iframe').srcdoc=demos[i];
}
const page=document.body.dataset.page;
$('main').innerHTML=page==='index'?home():page==='messages'?writer():page==='practice'?studio():product(Number(page==='interview'));
if(page==='messages')initWriter();
if(page==='practice')initStudio();
if(location.hash)document.getElementById(location.hash.slice(1))?.scrollIntoView();
