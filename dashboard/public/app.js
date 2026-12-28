const $=id=>document.getElementById(id), say=(id,v)=>$(id).textContent=v
let data,layer='sent',index=0,registry,hub='Cushing',scene,loadID=0
const nameOf=i=>'Tank '+String(i+1).padStart(3,'0')
const city=()=>registry[hub]
const count=values=>values.filter(Number.isFinite).length
let snapshot=false
function atlas(){
 let total=0,oil=0
 for(const [name,h] of Object.entries(registry)){
  const [w,s,e,n]=h.bbox
  total+=h.tanks.length
  const tagged=h.tanks.filter(t=>t[4]!=='?').length;oil+=tagged
  for(const id of ['earth','hubs']){
   const b=document.createElement('button')
   b.dataset.name=name;b.title=name+' · '+h.tanks.length+' tanks'
   if(id==='earth'){
    b.style.left=((w+e)/2+180)/3.6+'%'
    b.style.top=(85-(s+n)/2)/1.44+'%'
    const label=document.createElement('span');label.textContent=name;b.append(label)
   }else{
    b.append(name);const stat=document.createElement('span');stat.textContent=tagged+' / '+h.tanks.length;b.append(stat)
   }
   b.setAttribute('aria-label',b.title)
   b.onclick=()=>{select(name);if(innerWidth<850)$('hubtitle').scrollIntoView({behavior:'smooth'})}
   $(id).append(b)
  }
 }
 say('totals',total+' mapped tanks · '+oil+' tagged oil or crude · '+(total-oil)+' with unknown contents')
 select(hub)
}
async function select(name,keep=false){
 const token=++loadID
 hub=name
 if(!keep){index=0;layer='sent'}
 document.querySelectorAll('#atlas button').forEach(b=>{
  b.classList.toggle('on',b.dataset.name===name)
  b.setAttribute('aria-pressed',String(b.dataset.name===name))
 })
 say('hubtitle',name)
 $('base').hidden=name!=='Cushing'
 function draw(d,offline){
  if(token!==loadID||!d?.rows?.length||d.rows[0][2].length!==city().tanks.length)return
  scene=d;snapshot=offline
  const selected=keep?$('day').selectedIndex:0
  $('tank').replaceChildren();$('day').replaceChildren()
  city().tanks.forEach((t,i)=>$('tank').add(new Option(nameOf(i)+(t[4]==='?'?' · unknown':' · oil'),i)))
  $('tank').value=index
  d.rows.forEach((r,i)=>$('day').add(new Option(r[0],i)))
  $('day').selectedIndex=Math.max(0,Math.min(d.rows.length-1,selected))
  const link=$('csv')
  if(link.href.startsWith('blob:'))URL.revokeObjectURL(link.href)
  link.href=URL.createObjectURL(new Blob([JSON.stringify({hub,registry:city(),...scene})],{type:'application/json'}))
  link.download=name+'.json'
  map();bars()
 }
 if(!keep){
  scene=null
  $('map').replaceChildren();$('bars').replaceChildren()
  say('coverage','Loading observations…')
  try{draw(await read('/'+name+'.json'),true)}catch{say('coverage','Contacting live feed…')}
 }
 if(token!==loadID)return
 try{draw(await read('/hub/'+name+'.json'),false)}
 catch{try{draw(await read('https://raw.githubusercontent.com/Kulraj69/petroscope/main/monitoring/hubs/'+name+'.json'),false)}catch{if(token===loadID){snapshot=true;if(scene)map();else say('coverage','Hub unavailable. Please retry.')}}}
}
function map(){
 if(!scene)return
 const box=$('map');box.replaceChildren()
 const h=city(),[id,lon,lat,r,content]=h.tanks[index],row=scene.rows[0]
 $('osm').href='https://www.openstreetmap.org/way/'+id
 say('coverage',count(row[2])+' / '+h.tanks.length+' usable · '+row[0]+(snapshot?' · saved copy':'')+(Date.now()-Date.parse(row[0])>14*86400000?' · over two weeks old':''))
 say('note',nameOf(index)+' · '+(content==='?'?'Contents unknown':'Mapped as oil')+' · ~'+Math.round(r*2)+' m across · '+lat.toFixed(4)+'°, '+lon.toFixed(4)+'°')
 for(const l of ['base','sent','wv'])$(l).classList.toggle('on',l===layer)
 if(layer==='wv'){
  const x=(lon+180)/360*524288,y=(1-Math.asinh(Math.tan(lat*Math.PI/180))/Math.PI)/2*524288
  const z=document.createElement('div');z.id='zoom';box.append(z)
  let n=Math.ceil(box.clientWidth/512)
  for(let i=Math.floor(x)-n;i<=Math.floor(x)+n;i++)for(let j=Math.floor(y)-n;j<=Math.floor(y)+n;j++){
   const a=new Image()
   a.style.left='calc(50% + '+(i-x)*256+'px)';a.style.top='calc(50% + '+(j-y)*256+'px)'
   a.src='https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/19/'+j+'/'+i
   a.onerror=()=>say('note','Map tiles unavailable. Switch to Sentinel-2.')
   z.append(a)
  }
  const cross=document.createElement('span');cross.id='cross';cross.textContent='+';box.append(cross)
  say('credit','Esri World Imagery · Reference only · Capture date varies')
  return
 }
 const a=new Image();a.src=layer==='base'?'reference.jpg':'data:image/jpeg;base64,'+scene.image;a.alt=hub+' tank farm';box.append(a)
 const [w,s,e,n]=layer==='base'?[-96.759,35.940,-96.750,35.9473]:h.bbox
 h.tanks.forEach(([osm,x,y,r],i)=>{
  if(x<w||x>e||y<s||y>n)return
  const b=document.createElement('button');b.title=nameOf(i)+' · '+(row[2][i]??'Masked');b.ariaLabel=b.title
  b.style.cssText='left:'+(x-w)*100/(e-w)+'%;top:'+(n-y)*100/(n-s)+'%;width:'+Math.max(1.25,200*r/111320/(n-s))+'%'
  b.className=i===index?'active':row[2][i]===null?'dim':''
  b.onclick=()=>{index=i;$('tank').value=i;map();bars()};box.append(b)
 })
 say('credit',layer==='base'?'USDA NAIP · Central area only · Capture date unverified':'Sentinel-2 · 10 m · Latest accepted scene · Gray rings indicate missing readings')
}
function bars(){
 if(!scene)return
 const rows=scene.rows, i=+$('day').value, v=rows[i][2][index]
 say('label',nameOf(index)+' · brightness')
 $('bars').replaceChildren()
 rows.forEach(([d,,values],j)=>{
  const b=document.createElement('button'),n=values[index]
  b.style.height=Math.max(3,n/2.55)+'%';b.title=d+' · '+(n??'Masked');b.ariaLabel=b.title
  if(i===j)b.className='on'
  b.onclick=()=>{$('day').value=j;bars()};$('bars').prepend(b)
 })
 say('first',rows.at(-1)[0]);say('end',rows[0][0])
 say('value',rows[i][0]+'  /  '+(v==null?'Insufficient clear pixels':v+' of 255'))
}
function forecast(){
 const k=$('market').value, m=data.models[k],s=m.series,u=k==='WTI'?' $/bbl':' M bbl'
 say('pred',s.at(-1)[1].toFixed(2)+u);say('target','Estimate · '+s.at(-1)[0]);say('last','Reported · '+data.week)
 say('actual',data.latest[k==='WTI'?0:1].toFixed(2)+u)
 const vals=s.flatMap(r=>r.slice(1)).filter(v=>v!=null),lo=Math.min(...vals),hi=Math.max(...vals)
 const chart=$('chart');chart.replaceChildren()
 for(let i=0;i<=3;i++){
  const y=13+i*44
  chart.innerHTML+='<path d="M46 '+y+'H498" stroke="#2a4142"/><text y="'+(y+4)+'" fill="#a5bbbb" font-size="11">'+(hi-i*(hi-lo)/3).toFixed(1)+'</text>'
 }
 for(let n of [1,2]){
  const line=s.map((r,i)=>r[n]==null?'':(46+i*450/(s.length-1))+','+(13+132*(hi-r[n])/(hi-lo||1))).join(' ')
  chart.innerHTML+='<polyline points="'+line+'" stroke="'+(n===1?'#ffca7b':'#8bedd0')+'" stroke-width="2.2" fill="none"/>'
 }
 say('score',m.n+' backtests · Mean absolute error '+m.mae.forecast.toFixed(3)+' vs '+m.mae.base.toFixed(3)+' holding the last value.')
}
function render(d){
 data=d;say('stamp','US data check · '+d.updated.slice(0,16).replace('T',' ')+' UTC')
 $('download').href=URL.createObjectURL(new Blob([JSON.stringify(d)],{type:'application/json'}))
 forecast()
}
function results(d,saved=false){
 const filter=$('seriesFilter'),prev=filter.value
 filter.replaceChildren(new Option('All models',''))
 for(const name of [...new Set(d.forecasts.map(r=>r.series))])filter.add(new Option(name,name))
 if([...filter.options].some(o=>o.value===prev))filter.value=prev
 const overdue=!d.checked||Date.now()-Date.parse(d.checked)>36*3600000
 say('ledgerstate',(saved?'Saved snapshot':overdue?'Check overdue':'Ledger checked')+' · '+(d.checked?.slice(0,16).replace('T',' ')||'unknown')+' UTC · EIA through '+(d.through||'unknown'))
 filter.onchange=()=>drawRecord(d)
 drawRecord(d)
}
function drawRecord(d){
 const rows=d.forecasts
 const done=rows.filter(r=>Number.isFinite(r.error))
 const latest=rows.filter(r=>r.series==='WTI lagged daily').sort((a,b)=>b.target.localeCompare(a.target))[0]
 say('settled',done.length+' / '+rows.length)
 if(latest){
  say('issued','$'+latest.forecast.toFixed(2)+' / bbl')
  say('issueDate',latest.target+' · '+latest.status+' · issued '+latest.issued.slice(0,10))
 }
 const selected=$('seriesFilter').value
 const view=rows.filter(r=>!selected||r.series===selected)
 const scored=view.filter(r=>Number.isFinite(r.error))
 const avg=k=>(scored.reduce((s,r)=>s+r[k],0)/scored.length).toFixed(3)
 const comparison=selected&&scored.length?' · MAE '+avg('error')+' vs '+avg('base_error')+' carrying forward':''
 say('summary',scored.length+' scored · '+view.filter(r=>r.status==='Pending').length+' pending · '+view.filter(r=>r.status==='Late').length+' late · '+scored.filter(r=>r.status==='Win').length+' wins'+comparison)
 $('rows').replaceChildren()
 const fmt=n=>Number.isFinite(n)?n.toFixed(3):'—'
 for(const r of view){
  const tr=$('rows').insertRow()
  for(const val of [r.series,r.issued.slice(0,10),r.target,fmt(r.forecast),r.interval?r.interval.low+' – '+r.interval.high:'—',fmt(r.base),fmt(r.actual),fmt(r.error),r.status]){
   const cell=tr.insertCell();cell.textContent=val
   if(val==='Win')cell.style.color='#8bedd0'
   if(val==='Pending'||val==='Loss')cell.style.color='#ffca7b'
  }
 }
}
async function read(path){
 const r=await fetch(path,{credentials:'omit',signal:AbortSignal.timeout(13000)})
 if(!r.ok)throw Error('Feed unavailable')
 return r.json()
}
async function feed(file){
 try{return await read('/'+(file==='current'?'current':'outcomes-live')+'.json')}
 catch{return read('https://raw.githubusercontent.com/Kulraj69/petroscope/main/monitoring/'+file+'.json')}
}
async function sync(){
 marketFlows();radarPanel();refreshVolume()
 if(scene)select(hub,true)
 say('status','Checking public feeds…')
 const [c,o]=await Promise.allSettled([feed('current'),feed('outcomes')])
 if(c.status==='fulfilled')render(c.value)
 if(o.status==='fulfilled')results(o.value)
 say('status',c.status!=='fulfilled'?'Saved imagery · feed unavailable':o.status!=='fulfilled'?'Saved outcomes · feed unavailable':Date.now()-Date.parse(data.updated)>36*3600000?'Collector overdue':'Public feeds synced')
}
for(const l of ['base','sent','wv'])$(l).onclick=()=>{layer=l;map()}
$('tank').onchange=()=>{index=+$('tank').value;if(layer==='base')layer='sent';map();bars()}
$('day').onchange=bars;$('market').onchange=forecast;$('sync').onclick=sync
Promise.allSettled([read('/snapshot.json').then(render),read('/outcomes.json').then(d=>results(d,true))]).then(sync)
setInterval(()=>{if(!document.hidden)sync()},3600000)

