"""Finds broken layout that is easy to look past: python3 layout.py index.html
Writes a copy, _layout.html, that checks itself. Capture the copy at 1280, 390 and 360 wide, whole page, and after opening each dialog or step, with the browser command you already use.
Every finding is outlined in red with a number on the picture and written to the browser console as LAYOUT (n) ... . Fix the cause in the source page, then run it again. Delete _layout.html at the end."""
import os, re, sys
JS = r"""<script>(()=>{const run=()=>{document.querySelectorAll('[data-lay]').forEach(e=>e.remove());
const W=innerWidth,out=[],vis=e=>{if(!e.checkVisibility||!e.checkVisibility({opacityProperty:true,visibilityProperty:true}))return false;const r=e.getBoundingClientRect();return r.width>1&&r.height>1},say=(e,r,m)=>{if(out.some(o=>o.e===e&&o.k===m.slice(0,9)))return;out.push({e,k:m.slice(0,9),r,m})};
const nm=e=>'"'+(e.textContent||'').trim().replace(/\s+/g,' ').slice(0,24)+'"',box=n=>{const g=document.createRange();g.selectNodeContents(n);return g.getBoundingClientRect()};
const T=[];for(const e of document.querySelectorAll('body *')){if(e.closest('svg,script,style,noscript,[data-lay]')||!vis(e))continue;const own=[...e.childNodes].filter(n=>n.nodeType===3&&n.textContent.trim());if(own.length){const r=box(e);if(r.width>1&&r.bottom+scrollY>0&&r.right>0&&r.left<W)T.push({e,r})}
 if(e.hasAttribute('hidden'))say(e,e.getBoundingClientRect(),'hidden element is visible (a display rule overrides [hidden]): '+nm(e))}
for(const {e,r} of T){const s=getComputedStyle(e),fixed=e.closest('[aria-hidden=true]');if(fixed)continue;
 let q=e,scroll=false;while(q&&q!==document.body){const o=getComputedStyle(q);if(/auto|scroll|hidden|clip/.test(o.overflowX)&&q.scrollWidth>q.clientWidth+2)scroll=true;q=q.parentElement}
 if(!scroll&&(r.left<12||r.right>W-12))say(e,r,`text touches the screen edge (${Math.round(Math.min(r.left,W-r.right))} px left): ${nm(e)} - look for a padding shorthand that resets the side padding`);
 if(/hidden|clip/.test(s.overflowX+s.overflowY)&&(e.scrollWidth>e.clientWidth+2||e.scrollHeight>e.clientHeight+4)&&s.textOverflow!=='ellipsis')say(e,r,'text is cut off: '+nm(e));
 if(parseFloat(s.fontSize)<12)say(e,r,`text is ${parseFloat(s.fontSize)} px: ${nm(e)}`)}
for(let i=0;i<T.length;i++)for(let j=i+1;j<T.length&&T.length<1500;j++){const a=T[i],b=T[j];if(a.e.contains(b.e)||b.e.contains(a.e))continue;const pa=getComputedStyle(a.e.closest('header,nav,dialog,[style*=fixed]')||a.e).position,pb=getComputedStyle(b.e.closest('header,nav,dialog,[style*=fixed]')||b.e).position;if(/fixed|sticky/.test(pa+pb)||a.e.closest('dialog,[role=dialog]')!==b.e.closest('dialog,[role=dialog]'))continue;
 const x=Math.min(a.r.right,b.r.right)-Math.max(a.r.left,b.r.left),y=Math.min(a.r.bottom,b.r.bottom)-Math.max(a.r.top,b.r.top);if(x>4&&y>5)say(b.e,b.r,`text overlaps other text: ${nm(b.e)} over ${nm(a.e)}`);
 else if(x>20&&y>-5&&Math.max(parseFloat(getComputedStyle(a.e).fontSize),parseFloat(getComputedStyle(b.e).fontSize))>=30)say(b.e,b.r,`only ${Math.round(Math.max(0,-y))} px between a large line and the next text: ${nm(a.e)} / ${nm(b.e)}`)}
for(const e of document.querySelectorAll('section,footer,main>div,article')){if(!vis(e))continue;const r=e.getBoundingClientRect(),c=getComputedStyle(e);if(r.width<W*.9||r.height<120)continue;const t=T.filter(x=>e.contains(x.e));if(!t.length)continue;const top=Math.min(...t.map(x=>x.r.top))-r.top,bot=r.bottom-Math.max(...t.map(x=>x.r.bottom));const pv=e.previousElementSibling,nx=e.nextElementSibling,bg=q=>q?getComputedStyle(q).backgroundColor:'';
 if(top<14&&(bg(pv)!==c.backgroundColor||c.borderTopWidth!=='0px'))say(e,r,`section has no space above its text (${Math.round(top)} px): ${nm(e)}`);if(bot<14&&(bg(nx)!==c.backgroundColor||c.borderBottomWidth!=='0px'))say(e,r,`section has no space below its text (${Math.round(bot)} px): ${nm(e)}`)}
if(document.documentElement.scrollWidth>W+1)say(document.body,{left:0,top:0,width:W,height:4},`page is ${document.documentElement.scrollWidth-W} px wider than the screen`);
if(/^(ko|ja|zh)/.test(document.documentElement.lang)){const E=T.filter(({e})=>/^[A-Za-z0-9 ,.'’&\-—·:/]+$/.test(e.textContent.trim())&&(e.textContent.match(/[A-Za-z]{3,}/g)||[]).length>=2);if(E.length>2)say(E[0].e,E[0].r,`${E.length} decorative English lines on a page in another language: `+E.slice(0,6).map(x=>nm(x.e)).join(', '))}
const rank=['page is','text touc','text over','text is c','hidden el','section h','only','text is'],pos=o=>{const i=rank.findIndex(k=>o.m.startsWith(k));return i<0?9:i};out.sort((a,b)=>pos(a)-pos(b));
const G=[];for(const o of out){const g=G.find(x=>pos(x[0])===pos(o)&&pos(o)<9&&pos(o)!==5&&pos(o)!==6);g?g.push(o):G.push([o])}
out.slice(0,40).forEach((o,i)=>{const d=document.createElement('div');d.dataset.lay=1;d.style.cssText=`position:absolute;z-index:2147483647;pointer-events:none;border:2px solid #f00;left:${o.r.left+scrollX}px;top:${o.r.top+scrollY}px;width:${o.r.width}px;height:${o.r.height}px;margin:0`;d.innerHTML=`<b style="position:absolute;left:0;top:0;background:#f00;color:#fff;font:700 13px/16px sans-serif;padding:0 4px">${i+1}</b>`;document.body.append(d)});
const key=out.map(o=>o.m).join('|');if(key!==self.__lay){self.__lay=key;console.error(out.length?`LAYOUT at ${W} px: `+G.slice(0,12).map(g=>`(${out.indexOf(g[0])+1}) ${g[0].m}`+(g.length>1?` [and ${g.length-1} more: ${g.slice(1,5).map(x=>nm(x.e)).join(', ')}]`:'')).join(' ; '):`LAYOUT at ${W} px: nothing found`)}};
addEventListener('load',()=>setTimeout(run,350));addEventListener('click',()=>setTimeout(run,250),true)})()</script>"""
if __name__ == '__main__':
    if len(sys.argv) != 2: sys.exit(__doc__)
    s = open(sys.argv[1], encoding='utf-8').read(); o = os.path.join(os.path.dirname(sys.argv[1]), '_layout.html')
    i = s.lower().rfind('</body>'); i = len(s) if i < 0 else i
    open(o, 'w', encoding='utf-8').write(s[:i] + JS + s[i:]); print('wrote', o, '- capture it at 1280, 390 and 360 wide, whole page, and read the LAYOUT line and the red boxes')
