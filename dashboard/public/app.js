const $=id=>document.getElementById(id), say=(id,v)=>$(id).textContent=v
let data,layer='sent',index=0
const nameOf=i=>'Tank '+String(i+1).padStart(2,'0')
function map(){
 const box=$('map'); box.replaceChildren()
 for(const l of ['base','sent','wv'])$(l).classList.toggle('on',l===layer)
 if(layer==='wv'){
  const [cx,cy]=data.tanks[index],lon=-96.759+cx/440*.009,lat=35.94365+(.5-cy/440)*.009*Math.cos(35.94365*Math.PI/180)
  const x=(lon+180)/360*524288,y=(1-Math.asinh(Math.tan(lat*Math.PI/180))/Math.PI)/2*524288
  const z=document.createElement('div');z.id='zoom';box.append(z)
  let n=Math.ceil(box.clientWidth/512)
  for(let i=Math.floor(x)-n;i<=Math.floor(x)+n;i++)for(let j=Math.floor(y)-n;j<=Math.floor(y)+n;j++){
   const a=new Image()
   a.style.left='calc(50% + '+(i-x)*256+'px)';a.style.top='calc(50% + '+(j-y)*256+'px)'
   a.src='https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/19/'+j+'/'+i
   a.onerror=()=>say('note','Map tiles unavailable. Switch to the USDA reference.')
   z.append(a)
  }
  const cross=document.createElement('span');cross.id='cross';cross.textContent='+';box.append(cross)
  const m=data.meta
  say('credit',m?'Esri World Imagery · '+m[3]+' / '+m[2]+' · '+m[1]+' m · '+String(m[0]).replace(/(....)(..)(..)/,'$1-$2-$3'):'Esri World Imagery')
  say('note',nameOf(index)+' · Reference only. Metadata sampled at site center. Basemap tiles can change independently.')
  return
 }
 const a=new Image();a.src=layer==='base'?'reference.jpg':'data:image/jpeg;base64,'+data.image;box.append(a)
 data.tanks.forEach(([x,y,r],i)=>{
  const b=document.createElement('button');b.title=nameOf(i);b.ariaLabel=b.title
  b.style.cssText='left:'+x/4.4+'%;top:'+y/4.4+'%;width:'+r/2.2+'%'
  if(i===index)b.className='active'
  b.onclick=()=>{index=i;$('tank').value=i;map();bars()};box.append(b)
 })
 say('credit',layer==='base'?'USDA NAIP · USGS aerial reference · Capture date unverified':'Sentinel-2 L2A · 10 m · '+data.observations[0][0])
 say('note',layer==='base'?'Select one of 19 manually mapped roofs. The amber ring marks the selected tank.':'Latest accepted acquisition, enlarged. The chart below the forecast contains the observation history.')
}
function bars(){
 const rows=data.observations, i=+$('day').value, v=rows[i][2][index]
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
 data=d;say('stamp','Snapshot · '+d.updated.slice(0,16).replace('T',' ')+' UTC')
 $('tank').replaceChildren();$('day').replaceChildren()
 d.tanks.forEach((_,i)=>$('tank').add(new Option(nameOf(i),i)))
 $('tank').value=index
 d.observations.forEach((r,i)=>$('day').add(new Option(r[0],i)))
 $('download').href=URL.createObjectURL(new Blob([JSON.stringify(d)],{type:'application/json'}))
 map();bars();forecast()
}
function results(d){
 const rows=d.forecasts
 const done=rows.filter(r=>Number.isFinite(r.error))
 say('summary',done.length+' scored · '+rows.filter(r=>r.status==='Pending').length+' pending · '+done.filter(r=>r.status==='Win').length+' wins')
 $('rows').replaceChildren()
 const fmt=n=>Number.isFinite(n)?n.toFixed(3):'—'
 for(const r of rows){
  const tr=$('rows').insertRow()
  for(const val of [r.series,r.issued.slice(0,10),r.target,fmt(r.forecast),fmt(r.actual),fmt(r.error),r.status]){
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
 say('status','Checking public feeds…')
 const [c,o]=await Promise.allSettled([feed('current'),feed('outcomes')])
 if(c.status==='fulfilled')render(c.value)
 if(o.status==='fulfilled')results(o.value)
 say('status',c.status!=='fulfilled'?'Saved imagery · feed unavailable':o.status!=='fulfilled'?'Saved outcomes · feed unavailable':Date.now()-Date.parse(data.updated)>36*3600000?'Collector overdue':'Public feeds synced')
}
for(const l of ['base','sent','wv'])$(l).onclick=()=>{layer=l;map()}
$('tank').onchange=()=>{index=+$('tank').value;map();bars()}
$('day').onchange=bars;$('market').onchange=forecast;$('sync').onclick=sync
Promise.allSettled([read('/snapshot.json').then(render),read('/outcomes.json').then(results)]).then(sync)
setInterval(()=>{if(!document.hidden)sync()},3600000)