read('/registry.json').then(r=>{registry=r;atlas()}).catch(()=>say('totals','Registry unavailable'))
async function refreshVolume(){
 let d,source='Updated feed'
 try{d=await read('/volume-live.json')}
 catch{
  try{d=await read('https://raw.githubusercontent.com/Kulraj69/petroscope/main/monitoring/volume.json')}
  catch{source='Saved snapshot';d=await read('/volume.json')}
 }
 const add=(id,items)=>{
  const tr=$(id).insertRow()
  for(const value of items)tr.insertCell().textContent=value
 }
 $('refrows').replaceChildren()
 const audit=d.audit
 let ranges=audit?.uncertainty,rangeSource=source
 if(!ranges?.checks?.length){
  for(const [url,label] of [['https://raw.githubusercontent.com/Kulraj69/petroscope/main/monitoring/volume.json','GitHub'],['/volume.json','Saved snapshot']]){
   try{
    ranges=(await read(url)).audit?.uncertainty
    if(ranges?.checks?.length){rangeSource=label;break}
   }catch{}
  }
 }
 plotRange(ranges,rangeSource)
 if(audit){
  const {all,anchor,calibration:c}=audit
  const dollars=n=>'$'+n.toFixed(2)
  say('dailycheck', (anchor?'Lagged daily WTI · '+dollars(anchor[1])+' for week ending '+d.latest.target+' using '+anchor[0]+'. ':'')+
    (all.mae?all.n+' replay weeks · average absolute error '+dollars(all.mae[0])+' vs '+dollars(all.mae[1])+' with weekly carry. ':'')+'Uses newer prices. See the ledger for actual issuance.')
  say('stockcheck', c.mae?'Cushing · '+c.n+' historical checks · inventory error '+c.mae[0]+'M barrels using contrast vs '+c.mae[1]+'M carrying the prior matched stock. Excluded from production.':'Insufficient matched inventory observations.')
  for(const [city,[[lon,lat],stamp,res,type,provider]] of Object.entries(audit.imagery)){
   const day=String(stamp)
   add('refrows',[city,day.slice(0,4)+'-'+day.slice(4,6)+'-'+day.slice(6),res,provider+' · '+type,''])
   const link=document.createElement('a')
   link.href='https://livingatlas.arcgis.com/wayback/#map='+[lon,lat,18].join(',')
   link.textContent='Wayback ↗';link.target='_blank';link.rel='noopener'
   $('refrows').lastElementChild.lastElementChild.append(link)
  }
 }else{say('dailycheck','Checks unavailable for this refresh.');say('stockcheck','')}
 $('vrows').replaceChildren();$('vmetrics').replaceChildren()
 say('vstatus',source+' · WTI outcomes through '+d.through)
 const fmt=v=>v.toLocaleString('en-US')
 for(const [name,h] of Object.entries(d.hubs)){
  const r=h.last
  add('vrows',[name,h.scenes,r?r.day+(r.provisional?'*':''):'—',r?.count??'—',r?fmt(r.range[1]):'—',r?fmt(r.range[0])+' – '+fmt(r.range[2]):'—'])
 }
 for(const [label,r] of [...Object.entries(d.years),['All weeks',d.scores],['Geometry available',d.supported]]){
  add('vmetrics',[label,r.weeks,...['carry','original','optical','coverage','geometry'].map(k=>r[k]?.toFixed(3)??'—')])
 }
 const gain=100*(1-d.scores.geometry/d.scores.original)
 say('vnote','Geometry error was '+Math.abs(gain).toFixed(1)+'% '+(gain>=0?'lower':'higher')+' than the original model in replay. Only '+d.supported.weeks+' of '+d.scores.weeks+' weeks had a recent geometry input.')
}

