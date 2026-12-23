"use strict";
(() => {
  const appURL = document.currentScript.src;
  const asset = path => new URL(path,appURL).href;
  const {metadata,tiles} = QC_REFERENCE;
  const records = new Map(tiles.map(tile=>[tile.id,tile]));
  const {construct,normals} = window.QCrystalGeneration;
  const letters = "ABCD";
  const fmt = number => (Math.abs(number)<0.0005 ? 0 : number).toFixed(3);
  const tuple = values => "(" + values.map(fmt).join(", ") + ")";
  const points = coords => coords.map(p=>p.join(",")).join(" ");
  const line = (a,b,cls) => `<line x1="${a[0]}" y1="${a[1]}" x2="${b[0]}" y2="${b[1]}" class="${cls}"/>`;
  const dotAt = (p,r,cls) => `<circle cx="${p[0]}" cy="${p[1]}" r="${r}" class="${cls}"/>`;
  const label = (p,text,cls="") => `<text x="${p[0]}" y="${p[1]}" class="${cls}">${text}</text>`;
  const polygon = (p,cls) => `<polygon points="${points(p)}" class="${cls}"/>`;
  const mean = coords => coords[0].map((_,i)=>coords.reduce((s,p)=>s+p[i],0)/coords.length);
  function cornerMarks(coords, selected) {
    const center=mean(coords);
    return coords.map((p,i)=>{
      const dx=p[0]-center[0], dy=p[1]-center[1], len=Math.hypot(dx,dy)||1;
      return dotAt(p,i===selected?5.5:3,i===selected?"chosen":"vertex")+
        label([p[0]+dx*13/len,p[1]+dy*13/len+4],letters[i],"letter");
    }).join("");
  }
  function drawGrid(tile,model,family) {
    const ink=["family-a","family-b"];
    let faint="", active="";
    normals.forEach(([x,y],i)=>{
      const coordinate=model.levels[i];
      for(let k=Math.floor(coordinate)-3;k<=Math.ceil(coordinate)+3;k++){
        const d=k-coordinate, center=[140+80*x*d,100-80*y*d];
        const ends=[-1,1].map(sign=>[center[0]-sign*y*230,center[1]-sign*x*230]);
        const which=tile.strips.findIndex(s=>s.family===i && s.multiple===k);
        if(which<0) faint+=line(...ends,i===family?"grid-parallel":"gridline");
        else active+=line(...ends,ink[which]);
      }
    });
    return faint+active+dotAt([140,100],5,"chosen");
  }
  function drawPatch(tile,model,selected,pair) {
    const xy=([x,y])=>[140+(x-tile.center[0])*59,100-(y-tile.center[1])*59];
    const neighbors=tile.neighbors.map(id=>polygon(records.get(id).vertices.map(xy),"neighbor")).join("");
    const [x,y]=metadata.window_origin,[width,height]=metadata.window_size;
    const bounds=[[x,y],[x+width,y],[x+width,y+height],[x,y+height]].map(xy);
    const corners=model.corners.map(c=>xy(c.xy));
    const segments=pair===0?[[0,1],[3,2]]:pair===1?[[0,3],[1,2]]:[];
    const guides=segments.map(([i,j])=>{
      const a=corners[i], b=corners[j], v=b.map((x,k)=>x-a[k]);
      return line(a.map((x,k)=>x-4*v[k]),b.map((x,k)=>x+4*v[k]),"extension")+
        line(a,b,"selected-edge");
    }).join("");
    return neighbors+polygon(corners,"physical")+polygon(bounds,"crop")+guides+
      dotAt([140,100],2.6,"midpoint")+cornerMarks(corners,selected);
  }
  function drawInternal(model,selected,yaw,pitch) {
    const cs=Math.cos(yaw),sn=Math.sin(yaw),cp=Math.cos(pitch),sp=Math.sin(pitch);
    const project=([x,y,z])=>[cs*x-sn*z, -(cp*y-sp*(sn*x+cs*z))];
    const ws=model.corners.map(c=>c.w), center=mean(ws);
    const coords=ws.map(w=>project(w.map((v,i)=>v-center[i])).map((v,i)=>[145,98][i]+v*102));
    const axes=["w₁","w₂","w₃"].map((name,i)=>{
      const unit=[0,0,0]; unit[i]=1;
      const p=project(unit).map((v,j)=>[40,152][j]+v*23);
      return line([40,152],p,"axis")+label([p[0]+(p[0]<40?-6:6),p[1]+(p[1]<152?-4:10)],name,"axis-text");
    }).join("");
    return polygon(coords,"internal")+cornerMarks(coords,selected)+axes;
  }
  class TileConstruction extends HTMLElement {
    connectedCallback() {
      if(this.shadowRoot) return;
      const root=this.attachShadow({mode:"open"});
      const requested=new URLSearchParams(location.search).get("tile");
      const initialId=requested!==null && /^\d+$/.test(requested) && records.has(+requested)?+requested:2971;
      root.innerHTML=`<link rel="stylesheet" href="${asset("generation.css")}"><section>
        <header><h3>Tile construction</h3><form><label>Tile ID <input type="number" min="0" max="${Math.max(...records.keys())}" step="1" required></label><button>Inspect</button></form></header>
        <div class="examples" aria-label="Example tiles"><span>Try a tile</span><button data-tile="2971">Thick interior</button><button data-tile="2972">Thin interior</button><button data-tile="2">Crop edge</button></div>
        <div class="views"><figure><figcaption>Pentagrid crossing <small>2D · generating plane</small></figcaption><svg id="grid" viewBox="0 0 280 200" role="img" aria-label="Five line families with the selected crossing highlighted"></svg><p id="lines"></p></figure>
        <figure><figcaption>Saved rhombus <small>2D · physical plane</small></figcaption><svg id="patch" viewBox="0 0 280 200" role="img" aria-label="Projected corners, saved neighbors and nearby crop edges"></svg><p id="neighbors"></p></figure>
        <figure><figcaption>Internal projection <small>3D · perpendicular space</small></figcaption><svg id="space" viewBox="0 0 280 200" tabindex="0" role="img" aria-label="Internal projections of the four corners. Drag or use arrow keys to rotate."></svg><p>Drag or use the arrow keys to rotate. <button id="reset">Reset angle</button></p></figure></div>
        <div class="parallel-panel"><q-tile-atlas parallel tile="${initialId}"></q-tile-atlas><p>Mint edges share the selected direction. Angles are measured from the physical x-axis modulo 180°. In the pentagrid, the corresponding lines run perpendicular to those edges. Dotted lines extend the matching sides of the enlarged rhombus.</p></div>
        <div class="inspector"><div class="corner-tools"><strong>Trace a corner</strong><div role="group" aria-label="Selected corner">${Array.from(letters,(l,i)=>`<button data-corner="${i}">${l}</button>`).join("")}</div></div>
        <div id="values" aria-live="polite"></div><p id="explain"></p></div>
        <details><summary>Follow the calculation and source files</summary><p id="math"></p><p id="window"></p><p>The phason calculation uses differences in internal coordinates between neighboring tiles. This face shows the internal coordinates of four corners of one tile. Depth here represents a mathematical coordinate. The physical tile lies in the plane.</p>
        <div class="sources"><a href="${asset("../library/evidence/verified/src/tilings/penrose_p3.py.html")}">Tile generation and adjacency</a> · <a href="${asset("../library/evidence/verified/src/energy/phason_strain.py.html")}">Phason calculation</a> · <a href="${asset("../library/evidence/verified/configs/phason_calibration.json")}">Projection matrices</a></div></details></section>`;
      const el=id=>root.getElementById(id), input=root.querySelector("input"), space=el("space");
      const atlas=root.querySelector("q-tile-atlas");
      let tile,model,selected=0,family=records.get(initialId).strips[0].family,yaw=-0.55,pitch=0.4,drag=null,frame=0;
      const repaint=()=>{ space.innerHTML=drawInternal(model,selected,yaw,pitch); };
      function drawPhysical() {
        const pair=tile.strips.findIndex(strip=>strip.family===family);
        el("patch").innerHTML=drawPatch(tile,model,selected,pair);
      }
      function refresh() {
        drawPhysical();
        repaint();
        root.querySelectorAll("[data-corner]").forEach(b=>b.setAttribute("aria-pressed",String(+b.dataset.corner===selected)));
        const c=model.corners[selected];
        el("values").innerHTML=`<div><small>Corner ${letters[selected]} · lattice tag</small><code>[${c.n.join(", ")}]</code></div><div><small>Physical (x, y)</small><code>${tuple(c.xy)}</code></div><div><small>Internal (w₁, w₂, w₃)</small><code>${tuple(c.w)}</code></div>`;
      }
      function refreshFamily() {
        el("grid").innerHTML=drawGrid(tile,model,family);
        drawPhysical();
      }
      function inspect(id) {
        if(tile?.id===id)return;
        tile=records.get(id); model=construct(tile,metadata.offsets,QC_FLIP,QC_INTERNAL_BASIS);
        const [a,b]=tile.strips;
        input.value=tile.id;
        root.querySelectorAll("[data-tile]").forEach(btn=>btn.setAttribute("aria-pressed",String(+btn.dataset.tile===id)));
        el("lines").innerHTML=`<b class="ink-a">Family ${a.family} · line ${a.multiple}</b><br><b class="ink-b">Family ${b.family} · line ${b.multiple}</b>`;
        el("neighbors").textContent=`Tile ${id} · ${tile.type.toLowerCase()} · ${tile.neighbors.length} saved neighbors. ${tile.is_outer_edge?"Gold dashes mark the crop. ":""}The center dot is the midpoint.`;
        el("explain").textContent=`A is the saved tag. From A, subtract one in family ${a.family} to reach B, in family ${b.family} to reach D, or in both to reach C. The gold point follows your corner in both projections.`;
        el("math").textContent=`At crossing ${tuple(model.crossing)}, each family’s level is its unit normal dotted with the crossing, minus its offset. The two crossed lines supply their integer indices. Flooring the three other levels gives the remaining tag entries. Levels in family order are ${tuple(model.levels)}. Physical coordinates use M_par × n + origin. Internal coordinates use the transpose of M_perp × n.`;
        const [ox,oy]=metadata.window_origin,[sx,sy]=metadata.window_size;
        el("window").textContent=`The generator keeps a rhombus when its midpoint lies in ${ox} ≤ x < ${ox+sx} and ${oy} ≤ y < ${oy+sy}. Here the midpoint is ${tuple(tile.center)}. A dashed gold line marks any crop edge in view. Gray rhombi share a saved edge with this tile.`;
        refresh();
        el("grid").innerHTML=drawGrid(tile,model,family);
      }
      function select(id) {
        inspect(id);
        input.value=id;
        atlas.focusTile(id);
      }
      root.querySelector("form").onsubmit=e=>{e.preventDefault();const id=input.valueAsNumber;if(records.has(id))select(id);};
      root.addEventListener("click",e=>{
        if(e.target.hasAttribute("data-corner")){selected=+e.target.dataset.corner;refresh();}
        if(e.target.hasAttribute("data-tile"))select(+e.target.dataset.tile);
      });
      atlas.addEventListener("tile-inspect",event=>inspect(event.detail));
      atlas.addEventListener("edge-direction",event=>{family=event.detail;refreshFamily();});
      function rotate(dx,dy) {
        yaw+=dx; pitch=Math.max(-1.48,Math.min(1.48,pitch+dy));
        if(!frame)frame=requestAnimationFrame(()=>{frame=0;repaint();});
      }
      space.onpointerdown=e=>{if(e.button!==0||drag)return;drag={id:e.pointerId,x:e.clientX,y:e.clientY};space.setPointerCapture(e.pointerId);};
      space.onpointermove=e=>{if(drag?.id!==e.pointerId)return;rotate((e.clientX-drag.x)*0.012,(e.clientY-drag.y)*0.012);drag.x=e.clientX;drag.y=e.clientY;};
      space.onlostpointercapture=()=>{drag=null;};
      space.onkeydown=e=>{const d={ArrowLeft:[-.12,0],ArrowRight:[.12,0],ArrowUp:[0,-.12],ArrowDown:[0,.12]}[e.key];if(d){e.preventDefault();rotate(...d);}};
      el("reset").onclick=()=>{yaw=-.55;pitch=.4;repaint();};
      inspect(initialId);
    }
  }
  customElements.define("q-tile-construction",TileConstruction);
})();
