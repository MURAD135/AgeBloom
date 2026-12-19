/* AgeBloom offline shell. Created & Developed by Murad Adnan Khayoon.
   Data and backup files are never put into this cache. */
'use strict';
const folder=new URL('./',self.location.href).href;
if(folder!==self.registration.scope)throw Error('Unexpected offline scope');
const files=%%FILES%%;
const prefix='agebloom-shell:'+encodeURIComponent(folder)+':';
const current=prefix+'%%GENERATION%%';
const pendingPrefix='agebloom-pending:'+encodeURIComponent(folder)+':';
const pending=pendingPrefix+current.slice(prefix.length);
const urls=new Map(files.map(entry=>[new URL(entry.path,folder).href,entry]));
const options={cache:'no-store',method:'GET',credentials:'omit',mode:'same-origin',redirect:'error',referrerPolicy:'no-referrer'};
async function checked(response,entry){
 if(!response||response.status!==200||response.redirected||response.type==='opaque')throw Error('Invalid response');
 const data=await response.arrayBuffer();
 if(data.byteLength!==entry.bytes)throw Error('Size mismatch');
 const bytes=new Uint8Array(await crypto.subtle.digest('SHA-256',data));
 if('sha256-'+btoa(String.fromCharCode(...bytes))!==entry.integrity)throw Error('Integrity mismatch');
 return new Response(data,{headers:{'Content-Type':entry.type,'Cache-Control':'no-store',
   'X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer',
   'Content-Security-Policy':entry.type.startsWith('text/html')?"frame-ancestors 'none'; base-uri 'none'; object-src 'none'":"default-src 'none'"}});
}
self.addEventListener('install',event=>event.waitUntil((async()=>{
 // No activation while an older tab is editing. Fetch only the finite static list.
 const cache=await caches.open(current);
 await cache.addAll([...urls].map(([url,x])=>new Request(url,{...options,integrity:x.integrity})));
 // Keep a verified temporary copy of the six public assets until the
 // waiting worker activates. No history, records or backups enter it.
 const stage=await caches.open(pending);
 for(const [url,x] of urls){
  const response=await checked(await cache.match(url,{ignoreVary:true}),x);
  await stage.put(url,response);
  await checked(await stage.match(url),x)
 }
})()));
self.addEventListener('activate',event=>event.waitUntil((async()=>{
 // Verify again after the last active editor has closed. Do not retire
 // the prior generation if the new set cannot be proved complete.
 try{
  const cache=await caches.open(current);
  for(const [url,x] of urls){
   try{await checked(await cache.match(url,{ignoreVary:true}),x)}
   catch{
    const stage=await caches.open(pending);
    let response;
    try{response=await checked(await stage.match(url),x)}
    catch{response=await checked(await fetch(url,{...options,integrity:x.integrity}),x)}
    await cache.put(url,response)
   }
  }
  for(const [url,x] of urls)await checked(await cache.match(url,{ignoreVary:true}),x)
 }catch{return}
 for(const name of await caches.keys()){
  if(name!==current&&[prefix,pendingPrefix].some(p=>name.startsWith(p)&&/^[0-9a-f]{64}$/.test(name.slice(p.length))))await caches.delete(name)
 }
})()));
self.addEventListener('fetch',event=>{
 const req=event.request;
 if(req.method!=='GET'||req.headers.has('Range'))return;
 const url=req.url===folder?new URL('index.html',folder).href:req.url;
 const entry=urls.get(url);
 if(!entry)return;
 event.respondWith((async()=>{
  try{
   const cache=await caches.open(current);
   return await checked(await cache.match(url,{ignoreVary:true}),entry)
  }catch{
   // A browser may evict or corrupt a cache entry. Only a verified refetch
   // can repair it. Unavailable or mixed generations never execute as HTML.
   try{
    const response=await checked(await fetch(url,{...options,integrity:entry.integrity}),entry);
    try{await (await caches.open(current)).put(url,response.clone())}catch{}
    return response
   }catch{
    return new Response('تعذّر تحميل نسخة موثوقة من عُمري. اتصل بالإنترنت، وأغلق نوافذ التطبيق ثم افتحه مجددًا. لا تمسح بياناتك.\nAgeBloom could not load a verified copy. Reconnect, close the app windows and reopen. Keep your site data.',{status:503,headers:{'Content-Type':'text/plain; charset=utf-8','Cache-Control':'no-store','Content-Security-Policy':"default-src 'none'"}})
   }
  }
 })())
});
