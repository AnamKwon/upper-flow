"""Finds broken layout that is easy to look past: python3 layout.py index.html
Optional: python3 layout.py index.html --together '.choice' '.result'
TOGETHER reports selector matches, full rectangles in the viewport, unobstructed centre hits,
hidden counts, minimum displayed width and height in CSS pixels, and excursion beyond the viewport.
With --together, edgeMisses counts in-view elements missing a hit near each edge midpoint.
Reports update after scrolling settles. A miss is a clue: inspect overlays, clipping, hit regions
and pointer-events in the actual view. These five samples cannot rule out partial obstruction.
LAYOUT blocked lists visible control centres hit by unrelated floating layers. Try the next action while a status message is visible.
Contrast is an estimate for opaque sRGB text against solid backgrounds. Check other surfaces visually.
Like LAYOUT, this diagnostic uses
console.error so capture tools show it even when they suppress informational logs.
Confirm clipping and legibility visually.
Writes a copy, _layout.html, that checks itself. Capture the copy at 1280, 390 and 360 wide, whole page, and after opening each dialog or step, with the browser command you already use.
Every finding is outlined in red with a number on the picture and written to the browser console as LAYOUT (n) ... . Fix the cause in the source page, then run it again. Delete _layout.html at the end."""
import json, os, re, sys
JS = r"""<script>(()=>{
const selectors = []/*__TOGETHER__*/;
const identify=node=>node.id?'#'+node.id:node.localName+(node.classList[0]?'.'+node.classList[0]:'');
const inspectControls=()=>{
  const blocked=[];
  for(const control of document.querySelectorAll('button,a[href],input,select,textarea,[role="button"],[contenteditable="true"]')){
    if(control.matches(':disabled')||control.closest('[inert],[aria-hidden="true"]'))continue;
    if(control.checkVisibility&&!control.checkVisibility({opacityProperty:true,visibilityProperty:true}))continue;
    const r=control.getBoundingClientRect(), x=r.left+r.width/2, y=r.top+r.height/2;
    if(r.width<3||r.height<3||x<0||x>=innerWidth||y<0||y>=innerHeight)continue;
    const front=document.elementFromPoint(x,y);
    if(!front||control.contains(front)||front.closest('label')?.control===control)continue;
    if(front.closest('dialog[open],[aria-modal="true"]')&&!control.closest('dialog[open],[aria-modal="true"]'))continue;
    for(let layer=front;layer&&!layer.contains(control);layer=layer.parentElement){
      if(!['fixed','sticky'].includes(getComputedStyle(layer).position))continue;
      blocked.push({control:identify(control),overlay:identify(layer)});
      break;
    }
  }
  if(self.__layBlocked?.length&&!blocked.length)console.error('LAYOUT blocked centres cleared at '+innerWidth+' px');
  if(blocked.length&&JSON.stringify(blocked)!==JSON.stringify(self.__layBlocked))
    console.error('LAYOUT blocked centres at '+innerWidth+' px '+JSON.stringify(blocked.slice(0,8)));
  self.__layBlocked=blocked;
};
const sample=()=>{
  inspectControls();
  if(!selectors.length)return
  const sizeOrNull=n=>Number.isFinite(n)?Math.round(n*100)/100:null
  const items = selectors.map(selector=>{
    let nodes;
    try { nodes = document.querySelectorAll(selector) }
    catch { return {selector,error:'invalid selector'} }
    const missed={};
    let inside=0, centres=0, hidden=0, outside=0, minWidth=Infinity, minHeight=Infinity;
    for(const node of nodes){
      const r=node.getBoundingClientRect();
      if(!r.width || !r.height || (node.checkVisibility && !node.checkVisibility({opacityProperty:true,visibilityProperty:true}))){
        hidden++;
        continue;
      }
      minWidth=Math.min(minWidth,r.width)
      minHeight=Math.min(minHeight,r.height)
      const over=Math.max(-r.left,-r.top,r.right-innerWidth,r.bottom-innerHeight);
      if(over>0){outside=Math.max(outside,over);continue}
      inside++;
      const front=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);
      if(front && node.contains(front))centres++;
      for(const [edge,x,y] of [['top',.5,.05],['bottom',.5,.95],['left',.05,.5],['right',.95,.5]]){
        const hit=document.elementFromPoint(r.left+r.width*x,r.top+r.height*y);
        if(!hit || !node.contains(hit))missed[edge]=(missed[edge]||0)+1;
      }
    }
    return {selector,total:nodes.length,inside,centres,hidden,
            ...(Object.keys(missed).length?{edgeMisses:missed}:{}),outsidePx:Math.ceil(outside),
            minWidth:sizeOrNull(minWidth),minHeight:sizeOrNull(minHeight)};
  });
  const summary=JSON.stringify({width:innerWidth,height:innerHeight,items});
  if(summary!==self.__layTogether){self.__layTogether=summary;console.error('TOGETHER '+summary)}
}
{
  let pending;
  const later=()=>{clearTimeout(pending);pending=setTimeout(sample,140)}
  addEventListener('scroll',later,{capture:true,passive:true})
  addEventListener('resize',later)
  addEventListener('change',later,true)
  addEventListener('input',later,true)
  const status='[role="status"],[role="alert"],[aria-live]';
  new MutationObserver(changes=>{
    if(changes.some(c=>c.target.closest?.(status)||Array.from(c.addedNodes).some(e=>e.matches?.(status))))later();
  }).observe(document.body,{subtree:true,childList:true,attributes:true,attributeFilter:['hidden','class','style']})
}
const run=()=>{document.querySelectorAll('[data-lay]').forEach(e=>e.remove());
sample();
const W=innerWidth,out=[],vis=e=>{if(!e.checkVisibility||!e.checkVisibility({opacityProperty:true,visibilityProperty:true}))return false;const r=e.getBoundingClientRect();return r.width>1&&r.height>1},say=(e,r,m)=>{if(out.some(o=>o.e===e&&o.k===m.slice(0,9)))return;out.push({e,k:m.slice(0,9),r,m})};
const nm=e=>'"'+(e.textContent||'').trim().replace(/\s+/g,' ').slice(0,24)+'"',box=n=>{const g=document.createRange();g.selectNodeContents(n);return g.getBoundingClientRect()};
const T=[];for(const e of document.querySelectorAll('body *')){if(e.closest('svg,script,style,noscript,[data-lay]')||!vis(e))continue;const own=[...e.childNodes].filter(n=>n.nodeType===3&&n.textContent.trim());if(own.length){const r=box(e);if(r.width>1&&r.bottom+scrollY>0&&r.right>0&&r.left<W)T.push({e,r})}
 if(e.hasAttribute('hidden'))say(e,e.getBoundingClientRect(),'hidden element is visible (a display rule overrides [hidden]): '+nm(e))}
function luminance(rgb){
  const m=/^rgb\((\d+), (\d+), (\d+)\)$/.exec(rgb)
  if(!m)return null
  const [r,g,b]=m.slice(1).map(x=>x/255).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4)
  return .2126*r+.7152*g+.0722*b
}
function contrast(e,s){
  const ink=luminance(s.color)
  if(ink===null || s.textShadow!=='none' || e.closest(':disabled'))return
  let paper=null
  for(let q=e;q;q=q.parentElement){
    const o=getComputedStyle(q)
    if(o.opacity!=='1' || o.mixBlendMode!=='normal' || o.filter!=='none')return
    if(paper!==null)continue
    if(o.backgroundImage!=='none')return
    if(o.backgroundColor==='rgba(0, 0, 0, 0)')continue
    paper=luminance(o.backgroundColor)
    if(paper===null)return
  }
  if(paper===null)return
  return (Math.max(ink,paper)+.05)/(Math.min(ink,paper)+.05)
}
for(const {e,r} of T){const s=getComputedStyle(e),fixed=e.closest('[aria-hidden=true]');if(fixed)continue;
 let q=e,scroll=false;while(q&&q!==document.body){const o=getComputedStyle(q);if(/auto|scroll|hidden|clip/.test(o.overflowX)&&q.scrollWidth>q.clientWidth+2)scroll=true;q=q.parentElement}
 if(!scroll&&(r.left<12||r.right>W-12))say(e,r,`text touches the screen edge (${Math.round(Math.min(r.left,W-r.right))} px left): ${nm(e)} - look for a padding shorthand that resets the side padding`);
 if(/hidden|clip/.test(s.overflowX+s.overflowY)&&(e.scrollWidth>e.clientWidth+2||e.scrollHeight>e.clientHeight+4)&&s.textOverflow!=='ellipsis')say(e,r,'text is cut off: '+nm(e));
 const ratio=contrast(e,s),size=parseFloat(s.fontSize),goal=size>=24||size>=56/3&&Number(s.fontWeight)>=700?3:4.5
 if(ratio<goal)say(e,r,`check text contrast ${ratio.toFixed(2)}:1 below ${goal}:1 for ${nm(e)}`)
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
    if len(sys.argv) != 2 and not (len(sys.argv) >= 4 and sys.argv[2] == '--together'):
        sys.exit(__doc__)
    selectors = json.dumps(sys.argv[3:]).replace('<', '\\u003c')
    JS = JS.replace('[]/*__TOGETHER__*/', selectors)
    s = open(sys.argv[1], encoding='utf-8').read(); o = os.path.join(os.path.dirname(sys.argv[1]), '_layout.html')
    ends = list(re.finditer(r'</body\s*>', s, re.I|re.ASCII))
    i = ends[-1].start() if ends else len(s)
    open(o, 'w', encoding='utf-8').write(s[:i] + JS + s[i:]); print('wrote', o, '- capture it at 1280, 390 and 360 wide, whole page, and read the LAYOUT line and the red boxes')
