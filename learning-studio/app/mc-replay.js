"use strict";
(() => {
  const script = document.currentScript.src;
  const asset = path => new URL(path,script).href;
  const styleURL = new URL("mc-replay.css",script);
  styleURL.search = new URL(script).search;
  const tiles = QC_REFERENCE.tiles;
  const runs = {
    replay:{label:"Fixed-temperature reference", trace:QC_MC_REPLAY},
    cooling:{label:"Cooling · clean patch", trace:QC_MC_COOLING},
    pores:{label:"Cooling · pores", trace:QC_MC_PORES},
    pins:{label:"Cooling · pinned tiles", trace:QC_MC_PINS},
  };
  const prepared = new Map();
  const colors = ["#79b8a2","#e7bb77","#a29ece"];
  const phases = ["Selected","Trial flip","Result"];
  const outcomeLabel = {
    accepted:"Accepted", rejected:"Rejected · restored",
    "no-candidate":"No eligible cluster", "pre-decision-rejection":"Stopped before Metropolis",
  };
  const fmt = value => value.toFixed(4);
  let bounds;
  function prepare(key,run){
    if(!prepared.has(key)){
      const schedule=run.schedule||[{temperature:run.temperature,steps:run.events.length}];
      let offset=0;
      const stages=schedule.map((stage,i)=>{
        const start=offset;
        const end=offset+=stage.steps;
        const accepted=run.events.slice(start,end).filter(event=>event.outcome==="accepted").length;
        return {...stage,number:i+1,start,end,accepted};
      });
      const layout={
        removed:new Set(key==="pores"?QC_FOOTPRINTS.pore.ids:[]),
        pinned:new Set(key==="pins"?QC_FOOTPRINTS.pin.ids:[]),
        active:new Set(run.regions?.active),
        measurement:new Set(run.regions?.measurement),
        disks:run.obstacleMetadata?.positions?.map(([x,y],i)=>[x,y,run.obstacleMetadata.radii[i]])||[],
      };
      prepared.set(key,{stages,layout,steps:QCrystalLift.replayRun(run.events,tiles,QC_FLIP)});
    }
    return prepared.get(key);
  }
  function board(svg,step,phase,nearby,layout,layer) {
    const {event,prior}=step;
    const trial=event.trial && (phase===1 || (phase===2 && event.outcome==="accepted"));
    const patches=new Map((trial?event.trial:[]).map(tile=>[tile.id,tile]));
    const vertices=event.before?.flatMap(tile=>tile.vertices);
    let view=bounds;
    if(nearby && vertices?.length){
      const x=vertices.map(v=>v[0]), y=vertices.map(v=>v[1]);
      view=[Math.min(...x)-2.5,Math.min(...y)-2.5,Math.max(...x)+2.5,Math.max(...y)+2.5];
    }
    const camera=AtlasGeometry.fit(view,300,280,10);
    const active=[];
    const paths={patch:[],removed:[],pinned:[],region:[]};
    for(const tile of tiles){
      const geometry=patches.get(tile.id)||prior.get(tile.id)||tile;
      if(nearby && !geometry.vertices.some(([x,y])=>x>view[0]-1&&x<view[2]+1&&y>view[1]-1&&y<view[3]+1))continue;
      const points=geometry.vertices.map(point=>AtlasGeometry.project(camera,...point).map(v=>v.toFixed(2)).join(","));
      const i=event.ids.indexOf(tile.id);
      if(i>=0){
        active.push(`<polygon points="${points.join(" ")}" fill="${colors[i]}" class="active"/>`);
      }else{
        const kind=layout.removed.has(tile.id)?"removed":layout.pinned.has(tile.id)?"pinned":
          layout[layer]?.has(tile.id)?"region":"patch";
        paths[kind].push(`M${points.join("L")}Z`);
      }
    }
    let marker="";
    if(vertices?.length&&!nearby){
      const mid=[0,1].map(i=>vertices.reduce((s,v)=>s+v[i],0)/vertices.length);
      const [x,y]=AtlasGeometry.project(camera,...mid);
      marker=`<circle cx="${x}" cy="${y}" r="11"/>`;
    }
    const disks=layout.disks.map(([x,y,r])=>{
      const [cx,cy]=AtlasGeometry.project(camera,x,y);
      return `<circle class="pore-disk" cx="${cx}" cy="${cy}" r="${r*camera.z}"/>`;
    }).join("");
    svg.innerHTML=Object.entries(paths).map(([kind,parts])=>`<path d="${parts.join("")}" class="board-tiles ${kind}"/>`).join("")+
      disks+active.join("")+marker;
  }
  class MonteCarloReplay extends HTMLElement {
    connectedCallback(){
      const query=new URLSearchParams(location.search).get("run");
      this.showRun(Object.hasOwn(runs,query)?query:this.getAttribute("run"));
    }
    showRun(requested,iteration=0){
      this.stop?.();
      const key=Object.hasOwn(runs,requested)?requested:"replay";
      const {label,trace:run}=runs[key];
      const {steps,stages,layout}=prepare(key,run);
      const root=this.shadowRoot||this.attachShadow({mode:"open"});
      bounds??=AtlasGeometry.buildIndex(tiles).bounds;
      const accepted=run.events.filter(event=>event.outcome==="accepted").length;
      const rejected=run.events.filter(event=>event.outcome==="rejected").length;
      const screened=steps.length-accepted-rejected;
      const regionControls=run.regions?.active?.length
        ? '<label>Overlay <select id="overlay"><option value="">Obstacles</option><option value="active">Move mask</option><option value="measurement">Measurement region</option></select></label>' : "";
      const layoutDescription=key==="pores"?`Dark cells are the ${layout.removed.size} removed tiles. The dashed circles show the recorded pore radii.`:
        key==="pins"?`Green cells are the ${layout.pinned.size} pinned tiles.`:"";
      root.innerHTML=`<link rel="stylesheet" href="${styleURL.href}"><section>
        <header><div><h3>Monte Carlo replay</h3><p>${steps.length} iterations · ${accepted} accepted · ${rejected} rejected at Metropolis${screened?` · ${screened} stopped before Metropolis`:""}</p></div><button id="play">Play run</button></header>
        <div class="run-controls"><label>Run <select id="run">${Object.entries(runs).map(([id,entry])=>`<option value="${id}"${id===key?" selected":""}>${entry.label}</option>`).join("")}</select></label>${regionControls}</div>
        ${stages.length>1?`<div id="stages" role="group" aria-label="Cooling stages">${stages.map(stage=>`<button data-stage="${stage.number}" data-start="${stage.start}"><strong>T = ${stage.temperature}</strong><small>Steps ${stage.start+1}–${stage.end} · ${stage.accepted}/${stage.steps} accepted</small></button>`).join("")}</div>`:""}
        <div class="control"><button id="prev" aria-label="Previous iteration">←</button><label class="scrub">Iteration <output id="position"></output><input id="slider" type="range" min="1" max="${steps.length}" value="1" aria-label="Iteration"></label><button id="next" aria-label="Next iteration">→</button>
        <label>Speed <select id="speed"><option value="1520">½×</option><option value="760" selected>1×</option><option value="380">2×</option></select></label></div>
        <div id="timeline" role="group" aria-label="Jump to a recorded iteration">${steps.map(({event},i)=>`<button data-index="${i}" class="${event.outcome}" title="Iteration ${i+1} · ${outcomeLabel[event.outcome]}" aria-label="Iteration ${i+1}, ${outcomeLabel[event.outcome]}">${i+1}</button>`).join("")}</div>
        <div class="phase" role="group" aria-label="Stage within iteration">${phases.map((name,i)=>`<button data-phase="${i}">${name}</button>`).join("")}</div>
        <div class="analysis"><figure><figcaption><strong>Physical patch</strong><button id="extent" aria-pressed="false">Zoom to cluster</button></figcaption><svg id="board" viewBox="0 0 300 280" role="img" aria-label="Current tiling and the proposed three-tile cluster"></svg><p id="map-legend"${layoutDescription?"":" hidden"}></p></figure>
        <div><q-flip-cube follow-run></q-flip-cube><p id="missing" hidden>The engine recorded no flip geometry for this iteration.</p></div></div>
        <div class="decision" aria-live="polite"><h4 id="status"></h4><dl id="readouts"></dl><p id="reason"></p></div>
        <details><summary>Run settings and source</summary><p>${label} · seed ${run.seed} · Python ${run.python}. ${stages.length>1?"This teaching run uses the configured temperatures with an even step budget.":"This run holds the temperature constant."} The recorder uses the phase 2 energy configuration with optional verification checks disabled during sampling.</p>
        ${layoutDescription?`<p>The region functions selected ${layout.active.size.toLocaleString("en-US")} tiles for the move mask and ${layout.measurement.size.toLocaleString("en-US")} tiles for measurement on the initial layout. Each selection follows those tile IDs during playback. The run starts from the archived obstacle layout.</p>`:""}
        <p>The final tracked energy was ${fmt(run.events.at(-1).trackedEnergy)}, and a fresh final recomputation gave ${fmt(run.freshFinalEnergy)}.</p>
        <p>Playback timing represents Monte Carlo iterations. Each flip is a discrete change between two geometries. The cube uses three changing axes of the five-coordinate integer lift. Its teaching labels are reconstructed from the saved corners.</p>
        <p><a href="${asset("../library/evidence/desktop-baseline/src/simulation/mc_engine.py.html")}">Monte Carlo engine</a> · <a href="${asset("../library/evidence/desktop-baseline/src/simulation/flip_engine.py.html")}">Flip engine</a> · <a href="${asset("../library/evidence/desktop-baseline/src/obstacle_healing/regions.py.html")}">Region functions</a> · <a href="${asset("../tools/record_mc.py")}">Trace recorder</a> · <a href="${asset(`../data/mc-${key}.js`)}">Recorded trace</a></p></details></section>`;
      const el=id=>root.getElementById(id);
      const cube=root.querySelector("q-flip-cube");
      const slider=el("slider");
      let index=Math.min(iteration,steps.length-1), phase=0, timer, playing=false, nearby=false, layer="";
      function render(){
        const step=steps[index], {event}=step;
        const stage=stages[(event.stage||1)-1];
        const finished=phase===2;
        const endpoint=phase===1||finished&&event.outcome==="accepted"?"after":"before";
        slider.value=index+1;
        el("position").textContent=`${index+1} / ${steps.length}`;
        el("prev").disabled=index===0;el("next").disabled=index===steps.length-1;
        el("play").textContent=playing?"Pause":"Play run";
        for(const control of root.querySelectorAll("[data-index],[data-phase]")){
          const selected=control.dataset.index!==undefined?+control.dataset.index===index:+control.dataset.phase===phase;
          control.setAttribute("aria-pressed",String(selected));
        }
        for(const control of root.querySelectorAll("[data-stage]")){
          control.setAttribute("aria-pressed",String(+control.dataset.stage===stage.number));
        }
        el("extent").setAttribute("aria-pressed",String(nearby));
        el("extent").textContent=nearby?"Fit patch":"Zoom to cluster";
        el("extent").disabled=!event.before;
        board(el("board"),step,phase,nearby,layout,layer);
        const overlayExplanation=layer==="active"
          ? ` Violet marks the ${layout.active.size.toLocaleString("en-US")} IDs allowed into the move search.`
          : layer==="measurement"
            ? ` Violet marks the ${layout.measurement.size.toLocaleString("en-US")} IDs used for the experiment’s defect counts.`
            : "";
        el("map-legend").textContent=layoutDescription+overlayExplanation;
        cube.hidden=!step.replay;el("missing").hidden=Boolean(step.replay);
        if(step.replay)cube.showTrial(step.replay,step.model,endpoint);
        const current=finished?event.trackedEnergy:run.events[index-1]?.trackedEnergy??run.initialEnergy;
        const stats=[
          ["Temperature (model units)",event.temperature??run.temperature],
          ["Eligible clusters",event.candidates],["Chosen tile IDs",event.ids.join(" · ")||"None"],
          ["Trial ΔE",phase>0 && event.delta!==undefined?fmt(event.delta):"—"],
          ["Acceptance probability",phase>0 && event.probability!==undefined?fmt(event.probability):"—"],
          ["Random draw",finished&&event.draw!=null?fmt(event.draw):"—"],
          ["Tracked patch energy",fmt(current)],
        ];
        el("readouts").innerHTML=stats.map(([name,value])=>`<div><dt>${name}</dt><dd>${value}</dd></div>`).join("");
        el("status").textContent=`Iteration ${index+1} · ${finished?outcomeLabel[event.outcome]:phases[phase]}`;
        el("reason").textContent=phase===0?(event.ids.length?"The engine samples one cluster from the current list of eligible three-tile hexagons.":"The candidate list is empty, so the engine skips the move."):
          phase===1?(event.guard==="pore-disk"?"The trial reaches the pore-disk check before any energy-based decision.":
            step.replay?"The engine tries the new geometry and computes its change in energy.":"This iteration has no trial geometry to display."):
          event.outcome==="accepted"?(event.delta<=0?"The energy change is zero or negative. The trial becomes the state for the next iteration.":"The draw falls below the acceptance probability. The trial becomes the state for the next iteration."):
          event.outcome==="rejected"?"The draw reaches or exceeds the acceptance probability. The original geometry returns.":
          event.guard==="pore-disk"?"The trial failed the pore-disk constraint before the Metropolis decision. The original geometry returns.":
          "The engine leaves the patch unchanged.";
      }
      function pause(){playing=false;clearTimeout(timer);}
      function jump(iteration,stage=0){pause();index=iteration;phase=stage;render();}
      function schedule(){
        timer=setTimeout(()=>{
          if(phase<2)phase++;
          else if(index<steps.length-1){index++;phase=0;}
          if(index===steps.length-1 && phase===2)pause();
          render();
          if(playing)schedule();
        },+el("speed").value);
      }
      el("play").onclick=()=>{
        if(playing){pause();render();return;}
        if(index===steps.length-1 && phase===2){index=0;phase=0;}
        playing=true;render();schedule();
      };
      el("speed").onchange=()=>{if(playing){clearTimeout(timer);schedule();}};
      el("prev").onclick=()=>jump(index-1);
      el("next").onclick=()=>jump(index+1);
      slider.oninput=()=>jump(+slider.value-1);
      el("extent").onclick=()=>{nearby=!nearby;render();};
      el("run").onchange=event=>{
        this.showRun(event.target.value,index);
        root.getElementById("run").focus({preventScroll:true});
      };
      if(el("overlay"))el("overlay").onchange=event=>{layer=event.target.value;render();};
      for(const control of root.querySelectorAll("[data-stage]"))control.onclick=()=>jump(+control.dataset.start);
      for(const control of root.querySelectorAll("[data-index]"))control.onclick=()=>jump(+control.dataset.index);
      for(const control of root.querySelectorAll("[data-phase]"))control.onclick=()=>jump(index,+control.dataset.phase);
      this.stop=pause;
      render();
    }
    disconnectedCallback(){this.stop?.();}
  }
  customElements.define("q-mc-replay",MonteCarloReplay);
})();
