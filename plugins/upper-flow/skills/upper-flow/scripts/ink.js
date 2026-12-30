// Canvas 2D. Use design coordinates and set the output scale on ctx once.
function ink(ctx) {
  function generator(seed) {
    return () => {
      seed=(Math.imul(seed,1664525)+1013904223)>>>0;
      return seed/4294967296;
    };
  }

  function wash(path, [x1,y1,x2,y2], stops) {
    const gradient = ctx.createLinearGradient(x1,y1,x2,y2);
    for (const [at,color] of stops) gradient.addColorStop(at,color);
    ctx.save();
    ctx.fillStyle = gradient;
    ctx.fill(new Path2D(path));
    ctx.restore();
  }

  // Scatter small, tilted pools of pigment within a contour. Radii in design units.
  function marks(path, [left,top,width,height], count, rx, ry, angle, color, seed=1) {
    const random=generator(seed);
    ctx.save();
    ctx.clip(new Path2D(path));
    ctx.fillStyle = color;
    const opacity = ctx.globalAlpha;
    const dot = new Path2D();
    dot.ellipse(0,0,rx,ry,0,0,2*Math.PI);
    for (let i=0; i<count; i++) {
      ctx.save();
      ctx.translate(left+width*random(),top+height*random());
      ctx.rotate(angle+.6*(random()-.5));
      const scale = .25+random();
      ctx.scale(scale,scale);
      ctx.globalAlpha = opacity*(.25+.75*random());
      ctx.fill(dot);
      ctx.restore();
    }
    ctx.restore();
  }

  // Fit one line by its visible ink. Keep the aspect ratio and center the line.
  function line(text, font, [x,y,width,height], color) {
    ctx.save();
    ctx.font = font;
    ctx.textAlign = 'left';
    ctx.textBaseline = 'alphabetic';
    const m = ctx.measureText(text);
    const w = m.actualBoundingBoxLeft+m.actualBoundingBoxRight;
    const h = m.actualBoundingBoxAscent+m.actualBoundingBoxDescent;
    if (w>0 && h>0 && width>0 && height>0) {
      const scale = Math.min(width/w,height/h);
      ctx.translate(x+width/2,y+height/2);
      ctx.scale(scale,scale);
      ctx.fillStyle = color;
      ctx.fillText(text,m.actualBoundingBoxLeft-w/2,m.actualBoundingBoxAscent-h/2);
    }
    ctx.restore();
  }
  // A tapered paint load. Set the size and direction at a few pressure points.
  function brush(points, palette, seed=1) {
    if (!Array.isArray(points) || points.length<2 || !Array.isArray(palette) || !palette.length ||
        palette.some(c=>typeof c!=='string' || !c.trim())) throw Error('Supply a stroke and a palette');
    let radius=0;
    for (let i=0; i<points.length; i++) {
      const p=points[i], prev=points[i-1];
      if (!Array.isArray(p) || p.length!==3 || ![p[0],p[1],p[2]].every(Number.isFinite) || p[2]<0 ||
          (prev && p[0]===prev[0] && p[1]===prev[1])) throw Error('Use distinct [x,y,halfWidth] pressure points');
      radius=Math.max(radius,p[2]);
    }
    if (!radius) return;
    const random=generator(seed);
    // Sample the centre curve once. Width is interpolated without overshoot.
    const spine=[];
    for (let i=0; i<points.length-1; i++) {
      const a=points[Math.max(0,i-1)], b=points[i], c=points[i+1], d=points[Math.min(points.length-1,i+2)];
      for (let j=i?1:0; j<=12; j++) {
        const t=j/12, s=1-t;
        const at=k=>(1+2*t)*s*s*b[k]+(1+2*s)*t*t*c[k]+.5*s*t*(s*(c[k]-a[k])-t*(d[k]-b[k]));
        spine.push([at(0),at(1),s*b[2]+t*c[2]]);
      }
    }
    const samples=spine.map(([x,y,r],i)=>{
      const a=spine[Math.max(0,i-1)],b=spine[Math.min(i+1,spine.length-1)];
      const t=Math.atan2(b[1]-a[1],b[0]-a[0]);
      return [x,y,-r*Math.sin(t),r*Math.cos(t)];
    });
    function strand(offset, thickness, first, last) {
      const path=new Path2D();
      const edge=(i,k)=>{
        const [x,y,rx,ry]=samples[i];
        const t=(i-first)/(last-first);
        const u=offset+k*thickness*(1-.15*random())*(thickness<1?4*t*(1-t):1);
        path.lineTo(x+u*rx,y+u*ry);
      };
      for(let i=first;i<=last;i++)edge(i,1);
      for(let i=last;i>=first;i--)edge(i,-1);
      path.closePath();
      return path;
    }
    ctx.save();
    try {
      const last=samples.length-1, opacity=ctx.globalAlpha;
      const body=strand(0,1,0,last);
      ctx.fillStyle=palette[0];
      ctx.fill(body);
      if (palette.length===1) return;
      ctx.clip(body);
      const count=Math.min(80,Math.ceil(12+radius*1.6));
      for(let i=0;i<count;i++){
        const first=Math.floor(last*.7*random());
        const end=Math.min(last,first+2+Math.floor(last*(.15+.7*random())));
        ctx.globalAlpha=opacity*(.12+.53*random());
        ctx.fillStyle=palette[1+Math.floor((palette.length-1)*random())];
        ctx.fill(strand(2*random()-1,.025+.095*random(),first,end));
      }
    } finally {
      ctx.restore();
    }
  }

  return {wash,marks,line,brush};
}
