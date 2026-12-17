const MAX_EDGE = 1600;
const SEND_LIMIT = 3.5 * 1024 * 1024; // the host refuses request bodies over 4.5 MB
const OK_TYPES = ["image/jpeg", "image/png", "image/webp"];

async function decode(file) {
  if (typeof createImageBitmap === "function") {
    try { return await createImageBitmap(file, { imageOrientation: "from-image" }); } catch { /* fall through */ }
  }
  const url = URL.createObjectURL?.(file);
  if (!url) return null;
  return new Promise((resolve) => {
    const img = new Image();
    img.onload = () => { URL.revokeObjectURL(url); resolve(img); };
    img.onerror = () => { URL.revokeObjectURL(url); resolve(null); };
    img.src = url;
  });
}

/**
 * Phone cameras produce 3-12 MB photos, sometimes rotated by EXIF or in HEIC. Redraw the photo upright
 * at <= 1600 px as a JPEG (about 300 KB), which is plenty for identification and always fits the upload limit.
 * Where the browser cannot decode it, send the original if it is an allowed type and small enough.
 */
export async function prepareForUpload(file) {
  const img = await decode(file);
  const w = img?.width, h = img?.height;
  if (w && h && typeof document !== "undefined") {
    const k = Math.min(1, MAX_EDGE / Math.max(w, h));
    const c = document.createElement("canvas");
    c.width = Math.max(1, Math.round(w * k));
    c.height = Math.max(1, Math.round(h * k));
    const ctx = c.getContext?.("2d");
    if (ctx) {
      ctx.fillStyle = "#fff";
      ctx.fillRect(0, 0, c.width, c.height);
      ctx.drawImage(img, 0, 0, c.width, c.height);
      img.close?.();
      const blob = await new Promise((r) => (c.toBlob ? c.toBlob(r, "image/jpeg", 0.9) : r(null)));
      if (blob) return new File([blob], (file.name || "photo").replace(/\.\w+$/, "") + ".jpg", { type: "image/jpeg" });
    }
  }
  if (OK_TYPES.includes(file.type) && file.size <= SEND_LIMIT) return file;
  throw new Error("This browser cannot read that photo format. Take the picture again, or choose a JPEG or PNG.");
}
