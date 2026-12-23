"use strict";
// Lesson keys come from the guide's curriculum. A placement specifies only the question and starting view.
window.QCrystalLessons = (() => {
  const atlas = (prompt, options={}) => ({tag:"q-tile-atlas", prompt, options});
  const cube = (prompt, options={}) => ({tag:"q-flip-cube", prompt, options});
  const replay = (prompt,options={}) => ({tag:"q-mc-replay",prompt,options});
  const placements = {
    penrose: atlas("Find a thick rhombus and a thin one, then cross a shared edge using the neighbor buttons."),
    generation: {tag:"q-tile-construction", options:{}, prompt:"Trace a strip crossing into one saved tile. Choose the crop-edge example, then compare the center and corners against the window."},
    state: atlas("Inspect tile 2971’s four vertices and neighbors. Follow one neighbor and trace the reciprocal edge.", {details:true}),
    projection: cube("Select a face and rotate the local cube. Read the five-integer tag and compare the same tile in the physical projection."),
    gauge: atlas("Inspect tile 57’s stored lattice tag. This is the unmodified baseline used by the gauge-shift test below.", {tile:57,details:true}),
    energy: atlas("Read the local and bulk energies of an interior tile. Compare them with a crop-edge tile.", {layer:"local_energy",details:true}),
    phason: atlas("Follow an edge and compare the two stored phason scores. The selected layer shows the clean baseline.", {layer:"phason_energy"}),
    "delta-energy": cube("Switch between the two recorded endpoints. The projected cluster and measured total energies refer to the same audited trial."),
    candidate: cube("Identify the three internal edges and their common corner. Follow the same six boundary edges into the other configuration."),
    flip: cube("Keep one tile ID selected and change endpoints. Its strip-family pair stays the same as the faces rearrange."),
    rollback: cube("Compare the trial with the original endpoint. In the flip lab below, forced rejection restores the original geometry.", {endpoint:"after"}),
    acceptance: replay("Choose an iteration and compare the trial ΔE with the recorded probability and draw. Use Result to see which geometry the engine keeps."),
    sampling: replay("Step through the run to see which three tiles the engine chose and how many eligible clusters it considered at each iteration."),
    obstacles: atlas("Compare two archived layouts registered to the same reference polygons. Orange marks the pore footprint, green the pins and violet their overlap.", {layer:"footprints",fit:true}),
    regions: replay("Switch between the move mask and the measurement region. Follow the active IDs through a proposal, then compare the pin and pore layouts.", {run:"pins"}),
    criterion: atlas("Compare local energy, bulk energy and geometry class for the same clean tile. Use the pilot evidence below for the baseline-relative flag.", {layer:"bulk_energy",details:true}),
    annealing: replay("Jump to each cooling stage and compare the temperature, trial ΔE and decision. Switch layouts to see how obstacles change the eligible pool.", {run:"pores"}),
    outputs: atlas("Open the tile’s source JSON and match its polygon, neighbor IDs and stored scores to the clean reference record.", {details:true}),
    viz: atlas("Keep one tile locked while changing the color field. The geometry and tile ID stay fixed as the quantity represented by the fill changes.", {layer:"phason_energy"}),
    verification: cube("Check the two endpoint projections and integer tags for the historical three-tile regression."),
  };
  function mount(container,lesson) {
    const placement=placements[lesson];
    if(!placement)return;
    const prompt=document.createElement("p");
    prompt.className="model-prompt";prompt.textContent=placement.prompt;
    const model=document.createElement(placement.tag);
    for(const [k,v] of Object.entries(placement.options))model.setAttribute(k,v===true?"":String(v));
    container.append(prompt,model);
  }
  return {mount,placements};
})();
