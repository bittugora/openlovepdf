/* ==========================================================================
   OpenLovePDF — client-side tool engine
   Every tool in this file runs 100% in the browser. Files are read with the
   File API, processed with canvas / pdf-lib / PDF.js / JSZip / js-yaml and
   downloaded through a Blob URL. Nothing is uploaded, nothing is stored on a
   server, and every object URL is revoked when the page is closed.
   ========================================================================== */
(function () {
  'use strict';

  var OLP = (window.OLPClient = window.OLPClient || {});
  var blobUrls = [];

  function trackUrl(url) {
    blobUrls.push(url);
    return url;
  }

  function revokeAll() {
    blobUrls.forEach(function (u) { try { URL.revokeObjectURL(u); } catch (e) {} });
    blobUrls = [];
  }

  // Clear anything held in memory when the tab closes or navigates away.
  window.addEventListener('pagehide', revokeAll);
  window.addEventListener('beforeunload', revokeAll);
  OLP.revokeAll = revokeAll;

  /* ------------------------------------------------------------ helpers */
  function fail(message) {
    var err = new Error(message);
    err.userMessage = message;
    throw err;
  }

  function readFile(file) {
    return new Promise(function (resolve, reject) {
      var reader = new FileReader();
      reader.onload = function () { resolve(new Uint8Array(reader.result)); };
      reader.onerror = function () { reject(new Error('Could not read ' + (file.name || 'file'))); };
      reader.readAsArrayBuffer(file);
    });
  }

  function readText(file) {
    return new Promise(function (resolve, reject) {
      var reader = new FileReader();
      reader.onload = function () { resolve(String(reader.result || '')); };
      reader.onerror = function () { reject(new Error('Could not read ' + (file.name || 'file'))); };
      reader.readAsText(file);
    });
  }

  function loadImage(file) {
    return new Promise(function (resolve, reject) {
      var url = URL.createObjectURL(file);
      var img = new Image();
      img.onload = function () { URL.revokeObjectURL(url); resolve(img); };
      img.onerror = function () { URL.revokeObjectURL(url); reject(new Error('That file is not a readable image.')); };
      img.src = url;
    });
  }

  function canvasToBlob(canvas, type, quality) {
    return new Promise(function (resolve, reject) {
      canvas.toBlob(function (blob) {
        if (!blob) return reject(new Error('Could not encode the image.'));
        resolve(blob);
      }, type || 'image/png', quality);
    });
  }

  function baseName(name) {
    return String(name || 'file').replace(/\.[^.]+$/, '') || 'file';
  }

  function extOf(name) {
    var m = /\.([^.]+)$/.exec(String(name || ''));
    return m ? m[1].toLowerCase() : '';
  }

  function pad(n, w) { n = String(n); while (n.length < w) n = '0' + n; return n; }

  /* --------------------------------------------------- image compression */
  // Compress an image to an exact target size (bytes) by searching quality
  // and, when needed, scale. Mirrors what mb2kb.com does in the browser.
  async function compressImageToTarget(file, targetBytes, opts) {
    opts = opts || {};
    var img = await loadImage(file);
    var type = opts.type || (extOf(file.name) === 'png' ? 'image/png' : 'image/jpeg');
    if (type === 'image/png' && !opts.allowPng) type = 'image/jpeg';
    var maxScale = 1;
    var minScale = 0.08;
    var best = null;

    async function encode(scale, quality) {
      var w = Math.max(1, Math.round(img.naturalWidth * scale));
      var h = Math.max(1, Math.round(img.naturalHeight * scale));
      var canvas = document.createElement('canvas');
      canvas.width = w; canvas.height = h;
      var ctx = canvas.getContext('2d');
      if (type === 'image/jpeg') { ctx.fillStyle = '#ffffff'; ctx.fillRect(0, 0, w, h); }
      ctx.drawImage(img, 0, 0, w, h);
      return canvasToBlob(canvas, type, quality);
    }

    // First try shrinking quality at full size.
    var lo = 0.05, hi = 0.95;
    for (var i = 0; i < 9; i++) {
      var mid = (lo + hi) / 2;
      var blob = await encode(1, mid);
      if (blob.size <= targetBytes) { best = { blob: blob, scale: 1, quality: mid }; lo = mid; }
      else hi = mid;
    }
    if (best) return best;

    // Still too big: shrink dimensions, keeping the best quality we can.
    for (var s = 0.9; s >= minScale; s -= 0.08) {
      var b = await encode(s, 0.82);
      if (b.size <= targetBytes) { best = { blob: b, scale: s, quality: 0.82 }; break; }
    }
    if (!best) {
      var last = await encode(minScale, 0.6);
      best = { blob: last, scale: minScale, quality: 0.6 };
    }
    return best;
  }

  OLP.compressImageToTarget = async function (files, opts) {
    var file = files[0];
    if (!file) fail('Choose an image first.');
    var targetKb = parseFloat(opts.target || '100');
    var unit = opts.unit || 'kb';
    if (!(targetKb > 0)) fail('Enter a target size greater than zero.');
    var targetBytes = Math.round(targetKb * (unit === 'mb' ? 1024 * 1024 : 1024));
    var result = await compressImageToTarget(file, targetBytes, {});
    var ext = result.blob.type === 'image/png' ? 'png' : 'jpg';
    return { blob: result.blob, filename: baseName(file.name) + '-' + Math.round(targetBytes / 1024) + 'kb.' + ext };
  };

  /* ----------------------------------------------------- image resize */
  OLP.resizeImage = async function (files, opts) {
    var file = files[0];
    if (!file) fail('Choose an image first.');
    var img = await loadImage(file);
    var w = parseInt(opts.width || '0', 10);
    var h = parseInt(opts.height || '0', 10);
    var pct = parseFloat(opts.percent || '0');
    var nw, nh;
    if (pct > 0) { nw = Math.round(img.naturalWidth * pct / 100); nh = Math.round(img.naturalHeight * pct / 100); }
    else if (w > 0 && h > 0) { nw = w; nh = h; }
    else if (w > 0) { nw = w; nh = Math.round(img.naturalHeight * w / img.naturalWidth); }
    else if (h > 0) { nh = h; nw = Math.round(img.naturalWidth * h / img.naturalHeight); }
    else fail('Enter a width, a height or a percentage.');
    if (nw > 12000 || nh > 12000) fail('The requested size is too large (max 12000 px per side).');
    var canvas = document.createElement('canvas');
    canvas.width = nw; canvas.height = nh;
    var ctx = canvas.getContext('2d');
    ctx.drawImage(img, 0, 0, nw, nh);
    var type = extOf(file.name) === 'png' ? 'image/png' : 'image/jpeg';
    var blob = await canvasToBlob(canvas, type, 0.92);
    return { blob: blob, filename: baseName(file.name) + '-' + nw + 'x' + nh + '.' + (type === 'image/png' ? 'png' : 'jpg') };
  };

  /* ---------------------------------------------------- image convert */
  OLP.convertImage = async function (files, opts) {
    var file = files[0];
    if (!file) fail('Choose an image first.');
    var target = (opts.target || 'png').toLowerCase();
    var img = await loadImage(file);
    var canvas = document.createElement('canvas');
    canvas.width = img.naturalWidth; canvas.height = img.naturalHeight;
    var ctx = canvas.getContext('2d');
    if (target === 'jpg' || target === 'jpeg') { ctx.fillStyle = '#ffffff'; ctx.fillRect(0, 0, canvas.width, canvas.height); }
    ctx.drawImage(img, 0, 0);
    var mime = target === 'webp' ? 'image/webp' : (target === 'png' ? 'image/png' : 'image/jpeg');
    var blob = await canvasToBlob(canvas, mime, 0.92);
    return { blob: blob, filename: baseName(file.name) + '.' + (target === 'jpeg' ? 'jpg' : target) };
  };

  /* --------------------------------------------------- passport photo */
  OLP.passportPhoto = async function (files, opts) {
    var file = files[0];
    if (!file) fail('Choose a photo first.');
    var img = await loadImage(file);
    var presets = {
      '2x2in': [600, 600], '35x45mm': [413, 531], '33x48mm': [390, 567], '1x1in': [300, 300],
      '20kb': [300, 400], '50kb': [413, 531], '100kb': [600, 600], '200kb': [600, 600]
    };
    var size = presets[opts.size] || presets['2x2in'];
    var tw = size[0], th = size[1];
    var srcRatio = img.naturalWidth / img.naturalHeight;
    var tgtRatio = tw / th;
    var sx = 0, sy = 0, sw = img.naturalWidth, sh = img.naturalHeight;
    if (srcRatio > tgtRatio) { sw = Math.round(img.naturalHeight * tgtRatio); sx = Math.round((img.naturalWidth - sw) / 2); }
    else { sh = Math.round(img.naturalWidth / tgtRatio); sy = Math.round((img.naturalHeight - sh) / 2); }
    var canvas = document.createElement('canvas');
    canvas.width = tw; canvas.height = th;
    canvas.getContext('2d').drawImage(img, sx, sy, sw, sh, 0, 0, tw, th);
    var blob = await canvasToBlob(canvas, 'image/jpeg', 0.92);
    var targetKb = parseInt(opts.size, 10);
    if (targetKb && /kb$/.test(opts.size)) {
      var res = await compressImageToTarget(new File([blob], 'p.jpg', { type: 'image/jpeg' }), targetKb * 1024, {});
      blob = res.blob;
    }
    return { blob: blob, filename: baseName(file.name) + '-passport.jpg' };
  };

  /* -------------------------------------------------------- PDF helpers */
  async function loadPdfLib() {
    if (!window.PDFLib) fail('The PDF engine did not load. Refresh and try again.');
    return window.PDFLib;
  }

  OLP.mergePdf = async function (files, opts) {
    var PDFLib = await loadPdfLib();
    if (files.length < 2) fail('Choose at least two PDFs to merge.');
    var out = await PDFLib.PDFDocument.create();
    for (var i = 0; i < files.length; i++) {
      var bytes = await readFile(files[i]);
      var doc;
      try { doc = await PDFLib.PDFDocument.load(bytes, { ignoreEncryption: true }); }
      catch (e) { fail(files[i].name + ' is not a readable PDF.'); }
      var pages = await out.copyPages(doc, doc.getPageIndices());
      pages.forEach(function (p) { out.addPage(p); });
    }
    var bytesOut = await out.save();
    return { blob: new Blob([bytesOut], { type: 'application/pdf' }), filename: 'merged.pdf' };
  };

  function parseRanges(spec, total) {
    spec = String(spec || '').trim();
    if (!spec) return Array.from({ length: total }, function (_, i) { return i; });
    var out = [];
    spec.split(',').forEach(function (part) {
      part = part.trim();
      if (!part) return;
      if (part.indexOf('-') > 0) {
        var a = parseInt(part.split('-')[0], 10), b = parseInt(part.split('-')[1], 10);
        if (a > b) { var t = a; a = b; b = t; }
        for (var n = a; n <= b; n++) if (n >= 1 && n <= total && out.indexOf(n - 1) < 0) out.push(n - 1);
      } else {
        var n2 = parseInt(part, 10);
        if (n2 >= 1 && n2 <= total && out.indexOf(n2 - 1) < 0) out.push(n2 - 1);
      }
    });
    if (!out.length) fail('No valid pages in "' + spec + '". This PDF has ' + total + ' page(s).');
    return out;
  }

  OLP.splitPdf = async function (files, opts) {
    var PDFLib = await loadPdfLib();
    var file = files[0];
    if (!file) fail('Choose a PDF first.');
    var bytes = await readFile(file);
    var src = await PDFLib.PDFDocument.load(bytes, { ignoreEncryption: true });
    var total = src.getPageCount();
    var indexes = parseRanges(opts.pages, total);
    var out = await PDFLib.PDFDocument.create();
    var pages = await out.copyPages(src, indexes);
    pages.forEach(function (p) { out.addPage(p); });
    var bytesOut = await out.save();
    return { blob: new Blob([bytesOut], { type: 'application/pdf' }), filename: baseName(file.name) + '-pages.pdf' };
  };

  OLP.rotatePdf = async function (files, opts) {
    var PDFLib = await loadPdfLib();
    var file = files[0];
    if (!file) fail('Choose a PDF first.');
    var bytes = await readFile(file);
    var doc = await PDFLib.PDFDocument.load(bytes, { ignoreEncryption: true });
    var angle = parseInt(opts.angle || '90', 10);
    var total = doc.getPageCount();
    var indexes = opts.pages ? parseRanges(opts.pages, total) : doc.getPageIndices();
    indexes.forEach(function (i) {
      var page = doc.getPage(i);
      var cur = page.getRotation().angle || 0;
      page.setRotation(PDFLib.degrees((cur + angle) % 360));
    });
    var bytesOut = await doc.save();
    return { blob: new Blob([bytesOut], { type: 'application/pdf' }), filename: baseName(file.name) + '-rotated.pdf' };
  };

  OLP.watermarkPdf = async function (files, opts) {
    var PDFLib = await loadPdfLib();
    var file = files[0];
    if (!file) fail('Choose a PDF first.');
    var text = (opts.text || 'CONFIDENTIAL').trim();
    if (!text) fail('Enter the watermark text.');
    var bytes = await readFile(file);
    var doc = await PDFLib.PDFDocument.load(bytes, { ignoreEncryption: true });
    var font = await doc.embedFont(PDFLib.StandardFonts.HelveticaBold);
    var opacity = Math.max(0.02, Math.min(1, parseFloat(opts.opacity || '0.18')));
    var size = parseFloat(opts.fontsize || '64');
    var color = hexToRgb(opts.color || '#e11d48');
    doc.getPages().forEach(function (page) {
      var w = page.getWidth(), h = page.getHeight();
      var tw = font.widthOfTextAtSize(text, size);
      if (tw > w * 0.92) { size = size * (w * 0.92) / tw; tw = font.widthOfTextAtSize(text, size); }
      page.drawText(text, {
        x: (w - tw) / 2, y: h / 2 - size / 3, size: size, font: font,
        color: PDFLib.rgb(color[0], color[1], color[2]), opacity: opacity, rotate: PDFLib.degrees(parseFloat(opts.angle || '45'))
      });
    });
    var bytesOut = await doc.save();
    return { blob: new Blob([bytesOut], { type: 'application/pdf' }), filename: baseName(file.name) + '-watermarked.pdf' };
  };

  OLP.pageNumbers = async function (files, opts) {
    var PDFLib = await loadPdfLib();
    var file = files[0];
    if (!file) fail('Choose a PDF first.');
    var bytes = await readFile(file);
    var doc = await PDFLib.PDFDocument.load(bytes, { ignoreEncryption: true });
    var font = await doc.embedFont(PDFLib.StandardFonts.Helvetica);
    var size = parseFloat(opts.fontsize || '11');
    var fmt = opts.format || '{n}';
    var start = parseInt(opts.start || '1', 10);
    var total = doc.getPageCount();
    doc.getPages().forEach(function (page, i) {
      var label = fmt.replace('{n}', String(start + i)).replace('{total}', String(total));
      var w = page.getWidth(), h = page.getHeight();
      var tw = font.widthOfTextAtSize(label, size);
      page.drawText(label, { x: (w - tw) / 2, y: 24, size: size, font: font, color: PDFLib.rgb(0.09, 0.07, 0.12) });
    });
    var bytesOut = await doc.save();
    return { blob: new Blob([bytesOut], { type: 'application/pdf' }), filename: baseName(file.name) + '-numbered.pdf' };
  };

  OLP.pdfMetadata = async function (files, opts) {
    var PDFLib = await loadPdfLib();
    var file = files[0];
    if (!file) fail('Choose a PDF first.');
    var bytes = await readFile(file);
    var doc = await PDFLib.PDFDocument.load(bytes, { ignoreEncryption: true });
    if (opts.title) doc.setTitle(opts.title);
    if (opts.author) doc.setAuthor(opts.author);
    if (opts.subject) doc.setSubject(opts.subject);
    if (opts.keywords) doc.setKeywords(String(opts.keywords).split(','));
    if (opts.creator) doc.setCreator(opts.creator);
    var bytesOut = await doc.save();
    return { blob: new Blob([bytesOut], { type: 'application/pdf' }), filename: baseName(file.name) + '-metadata.pdf' };
  };

  function hexToRgb(hex) {
    hex = String(hex || '').replace('#', '');
    if (hex.length === 3) hex = hex.split('').map(function (c) { return c + c; }).join('');
    if (hex.length !== 6) return [0.88, 0.11, 0.28];
    return [parseInt(hex.slice(0, 2), 16) / 255, parseInt(hex.slice(2, 4), 16) / 255, parseInt(hex.slice(4, 6), 16) / 255];
  }

  /* ------------------------------------------------- PDF → images (PDF.js) */
  async function renderPdfPages(file, scale) {
    if (!window.pdfjsLib) fail('The PDF viewer engine did not load. Refresh and try again.');
    var bytes = await readFile(file);
    var pdf = await pdfjsLib.getDocument({ data: bytes }).promise;
    var pages = [];
    for (var i = 1; i <= pdf.numPages; i++) {
      var page = await pdf.getPage(i);
      var viewport = page.getViewport({ scale: scale || 1.5 });
      var canvas = document.createElement('canvas');
      canvas.width = Math.round(viewport.width);
      canvas.height = Math.round(viewport.height);
      await page.render({ canvasContext: canvas.getContext('2d'), viewport: viewport }).promise;
      pages.push(canvas);
    }
    return pages;
  }

  OLP.pdfToImages = async function (files, opts) {
    var file = files[0];
    if (!file) fail('Choose a PDF first.');
    var scale = parseFloat(opts.scale || '1.5');
    var canvases = await renderPdfPages(file, scale);
    var type = opts.format === 'png' ? 'image/png' : 'image/jpeg';
    var ext = opts.format === 'png' ? 'png' : 'jpg';
    if (canvases.length === 1) {
      var blob = await canvasToBlob(canvases[0], type, 0.9);
      return { blob: blob, filename: baseName(file.name) + '-1.' + ext };
    }
    var zip = new JSZip();
    for (var i = 0; i < canvases.length; i++) {
      var b = await canvasToBlob(canvases[i], type, 0.9);
      zip.file('page-' + pad(i + 1, 3) + '.' + ext, b);
    }
    var out = await zip.generateAsync({ type: 'blob' });
    return { blob: out, filename: baseName(file.name) + '-images.zip' };
  };

  OLP.pdfToText = async function (files, opts) {
    var file = files[0];
    if (!file) fail('Choose a PDF first.');
    if (!window.pdfjsLib) fail('The PDF viewer engine did not load.');
    var bytes = await readFile(file);
    var pdf = await pdfjsLib.getDocument({ data: bytes }).promise;
    var parts = [];
    for (var i = 1; i <= pdf.numPages; i++) {
      var page = await pdf.getPage(i);
      var content = await page.getTextContent();
      parts.push(content.items.map(function (it) { return it.str; }).join(' '));
    }
    return { blob: new Blob([parts.join('\n\n') + '\n'], { type: 'text/plain' }), filename: baseName(file.name) + '.txt' };
  };

  /* ------------------------------------------------- images → PDF */
  OLP.imagesToPdf = async function (files, opts) {
    var PDFLib = await loadPdfLib();
    if (!files.length) fail('Choose at least one image.');
    var out = await PDFLib.PDFDocument.create();
    for (var i = 0; i < files.length; i++) {
      var f = files[i];
      var bytes = await readFile(f);
      var img;
      if (extOf(f.name) === 'png') img = await out.embedPng(bytes);
      else img = await out.embedJpg(bytes);
      var page = out.addPage([img.width, img.height]);
      page.drawImage(img, { x: 0, y: 0, width: img.width, height: img.height });
    }
    var bytesOut = await out.save();
    return { blob: new Blob([bytesOut], { type: 'application/pdf' }), filename: 'images.pdf' };
  };

  /* ------------------------------------------------- PDF compress (target) */
  OLP.compressPdfToTarget = async function (files, opts) {
    var file = files[0];
    if (!file) fail('Choose a PDF first.');
    var targetKb = parseFloat(opts.target || '200');
    var unit = opts.unit || 'kb';
    if (!(targetKb > 0)) fail('Enter a target size greater than zero.');
    var targetBytes = Math.round(targetKb * (unit === 'mb' ? 1024 * 1024 : 1024));
    var PDFLib = await loadPdfLib();
    var scale = 1.4;
    var best = null;
    for (var attempt = 0; attempt < 6; attempt++) {
      var canvases = await renderPdfPages(file, scale);
      var out = await PDFLib.PDFDocument.create();
      for (var i = 0; i < canvases.length; i++) {
        var jpg = await canvasToBlob(canvases[i], 'image/jpeg', 0.75);
        var img = await out.embedJpg(await jpg.arrayBuffer());
        var page = out.addPage([img.width, img.height]);
        page.drawImage(img, { x: 0, y: 0, width: img.width, height: img.height });
      }
      var bytesOut = await out.save();
      best = bytesOut;
      if (bytesOut.length <= targetBytes) break;
      scale = scale * 0.75;
    }
    return { blob: new Blob([best], { type: 'application/pdf' }), filename: baseName(file.name) + '-' + Math.round(targetBytes / 1024) + 'kb.pdf' };
  };

  /* --------------------------------------------------------- data tools */
  OLP.dataConvert = async function (files, opts) {
    var file = files[0];
    if (!file) fail('Choose a data file first.');
    var text = await readText(file);
    var source = (opts.source || 'json').toLowerCase();
    var target = (opts.target || 'yaml').toLowerCase();
    if (source === target) fail('Source and target formats are the same.');
    var obj;
    if (source === 'json') obj = JSON.parse(text);
    else if (source === 'yaml' || source === 'yml') obj = jsyaml.load(text);
    else if (source === 'csv') {
      var rows = text.trim().split(/\r?\n/).map(function (l) { return l.split(','); });
      var header = rows.shift() || [];
      obj = rows.map(function (r) { var o = {}; header.forEach(function (h, i) { o[h] = r[i] || ''; }); return o; });
    } else fail('Unsupported source format.');
    var outText;
    if (target === 'json') outText = JSON.stringify(obj, null, 2);
    else if (target === 'yaml' || target === 'yml') outText = jsyaml.dump(obj);
    else if (target === 'csv') {
      var arr = Array.isArray(obj) ? obj : [obj];
      var keys = Object.keys(arr[0] || {});
      outText = keys.join(',') + '\n' + arr.map(function (r) { return keys.map(function (k) { return r[k] == null ? '' : r[k]; }).join(','); }).join('\n');
    } else fail('Unsupported target format.');
    return { blob: new Blob([outText], { type: 'text/plain' }), filename: baseName(file.name) + '.' + target };
  };

  /* ------------------------------------------------------------- QR code */
  OLP.qrCode = async function (files, opts) {
    var value = (opts.value || '').trim();
    if (!value) fail('Enter the text or URL to encode.');
    if (typeof qrcode !== 'function') fail('The QR engine did not load.');
    var qr = qrcode(0, 'M');
    qr.addData(value);
    qr.make();
    var count = qr.getModuleCount();
    var cell = Math.max(4, Math.floor(512 / count));
    var size = cell * count + cell * 8;
    var canvas = document.createElement('canvas');
    canvas.width = size; canvas.height = size;
    var ctx = canvas.getContext('2d');
    ctx.fillStyle = '#ffffff'; ctx.fillRect(0, 0, size, size);
    ctx.fillStyle = '#16121f';
    for (var r = 0; r < count; r++) for (var c = 0; c < count; c++) {
      if (qr.isDark(r, c)) ctx.fillRect(cell * 4 + c * cell, cell * 4 + r * cell, cell, cell);
    }
    var blob = await canvasToBlob(canvas, 'image/png');
    return { blob: blob, filename: 'qr-code.png' };
  };

  /* ------------------------------------------------------------- ZIP */
  OLP.createZip = async function (files, opts) {
    if (!files.length) fail('Choose at least one file.');
    var zip = new JSZip();
    files.forEach(function (f) { zip.file(f.name, f); });
    var blob = await zip.generateAsync({ type: 'blob' });
    return { blob: blob, filename: 'files.zip' };
  };

  OLP.extractZip = async function (files, opts) {
    var file = files[0];
    if (!file) fail('Choose a ZIP first.');
    var zip = await JSZip.loadAsync(file);
    var out = new JSZip();
    var names = Object.keys(zip.files).filter(function (n) { return !zip.files[n].dir; });
    for (var i = 0; i < names.length; i++) {
      out.file(names[i], await zip.files[names[i]].async('uint8array'));
    }
    var blob = await out.generateAsync({ type: 'blob' });
    return { blob: blob, filename: baseName(file.name) + '-extracted.zip' };
  };

  /* ------------------------------------------------------------- text */
  OLP.caseConvert = async function (files, opts) {
    var text = opts.text || '';
    var mode = opts.mode || 'upper';
    var out;
    if (mode === 'lower') out = text.toLowerCase();
    else if (mode === 'title') out = text.replace(/\w\S*/g, function (t) { return t.charAt(0).toUpperCase() + t.slice(1).toLowerCase(); });
    else if (mode === 'snake') out = text.trim().toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_+|_+$/g, '');
    else if (mode === 'kebab') out = text.trim().toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '');
    else if (mode === 'camel') out = text.trim().replace(/[^a-zA-Z0-9]+(.)/g, function (_, c) { return c.toUpperCase(); }).replace(/^./, function (c) { return c.toLowerCase(); });
    else out = text.toUpperCase();
    return { blob: new Blob([out], { type: 'text/plain' }), filename: 'converted-text.txt' };
  };

  OLP.wordCount = async function (files, opts) {
    var text = opts.text || '';
    var words = text.trim() ? text.trim().split(/\s+/).length : 0;
    var out = 'Words: ' + words + '\nCharacters: ' + text.length + '\nLines: ' + (text ? text.split(/\n/).length : 0);
    return { blob: new Blob([out], { type: 'text/plain' }), filename: 'word-count.txt' };
  };

  /* ------------------------------------------- PDF inspector (pdf-inspector) */
  OLP.pdfInspect = async function (files, opts) {
    var file = files[0];
    if (!file) fail('Choose a PDF first.');
    if (!window.pdfjsLib) fail('The PDF viewer engine did not load.');
    var bytes = await readFile(file);
    var pdf = await pdfjsLib.getDocument({ data: bytes }).promise;
    var pagesWithText = 0, totalWords = 0, totalChars = 0, pageInfo = [];
    for (var i = 1; i <= pdf.numPages; i++) {
      var page = await pdf.getPage(i);
      var content = await page.getTextContent();
      var text = content.items.map(function (it) { return it.str; }).join(' ').trim();
      var words = text ? text.split(/\s+/).length : 0;
      if (words > 0) pagesWithText++;
      totalWords += words;
      totalChars += text.length;
      pageInfo.push({ page: i, words: words, chars: text.length });
    }
    var ratio = pdf.numPages ? pagesWithText / pdf.numPages : 0;
    var kind = ratio >= 0.9 ? 'text-based' : (ratio <= 0.1 ? 'scanned / image-based' : 'mixed');
    var report = {
      file: file.name,
      pages: pdf.numPages,
      type: kind,
      pages_with_text: pagesWithText,
      words: totalWords,
      characters: totalChars,
      text_coverage: Math.round(ratio * 100) + '%',
      per_page: pageInfo
    };
    return { blob: new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' }), filename: baseName(file.name) + '-inspection.json' };
  };

  /* -------------------------------------- PDF to Markdown (browser, pdf-inspector style) */
  OLP.pdfToMarkdown = async function (files, opts) {
    var file = files[0];
    if (!file) fail('Choose a PDF first.');
    if (!window.pdfjsLib) fail('The PDF viewer engine did not load.');
    var bytes = await readFile(file);
    var pdf = await pdfjsLib.getDocument({ data: bytes }).promise;
    var out = [];
    for (var i = 1; i <= pdf.numPages; i++) {
      var page = await pdf.getPage(i);
      var content = await page.getTextContent();
      var items = content.items.filter(function (it) { return it.str && it.str.trim(); });
      if (!items.length) continue;
      // Group by vertical position (y) to rebuild lines, then detect headings by font size.
      var lines = [];
      var cur = null;
      items.forEach(function (it) {
        var y = Math.round(it.transform[5]);
        var size = Math.abs(it.transform[3]) || Math.abs(it.transform[0]) || 12;
        if (!cur || Math.abs(cur.y - y) > 3) {
          cur = { y: y, size: size, text: it.str };
          lines.push(cur);
        } else {
          cur.text += (cur.text.endsWith(' ') ? '' : ' ') + it.str;
          cur.size = Math.max(cur.size, size);
        }
      });
      var sizes = lines.map(function (l) { return l.size; }).sort(function (a, b) { return a - b; });
      var median = sizes[Math.floor(sizes.length / 2)] || 12;
      out.push('<!-- page ' + i + ' -->');
      lines.forEach(function (l) {
        var t = l.text.replace(/\s+/g, ' ').trim();
        if (!t) return;
        if (l.size >= median * 1.6) out.push('# ' + t);
        else if (l.size >= median * 1.3) out.push('## ' + t);
        else if (l.size >= median * 1.12) out.push('### ' + t);
        else out.push(t);
        out.push('');
      });
    }
    if (!out.length) fail('No readable text was found in this PDF.');
    return { blob: new Blob([out.join('\n') + '\n'], { type: 'text/markdown' }), filename: baseName(file.name) + '.md' };
  };

  /* ------------------------------------------------------ dispatcher */
  OLP.TOOLS = {
    compress_image_target: OLP.compressImageToTarget,
    resize_image: OLP.resizeImage,
    convert_image: OLP.convertImage,
    passport_photo: OLP.passportPhoto,
    merge_pdf: OLP.mergePdf,
    split_pdf: OLP.splitPdf,
    rotate_pdf: OLP.rotatePdf,
    watermark_pdf: OLP.watermarkPdf,
    page_numbers: OLP.pageNumbers,
    pdf_metadata: OLP.pdfMetadata,
    pdf_to_images: OLP.pdfToImages,
    pdf_to_text: OLP.pdfToText,
    images_to_pdf: OLP.imagesToPdf,
    compress_pdf_target: OLP.compressPdfToTarget,
    data_convert: OLP.dataConvert,
    qr_code: OLP.qrCode,
    create_zip: OLP.createZip,
    extract_zip: OLP.extractZip,
    case_convert: OLP.caseConvert,
    word_count: OLP.wordCount,
    pdf_inspect: OLP.pdfInspect,
    pdf_to_markdown: OLP.pdfToMarkdown
  };

  OLP.run = async function (slug, files, opts) {
    var fn = OLP.TOOLS[slug];
    if (!fn) fail('This tool is not available in the browser engine.');
    return fn(files, opts || {});
  };
})();