async function radarPanel(){
 let d,mode='Public feed'
 try{d=await read('/radar-live.json')}catch{
  mode='Saved snapshot'
  try{d=await read('/radar.json')}catch{say('sarstatus','Radar feed unavailable');return}
 }
 const grid=$('sargrid'),checks=$('checks')
 grid.replaceChildren();checks.replaceChildren()
 let total=0
 for(const [name,{series,latest}] of Object.entries(d.hubs)){
  total+=series.length
  const btn=document.createElement('button')
  const y=series.map(r=>r[1]),low=Math.min(...y),span=Math.max(...y)-low||1
  const path=y.map((v,i)=>[i*160/Math.max(1,y.length-1),52-48*(v-low)/span].join(',')).join(' ')
  btn.innerHTML='<strong></strong><small></small><svg viewBox="0 0 160 56" preserveAspectRatio="none" aria-hidden="true"><polyline fill="none" stroke="#87efd4" stroke-width="1.8" points="'+path+'"/></svg><small></small>'
  btn.firstChild.textContent=name
  btn.children[1].textContent=latest.day
  btn.lastChild.textContent=series.length+' scenes · '+latest.tanks+' tanks'
  btn.title='Latest log contrast '+latest.contrast+' · orbit '+latest.orbit
  btn.onclick=()=>{if(registry){select(name);$('atlas').scrollIntoView()}}
  grid.append(btn)
 }
 say('scenes',total)
 say('sarstatus',mode+' · Latest sample date and usable tank count per hub')
 function compare(title,labels,values,unit){
  const box=document.createElement('div');checks.append(box)
  const h=document.createElement('h3');h.textContent=title;box.append(h)
  if(!values){box.append('Awaiting matched observations');return}
  const scale=Math.max(...values,0.001)
  values.forEach((v,i)=>{
   const line=document.createElement('div');line.className='track'
   const label=document.createElement('span');label.textContent=labels[i]
   const bar=document.createElement('i');bar.style.width=48*v/scale+'%'
   line.append(label,bar,v.toFixed(3));box.append(line)
  })
  const sub=document.createElement('small')
  sub.textContent='Mean absolute error · '+unit+' · lower is better'
  box.append(sub)
 }
 compare('WTI replay · '+d.all.weeks+' weeks',['Daily price','Daily + radar'],d.all.mae,'USD/bbl')
 compare('Cushing · '+d.calibration.n+' checks',['Last stock','Radar fit'],d.calibration.mae?.slice().reverse(),'million bbl')
 const note=document.createElement('p')
 note.textContent='Historical estimates use assumed release delays. Radar remains experimental and does not change the issued daily-price forecast.'
 checks.append(note)
}

