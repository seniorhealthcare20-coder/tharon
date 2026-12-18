from pathlib import Path

root = Path(__file__).resolve().parent
server = root / 'server/index.mjs'
source = server.read_text()

def replace_once(old, new):
    global source
    if source.count(old) != 1:
        raise SystemExit('Unexpected source for remembered owner access')
    source = source.replace(old, new, 1)

replace_once(' const personalExpiresAt=()=>Date.parse(env.PERSONAL_ACCESS_EXPIRES_AT);', ''' const ownerDeviceCookieSeconds=400*24*60*60;
 async function ownerDeviceAvailable(){return live&&/^[a-f0-9]{64}$/.test(env.PERSONAL_ACCESS_HASH||'')&&!(await store.query('SELECT token_hash FROM access_revocations WHERE token_hash=$1',[env.PERSONAL_ACCESS_HASH])).length;}
 const personalExpiresAt=()=>Date.parse(env.PERSONAL_ACCESS_EXPIRES_AT);''')
replace_once("if(s.csrf.startsWith('personal.')", "if(s.csrf.startsWith('device.')&&(s.user_id!=='u0'||!await ownerDeviceAvailable()||!s.csrf.startsWith('device.'+env.PERSONAL_ACCESS_HASH+'.')))return null;if(s.csrf.startsWith('personal.')")
replace_once("if(req.method!=='GET')await store.query('UPDATE sessions SET expires_at=$1 WHERE token_hash=$2'", "if(req.method!=='GET'&&!s.csrf.startsWith('device.'))await store.query('UPDATE sessions SET expires_at=$1 WHERE token_hash=$2'")
replace_once("     const t=token(),csrf='personal.'+env.PERSONAL_ACCESS_HASH+'.'+token();await store.transaction(async q=>{await q('INSERT INTO sessions (token_hash,user_id,expires_at,csrf) VALUES ($1,$2,$3,$4)',[sessionHash(t),'u0',Math.min(Date.now()+30*60000,personalExpiresAt()),csrf]);await audit(q,'u0','login.personal_link');});", """     const remembered=b.rememberDevice===true,lifetime=Math.min(30*60000,personalExpiresAt()-Date.now());
     const t=token(),csrf=(remembered?'device.':'personal.')+env.PERSONAL_ACCESS_HASH+'.'+token();await store.transaction(async q=>{await q('INSERT INTO sessions (token_hash,user_id,expires_at,csrf) VALUES ($1,$2,$3,$4)',[sessionHash(t),'u0',remembered?Number.MAX_SAFE_INTEGER:Date.now()+lifetime,csrf]);await audit(q,'u0',remembered?'login.owner_device':'login.personal_link');});""")
replace_once("await audit(q,'u0',remembered?'login.owner_device':'login.personal_link');});\n     return json(res,200,{ok:true},{'Set-Cookie':`tl_session=${t}; Path=/; HttpOnly; SameSite=Strict${production?'; Secure':''}; Max-Age=1800`});", "await audit(q,'u0',remembered?'login.owner_device':'login.personal_link');});\n     return json(res,200,{ok:true},{'Cache-Control':'no-store','Set-Cookie':`tl_session=${t}; Path=/; HttpOnly; SameSite=Strict${production?'; Secure':''}; Max-Age=${remembered?ownerDeviceCookieSeconds:Math.floor(lifetime/1000)}`});")
replace_once("   const url=new URL(req.url,'http://localhost'),p=url.pathname;", """   const url=new URL(req.url,'http://localhost'),p=url.pathname;
   if(p==='/'||p.startsWith('/api/')){
    const device=await session(req);
    if(device?.csrf.startsWith('device.')){
     const raw=(req.headers.cookie||'').split(';').map(value=>value.trim()).find(value=>value.startsWith('tl_session='))?.slice(11);
     res.setHeader('Set-Cookie',`tl_session=${raw}; Path=/; HttpOnly; SameSite=Strict${production?'; Secure':''}; Max-Age=${ownerDeviceCookieSeconds}`);
    }
   }""")
server.write_text(source)

access = root / 'site/personal-access.js'
script = access.read_text()
if script.count('JSON.stringify({token:accessToken})') != 1:
    raise SystemExit('Unexpected personal access client')
access.write_text(script.replace('JSON.stringify({token:accessToken})', 'JSON.stringify({token:accessToken,rememberDevice:true})'))

login = root / 'site/login.html'
html = login.read_text()
anchor = '<form id="activateForm"'
if html.count(anchor) != 1:
    raise SystemExit('Unexpected login page')
html = html.replace(anchor, '''<details id="privateAccess"><summary>Use your private access link</summary><form id="privateAccessForm"><p>Paste the complete link from your email to open this app. This device stays signed in until you sign out, access is revoked, or the browser clears its stored data.</p><label>Private access link<input name="privateLink" type="password" autocomplete="off" required></label><button type="submit">Open app</button></form></details><form id="activateForm"''', 1)
login.write_text(html)

login_js = root / 'site/login.js'
script = login_js.read_text()
anchor = "$('#loginForm').onsubmit="
if script.count(anchor) != 1:
    raise SystemExit('Unexpected login script')
handler = '''$('#privateAccessForm').onsubmit=async e=>{
 e.preventDefault();const form=e.currentTarget,input=form.elements.privateLink,button=form.querySelector('button');
 let accessToken=input.value.trim();
 try{if(!/^[a-f0-9]{64}$/.test(accessToken)){const link=new URL(accessToken);if(link.origin!==location.origin||link.pathname!=='/personal-access')throw Error();accessToken=link.hash.slice(1);}if(!/^[a-f0-9]{64}$/.test(accessToken))throw Error();}catch{return message('Paste the complete private access link from your Tharon Leads email.');}
 button.disabled=true;try{await post('/auth/personal-access',{token:accessToken,rememberDevice:true});input.value='';location.replace('/');}catch(error){message(error.message);}finally{button.disabled=false;}
};
'''
login_js.write_text(script.replace(anchor, handler + anchor, 1))
