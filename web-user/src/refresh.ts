/** Calls `render` every `seconds` while the page is visible, and once more when it becomes visible again. */
export function keepFresh(
  render: () => Promise<void>,
  seconds: number,
  doc: Pick<Document, "visibilityState" | "addEventListener"> = document,
): () => void {
  const timer = setInterval(() => {
    if (doc.visibilityState === "visible") void render();
  }, seconds * 1000);
  const onVisible = () => {
    if (doc.visibilityState === "visible") void render();
  };
  doc.addEventListener("visibilitychange", onVisible);
  return () => clearInterval(timer);
}