function plotRange(u,source){
 const svg=$('fan')
 svg.replaceChildren()
 if(!u?.checks?.length){say('hit','—');say('range','Historical range unavailable');return}
 const a=u.checks,n=a.length,values=a.flatMap(r=>r.slice(1))
 const min=Math.floor(Math.min(...values)/10)*10,max=Math.ceil(Math.max(...values)/10)*10
 const x=i=>65+820*i/Math.max(n-1,1),y=v=>12+177*(max-v)/(max-min||1)
 const pts=j=>a.map((r,i)=>x(i)+','+y(r[j]))
 say('hit',(100*u.hits/n).toFixed(1)+'% inside')
 say('range',source+' · '+u.hits+' of '+n+' weekly outcomes fell inside the daily model’s range. Each range uses 26–52 prior errors.')
 const add=(tag,attrs,label)=>{
  const el=document.createElementNS('http://www.w3.org/2000/svg',tag)
  for(const [key,value] of Object.entries(attrs))el.setAttribute(key,value)
  if(label)el.textContent=label
  svg.append(el);return el
 }
 for(let i=0;i<=3;i++){
  const v=min+(max-min)*i/3
  add('path',{d:'M65 '+y(v)+'H885',stroke:'#2a4153'})
  add('text',{x:1,y:y(v)+6,fill:'#bfced9'},'$'+Math.round(v))
 }
 add('polygon',{points:pts(1).concat(pts(3).reverse()).join(' '),fill:'#396485',opacity:.57})
 add('polyline',{points:pts(2).join(' '),fill:'none',stroke:'#93f7d7','stroke-width':3})
 a.forEach(([day,lo,v,hi],i)=>{
  const el=add('circle',{cx:x(i),cy:y(v),r:5,fill:v<lo||v>hi?'#ffad73':'transparent'})
  const tip=document.createElementNS(svg.namespaceURI,'title')
  tip.textContent=day+' · $'+v+' · range $'+lo+'–'+hi;el.append(tip)
 })
 for(const i of [0,Math.floor(n/2),n-1])add('text',{x:x(i),y:220,fill:'#bfced9','text-anchor':i===0?'start':i===n-1?'end':'middle'},a[i][0])
}

