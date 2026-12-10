document.getElementById("digest").textContent = "SHA-256 · " + QC_REFERENCE_HASH;
document.getElementById("example").onclick = () => {
  const atlas = document.querySelector("q-tile-atlas");
  atlas.focusTile(2971);
  atlas.scrollIntoView();
};
