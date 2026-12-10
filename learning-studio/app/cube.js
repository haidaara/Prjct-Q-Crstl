"use strict";
(() => {
  const styleURL=new URL("cube.css",document.currentScript.src).href;
  const historical=QCrystalLift.build(QC_FLIP);
  const colors=["#79b8a2","#e7bb77","#a29ece"];
  const svgNS="http://www.w3.org/2000/svg";
  function shape(name,attrs,text){
    const el=document.createElementNS(svgNS,name);
    for(const [key,value] of Object.entries(attrs))el.setAttribute(key,value);
    if(text!==undefined)el.textContent=text;
    return el;
  }
  const pointList=pts=>pts.map(p=>p.slice(0,2).join(",")).join(" ");
  const midpoint=pts=>[0,1].map(i=>pts.reduce((s,p)=>s+p[i],0)/pts.length);

  class FlipCube extends HTMLElement {
    connectedCallback(){
      const root=this.shadowRoot||this.attachShadow({mode:"open"});
      root.innerHTML='<link rel="stylesheet" href="'+styleURL+'"><section><header><h3>Lifted flip</h3><div class="switch" role="group" aria-label="Recorded endpoint"><button data-state="before">Before</button><button data-state="after">After</button></div></header><div class="views"><figure><figcaption>Integer cube <span>drag to rotate</span></figcaption><svg id="cube" viewBox="0 0 320 260" tabindex="0" role="img" aria-label="Rotatable cube. Use the arrow keys to rotate."></svg></figure><figure><figcaption>Physical projection <span>x, y</span></figcaption><svg id="plane" viewBox="0 0 320 260" role="img" aria-label="Three projected rhombi in the fixed hexagon"></svg></figure></div><div class="tools"><div id="tiles" aria-label="Highlight a tile"></div><button id="reset">Reset angle</button></div><p id="record" aria-live="polite"></p><p class="note">The dot marks the common interior corner. The cube uses three changing integer coordinates of the 5D lift. The recorded move has two discrete endpoints.</p></section>';
      const $=id=>root.getElementById(id), cube=$("cube"), plane=$("plane");
      let model=historical, replay=QC_FLIP.replay, bounds, scale;
      let state=this.getAttribute("endpoint")==="after"?"after":"before", active=replay.ids[0];
      let yaw=-.68, pitch=-.51, frame=0, drag=null;
      function fitProjection(){
        const xyAll=model.corners.map(n=>QCrystalLift.project(n,QC_FLIP));
        bounds=[0,1].map(i=>[Math.min(...xyAll.map(p=>p[i])),Math.max(...xyAll.map(p=>p[i]))]);
        scale=Math.min(255/(bounds[0][1]-bounds[0][0]),194/(bounds[1][1]-bounds[1][0]));
      }
      function physical([x,y]){return [160+(x-(bounds[0][0]+bounds[0][1])/2)*scale,130-(y-(bounds[1][0]+bounds[1][1])/2)*scale];}
      function perspective(point){
        const [x,y,z]=point.map(n=>n-.5);
        const u=Math.cos(yaw)*x+Math.sin(yaw)*z, v=-Math.sin(yaw)*x+Math.cos(yaw)*z;
        return [160+u*116,128-(Math.cos(pitch)*y-Math.sin(pitch)*v)*116,Math.sin(pitch)*y+Math.cos(pitch)*v];
      }
      function drawFace(surface,face,points){
        surface.append(shape("polygon",{points:pointList(points),fill:colors[replay.ids.indexOf(face.id)],"fill-opacity":face.id===active ? 0.94 : 0.62,stroke:face.id===active?"#fff3ba":"#203c40","stroke-width":face.id===active?3:1.5,"data-id":face.id}));
        if(surface===plane){
          const [x,y]=midpoint(points);
          surface.append(shape("text",{x,y,"data-id":face.id,"text-anchor":"middle","dominant-baseline":"middle",class:"id"},face.id));
        }
      }
      function drawCube(){
        frame=0;cube.replaceChildren();
        const points=model.corners.map(n=>model.local(n));
        const faces=model.states[state].faces.map(face=>{
          const pts=face.corners.map(n=>perspective(model.local(n)));
          return {face,pts,depth:pts.reduce((s,p)=>s+p[2],0)/4};
        }).sort((a,b)=>a.depth-b.depth);
        for(const a of points) for(let i=0;i<3;i++) if(a[i]===0){
          const b=a.slice();b[i]=1;
          const [x1,y1]=perspective(a),[x2,y2]=perspective(b);
          cube.append(shape("line",{x1,y1,x2,y2,stroke:"#93a9a9","stroke-dasharray":"3 3"}));
        }
        for(const f of faces)drawFace(cube,f.face,f.pts);
        const [cx,cy]=perspective(model.local(model.states[state].vertex));
        cube.append(shape("circle",{cx,cy,r:5.2,fill:"#173739",stroke:"white","stroke-width":2,"pointer-events":"none"}));
        // Axis key shares the cube camera, and uses the original zero-based lattice indices.
        for(let i=0;i<3;i++){
          const u=[0,0,0];u[i]=1;
          const a=perspective([0,0,0]), b=perspective(u), x2=49+(b[0]-a[0])*.22,y2=213+(b[1]-a[1])*.22;
          cube.append(shape("line",{x1:49,y1:213,x2,y2,stroke:colors[i],"stroke-width":2}));
          cube.append(shape("text",{x:49+(x2-49)*1.52,y:214+(y2-213)*1.52,fill:colors[i],"text-anchor":"middle",class:"axis"},"n"+model.axes[i]));
        }
      }
      function schedule(){if(!frame)frame=requestAnimationFrame(drawCube);}
      function drawState(){
        const endpoint=model.states[state],face=endpoint.faces.find(f=>f.id===active);
        plane.replaceChildren();
        for(const f of endpoint.faces) drawFace(plane,f,f.vertices.map(physical));
        const [cx,cy]=physical(endpoint.xy);
        plane.append(shape("circle",{cx,cy,r:5,fill:"#173739",stroke:"white","stroke-width":2,"pointer-events":"none"}));
        for(const b of root.querySelectorAll("[data-state]"))b.setAttribute("aria-pressed",String(b.dataset.state===state));
        for(const b of $("tiles").children)b.setAttribute("aria-pressed",String(Number(b.dataset.id)===active));
        const tile=replay[state].find(t=>t.id===active);
        const energy=replay[state+"Energy"];
        $("record").textContent="Tile "+active+" · families "+face.families.join(", ")+" · tile tag ["+tile.lattice_coords.join(", ")+"] · interior corner ["+endpoint.vertex.join(", ")+"] → ("+endpoint.xy.map(v=>v.toFixed(6)).join(", ")+")"+
          (Number.isFinite(energy)?" · endpoint E "+energy.toFixed(8)+" model units":"");
        schedule();
      }
      this.showTrial=(next,geometry,endpoint)=>{
        if(replay!==next){
          replay=next;model=geometry;active=replay.ids[0];
          fitProjection();
          renderTileButtons();
        }
        this.setEndpoint(endpoint);
      };
      this.setEndpoint=next=>{
        if(next!=="before" && next!=="after")return;
        state=next;drawState();
      };
      if(this.hasAttribute("follow-lab")){
        for(const b of root.querySelectorAll("[data-state]"))b.disabled=true;
        root.querySelector(".note").textContent="The flip lab controls the endpoint. Rotate the camera or select a tile to inspect the current stage.";
      }
      if(this.hasAttribute("follow-run")){
        root.querySelector(".switch").remove();
        root.querySelector(".note").textContent="The cube shows the three changing integer coordinates. The physical view shows the same three faces projected onto the tiling. Select a tile ID to follow its face.";
      }
      function pick(el){const id=Number(el?.dataset?.id);if(replay.ids.includes(id)){active=id;drawState();}}
      function renderTileButtons(){
        $("tiles").replaceChildren();
        for(const id of replay.ids){
          const b=document.createElement("button");b.dataset.id=id;b.textContent=id;b.onclick=()=>pick(b);$("tiles").append(b);
        }
      }
      plane.onclick=e=>pick(e.target);
      for(const b of root.querySelectorAll("[data-state]"))b.onclick=()=>{state=b.dataset.state;drawState();};
      $("reset").onclick=()=>{yaw=-.68;pitch=-.51;schedule();};
      cube.onpointerdown=e=>{if(e.button!==0 || drag)return;e.preventDefault();cube.focus({preventScroll:true});drag={id:e.pointerId,x:e.clientX,y:e.clientY,yaw,pitch,target:e.target,moved:false};cube.setPointerCapture(e.pointerId);};
      cube.onpointermove=e=>{if(!drag||e.pointerId!==drag.id)return;const dx=e.clientX-drag.x,dy=e.clientY-drag.y;drag.moved ||= Math.hypot(dx,dy)>3;if(drag.moved){yaw=drag.yaw+dx*.012;pitch=Math.max(-1.5,Math.min(1.5,drag.pitch+dy*.012));schedule();}};
      cube.onpointerup=e=>{if(drag?.id!==e.pointerId)return;if(!drag.moved)pick(drag.target);drag=null;};
      cube.onpointercancel=()=>{drag=null;};
      cube.onlostpointercapture=e=>{if(!e.buttons)drag=null;};
      cube.onkeydown=e=>{const delta={ArrowLeft:[-.14,0],ArrowRight:[.14,0],ArrowUp:[0,-.14],ArrowDown:[0,.14]}[e.key];if(delta){e.preventDefault();yaw+=delta[0];pitch=Math.max(-1.5,Math.min(1.5,pitch+delta[1]));schedule();}};
      this.stop=()=>cancelAnimationFrame(frame);
      fitProjection();
      renderTileButtons();
      drawState();
    }
    disconnectedCallback(){this.stop?.();}
  }
  customElements.define("q-flip-cube",FlipCube);
})();