async function marketFlows(){
 let d,label='Public feed'
 try{d=await read('/flows-live.json')}catch{
  label='Saved snapshot'
  try{d=await read('/flows.json')}catch{say('flowstate','Market data unavailable');return}
 }
 say('flowstate',label+' · Transit week ending '+d.through+' · Checked '+d.checked.slice(0,10))
 $('lanes').replaceChildren()
 for(const [route,[n,,tons,delta]] of Object.entries(d.lanes)){
  const tr=$('lanes').insertRow()
  for(const value of [route,n,delta==null?'—':(delta>0?'+':'')+(100*delta).toFixed(1)+'%',(tons/1e6).toFixed(2)])tr.insertCell().textContent=value
  if(delta!=null&&delta<=-.25)tr.cells[2].style.color='#ffac71'
 }
 const [week,run,use,,prev]=d.refinery
 say('runs',week+' · '+(run/1000).toFixed(3)+'M bbl/day · '+use+'% utilization ('+(use>=prev?'+':'')+(use-prev).toFixed(1)+' pp)')
 const c=d.curve
 say('curve',c?c.day+' · '+c.contracts.join(' − ')+' · $'+c.spread.toFixed(2)+' / bbl · '+(c.spread>0?'Backwardation':c.spread<0?'Contango':'Flat')+' · TradingView · context only':'No matched quotes available')
 $('compare').replaceChildren()
 const values=Object.values(d.scores)
 for(const [k,v] of Object.entries(d.scores)){
  const line=document.createElement('div'),name=document.createElement('span'),bar=document.createElement('i'),value=document.createElement('b')
  name.textContent=k;value.textContent=v.toFixed(4)
  line.className='track'+(v===Math.min(...values)?' best':'')
  bar.style.width=46*v/Math.max(...values)+'%'
  line.append(name,bar,value);$('compare').append(line)
 }
 say('gain','Adaptive beat daily in '+d.wins+' of '+d.rows.length+' weeks · '+d.rows[0][0]+' to '+d.rows.at(-1)[0])
 say('confidence','95% interval for savings per barrel: '+d.gain95.join(' to ')+' USD. '+(d.gain95[0]<=0&&d.gain95[1]>=0?'The improvement is uncertain. ':'')+'The daily model remains the benchmark.')
}
