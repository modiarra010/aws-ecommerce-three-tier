let token='', cart=new Map(), signedIn=false;
const $=id=>document.getElementById(id);
function msg(s){$('message').textContent=s;}
async function api(path,data){const options=data===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':token},body:JSON.stringify(data)};const r=await fetch('/api/'+path,options);const j=await r.json();if(!r.ok)throw Error(j.error||'Request failed');if(j.csrf)token=j.csrf;return j;}
function line(parent,text){let p=document.createElement('p');p.textContent=text;parent.append(p);}
function renderCart(){ $('cart').replaceChildren();let total=0;for(const {p,q} of cart.values()){line($('cart'),`${p.name} × ${q}`);total+=Number(p.price)*q;}line($('cart'),`Total: $${total.toFixed(2)}`);}
function auth(v){signedIn=v;$('login').hidden=v;$('signup').hidden=v;$('logout').hidden=!v;if(!v)$('orders').replaceChildren();}
async function run(fn){try{await fn();}catch(e){msg(e.message);}}
for(const id of ['signup','login'])$(id).addEventListener('submit',e=>{e.preventDefault();run(async()=>{let j=await api(id,Object.fromEntries(new FormData(e.target)));e.target.reset();if(id==='login')auth(true);msg(id==='login'?'Logged in':j.message);});});
$('logout').onclick=()=>run(async()=>{await api('logout',{});auth(false);msg('Logged out');});
$('clear').onclick=()=>{cart.clear();renderCart();};
$('order').onclick=()=>run(async()=>{if(!signedIn)throw Error('Please log in');let j=await api('orders',{items:[...cart.values()].map(({p,q})=>({id:p.id,quantity:q}))});cart.clear();renderCart();msg(j.message);});
$('history').onclick=()=>run(async()=>{let rows=await api('orders');$('orders').replaceChildren();for(const r of rows)line($('orders'),`#${r.id} — ${r.name} × ${r.quantity} — $${r.unit_price} each`);if(!rows.length)line($('orders'),'No orders yet');});
run(async()=>{let s=await api('session');auth(s.authenticated);for(const p of await api('products')){let box=document.createElement('article');box.className='product';line(box,p.name);line(box,p.description);let price=document.createElement('strong');price.textContent='$'+p.price;box.append(price);let button=document.createElement('button');button.textContent='Add to cart';button.onclick=()=>{let q=(cart.get(p.id)?.q||0)+1;if(q<=99)cart.set(p.id,{p,q});renderCart();};box.append(button);$('products').append(box);}renderCart();});
