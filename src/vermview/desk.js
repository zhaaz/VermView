const $=id=>document.getElementById(id), modal=$('modal'), grid=$('grid')
const token=location.hash.slice(1)||sessionStorage.desk
sessionStorage.desk=token
history.replaceState(null,'','/')
const esc=x=>String(x??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const iso=d=>d.toISOString().slice(0,10), add=(d,n)=>iso(new Date(Date.parse(d)+n*86400000)), diff=(x,y)=>(Date.parse(x)-Date.parse(y))/86400000
const today=new Date().toLocaleDateString('sv-SE'), de=(d,o)=>new Date(d+'T12:00').toLocaleDateString('de-DE',o)
const eur=n=>Number(n).toLocaleString('de-DE',{style:'currency',currency:'EUR'})
const statusText={booked:'Gebucht',reserved:'Reserviert',offer:'Anfrage',completed:'Abgeschlossen',cancelled:'Storniert'}
let state,start=today,timer,pdfUrl
function note(t){$('msg').textContent=t;clearTimeout(timer);timer=setTimeout(()=>$('msg').textContent='',5000)}
async function api(url,data={}){
 const r=await fetch('/'+url,{method:'POST',headers:{'X-Desk':token,'Content-Type':'application/json'},body:JSON.stringify(data)})
 if(r.status===403)throw Error('Bitte VermView erneut über das Startprogramm öffnen.')
 if(r.headers.get('content-type')==='application/pdf')return r.blob()
 const result=await r.json()
 if(!r.ok)throw Error(result.error)
 return result
}
function report(err){if(modal.open)$('error').textContent=err.message;else note(err.message)}
window.onunhandledrejection=e=>report(e.reason)
function show(title,html){
 $('error').textContent='';$('title').textContent=title;$('body').innerHTML=html
 if(!modal.open)modal.showModal()
 modal.scrollTop=0
}
$('close').onclick=()=>modal.close()
modal.onclose=()=>{if(pdfUrl)URL.revokeObjectURL(pdfUrl)}
function list(title,rows){
 show(title,rows.map(b=>'<button class="item" data-id="'+b.id+'">'+esc(b.name)+' · '+esc(state.rooms.find(a=>a.id===b.room)?.code)+'<small>'+de(b.start)+' – '+de(b.end)+' · '+esc(b.bill?.number||statusText[b.status])+' · '+eur(b.bill?.total??b.price)+(b.bill?.cancelled?' · Storno':'')+'</small></button>').join('')||'<p>Keine Einträge.</p>')
 $('body').querySelectorAll('button').forEach(el=>el.onclick=()=>edit(find(el.dataset.id)))
}
const find=id=>state.bookings.find(b=>b.id==id)
function draw(){
 const all=state.bookings.filter(b=>b.status!=='cancelled')
 const arrivals=all.filter(b=>b.start===today), departures=all.filter(b=>b.end===today)
 const occupied=all.filter(b=>b.start<=today&&b.end>today)
 const busy=new Set([...occupied,...state.blocks.filter(b=>b.start<=today&&b.end>=today)].map(b=>b.room))
 const free=state.rooms.filter(a=>!busy.has(a.id))
 const stats=[['Heute frei',free,'#78e1be'],['Heute belegt',occupied,'#96baff'],['Anreisen',arrivals,'#ecc078'],['Abreisen',departures,'#b9a2ff']]
 $('stats').innerHTML=stats.map(([label,rows,color])=>'<button style="--accent:'+color+'"><strong>'+rows.length+'</strong>'+label+'</button>').join('')
 ;[...$('stats').children].forEach((el,i)=>el.onclick=()=>{
  if(i)return list(stats[i][0],stats[i][1])
  show('Heute frei',free.map(a=>'<button class="item" data-room="'+a.id+'">'+esc(a.code+' · '+a.name)+'</button>').join('')||'<p>Heute ist alles belegt.</p>')
  $('body').querySelectorAll('button').forEach(e=>e.onclick=()=>edit(null,e.dataset.room,today))
 })
 $('date').textContent=de(today,{dateStyle:'full'})+'  ·  '+state.rooms.length+' Apartments'
 $('jump').value=start
 const dates=Array.from({length:31},(_,i)=>add(start,i))
 $('month').textContent=de(start,{month:'long',year:'numeric'})
 const cls=d=>'cell '+(d===today?'today':([0,6].includes(new Date(d).getUTCDay())?'week':''))
 let html='<div class="line head"><div class="room">Apartment<small>Kapazität</small></div>'+dates.map(d=>'<div class="'+cls(d)+'"><small>'+de(d,{weekday:'short'})+'</small><br>'+(d.endsWith('-01')?d.slice(-2)+'.'+d.slice(5,7):Number(d.slice(-2)))+'</div>').join('')+'</div>'
 const query=$('search').value.toLowerCase().trim()
 const left=matchMedia('(max-width:850px)').matches?132:184
 let count=0
 for(const a of state.rooms){
  const bookings=all.filter(b=>b.room===a.id)
  if(![a.code,a.name,...bookings.map(b=>b.name)].join(' ').toLowerCase().includes(query))continue
  count++
  html+='<div class="line"><div class="room" title="'+esc(a.name)+'"><b>'+esc(a.code)+'</b><small>'+esc(a.name)+' · '+a.max+' Pers.</small></div>'
  html+=dates.map(d=>'<button class="'+cls(d)+'" data-room="'+a.id+'" data-date="'+d+'" aria-label="'+esc(a.code)+' '+de(d)+'"></button>').join('')
  for(const b of [...state.blocks.filter(b=>b.room===a.id),...bookings]){
   const block=!b.id, x=Math.max(0,diff(b.start,start)+(block?0:.5)), y=Math.min(31,diff(b.end,start)+(block?1:.5))
   if(y<=x)continue
   const label=block?b.label:b.name
   html+='<button class="bar '+(block?'block':b.status)+'" style="left:'+(left+x*74+2)+'px;width:'+((y-x)*74-4)+'px" '+(block?'disabled':'draggable="true" data-id="'+b.id+'"')+' title="'+esc(label)+' · '+de(b.start)+' – '+de(b.end)+'">'+esc(label)+'</button>'
  }
  html+='</div>'
 }
 grid.innerHTML=html+(count?'':'<p class="empty">'+(state.rooms.length?'Keine Treffer.':'Bitte Apartments in der Desktopversion anlegen.')+'</p>')
}
async function load(){state=await api('state');state.rooms.sort((a,b)=>a.code.localeCompare(b.code,'de',{numeric:true}));draw()}
function go(d){start=d;grid.scrollLeft=0;draw()}
grid.onscroll=()=>{const d=add(start,Math.floor(grid.scrollLeft/74));$("month").textContent=de(d,{month:"long",year:"numeric"})}
grid.onclick=e=>{const b=e.target.dataset;if(b.id)edit(find(b.id));else if(b.room)edit(null,b.room,b.date)}
$('prev').onclick=()=>go(add(start,-7));$('next').onclick=()=>go(add(start,7));$('today').onclick=()=>go(today)
$('jump').onchange=e=>{if(e.target.value)go(e.target.value)}
$('search').oninput=draw;$('reload').onclick=load;$('new').onclick=()=>edit(null,'',start)
$('bills').onclick=()=>list('Rechnungen',state.bookings.filter(b=>b.bill))
window.onresize=()=>{if(state)draw()}
const opt=(v,label,sel)=>'<option value="'+esc(v)+'" '+(v==sel?'selected':'')+'>'+esc(label)+'</option>'
const field=(name,title,value='',type='text',extra='')=>'<label>'+title+'<input name="'+name+'" type="'+type+'" value="'+esc(value)+'" '+extra+'></label>'
const select=(name,title,options)=>'<label>'+title+'<select required name="'+name+'">'+options+'</select></label>'
function clientForm(draft){
 show('Neuer Kunde','<form>'+[['first_name','Vorname'],['last_name','Nachname'],['company_name','Firma'],['email','E-Mail'],['street','Straße'],['house_number','Hausnummer'],['postal_code','PLZ'],['city','Ort'],['country','Land','Deutschland']].map(args=>field(...args)).join('')+'<button class="primary">Kunden anlegen</button></form>')
 const f=$('body').querySelector('form')
 f.onsubmit=async e=>{e.preventDefault();const c=await api('client',Object.fromEntries(new FormData(f)));state.clients.push(c);draft.customer=c.id;edit(draft)}
}
function edit(b,room,day){
 b=b||{start:day,end:add(day,1),room,status:'booked',count:1,price:''}
 const id=b.id,choices=b.choices||['booked','reserved','offer'],locked=!!b.bill
 show(id?'Buchung '+b.number:'Neue Buchung','<form>'+
 select('room','Apartment',opt('','Bitte auswählen',b.room)+state.rooms.map(a=>opt(a.id,a.code+' · '+a.name,b.room)).join(''))+
 select('status','Status',choices.map(s=>opt(s,statusText[s],b.status)).join(''))+
 select('customer','Rechnung an',opt('','Kunde wählen',b.customer)+state.clients.map(c=>opt(c.id,c.name+' · '+c.number,b.customer)).join(''))+
 '<button type="button" id="client">＋ Neuer Kunde</button>'+
 field('guest','Gast (falls abweichend)',b.guest)+field('count','Personen',b.count,'number','min="1" required')+
 field('start','Anreise',b.start,'date','required')+field('end','Abreise',b.end,'date','required')+
 select('mode','Preisart',opt('flat','Pauschalpreis',b.mode)+opt('night','Pro Nacht',b.mode))+
 field('price','Brutto in €',b.price,'number','required min="0" step="0.01"')+
 '<div class="sum wide" id="sum"></div>'+select('source','Herkunft',opt('direct','Direkt',b.source)+opt('booking_com','Booking.com',b.source))+field('notes','Interne Notiz',b.notes)+
 '<div class="row wide">'+(locked?'<button type="button" id="pdf">PDF · '+esc(b.bill.number)+'</button>'+(b.bill.cancelled?'Storniert':''):'<button class="primary">Speichern</button><button id="invoice" type="submit">Rechnung erstellen</button>')+'</div></form>')
 const f=$('body').querySelector('form'),el=f.elements,values=()=>Object.fromEntries(new FormData(f))
 const nights=()=>diff(el.end.value,el.start.value)
 function calc(){
  let n=nights(),gross=Number(el.price.value)*(el.mode.value==='night'?n:1)
  $('sum').textContent=n>0?n+(n===1?' Nacht':' Nächte')+' · '+eur(gross)+' gesamt':'Abreise nach Anreise wählen'
  if(!locked){
   $('invoice').hidden=el.status.value==='cancelled'
   $('invoice').textContent=id&&['booked','completed'].includes(el.status.value)&&JSON.stringify(values())===initial?'Rechnung erstellen':'Speichern & Rechnung vorbereiten'
  }
 }
 const initial=b.moved?null:JSON.stringify(values())
 el.mode.onchange=()=>{if(el.price.value&&nights()>0)el.price.value=(Number(el.price.value)*(el.mode.value==='night'?1/nights():nights())).toFixed(2);calc()}
 el.start.onchange=()=>{if(el.start.value&&nights()<1)el.end.value=add(el.start.value,1);calc()}
 f.oninput=calc;calc()
 if(locked){
  f.querySelectorAll('input,select,#client').forEach(e=>e.disabled=true)
  $('pdf').onclick=()=>pdf(b)
  return
 }
 $('client').onclick=()=>clientForm({...b,...values()})
 f.onsubmit=async e=>{
  e.preventDefault()
  const bill=e.submitter?.id==='invoice',data=values()
  if(data.status==='cancelled'&&b.status!=='cancelled'&&!confirm('Buchung wirklich stornieren?'))return
  if(bill&&['offer','reserved'].includes(data.status)){if(!confirm('Als verbindliche Buchung speichern und Rechnung vorbereiten?'))return;data.status='booked'}
  if(bill&&id&&JSON.stringify(data)===initial)return invoice(find(id))
  const buttons=f.querySelectorAll('button');buttons.forEach(x=>x.disabled=true)
  try{
   const result=await api('save',{...data,id,stamp:b.stamp})
   start=data.start;grid.scrollLeft=0;$('search').value='';await load()
   if(bill)invoice(find(result.id));else{modal.close();note('Buchung gespeichert')}
  }finally{buttons.forEach(x=>x.disabled=false)}
 }
}
function invoice(b){
 show('Rechnung vorbereiten','<p>'+esc(b.name)+' · '+de(b.start)+' – '+de(b.end)+'</p><p class="sum">'+eur(b.price)+' brutto</p><div class="row"><label>Steuersatz (%)<select id="rate"><option>7</option><option>19</option><option>0</option></select></label><button class="primary" id="preview">PDF-Vorschau</button></div>')
 $('preview').onclick=()=>pdf(b,$('rate').value)
}
async function pdf(b,rate){
 const data={id:b.id,stamp:b.stamp,rate}
 const blob=await api(rate?'preview':'pdf',data)
 if(pdfUrl)URL.revokeObjectURL(pdfUrl)
 pdfUrl=URL.createObjectURL(blob)
 show(rate?'Vorschau · '+rate+' %':b.bill.number,'<p><a target="_blank" rel="noopener" href="'+pdfUrl+'">PDF öffnen / drucken</a></p><iframe title="Rechnung" src="'+pdfUrl+'"></iframe>'+(rate?'<button class="primary" id="issue">Rechnung verbindlich erstellen · '+eur(b.price)+'</button>':''))
 if(rate)$('issue').onclick=async e=>{
  e.target.disabled=true
  try{await api('issue',data);await load();await pdf(find(b.id))}finally{e.target.disabled=false}
 }
}
load()
let moving
grid.addEventListener('dragstart',e=>{
 const b=find(e.target.dataset.id)
 if(!b||b.bill)return e.preventDefault()
 moving=b
 e.dataTransfer.setData('text/plain',b.number)
})
grid.addEventListener('dragover',e=>{if(moving&&e.target.dataset.date)e.preventDefault()})
grid.addEventListener('dragend',()=>moving=null)
grid.addEventListener('drop',e=>{
 const {room,date}=e.target.dataset
 if(!moving||!date)return
 e.preventDefault()
 edit({...moving,moved:true,room,start:date,end:add(date,diff(moving.end,moving.start))})
 $('title').textContent='Buchung verschieben'
 moving=null
})
