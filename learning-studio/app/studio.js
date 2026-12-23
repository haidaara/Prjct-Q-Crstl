"use strict";
(() => {
  const G=AtlasGeometry;
  const css = new URL("studio.css", document.currentScript.src).href;
  const constructionPage = new URL("../index.html", document.currentScript.src).href;
  const poreIds = new Set(QC_FOOTPRINTS.pore.ids), pinIds = new Set(QC_FOOTPRINTS.pin.ids);
  const rasters={};
  let parallelData;
  class TileAtlas extends HTMLElement {
    connectedCallback() {
      const shadow=this.shadowRoot || this.attachShadow({mode:"open"});
      shadow.innerHTML='<link rel="stylesheet" href="'+css+'">'+ATLAS_TEMPLATE;
      const abort=new AbortController();
      this.dispose=mount(this,shadow,abort);
    }
    disconnectedCallback() { this.dispose?.(); }
  }
  const tiles=QC_REFERENCE.tiles, index=G.buildIndex(tiles), example=index.tileById.get(2971);
  const domain={};
  for(const key of ["local_energy","bulk_energy","phason_energy"]){
    const values=tiles.map(t=>t[key]).filter(Number.isFinite);
    domain[key]=[Math.min(...values),Math.max(...values)];
  }
  const palette={THICK:"#427a82",THIN:"#93b297"};
  const fmt=(v,n=6)=>Number.isFinite(v)?v.toFixed(n):"unavailable";
  function getParallelData(){
    if(parallelData)return parallelData;
    const {indexEdges,normals}=QCrystalGeneration;
    parallelData=indexEdges(tiles).map((edges,i)=>{
      const [x,y]=normals[i];
      const angle=(Math.round(Math.atan2(y,x)*180/Math.PI)+180)%180;
      const path=new Path2D();
      for(const {a,b} of edges){path.moveTo(...a);path.lineTo(...b);}
      return {angle,path,count:edges.length};
    });
    return parallelData;
  }
  const shapes=new Map(tiles.map(tile=>{
    const path=new Path2D();
    tile.vertices.forEach(([x,y],i)=>i ? path.lineTo(x,y) : path.moveTo(x,y));
    path.closePath();
    return [tile.id,path];
  }));
  function mount(host,shadow,abort){
  const $=id=>shadow.getElementById(id);
  const initial=index.tileById.get(Number(host.getAttribute("tile") || 2971)) || example;
  const parallel=host.hasAttribute("parallel");
  const directions=parallel?getParallelData():null;
  let family=initial.strips[0].family;
  if(parallel){
    $("atlas-title").textContent="Parallel edges";
    $("layer-control").hidden=true;$("family-control").hidden=false;
    $("center-tile").hidden=false;$("construction-link").hidden=true;$("edge-pairs").hidden=false;
    $("ring").checked=false;
    $("family").replaceChildren(...directions.map(({angle},i)=>new Option(`Family ${i} · ${angle}°`,i)));
    $("family").value=family;
  }
  const map=$("map"), mini=$("mini"), ctx=map.getContext("2d"), mc=mini.getContext("2d");
  const base=document.createElement("canvas"), miniBase=document.createElement("canvas");
  const cam={x:initial.center[0],y:initial.center[1],z:55,w:1,h:1};
  let mcCam, dpr=1, dirty=true, miniDirty=true, pending=false, locked=null, hover=null;
  let fallback=initial, fitMode=host.hasAttribute("fit"), expanded=false, layer=parallel?"parallel":"type", lastCard="";
  const startLayer=host.getAttribute("layer") || "type";
  if(Array.from($("layer").options).some(o=>o.value===startLayer)) layer=startLayer;
  $("layer").value=layer;
  if(host.hasAttribute("details")){ $("record").hidden=false; $("details").setAttribute("aria-expanded","true"); locked=initial; }
  let pointerPosition=null, tipTile=null, scaleKey=null;
  function footprint(id){
    if(poreIds.has(id) && pinIds.has(id))return "Both layouts";
    if(poreIds.has(id))return "Pore layout";
    return pinIds.has(id)?"Pin layout":"Neither layout";
  }
  function fill(tile){
    if(parallel)return tile.type==="THICK"?"#25484b":"#31565a";
    if(layer==="boundary")return tile.is_outer_edge?"#e8b265":"#477b77";
    if(layer==="footprints")return {"Both layouts":"#ba95d0","Pore layout":"#eda95f","Pin layout":"#8cc9ac","Neither layout":"#3f626e"}[footprint(tile.id)];
    if(layer==="type")return palette[tile.type];
    const [lo,hi]=domain[layer], p=hi>lo?G.clamp((tile[layer]-lo)/(hi-lo),0,1):0;
    const stops=[[41,74,88],[99,181,154],[245,193,115]];
    const start=p<.5?0:1, t=start===0?2*p:2*p-1;
    return "rgb("+stops[start].map((a,i)=>Math.round(a+(stops[start+1][i]-a)*t)).join(",")+")";
  }
  function refreshLegend(){
    $("overlay-note").hidden=layer!=="footprints";
    if(parallel){
      $("legend").textContent=`Family ${family} · ${directions[family].angle}° · ${directions[family].count.toLocaleString("en-US")} edges`;
      $("legend").classList.add("parallel-key");
    }else if(layer==="footprints"){
      $("overlay-note").textContent="Two archived layouts on clean geometry. Energy and neighbor readouts refer to the clean tile.";
      $("legend").innerHTML='<span style="color:#eda95f">■ Pore</span> · <span style="color:#8cc9ac">■ Pin</span> · <span style="color:#ba95d0">■ Both</span> · Neither';
    }else if(layer==="boundary")$("legend").innerHTML='<span style="color:#e8b265">■ Crop edge</span> · Interior';
    else if(layer==="type")$("legend").innerHTML='<span class="legend-items"><span><i style="background:#427a82"></i>Thick</span><span><i style="background:#93b297"></i>Thin</span></span>';
    else {const [lo,hi]=domain[layer];$("legend").innerHTML='<span class="legend-items">'+fmt(lo,3)+' <i class="gradient" style="width:54px"></i> '+fmt(hi,3)+' · model units</span>';}
  }
  function schedule(repaint=false){dirty=dirty||repaint;if(!pending){pending=true;requestAnimationFrame(paint);}}
  function sizeCanvas(c,w,h){c.width=Math.max(1,Math.round(w*dpr));c.height=Math.max(1,Math.round(h*dpr));}
  function resize(){
    const r=map.getBoundingClientRect(),m=mini.getBoundingClientRect();if(r.width<1||r.height<1)return;
    const ratio=Math.min(2,window.devicePixelRatio||1);
    if(cam.w===r.width && cam.h===r.height && mcCam?.w===m.width && mcCam?.h===m.height && ratio===dpr)return;
    const first=cam.w===1;
    dpr=Math.min(2,window.devicePixelRatio||1);cam.w=r.width;cam.h=r.height;
    if(first)cam.z=Math.min(cam.w/10.5,cam.h/6.8);
    if(fitMode)Object.assign(cam,G.fit(index.bounds,cam.w,cam.h));
    sizeCanvas(map,cam.w,cam.h);sizeCanvas(base,cam.w,cam.h);
    sizeCanvas(mini,m.width,m.height);sizeCanvas(miniBase,m.width,m.height);
    mcCam=G.fit(index.bounds,m.width,m.height,3);miniDirty=true;clearHover();schedule(true);
  }
  function poly(context,c,t){
    context.beginPath();
    t.vertices.forEach(([x,y],i)=>{const p=G.project(c,x,y);if(!i)context.moveTo(...p);else context.lineTo(...p);});
    context.closePath();
  }
  function drawBase(c,canvas,overview){
    const con=canvas.getContext("2d");
    con.setTransform(dpr,0,0,dpr,0,0);con.fillStyle="#10292e";con.fillRect(0,0,c.w,c.h);
    if(overview || c.z*dpr<=20){
      // At a patch-wide scale, pan and zoom one raster instead of repainting 4,406 paths.
      const mode=parallel?"parallel":"atlas";
      const rasterKey=parallel?family:layer;
      if(rasters[mode]?.key!==rasterKey){
        const image=document.createElement("canvas");image.width=image.height=1536;
        const view=G.fit(index.bounds,1536,1536,3), ink=image.getContext("2d");
        ink.setTransform(view.z,0,0,-view.z,768-view.z*view.x,768+view.z*view.y);
        ink.lineWidth=0.035;ink.strokeStyle="#203f45";
        for(const tile of tiles){ink.fillStyle=fill(tile);ink.fill(shapes.get(tile.id));ink.stroke(shapes.get(tile.id));}
        if(parallel)traceDirection(ink,.065);
        rasters[mode]={key:rasterKey,image,view};
      }
      const {image,view}=rasters[mode], topLeft=G.project(c,...G.world(view,0,0));
      con.drawImage(image,...topLeft,image.width*c.z/view.z,image.height*c.z/view.z);
      return;
    }
    const [xl,yt]=G.world(c,0,0),[xr,yb]=G.world(c,c.w,c.h);
    con.setTransform(dpr*c.z,0,0,-dpr*c.z,dpr*(c.w/2-c.z*c.x),dpr*(c.h/2+c.z*c.y));
    con.lineWidth=Math.min(1.15/c.z,.032);con.strokeStyle="#203f45";
    for(const t of tiles){
      const b=index.boxById.get(t.id);if(b[2]<xl||b[0]>xr||b[3]<yb||b[1]>yt)continue;
      con.fillStyle=fill(t);con.fill(shapes.get(t.id));con.stroke(shapes.get(t.id));
    }
    if(parallel)traceDirection(con,1.9/c.z);
  }
  function traceDirection(context,width){
    context.lineWidth=width;
    context.strokeStyle="#8fe5c9";
    context.stroke(directions[family].path);
  }
  function traceTileEdges(tile){
    if(!tile.strips.some(strip=>strip.family===family))return;
    const {measuredEdge}=QCrystalGeneration;
    ctx.beginPath();
    tile.vertices.forEach((a,i)=>{
      const b=tile.vertices[(i+1)%4];
      if(measuredEdge(a,b).family!==family)return;
      ctx.moveTo(...G.project(cam,...a));
      ctx.lineTo(...G.project(cam,...b));
    });
    ctx.lineWidth=3;ctx.strokeStyle="#a9f6db";ctx.stroke();
  }
  function overlay(t,color,width,dash=[]){
    if(!t)return;
    ctx.save();poly(ctx,cam,t);ctx.strokeStyle=color;ctx.lineWidth=width;ctx.setLineDash(dash);ctx.stroke();ctx.restore();
  }
  function displayTile(){return locked||hover||fallback;}
  function paint(){
    pending=false;if(!mcCam || abort.signal.aborted)return;
    if(pointerPosition)updateHover();
    if(dirty){drawBase(cam,base,false);dirty=false;}
    if(miniDirty){drawBase(mcCam,miniBase,true);miniDirty=false;}
    ctx.setTransform(1,0,0,1,0,0);ctx.drawImage(base,0,0);
    ctx.setTransform(dpr,0,0,dpr,0,0);
    const t=displayTile();
    if(t){
      if($("ring").checked) for(const id of t.neighbors)overlay(index.tileById.get(id),"#d8ebd5",1.6,[4,2]);
      overlay(t,"#ffcf79",parallel?2.4:3.5);
      if(parallel)traceTileEdges(t);
      if(hover && hover!==t)overlay(hover,"#fff9e8",2.8);
      if(cam.z>31){
        const [x,y]=G.project(cam,...t.center);
        ctx.font="bold 12px Consolas, monospace";ctx.textAlign="center";ctx.textBaseline="middle";
        const w=ctx.measureText(String(t.id)).width;ctx.fillStyle="#132e30e8";ctx.fillRect(x-w/2-4,y-8,w+8,16);ctx.fillStyle="#fff5d5";ctx.fillText(String(t.id),x,y);
      }
    }
    mc.setTransform(1,0,0,1,0,0);mc.drawImage(miniBase,0,0);mc.setTransform(dpr,0,0,dpr,0,0);
    const a=G.project(mcCam,...G.world(cam,0,0)),b=G.project(mcCam,...G.world(cam,cam.w,cam.h));
    const l=G.clamp(a[0],1,mcCam.w-1),r=G.clamp(b[0],1,mcCam.w-1),top=G.clamp(a[1],1,mcCam.h-1),bot=G.clamp(b[1],1,mcCam.h-1);
    mc.fillStyle="#f5d68b28";mc.fillRect(l,top,r-l,bot-top);mc.strokeStyle="#ffdc86";mc.lineWidth=1.4;mc.strokeRect(l,top,r-l,bot-top);
    if(t){const p=G.project(mcCam,...t.center);mc.beginPath();mc.arc(...p,2,0,2*Math.PI);mc.fillStyle="#fff7cf";mc.fill();}
    const target=60/cam.z, order=Math.pow(10,Math.floor(Math.log10(target)));
    const unit=[5,2,1].find(n=>n*order<=target)*order;
    if(scaleKey!==cam.z) $("scale").innerHTML='<i style="width:'+unit*cam.z+'px"></i>'+Number(unit.toPrecision(2))+(unit===1?' unit':' units');
    scaleKey=cam.z;card(t);
  }
  function field(label,value){const row=document.createElement("div");row.className="field";const dt=document.createElement("dt"),dd=document.createElement("dd");dt.textContent=label;dd.textContent=value;row.append(dt,dd);return row;}
  function rows(el,pairs){const list=document.createElement("dl");list.append(...pairs.map(p=>field(...p)));el.replaceChildren(list);}
  let lastInspected;
  function card(t){
    const mode=locked?"Locked":hover?"Hover":"Inspect";
    const cache=t.id+mode+layer+family+$("record").hidden;if(lastCard===cache)return;lastCard=cache;
    $("mode").textContent=mode;$("tile-title").textContent="Tile "+t.id;
    $("construction-link").href=constructionPage+"?tile="+t.id+"#construction";
    $("tile-sub").textContent=(t.type==="THICK"?"Thick":"Thin")+" rhombus · "+t.boundary_kind.replaceAll("_"," ")+" · "+(t.immobile?"immobile":"mobile");
    const fields=[["Center (x, y)",t.center.map(x=>fmt(x)).join(", ")],["Local energy",fmt(t.local_energy)]];
    if(parallel){
      fields.push(["Edge directions",t.strips.map(({family})=>`${directions[family].angle}°`).join(" · ")]);
      const pair=t.strips.findIndex(strip=>strip.family===family);
      $("edge-pairs").querySelectorAll("button").forEach(b=>b.setAttribute("aria-pressed",String(+b.dataset.pair===pair)));
      $("pair-summary").textContent=pair>=0?`Two sides of this tile follow family ${family}.`:`This tile has no sides in family ${family}.`;
      if(lastInspected!==t.id){lastInspected=t.id;host.dispatchEvent(new CustomEvent("tile-inspect",{detail:t.id}));}
    }else fields.push(["Bulk energy",fmt(t.bulk_energy)],["Phason energy",fmt(t.phason_energy)]);
    rows($("fields"),fields);
    $("neighbors").replaceChildren(...t.neighbors.map(id=>{const b=document.createElement("button");b.textContent=id;b.setAttribute("aria-label","Inspect neighbor "+id);b.onclick=()=>select(id,true);return b;}));
    const scores=t.neighbors.map(id=>index.tileById.get(id)?.local_energy).filter(Number.isFinite);
    $("mean").textContent="Mean local energy · "+(scores.length?fmt(scores.reduce((a,b)=>a+b,0)/scores.length):"unavailable")+" across "+scores.length+" neighbors";
    $("unlock").textContent=locked?"Unlock tile":"Lock tile";
    if($("record").hidden)return;
    rows($("extra"),[["Lattice corner",t.lattice_coords.join(", ")],["Strip family / multiple",t.strips.map(s=>s.family+" / "+s.multiple).join(" · ")],["Stored geometry class",t.vertex_class],["Energy class",t.energy_class],["Growth status",t.growth_status],["Eligible flag",String(t.flippable)],["Missing bonds",t.missing_bonds],["Weighted surface",fmt(t.surface_contribution)],...t.vertices.map((v,i)=>["Vertex "+(i+1),v.map(x=>fmt(x)).join(", ")])]);
    $("raw").textContent=JSON.stringify(t,null,2);
    $("extra").firstChild.prepend(field("Display fill",fill(t)));
    if(layer==="footprints")$("extra").firstChild.prepend(field("Archived footprint",footprint(t.id)));
  }
  function clearHover(){hover=null;pointerPosition=null;tipTile=null;$("tip").hidden=true;}
  function point(e,el=map){const r=el.getBoundingClientRect();return [e.clientX-r.left,e.clientY-r.top];}
  function inspect(p){pointerPosition=p;schedule();}
  function updateHover(){
    const p=pointerPosition;
    hover=index.pick(...G.world(cam,...p));
    const tip=$("tip");
    tip.hidden=!hover;
    if(!hover)return;
    if(!locked)fallback=hover;
    if(hover!==tipTile){
      const summary=document.createElement("strong"), coords=document.createElement("div");
      summary.textContent="#"+hover.id+" · "+hover.type.toLowerCase()+" · E "+fmt(hover.local_energy,4);
      coords.textContent=parallel
        ? "Edge directions · "+hover.strips.map(({family})=>`${directions[family].angle}°`).join(" / ")
        : hover.center.map(x=>fmt(x,3)).join(", ")+" · "+hover.boundary_kind.replaceAll("_"," ");
      tip.replaceChildren(summary,coords);tipTile=hover;
    }
    tip.style.transform="translate("+G.clamp(p[0]+12,4,cam.w-224)+"px,"+G.clamp(p[1]+12,4,cam.h-60)+"px)";
  }
  function select(id,center){
    const tile=index.tileById.get(id);if(!tile)return;
    locked=tile;fallback=tile;clearHover();$("search-status").textContent="";
    if(center){cam.x=tile.center[0];cam.y=tile.center[1];cam.z=Math.max(cam.z,Math.min(cam.w/10.5,cam.h/6.8));fitMode=false;}
    schedule(center);
  }
  function unlock(){if(locked)fallback=locked;locked=null;clearHover();schedule();}
  function limitPan(){const b=index.bounds;cam.x=G.clamp(cam.x,b[0],b[2]);cam.y=G.clamp(cam.y,b[1],b[3]);}
  function zoom(factor,p=[cam.w/2,cam.h/2]){
    const fit=G.fit(index.bounds,cam.w,cam.h);
    G.zoomAt(cam,...p,factor,fit.z,Math.max(220,fit.z*20));fitMode=false;clearHover();schedule(true);
  }
  function fit(){Object.assign(cam,G.fit(index.bounds,cam.w,cam.h));fitMode=true;clearHover();schedule(true);}
  $("plus").onclick=()=>zoom(1.4);$("minus").onclick=()=>zoom(1/1.4);$("fit").onclick=fit;
  $("layer").onchange=e=>{layer=e.target.value;miniDirty=true;refreshLegend();schedule(true);};
  function selectFamily(value){
    if(family===value)return;
    family=value;$("family").value=family;miniDirty=true;refreshLegend();schedule(true);
    host.dispatchEvent(new CustomEvent("edge-direction",{detail:family}));
  }
  if(parallel){
    $("family").onchange=e=>selectFamily(+e.target.value);
    $("edge-pairs").querySelectorAll("button").forEach(b=>{b.onclick=()=>{
      const tile=displayTile();
      select(tile.id,false);
      selectFamily(tile.strips[+b.dataset.pair].family);
    };});
    $("center-tile").onclick=()=>{
      const tile=displayTile();
      select(tile.id,true);
    };
  }
  $("search").onsubmit=e=>{e.preventDefault();const value=$("tile-id").value.trim();
    if(!/^\d+$/.test(value)||!index.tileById.has(Number(value))){$("search-status").textContent="Choose a tile ID from 0 to 4405.";return;}
    select(Number(value),true);};
  $("unlock").onclick=()=>locked?unlock():select(displayTile().id,false);
  $("details").onclick=()=>{if($("record").hidden&&!locked)select(displayTile().id,false);$("record").hidden=!$("record").hidden;$("details").setAttribute("aria-expanded",String(!$("record").hidden));schedule();};
  host.focusTile=id=>select(id,true);
  $("ring").onchange=()=>schedule();
  mini.onclick=e=>{const [x,y]=G.world(mcCam,...point(e,mini));cam.x=x;cam.y=y;limitPan();fitMode=false;clearHover();schedule(true);};
  // Adapted from Cosmic Juniors' RoverViewer.zoomWithWheel and captured pointer tracking.
  map.addEventListener("wheel",e=>{if(e.ctrlKey||!e.deltaY)return;e.preventDefault();
    const unit=e.deltaMode===1?16:e.deltaMode===2?240:1;
    const delta=G.clamp(e.deltaY*unit,-240,240),p=point(e);
    zoom(Math.exp(-delta*.0015),p);if(e.pointerType!=="touch")inspect(p);
  },{passive:false});
  const pointers=new Map();let moved=false;
  map.onpointerdown=e=>{if(e.button!==0||pointers.size>=2)return;const p=point(e);
    e.preventDefault();
    map.focus({preventScroll:true});
    if(!pointers.size)moved=false;else moved=true;
    pointers.set(e.pointerId,{start:p,now:p});map.setPointerCapture(e.pointerId);};
  map.onpointermove=e=>{const p=point(e),rec=pointers.get(e.pointerId);
    if(!rec){if(!pointers.size&&e.pointerType!=="touch")inspect(p);return;}
    const prior=rec.now;rec.now=p;
    if(pointers.size===2){
      const other=[...pointers.values()].find(v=>v!==rec).now;
      const old=Math.hypot(prior[0]-other[0],prior[1]-other[1]),now=Math.hypot(p[0]-other[0],p[1]-other[1]);
      if(old>4&&now>4){
        const oldMid=[(prior[0]+other[0])/2,(prior[1]+other[1])/2],newMid=[(p[0]+other[0])/2,(p[1]+other[1])/2];
        zoom(now/old,oldMid);cam.x-=(newMid[0]-oldMid[0])/cam.z;cam.y+=(newMid[1]-oldMid[1])/cam.z;limitPan();
      }return;
    }
    if(!moved && Math.hypot(p[0]-rec.start[0],p[1]-rec.start[1])<4)return;
    const from=moved?prior:rec.start;moved=true;
    map.classList.add("drag");cam.x-=(p[0]-from[0])/cam.z;cam.y+=(p[1]-from[1])/cam.z;limitPan();fitMode=false;clearHover();schedule(true);
  };
  map.onpointerup=e=>{if(!pointers.has(e.pointerId))return;
    if(!moved){const tile=index.pick(...G.world(cam,...point(e)));if(tile)select(tile.id,false);else unlock();}
    pointers.delete(e.pointerId);if(!pointers.size)map.classList.remove("drag");};
  function releasePointer(e){pointers.delete(e.pointerId);if(!pointers.size)map.classList.remove("drag");}
  map.onpointercancel=releasePointer;
  const options={signal:abort.signal};
  // A browser may report capture loss with the primary button still down. Finish
  // that drag through document events, including a release outside the canvas.
  map.onlostpointercapture=e=>{if(!e.buttons)releasePointer(e);};
  document.addEventListener("pointermove",e=>{if(e.target!==map && pointers.has(e.pointerId))map.onpointermove(e);},options);
  document.addEventListener("pointerup",e=>{if(e.target!==map)releasePointer(e);},options);
  document.addEventListener("pointercancel",releasePointer,options);
  window.addEventListener("blur",()=>{pointers.clear();map.classList.remove("drag");},options);
  map.onpointerleave=()=>{if(!pointers.size){clearHover();schedule();}};
  map.onkeydown=e=>{
    if(e.key==="Home")fit();else if(e.key==="+"||e.key==="=")zoom(1.4);else if(e.key==="-")zoom(1/1.4);
    else if(e.key==="Escape"&&locked){unlock();e.stopPropagation();}
    else if(e.key.startsWith("Arrow")){const step=65/cam.z;
      if(e.key==="ArrowRight")cam.x+=step;if(e.key==="ArrowLeft")cam.x-=step;if(e.key==="ArrowUp")cam.y+=step;if(e.key==="ArrowDown")cam.y-=step;
      limitPan();fitMode=false;clearHover();schedule(true);
    }else return;e.preventDefault();
  };
  const dialog=$("expanded");
  function restoreViewer(){
    if(!expanded)return;expanded=false;$("viewer-slot").append($("atlas"));
    $("expand").innerHTML='<span aria-hidden="true">⛶</span> Expand atlas';$("expand").focus({preventScroll:true});resize();
  }
  $("expand").onclick=()=>{
    if(expanded){dialog.close();return;}
    expanded=true;dialog.append($("atlas"));dialog.showModal();$("expand").textContent="↙  Return to article";$("expand").focus();resize();
  };
  dialog.addEventListener("close",restoreViewer);
  dialog.addEventListener("click",e=>{if(e.target!==dialog)return;const r=dialog.getBoundingClientRect();
    if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)dialog.close();});
  refreshLegend();
  const observer=new ResizeObserver(resize);
  observer.observe($("stage"));window.addEventListener("resize",resize,options);resize();
  return ()=>{observer.disconnect();abort.abort();if(dialog.open)dialog.close();};
  }
  customElements.define("q-tile-atlas",TileAtlas);
})();
