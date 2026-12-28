// Gambar ikon dalam kanvas 1024. Kode "resep" di bawah dipakai dua kali: pratinjau SVG di sini, dan di Canva lewat add_shape.
function resep(taruh) {
  const n2 = (v) => +v.toFixed(1)
  const P = (t, w, o = 1) => {
    const xs = t.map((q) => q[0]), ys = t.map((q) => q[1])
    const x = Math.min(...xs), y = Math.min(...ys), lw = Math.max(...xs) - x, lh = Math.max(...ys) - y
    taruh({ x: n2(x), y: n2(y), w: n2(lw), h: n2(lh), d: t.map((q, i) => (i ? 'L' : 'M') + n2(q[0] - x) + ' ' + n2(q[1] - y)).join(' ') + ' Z', warna: w, o })
  }
  const busur = (cx, cy, r, a, b, n) => Array.from({ length: n + 1 }, (_, i) => { const t = ((a + ((b - a) * i) / n) * Math.PI) / 180; return [cx + r * Math.cos(t), cy + r * Math.sin(t)] })
  const C = (cx, cy, r, w, o) => P(busur(cx, cy, r, 0, 360, 72).slice(0, -1), w, o)
  const S = (cx, cy, r1, r2, a, b, w, o) => P([...busur(cx, cy, r2, a, b, 24), ...busur(cx, cy, r1, b, a, 24)], w, o)
  const R = (x, y, w, h, r, c, o) => P([...busur(x + w - r, y + r, r, -90, 0, 10), ...busur(x + w - r, y + h - r, r, 0, 90, 10), ...busur(x + r, y + h - r, r, 90, 180, 10), ...busur(x + r, y + r, r, 180, 270, 10)], c, o)
  const lengkung = (a, b, c, d) => Array.from({ length: 29 }, (_, i) => { const t = i / 28, u = 1 - t; return [0, 1].map((k) => u * u * u * a[k] + 3 * u * u * t * b[k] + 3 * u * t * t * c[k] + t * t * t * d[k]) })
  const K = (t, w, c, o) => {
    const ar = t.map((q, i) => { const a = t[Math.max(0, i - 1)], b = t[Math.min(t.length - 1, i + 1)]; return Math.atan2(b[1] - a[1], b[0] - a[0]) })
    const sisi = (s) => t.map((q, i) => [q[0] - s * Math.sin(ar[i]) * w / 2, q[1] + s * Math.cos(ar[i]) * w / 2])
    const der = (x) => (x * 180) / Math.PI, z = t.length - 1
    P([...sisi(1), ...busur(...t[z], w / 2, der(ar[z]) + 90, der(ar[z]) - 90, 10), ...sisi(-1).reverse(), ...busur(...t[0], w / 2, der(ar[0]) - 90, der(ar[0]) - 270, 10)], c, o)
  }
  // riak cahaya dari kiri atas, sama arah dengan jendela di foto
  const alas = (w, riak) => { R(0, 0, 1024, 1024, 0.1, w); [[760, 0.16], [540, 0.18], [330, 0.2]].forEach(([r, o]) => S(0, 0, 0.1, r, 0, 90, riak, o)) }
  const cakram = (x, y, r, label, isi) => {
    C(x, y, r, '#17130f'); C(x, y, r * 0.88, '#39312a'); C(x, y, r * 0.86, '#17130f'); C(x, y, r * 0.7, '#39312a'); C(x, y, r * 0.68, '#17130f')
    S(x, y, r * 0.42, r * 0.97, 205, 245, '#ffffff', 0.16); S(x, y, r * 0.42, r * 0.97, 25, 65, '#ffffff', 0.1)
    C(x, y, r * 0.38, label); if (isi) C(x, y, r * 0.07, isi)
  }
  return {
    tanya() {
      alas('#e4672a', '#ffc489')
      P([...lengkung([250, 640], [262, 760], [226, 846], [150, 900]), ...lengkung([150, 900], [300, 908], [440, 870], [540, 780])], '#17130f')
      cakram(530, 474, 346, '#f8e7c4')
      ;[-64, 0, 64].forEach((d) => C(530 + d, 474, 21, '#17130f'))
    },
    lagu() {
      alas('#1d5a45', '#9ed3a8')
      const b = '#d4e6b5'
      K(lengkung([512, 760], [512, 610], [250, 640], [250, 440]), 34, b); K(lengkung([512, 760], [512, 600], [774, 660], [774, 500]), 34, b)
      K(lengkung([512, 760], [512, 600], [512, 480], [512, 300]), 34, b); K(lengkung([774, 500], [774, 400], [806, 350], [806, 250]), 28, b)
      C(250, 410, 96, '#f8e7c4'); C(250, 410, 34, '#1d5a45'); C(512, 250, 108, '#f8e7c4'); C(512, 250, 38, '#1d5a45')
      C(774, 510, 86, '#f8e7c4'); C(774, 510, 30, '#1d5a45'); C(806, 230, 66, '#f0803c'); C(806, 230, 22, '#1d5a45')
      cakram(512, 772, 168, '#f0803c', '#17130f')
    },
    jalur() {
      alas('#2f7484', '#bfe6e2')
      K(lengkung([238, 772], [238, 430], [786, 600], [786, 252]), 52, '#f8e7c4')
      C(372, 566, 46, '#f8e7c4'); C(372, 566, 24, '#2f7484'); C(652, 458, 46, '#f8e7c4'); C(652, 458, 24, '#2f7484')
      C(238, 772, 112, '#f8e7c4'); C(238, 772, 62, '#17130f'); C(786, 252, 138, '#17130f'); C(786, 252, 100, '#f0803c'); C(786, 252, 26, '#17130f')
    },
    analitik() {
      alas('#2b2520', '#d9a878')
      R(118, 196, 788, 640, 92, '#17130f'); R(118, 196, 788, 420, 92, '#f8e7c4'); R(118, 400, 788, 300, 0.1, '#f8e7c4')
      S(512, 744, 372, 390, 220, 292, '#17130f'); S(512, 744, 360, 402, 294, 320, '#cf4427')
      ;[220, 238, 256, 274, 292, 306, 320].forEach((a, i) => S(512, 744, 402, 446, a - 1.5, a + 1.5, i > 4 ? '#cf4427' : '#17130f'))
      K([[512, 744], [512 + 380 * Math.cos((283 * Math.PI) / 180), 744 + 380 * Math.sin((283 * Math.PI) / 180)]], 24, '#17130f')
      R(118, 694, 788, 60, 0.1, '#17130f'); C(512, 744, 60, '#f0803c')
    },
    kelola() {
      alas('#7c3a1d', '#f3b27a')
      cakram(668, 512, 254, '#f0803c', '#17130f')
      R(160, 236, 520, 552, 30, '#173f33', 0.35); R(150, 222, 520, 552, 30, '#2f6f58'); R(150, 222, 46, 552, 22, '#255a47')
      K([[318, 498], [530, 498]], 56, '#f8e7c4'); K([[424, 392], [424, 604]], 56, '#f8e7c4')
    },
    tampilan() {
      alas('#b9c6a4', '#fffbe6')
      for (let i = 0; i < 11; i++) { const a = 135 + i * 27; S(512, 530, 352, 412, a - 3.4, a + 3.4, i < 7 ? '#d9601f' : '#7d8a6b') }
      C(512, 546, 284, '#5f6b50', 0.45); C(512, 530, 284, '#17130f'); C(512, 530, 236, '#39312a'); C(512, 530, 228, '#26201b')
      S(512, 530, 0.1, 228, 200, 250, '#ffffff', 0.1); S(512, 530, 0.1, 228, 20, 70, '#ffffff', 0.07)
      const a = (297 * Math.PI) / 180; K([[512 + 120 * Math.cos(a), 530 + 120 * Math.sin(a)], [512 + 206 * Math.cos(a), 530 + 206 * Math.sin(a)]], 34, '#f8e7c4')
    },
  }
}
if (typeof module !== 'undefined') module.exports = resep
