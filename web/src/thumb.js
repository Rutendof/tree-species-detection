/** Shrink a photo to a small JPEG data URL so a journal entry costs ~10 KB, not the full file. */
export function makeThumb(file, edge = 160) {
  return new Promise((resolve) => {
    const url = URL.createObjectURL?.(file);
    if (!url) return resolve(null);
    const img = new Image();
    img.onload = () => {
      const k = edge / Math.min(img.width, img.height);
      const w = Math.round(img.width * k), h = Math.round(img.height * k);
      const c = document.createElement("canvas");
      c.width = c.height = edge;
      c.getContext("2d")?.drawImage(img, (edge - w) / 2, (edge - h) / 2, w, h);
      URL.revokeObjectURL(url);
      resolve(c.toDataURL?.("image/jpeg", 0.7) ?? null);
    };
    img.onerror = () => { URL.revokeObjectURL(url); resolve(null); };
    img.src = url;
  });
}
