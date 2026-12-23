"use strict";
// Reconstruct each recorded rhombus with the maximal-corner convention of lattice_corners.
window.QCrystalLift = (() => {
  function project(n, fixture) {
    return fixture.projection.map((row, i) =>
      row.reduce((total, weight, j) => total + weight*n[j], fixture.origin[i]));
  }

  function matchFace(tile, fixture) {
    const matches = [];
    for (let a=0; a<5; a++) for (let b=a+1; b<5; b++) {
      const corners = [[0,0],[1,0],[1,1],[0,1]].map(([u,v]) => {
        const n = tile.lattice_coords.slice();
        n[a]-=u; n[b]-=v;
        return n;
      });
      const projected = corners.map(n => project(n, fixture));
      const indices = tile.vertices.map(([x,y]) =>
        projected.findIndex(([px,py]) => Math.hypot(px-x, py-y) < 2e-6));
      if (!indices.includes(-1) && new Set(indices).size===4) {
        matches.push({id:tile.id, families:[a,b], corners:indices.map(i=>corners[i]), vertices:tile.vertices});
      }
    }
    if (matches.length!==1) throw Error("Cannot uniquely reconstruct tile "+tile.id);
    return matches[0];
  }

  function build(fixture) {
    const {replay} = fixture;
    const states = {};
    for (const key of ["before","after"]) {
      const faces = replay[key].map(t=>matchFace(t,fixture));
      const occurrences = new Map();
      for (const f of faces) for (const n of f.corners) {
        const k=n.join(",");
        occurrences.set(k,(occurrences.get(k)||0)+1);
      }
      const interior = [...occurrences].filter(([,count])=>count===3);
      if (occurrences.size!==7 || interior.length!==1) throw Error("Invalid lifted hexagon");
      const vertex = interior[0][0].split(",").map(Number);
      const xy = project(vertex,fixture);
      const recorded=replay[key+"Vertex"];
      if (recorded && Math.hypot(...xy.map((v,i)=>v-recorded[i]))>2e-6) throw Error("Interior projection mismatch");
      states[key]={faces, vertex, xy:recorded || xy};
    }
    const corners = [...new Map(Object.values(states).flatMap(s=>s.faces.flatMap(f=>
      f.corners.map(n=>[n.join(","),n])))).values()];
    const lower = Array.from({length:5},(_,i)=>Math.min(...corners.map(n=>n[i])));
    const span = lower.map((v,i)=>Math.max(...corners.map(n=>n[i]))-v);
    const axes = span.flatMap((delta,i)=>delta===1?[i]:[]);
    if (corners.length!==8 || axes.length!==3 || span.some(x=>x>1) ||
        axes.some(i=>states.before.vertex[i]===states.after.vertex[i])) throw Error("Expected opposite cube corners");
    return {states,corners,axes,lower,local:n=>axes.map(i=>n[i]-lower[i])};
  }
  // The flip engine updates geometry. Recover teaching tags from shared corners,
  // whose integer coordinates must agree on both sides of a face.
  function replayRun(events, tiles, fixture) {
    const reference=new Map(tiles.map(t=>[t.id,t]));
    const changed=new Map();
    const close=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1])<2e-6;
    return events.map(event=>{
      const prior=new Map(changed);
      if(!event.trial)return {event,prior};
      const before=event.before.map(f=>{
        const tile=changed.get(f.id) || reference.get(f.id);
        if(!tile.vertices.every(v=>f.vertices.some(w=>close(v,w))))throw Error("Replay diverged before "+event.iteration);
        return {...f,lattice_coords:tile.lattice_coords};
      });
      const corners=before.flatMap(t=>matchFace(t,fixture).corners);
      const byKey=new Map();
      for(const n of corners){
        const k=n.join(",");
        if(!byKey.has(k))byKey.set(k,{n,count:0});
        byKey.get(k).count++;
      }
      const unique=[...byKey.values()];
      const interior=unique.find(c=>c.count===3);
      if(unique.length!==7 || !interior)throw Error("Missing interior at "+event.iteration);
      const opposite=interior.n.map((value,i)=>{
        const all=corners.map(n=>n[i]);
        return Math.min(...all)+Math.max(...all)-value;
      });
      const allowed=[opposite,...unique.filter(c=>c!==interior).map(c=>c.n)].map(n=>({n,xy:project(n,fixture)}));
      const after=event.trial.map(f=>{
        const indices=f.vertices.map(xy=>{
          const match=allowed.find(c=>close(c.xy,xy));
          if(!match)throw Error("Trial vertex projection mismatch at "+event.iteration);
          return match.n;
        });
        return {...f,lattice_coords:[0,1,2,3,4].map(i=>Math.max(...indices.map(n=>n[i])))};
      });
      const replay={ids:event.ids,before,after};
      const model=build({...fixture,replay});
      if(event.outcome==="accepted")for(const tile of after)changed.set(tile.id,tile);
      return {event,prior,replay,model};
    });
  }
  return {build,project,replayRun};
})();
