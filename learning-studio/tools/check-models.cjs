// Run with Node from any directory. Exercises the same geometry and fixtures as the browser.
const assert=require("node:assert/strict");
const fs=require("node:fs"),path=require("node:path"),vm=require("node:vm");
const root=path.resolve(__dirname,"..");
const context=vm.createContext({window:{}});
for(const file of ["data/reference.js","data/footprints.js","data/flip-fixture.js","data/generation-basis.js","data/mc-replay.js","data/mc-cooling.js","data/mc-pores.js","data/mc-pins.js","app/geometry.js","app/lift-geometry.js","app/generation-geometry.js","app/lesson-models.js"])
  vm.runInContext(fs.readFileSync(path.join(root,file),"utf8"),context,{filename:file});
const {tiles,footprints,fixture}=vm.runInContext("({tiles:QC_REFERENCE.tiles,footprints:QC_FOOTPRINTS,fixture:QC_FLIP})",context);
const {AtlasGeometry:G,QCrystalLift:L,QCrystalLessons:course}=context.window;
const index=G.buildIndex(tiles);
assert.equal(index.tileById.size,4406);
const calibration=JSON.parse(fs.readFileSync(path.join(root,"library/evidence/verified/configs/phason_calibration.json")));
const {offsets,basis}=vm.runInContext("({offsets:QC_REFERENCE.metadata.offsets,basis:QC_INTERNAL_BASIS})",context);
assert.equal(JSON.stringify(basis),JSON.stringify(calibration.M_perp));
assert.equal(JSON.stringify(fixture.projection),JSON.stringify(calibration.M_par));
assert.equal(JSON.stringify(fixture.origin),JSON.stringify(calibration.origin));
const {indexEdges,measuredEdge,normals,dot}=context.window.QCrystalGeneration;
const families=indexEdges(tiles);
assert.equal(families.flat().length,4*tiles.length-tiles.reduce((s,t)=>s+t.neighbors.length,0)/2);
const cross=(u,v)=>u[0]*v[1]-u[1]*v[0];
let maxPairError=0;
for(const tile of tiles){
  const {tag,corners}=context.window.QCrystalGeneration.construct(tile,offsets,fixture,basis);
  assert.equal(String(tag),String(tile.lattice_coords));
  const matched=corners.map(c=>tile.vertices.findIndex(p=>Math.hypot(p[0]-c.xy[0],p[1]-c.xy[1])<2e-6));
  assert(!matched.includes(-1) && new Set(matched).size===4);
  const saved=matched.map(i=>tile.vertices[i]);
  for(const [pair,i,j,k] of [[0,1,3,2],[1,3,1,2]]){
    const first=measuredEdge(saved[0],saved[i]),opposite=measuredEdge(saved[j],saved[k]);
    const family=tile.strips[pair].family;
    assert.equal(first.family,family);assert.equal(opposite.family,family);
    const error=Math.abs(cross(first.unit,opposite.unit));
    assert(error<3e-6 && dot(first.unit,opposite.unit)>0);
    assert(Math.abs(cross(first.unit,normals[family]))<2e-6);
    maxPairError=Math.max(error,maxPairError);
  }
  for(const c of corners)assert.equal(c.w.length,3);
}
console.log("Verified both opposite-edge pairs on every tile. Unique physical edges by family:",families.map(es=>es.length).join(", "),"Maximum angular mismatch:",Math.asin(maxPairError)*180/Math.PI,"degrees.");
for(let axis=0;axis<3;axis++){
  const column=basis.map(row=>row[axis]);
  for(const row of calibration.M_par)assert(Math.abs(row.reduce((s,x,i)=>s+x*column[i],0))<1e-10);
  for(let j=0;j<3;j++) assert(Math.abs(column.reduce((s,x,i)=>s+x*basis[i][j],0)-Number(axis===j))<1e-10);
}
console.log("Checked pentagrid tags and all four projected corners for every archived tile, plus the calibrated internal basis.");
for(const t of tiles)assert.equal(index.pick(...t.center)?.id,t.id);
const t=index.tileById.get(2971),n=index.tileById.get(2972);
const edge=t.vertices.filter(a=>n.vertices.some(b=>String(a)===String(b)));
const midpoint=edge[0].map((x,i)=>(x+edge[1][i])/2);
assert.equal(index.pick(...midpoint).id,2971);
for(const tile of [t,n])assert.equal(index.pick(...midpoint.map((x,i)=>x+(tile.center[i]-x)*1e-4)).id,tile.id);
assert.equal(index.pick(-100,-100),null);
assert.equal(new Set(footprints.pore.ids).size,481);assert.equal(new Set(footprints.pin.ids).size,418);
const model=L.build(fixture);
assert.equal(model.corners.length,8);
const perimeter=faces=>{
  const counts=new Map();
  for(const face of faces)face.corners.forEach((n,i)=>{
    const edge=[String(n),String(face.corners[(i+1)%4])].sort().join("|");
    counts.set(edge,1+(counts.get(edge)||0));
  });
  return [...counts].filter(([,v])=>v===1).map(([edge])=>edge).sort();
};
const before=perimeter(model.states.before.faces), after=perimeter(model.states.after.faces);
assert.equal(before.length,6);assert.deepEqual(before,after);
for(const face of model.states.before.faces){
  const reverse=model.states.after.faces.find(f=>f.id===face.id);
  assert.deepEqual(Array.from(face.families),Array.from(reverse.families));
}
assert(Math.abs(fixture.replay.afterEnergy-fixture.replay.beforeEnergy-fixture.replay.delta)<1e-10);
const cleanHash=vm.runInContext("QC_REFERENCE_HASH",context);
const traces=vm.runInContext("({replay:QC_MC_REPLAY,cooling:QC_MC_COOLING,pores:QC_MC_PORES,pins:QC_MC_PINS})",context);
for(const [name,trace] of Object.entries(traces)){
  assert.equal(trace.referenceSha256,cleanHash);
  const replay=L.replayRun(trace.events,tiles,fixture);
  let tracked=trace.initialEnergy;
  let accepted=0,rejected=0;
  const expandedTemps=trace.schedule?.flatMap(stage=>Array(stage.steps).fill(stage.temperature));
  const obstacle=name==="pores"?footprints.pore:name==="pins"?footprints.pin:null;
  const excluded=new Set(obstacle?.ids);
  const moveMask=new Set(trace.regions?.active);
  if(obstacle){
    assert.equal(trace.inputSha256,obstacle.sha256);
    assert(moveMask.size>0 && trace.regions.measurement.length>0);
    for(const id of [...moveMask,...trace.regions.measurement]){
      assert(index.tileById.has(id) && !excluded.has(id) && !index.tileById.get(id).immobile);
    }
  }
  if(expandedTemps){
    assert.equal(expandedTemps.length,replay.length);
    assert.equal(String(trace.schedule.map(stage=>stage.temperature)),"0.6,0.3,0.15,0.1");
  }
  for(const [i,step] of replay.entries()){
    const {event,model}=step;
    const temperature=event.temperature??trace.temperature;
    assert.equal(event.iteration,i+1);
    if(expandedTemps)assert.equal(temperature,expandedTemps[i]);
    if(obstacle)assert(event.ids.every(id=>moveMask.has(id) && !excluded.has(id)));
    if(model){
      assert.equal(perimeter(model.states.before.faces).length,6);
      assert.deepEqual(perimeter(model.states.before.faces),perimeter(model.states.after.faces));
    }
    if(event.delta!==undefined){
      assert(model);
      assert(Math.abs(event.probability-(event.delta<=0?1:Math.exp(-event.delta/temperature)))<1e-12);
      const keep=event.delta<=0 || event.draw<event.probability;
      assert.equal(event.outcome,keep?"accepted":"rejected");
      if(keep){accepted++;tracked+=event.delta;}else rejected++;
    }
    assert(Math.abs(tracked-event.trackedEnergy)<1e-9);
  }
  assert(Math.abs(tracked-trace.freshFinalEnergy)<1e-8);
  if(name==="replay")assert(accepted>0 && rejected>0);
  console.log(name, replay.length, "iterations with matching decisions, energy and lifted perimeters. Accepted:", accepted, "Metropolis rejections:", rejected);
}
const doc=fs.readFileSync(path.join(root,"library","field-guide.html"),"utf8");
const guide=JSON.parse(doc.match(/<script id="guide-data" type="application\/json">([\s\S]*?)<\/script>/)[1]);
assert.equal(guide.lessons.length,28);
for(const [key,p] of Object.entries(course.placements)){
  assert(guide.lessons.some(l=>l.id===key));if(p.options.tile)assert(index.tileById.has(p.options.tile));
}
console.log("Checked all 4,406 centers, a shared-edge tie, both footprints, 24 projected face vertices, both six-edge perimeters and "+Object.keys(course.placements).length+" lesson presets. Active axes: "+model.axes);
