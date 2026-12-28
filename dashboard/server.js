export default {
 async fetch(req){
  const url=new URL(req.url), headers={'Cache-Control':'no-cache'}
  const hub=url.pathname.match(/^\/hub\/(Cushing|Houston|Rotterdam|Fujairah|Singapore)\.json$/)
  if(hub||['/flows-live.json','/radar-live.json','/current.json','/outcomes-live.json','/volume-live.json'].includes(url.pathname)){
   const file=hub?'hubs/'+hub[1]:url.pathname==='/flows-live.json'?'flows':url.pathname==='/radar-live.json'?'radar':url.pathname==='/current.json'?'current':url.pathname==='/volume-live.json'?'volume':'outcomes'
   try{
    const response=await fetch('https://raw.githubusercontent.com/Kulraj69/petroscope/main/monitoring/'+file+'.json',{signal:AbortSignal.timeout(10000)})
    if(response.ok)return Response.json(await response.json(),{headers:{'Cache-Control':'public, max-age=120'}})
   }catch{}
   return new Response('Feed unavailable',{status:503})
  }
  const asset=assets[url.pathname==='/'?'/index.html':url.pathname]
  if(!Array.isArray(asset))return new Response('Missing',{status:404})
  return new Response(Uint8Array.from(atob(asset[1]),x=>x.charCodeAt(0)),{headers:{...headers,'Content-Type':asset[0]}})
 }
}
