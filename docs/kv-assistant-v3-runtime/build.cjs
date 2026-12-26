// Run with Node from this directory. Redirect stdout to review.mjs outside the package.
const fs=require('node:fs'),crypto=require('node:crypto')
const hash=b=>crypto.createHash('sha256').update(b).digest('hex')
const read=p=>fs.readFileSync(__dirname+'/../kv-assistant-v3/'+p,'utf8')
const files={'manifest.json':read('manifest.json')}
if(hash(files['manifest.json'])!=='809f370a0a9fbe8080bd0670b9b5b4213a9471f632087f314cca5f4efec89d2b')throw Error('manifest mismatch')
for(const f of JSON.parse(files['manifest.json']).files){
 const b=read(f.path)
 if(hash(b)!==f.sha256||Buffer.byteLength(b)!==f.bytes)throw Error(f.path)
 files[f.path]=b
}
files['']=fs.readFileSync(__dirname+'/landing.html','utf8')
process.stdout.write('const files='+JSON.stringify(Object.fromEntries(["manifest.json",".openai/hosting.json","README.md","REVIEW.md","dist/app.js","dist/data.js","dist/assistant.css","dist/assistant.js","dist/index.html","dist/style.css","dist/owner.js","dist/owner.css","index.html","tests/independent.cjs","tests/replay.cjs","review.cjs","tests/bootstrap.cjs",""].map(k=>[k,files[k]])))+";\nexport default {fetch(request){const url=new URL(request.url),p=url.pathname.slice(1);if(!['GET','HEAD'].includes(request.method))return new Response(null,{status:405});if(!Object.hasOwn(files,p))return new Response('Not found',{status:404});const mime=p===''||p.endsWith('.html')?'text/html':p.endsWith('.js')?'text/javascript':p.endsWith('.css')?'text/css':p.endsWith('.json')?'application/json':'text/plain';return new Response(request.method==='HEAD'?null:files[p],{headers:{'content-type':mime+'; charset=utf-8','cache-control':'no-store','x-content-type-options':'nosniff','x-robots-tag':'noindex, nofollow','referrer-policy':'no-referrer','content-security-policy':\"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; frame-ancestors 'self'; object-src 'none'; base-uri 'none'; form-action 'self'\",'x-review-commit':'8a901fd14cb886fbac199c23544c2cfa29fac2a2'}})}}")
