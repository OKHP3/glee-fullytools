// Mermaid 13 fixes each HTML label's color when it draws the diagram, while boxes
// and lines keep following the page's colors. Tie the labels to the page as well,
// so they stay readable when the color scheme changes later.
function followPageColors(diagram) {
  diagram.querySelectorAll(".html-label").forEach((label) => {
    label.style.color = "var(--color-fg)";
  });
}

document.querySelectorAll("pre.mermaid").forEach((diagram) => {
  new MutationObserver(() => followPageColors(diagram)).observe(diagram, { childList: true, subtree: true });
  followPageColors(diagram);
});
