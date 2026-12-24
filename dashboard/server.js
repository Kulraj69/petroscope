const ID='connector_76869538009648d5b282a4bb21c3d157'
export default {
 async fetch(req,env,ctx){
  const url=new URL(req.url), headers={'Cache-Control':'private, no-store'}
  if(url.pathname==='/sync'){
   if(req.method!=='POST'||req.headers.get('origin')!==url.origin)return new Response('Forbidden',{status:403})
   try{
    const api=ctx.props.CONNECTORS
    const result=await api.invoke(ID,'fetch_file',{repository_full_name:'Kulraj69/petroscope',path:'monitoring/current.json',ref:'main'})
    if(result.status!=='success')return Response.json({status:result.status,retry:result.retryAfterMs},{headers,status:502})
    const raw=result.result.structuredContent?.content??result.result.content[0].text
    let data=JSON.parse(raw)
    if(data.content)data=JSON.parse(data.content)
    if(!data.observations?.length||!data.models?.WTI||!data.tanks?.length)throw Error()
    return Response.json({status:'success',data},{headers})
   }catch{return Response.json({status:'unavailable'},{headers,status:502})}
  }
  const asset=assets[url.pathname==='/'?'/index.html':url.pathname]
  if(!Array.isArray(asset))return new Response('Missing',{status:404})
  return new Response(Uint8Array.from(atob(asset[1]),x=>x.charCodeAt(0)),{headers:{...headers,'Content-Type':asset[0]}})
 }
}
