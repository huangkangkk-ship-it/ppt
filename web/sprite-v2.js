/* Original BnB Sprite v2 decoder. Decodes source bytes without altering their artwork. */
(function (global) {
  "use strict";
  const MAX_PIXELS = 4096 * 4096;
  const COLORS = {
    red: { hue: 0, light: 0, sat: 0 },
    yellow: { hue: 45, light: 5, sat: 0 },
    orange: { hue: 27, light: 5, sat: 20 },
    green: { hue: 128, light: 0, sat: -50 },
    cyan: { hue: -178, light: 0, sat: -30 },
    blue: { hue: -155, light: 0, sat: 0 },
    purple: { hue: -77, light: 0, sat: 0 },
    pink: { hue: -40, light: 0, sat: 0 },
    gray: { hue: 0, light: 5, sat: -100 }
  };
  function view(raw) { return new DataView(raw.buffer, raw.byteOffset, raw.byteLength); }
  function parseSpriteV2(raw) {
    if (!(raw instanceof Uint8Array) || raw.length < 16) throw new Error("Sprite v2 header too short");
    const dv = view(raw), frameCount = dv.getUint32(0, true), version = dv.getUint32(4, true);
    const atlasCount = dv.getUint32(8, true), reserved = dv.getUint32(12, true);
    if (version !== 2 || !frameCount || frameCount > 65536 || !atlasCount || atlasCount > 65536)
      throw new Error("Unsupported or invalid Sprite v2 header");
    let pos = 16;
    if (pos + atlasCount * 8 + frameCount * 48 > raw.length) throw new Error("Sprite v2 tables truncated");
    const dims = [];
    for (let i = 0; i < atlasCount; i++) {
      const h = dv.getUint32(pos, true), w = dv.getUint32(pos + 4, true); pos += 8;
      if (w * h > MAX_PIXELS) throw new Error("Sprite atlas dimensions out of bounds");
      dims.push({ width: w, height: h });
    }
    const frames = [];
    for (let i = 0; i < frameCount; i++) {
      const f = [];
      for (let k = 0; k < 12; k++) f.push(dv.getInt32(pos + k * 4, true));
      pos += 48;
      const [hotX, hotY, flag, atlasIndex, left, top, right, bottom, canvasWidth, canvasHeight, trimX, trimY] = f;
      if (atlasIndex < 0 || atlasIndex >= atlasCount) throw new Error("Sprite frame atlas index invalid");
      const d = dims[atlasIndex];
      if (left < 0 || top < 0 || right < left || bottom < top || right > d.width || bottom > d.height)
        throw new Error("Sprite frame crop out of bounds");
      frames.push({ hotX, hotY, flag, atlasIndex, left, top, right, bottom,
        width: right - left, height: bottom - top, canvasWidth, canvasHeight, trimX, trimY });
    }
    const atlases = [];
    for (let i = 0; i < atlasCount; i++) {
      if (pos + 4 > raw.length) throw new Error("Sprite atlas length missing");
      const n = dv.getUint32(pos, true); pos += 4;
      if (n > raw.length - pos) throw new Error("Sprite atlas payload truncated");
      atlases.push({ ...dims[i], dataOffset: pos, dataLength: n });
      pos += n;
    }
    if (pos !== raw.length) throw new Error("Sprite v2 has trailing bytes");
    return { version, frameCount, atlasCount, reserved, frames, atlases };
  }
  function decodeColorRle(data, width, height, bpp, bgr) {
    const rgba = new Uint8ClampedArray(width * height * 4);
    let p = 0, x = 0, y = 0;
    while (y < height) {
      if (p >= data.length) throw new Error("Sprite RLE ended before all rows");
      const tag = data[p++];
      if (tag & 0x80) {
        if (tag & 0x40) throw new Error("Invalid Sprite RLE skip tag");
        const n = tag & 0x3f;
        if (!n) throw new Error("Zero-length Sprite RLE skip");
        x += n;
      } else if (tag & 0x40) {
        const n = tag & 0x3f;
        if (!n || p + bpp > data.length || x + n > width) throw new Error("Invalid Sprite RLE repeat run");
        const px = data.subarray(p, p + bpp); p += bpp;
        for (let k = 0; k < n; k++) putPixel(rgba, (y * width + x + k) * 4, px, bpp, bgr);
        x += n;
      } else {
        const n = tag;
        if (!n || p + n * bpp > data.length || x + n > width) throw new Error("Invalid Sprite RLE literal run");
        for (let k = 0; k < n; k++) putPixel(rgba, (y * width + x + k) * 4, data.subarray(p + k * bpp, p + (k + 1) * bpp), bpp, bgr);
        p += n * bpp; x += n;
      }
      if (x === width) { x = 0; y++; }
      else if (x > width) throw new Error("Sprite RLE run crossed scanline");
    }
    if (p !== data.length) throw new Error("Sprite RLE has trailing bytes");
    return rgba;
  }
  function putPixel(out, at, px, bpp, bgr) {
    if (bpp === 3) {
      out[at] = bgr ? px[2] : px[0]; out[at + 1] = px[1]; out[at + 2] = bgr ? px[0] : px[2];
    } else {
      const v = px[0] | (px[1] << 8);
      const r5 = (v >>> 8) & 0xf8, g6 = (v >>> 3) & 0xfc, b5 = (v & 31) << 3;
      out[at] = r5 + (r5 >>> 5); out[at + 1] = g6 + (g6 >>> 6); out[at + 2] = b5 + (b5 >>> 5);
    }
    out[at + 3] = 255;
  }
  function decodeAlphaRle(data, count) {
    const alpha = new Uint8Array(count); let p = 0, out = 0;
    while (out < count) {
      if (p >= data.length) throw new Error("Sprite alpha RLE truncated");
      const op = data[p++], n = Math.max(op & 63, 1);
      if (op & 0x80) { out += n; }
      else if (op & 0x40) {
        if (p >= data.length) throw new Error("Sprite alpha repeat missing byte");
        alpha.fill(data[p++], out, out + n); out += n;
      } else {
        if (p + n > data.length) throw new Error("Sprite alpha literal truncated");
        alpha.set(data.subarray(p, p + n), out); p += n; out += n;
      }
    }
    if (out !== count || p !== data.length) throw new Error("Sprite alpha RLE size mismatch");
    return alpha;
  }
  function decodeAtlas(raw, atlas) {
    const payload = raw.subarray(atlas.dataOffset, atlas.dataOffset + atlas.dataLength);
    if (!payload.length) return new Uint8ClampedArray(atlas.width * atlas.height * 4);
    let rgba;
    if (payload[0] === 0xc0) {
      rgba = decodeColorRle(payload.subarray(1), atlas.width, atlas.height, 3, true);
    } else if (payload[0] === 0xc1) {
      if (payload.length < 5) throw new Error("Sprite C1 header truncated");
      const alphaOffset = view(payload).getUint32(1, true);
      if (alphaOffset < 5 || alphaOffset >= payload.length) throw new Error("Sprite C1 alpha offset invalid");
      rgba = decodeColorRle(payload.subarray(5, alphaOffset), atlas.width, atlas.height, 3, true);
      const alpha = decodeAlphaRle(payload.subarray(alphaOffset), atlas.width * atlas.height);
      for (let i = 0; i < alpha.length; i++) rgba[i * 4 + 3] = alpha[i];
    } else {
      rgba = decodeColorRle(payload, atlas.width, atlas.height, 2, false);
    }
    return rgba;
  }
  function decodeFrame(raw, sprite, index, cache) {
    const f = sprite.frames[index], atlas = sprite.atlases[f.atlasIndex];
    let pixels = cache.get(f.atlasIndex);
    if (!pixels) { pixels = decodeAtlas(raw, atlas); cache.set(f.atlasIndex, pixels); }
    const out = new Uint8ClampedArray(f.width * f.height * 4);
    for (let y = 0; y < f.height; y++) {
      const src = ((f.top + y) * atlas.width + f.left) * 4;
      out.set(pixels.subarray(src, src + f.width * 4), y * f.width * 4);
    }
    return { width: f.width, height: f.height, rgba: out, frame: f };
  }
  function rgbToHls(r, g, b) {
    const max = Math.max(r, g, b), min = Math.min(r, g, b), sum = max + min, l = sum / 510;
    if (max === min) return [0, l, 0];
    const d = max - min, s = sum > 255 ? d / (510 - sum) : d / sum;
    let h;
    if (max === r) { h = ((g - b) / d + 6) * 60; if (h > 360) h -= 360; }
    else if (max === g) h = ((b - r) / d + 2) * 60;
    else h = ((r - g) / d + 4) * 60;
    return [h, l, s];
  }
  function hlsToRgb(h, l, s) {
    if (s === 0) { const v = Math.max(0, Math.min(255, Math.trunc(l * 255))); return [v, v, v]; }
    const m2 = l > .5 ? l + s - l * s : l * s + l, m1 = 2 * l - m2;
    const channel = hue => {
      let v = hue; if (v > 360) v -= 360; else if (v < 0) v += 360;
      let c = v < 60 ? m1 + v * (m2 - m1) / 60 : v < 180 ? m2 : v < 240 ? m1 + (240 - v) * (m2 - m1) / 60 : m1;
      return Math.max(0, Math.min(255, Math.trunc(c * 255)));
    };
    return [channel(h + 120), channel(h), channel(h - 120)];
  }
  function tintPixel(r, g, b, tint) {
    if (!tint || (!tint.hue && !tint.light && !tint.sat)) return [r, g, b];
    const [h, l, s] = rgbToHls(r, g, b);
    let nh = h + tint.hue;
    let nl = l + tint.light * (tint.light < 0 ? l : 1 - l) / 100;
    let ns = s + tint.sat * (tint.sat < 0 ? s : 1 - s) / 100;
    if (nh < 0) nh += 360; else if (nh > 360) nh -= 360;
    nl = Math.max(0, Math.min(1, nl)); ns = Math.max(0, Math.min(1, ns));
    return hlsToRgb(nh, nl, ns);
  }
  function blit(dst, dstW, dstH, src, srcW, srcH, dx, dy, tint) {
    const x0 = Math.max(0, -dx), y0 = Math.max(0, -dy), x1 = Math.min(srcW, dstW - dx), y1 = Math.min(srcH, dstH - dy);
    for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) {
      const si = (y * srcW + x) * 4, a = src[si + 3]; if (!a) continue;
      const [r, g, b] = tintPixel(src[si], src[si + 1], src[si + 2], tint);
      const di = ((dy + y) * dstW + dx + x) * 4;
      if (a === 255 || dst[di + 3] === 0) {
        dst[di] = r; dst[di + 1] = g; dst[di + 2] = b; dst[di + 3] = a;
      } else {
        const da = dst[di + 3], inv = 255 - a, oa = a + Math.floor((da * inv + 127) / 255);
        if (oa > 0) {
          dst[di] = Math.floor((r * a * 255 + dst[di] * da * inv + oa * 127) / (oa * 255));
          dst[di + 1] = Math.floor((g * a * 255 + dst[di + 1] * da * inv + oa * 127) / (oa * 255));
          dst[di + 2] = Math.floor((b * a * 255 + dst[di + 2] * da * inv + oa * 127) / (oa * 255));
          dst[di + 3] = oa;
        }
      }
    }
  }
  function compositeLayers(staticRaw, adjustRaw, colorName) {
    const s = staticRaw ? parseSpriteV2(staticRaw) : null, a = adjustRaw ? parseSpriteV2(adjustRaw) : null;
    const count = Math.max(s ? s.frameCount : 0, a ? a.frameCount : 0);
    if (!count) throw new Error("No sprite frames");
    let minX = 0, minY = 0, maxX = 0, maxY = 0, any = false;
    for (const sp of [s, a]) if (sp) for (const f of sp.frames) if (f.width && f.height) {
      const x0 = -f.hotX, y0 = -f.hotY, x1 = x0 + f.width, y1 = y0 + f.height;
      if (!any) { minX = x0; minY = y0; maxX = x1; maxY = y1; any = true; }
      else { minX = Math.min(minX, x0); minY = Math.min(minY, y0); maxX = Math.max(maxX, x1); maxY = Math.max(maxY, y1); }
    }
    const width = any ? Math.max(1, maxX - minX) : 1, height = any ? Math.max(1, maxY - minY) : 1;
    const anchorX = any ? -minX : 0, anchorY = any ? -minY : 0;
    const caches = [new Map(), new Map()];
    const tint = colorName === "original" ? null : (COLORS[colorName] || COLORS.red), frames = [];
    for (let i = 0; i < count; i++) {
      const canvas = new Uint8ClampedArray(width * height * 4);
      if (s && i < s.frameCount) {
        const f = s.frames[i], fr = decodeFrame(staticRaw, s, i, caches[0]);
        blit(canvas, width, height, fr.rgba, fr.width, fr.height, anchorX - f.hotX, anchorY - f.hotY, null);
      }
      if (a && i < a.frameCount) {
        const f = a.frames[i], fr = decodeFrame(adjustRaw, a, i, caches[1]);
        blit(canvas, width, height, fr.rgba, fr.width, fr.height, anchorX - f.hotX, anchorY - f.hotY, tint);
      }
      frames.push({ width, height, rgba: canvas });
    }
    return { width, height, anchorX, anchorY, frameCount: count, frames };
  }
  function fromBase64(text) {
    const binary = global.atob(text), out = new Uint8Array(binary.length);
    for (let i = 0; i < binary.length; i++) out[i] = binary.charCodeAt(i);
    return out;
  }
  function makeCanvasFrames(sprite, scale) {
    const canvases = [];
    for (const f of sprite.frames) {
      const c = document.createElement("canvas");
      if (!f.width || !f.height) { c.width = 1; c.height = 1; canvases.push(c); continue; }
      c.width = f.width * scale; c.height = f.height * scale;
      const cx = c.getContext("2d"), img = new ImageData(f.rgba, f.width, f.height);
      const temp = document.createElement("canvas"); temp.width = f.width; temp.height = f.height;
      temp.getContext("2d").putImageData(img, 0, 0);
      cx.imageSmoothingEnabled = false; cx.drawImage(temp, 0, 0, c.width, c.height);
      canvases.push(c);
    }
    return canvases;
  }
  function buildAnimations(bundle, colorName, scale) {
    const out = {};
    for (const [name, entry] of Object.entries(bundle.sprites)) {
      const sprite = compositeLayers(fromBase64(entry.static), entry.adjust ? fromBase64(entry.adjust) : null, colorName);
      out[name] = { ...sprite, canvases: makeCanvasFrames(sprite, scale || 1) };
    }
    return out;
  }
  global.PPTSpriteV2 = { parseSpriteV2, compositeLayers, fromBase64, buildAnimations, colors: COLORS };
})(window);
