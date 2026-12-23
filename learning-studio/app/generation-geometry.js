"use strict";
window.QCrystalGeneration = (() => {
  const normals = Array.from({length:5}, (_, i) => {
    const angle = 2 * Math.PI * i / 5;
    return [Math.cos(angle), -Math.sin(angle)];
  });
  const dot = (a,b) => a.reduce((sum,x,i) => sum+x*b[i],0);
  function measuredEdge(a,b) {
    const dx=b[0]-a[0], dy=b[1]-a[1], length=Math.hypot(dx,dy);
    const unit=[dx/length,dy/length];
    const alignment=normals.map(n=>Math.abs(dot(unit,n)));
    const family=alignment.indexOf(Math.max(...alignment));
    const angle=(Math.atan2(dy,dx)*180/Math.PI+180)%180;
    return {family,unit,angle};
  }
  function indexEdges(tiles) {
    const edges=new Map(),byFamily=normals.map(()=>[]);
    for(const tile of tiles) tile.vertices.forEach((a,i)=>{
      const b=tile.vertices[(i+1)%4];
      const key=[a.join(","),b.join(",")].sort().join("|");
      if(edges.has(key))return;
      const edge={a,b,...measuredEdge(a,b)};
      edges.set(key,edge);
      byFamily[edge.family].push(edge);
    });
    return byFamily;
  }
  function construct(tile, offsets, fixture, basis) {
    const [a,b] = tile.strips;
    const [ax,ay] = normals[a.family], [bx,by] = normals[b.family];
    const p = a.multiple + offsets[a.family], q = b.multiple + offsets[b.family];
    const determinant = ax*by-ay*bx;
    const crossing = [(p*by-ay*q)/determinant,(ax*q-p*bx)/determinant];
    const levels = normals.map((u,i) => dot(u,crossing)-offsets[i]);
    const tag = levels.map(Math.floor);
    // The two exact line indices are known, independent of numerical roundoff.
    tag[a.family] = a.multiple;
    tag[b.family] = b.multiple;
    const corners = [[0,0],[1,0],[1,1],[0,1]].map(([u,v]) => {
      const n = tag.slice();
      n[a.family] -= u;
      n[b.family] -= v;
      const xy = window.QCrystalLift.project(n,fixture);
      const w = [0,1,2].map(j => n.reduce((sum,value,i) => sum+value*basis[i][j],0));
      return {n,xy,w};
    });
    return {crossing,levels,tag,corners};
  }
  return {construct,normals,dot,measuredEdge,indexEdges};
})();
