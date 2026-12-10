"use strict";
// All model coordinates stay in the snapshot's Cartesian frame. Only this camera flips y.
window.AtlasGeometry = (() => {
  const clamp = (x, lo, hi) => Math.max(lo, Math.min(hi, x));
  const bounds = (points) => points.reduce((b, [x,y]) =>
    [Math.min(b[0],x),Math.min(b[1],y),Math.max(b[2],x),Math.max(b[3],y)],
    [Infinity,Infinity,-Infinity,-Infinity]);
  function contains(points,x,y) {
    // Convex rhombi. Include the perimeter and resolve shared-edge ties by ID.
    let positive=false, negative=false;
    for(let i=0;i<points.length;i++) {
      const [ax,ay]=points[i], [bx,by]=points[(i+1)%points.length];
      const cross=(bx-ax)*(y-ay)-(by-ay)*(x-ax);
      if(cross>1e-9) positive=true;
      if(cross< -1e-9) negative=true;
      if(positive && negative) return false;
    }
    return true;
  }
  function buildIndex(tiles) {
    const cells=new Map(), tileById=new Map(), boxById=new Map();
    for(const tile of tiles) {
      tileById.set(tile.id,tile);
      const b=bounds(tile.vertices);boxById.set(tile.id,b);
      for(let x=Math.floor(b[0]-1e-9);x<=Math.floor(b[2]+1e-9);x++)
        for(let y=Math.floor(b[1]-1e-9);y<=Math.floor(b[3]+1e-9);y++) {
          const key=x+","+y;
          if(!cells.has(key)) cells.set(key,[]);
          cells.get(key).push(tile);
        }
    }
    function pick(x,y) {
      const list=cells.get(Math.floor(x)+","+Math.floor(y))||[];
      let match=null;
      for(const tile of list) if(contains(tile.vertices,x,y) && (!match || tile.id<match.id)) match=tile;
      return match;
    }
    return {tileById,boxById,pick,bounds:bounds(tiles.flatMap(t=>t.vertices))};
  }
  function project(cam,x,y){return [(x-cam.x)*cam.z+cam.w/2,(cam.y-y)*cam.z+cam.h/2];}
  function world(cam,px,py){return [cam.x+(px-cam.w/2)/cam.z,cam.y-(py-cam.h/2)/cam.z];}
  function fit(box,w,h,pad=10){return {w,h,x:(box[0]+box[2])/2,y:(box[1]+box[3])/2,
    z:Math.max(0.01,Math.min((w-2*pad)/(box[2]-box[0]),(h-2*pad)/(box[3]-box[1])))};}
  function zoomAt(cam,px,py,factor,min,max) {
    const [x,y]=world(cam,px,py);cam.z=clamp(cam.z*factor,min,max);
    cam.x=x-(px-cam.w/2)/cam.z;cam.y=y+(py-cam.h/2)/cam.z;
  }
  return {buildIndex,project,world,fit,zoomAt,clamp};
})();
