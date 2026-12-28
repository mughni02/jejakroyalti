/* Mesin kaca cair.
   Setiap elemen .kaca mendapat tiga lapisan di belakang isinya:
     k-tepi  : tepi tebal yang MEMBIASKAN latar (peta geser dihitung dari bentuk elemen, seperti lensa cembung)
     k-isi   : bagian tengah yang memburamkan latar
     k-kilau : garis cahaya di pinggir
   Pembiasan memakai backdrop-filter: url(#...), didukung Chrome dan Edge. Browser lain otomatis memakai blur biasa.
   Jangan memberi opacity, filter, mask, atau clip-path pada .kaca itu sendiri: itu memutus backdrop-filter anaknya. */
window.Kaca = (() => {
  const NS = 'http://www.w3.org/2000/svg'
  const wadah = document.createElementNS(NS, 'svg')
  wadah.setAttribute('width', 0); wadah.setAttribute('height', 0); wadah.setAttribute('aria-hidden', 'true')
  wadah.style.cssText = 'position:absolute;overflow:hidden'
  document.body.prepend(wadah)
  const bisa = /Chrome\//.test(navigator.userAgent) && CSS.supports('backdrop-filter', 'url(#a)')
  document.documentElement.classList.toggle('tanpa-bias', !bisa)
  let nomor = 0

  // Peta geser: merah = arah x, hijau = arah y, 128 = diam. Alpha topeng: tepi ke tengah.
  function lukis(w, h, r, tebal) {
    const s = w * h > 160000 ? 0.5 : 1
    const W = Math.max(2, Math.round(w * s)), H = Math.max(2, Math.round(h * s))
    const buat = () => { const c = document.createElement('canvas'); c.width = W; c.height = H; return c }
    const [a, b] = [buat(), buat()]
    const [ca, cb] = [a.getContext('2d'), b.getContext('2d')]
    const [da, db] = [ca.createImageData(W, H), cb.createImageData(W, H)]
    for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) {
      const k = (j * W + i) * 4
      const x = (i + 0.5) / s - w / 2, y = (j + 0.5) / s - h / 2
      const qx = Math.abs(x) - (w / 2 - r), qy = Math.abs(y) - (h / 2 - r)
      const sudut = Math.hypot(Math.max(qx, 0), Math.max(qy, 0))
      const d = r - sudut - Math.min(Math.max(qx, qy), 0) // jarak ke pinggir, positif di dalam
      let gx = 0, gy = 0, t = 0
      if (d < tebal) {
        t = Math.min(1, Math.max(0, 1 - d / tebal))
        const m = 1 - Math.sqrt(1 - t * t) // lengkung lensa
        let nx = 0, ny = 0
        if (qx > 0 && qy > 0 && sudut) { nx = (qx / sudut) * Math.sign(x); ny = (qy / sudut) * Math.sign(y) }
        else if (qx > qy) nx = Math.sign(x)
        else ny = Math.sign(y)
        gx = -nx * m; gy = -ny * m
      }
      da.data[k] = 128 + 127 * gx; da.data[k + 1] = 128 + 127 * gy; da.data[k + 2] = 128; da.data[k + 3] = 255
      const u = Math.min(1, Math.max(0, (d / tebal - 0.12) / 0.88))
      db.data[k + 3] = 255 * u * u * (3 - 2 * u)
    }
    ca.putImageData(da, 0, 0); cb.putImageData(db, 0, 0)
    return { peta: a.toDataURL(), topeng: b.toDataURL() }
  }

  const buatEl = (nama, atribut, induk) => {
    const e = document.createElementNS(NS, nama)
    for (const [k, v] of Object.entries(atribut)) e.setAttribute(k, v)
    induk?.append(e)
    return e
  }

  function pasang(el) {
    if (el._kaca) return
    const [tepi, isi, kilau] = ['k-tepi', 'k-isi', 'k-kilau'].map((n) => { const i = document.createElement('i'); i.className = 'k ' + n; i.setAttribute('aria-hidden', 'true'); return i })
    el.prepend(tepi, isi, kilau)
    const id = 'bias' + ++nomor
    const tebal = +(el.dataset.tebal || 22), kuat = +(el.dataset.kuat || 90), pelangi = +(el.dataset.pelangi ?? 0.12)
    const f = buatEl('filter', { id, x: 0, y: 0, filterUnits: 'userSpaceOnUse', primitiveUnits: 'userSpaceOnUse', 'color-interpolation-filters': 'sRGB' }, wadah)
    const gambar = buatEl('feImage', { x: 0, y: 0, result: 'peta', preserveAspectRatio: 'none' }, f)
    if (pelangi) {
      // Merah, hijau, biru dibiaskan sedikit berbeda → pinggir pelangi tipis seperti kaca sungguhan
      const kanal = [['1 0 0 0 0 0 0 0 0 0 0 0 0 0 0', 1 + pelangi, 'm'], ['0 0 0 0 0 0 1 0 0 0 0 0 0 0 0', 1, 'h'], ['0 0 0 0 0 0 0 0 0 0 0 0 1 0 0', 1 - pelangi, 'b']]
      for (const [matriks, kali, n] of kanal) {
        buatEl('feDisplacementMap', { in: 'SourceGraphic', in2: 'peta', scale: kuat * kali, xChannelSelector: 'R', yChannelSelector: 'G', result: 'g' + n }, f)
        buatEl('feColorMatrix', { in: 'g' + n, type: 'matrix', values: matriks + ' 0 0 0 1 0', result: n }, f)
      }
      buatEl('feBlend', { in: 'm', in2: 'h', mode: 'screen', result: 'mh' }, f)
      buatEl('feBlend', { in: 'mh', in2: 'b', mode: 'screen' }, f)
    } else buatEl('feDisplacementMap', { in: 'SourceGraphic', in2: 'peta', scale: kuat, xChannelSelector: 'R', yChannelSelector: 'G' }, f)
    let lama = [0, 0], tunda
    const ukur = (w, h) => { for (const e of [f, gambar]) { e.setAttribute('width', w); e.setAttribute('height', h) } }
    const gambarUlang = () => {
      const w = Math.round(el.offsetWidth), h = Math.round(el.offsetHeight)
      if (!w || !h) return
      const r = Math.min(parseFloat(getComputedStyle(el).borderTopLeftRadius) || 0, w / 2, h / 2)
      const { peta, topeng } = lukis(w, h, Math.max(r, 1), Math.min(tebal, w / 2, h / 2))
      ukur(w, h)
      gambar.setAttribute('href', peta)
      isi.style.maskImage = `url(${topeng})`
      if (bisa) tepi.style.backdropFilter = `url(#${id}) blur(1.2px) brightness(1.1) saturate(1.25)`
      lama = [w, h]
    }
    new ResizeObserver(() => {
      const w = el.offsetWidth, h = el.offsetHeight
      if (w === lama[0] && h === lama[1]) return
      if (lama[0]) ukur(w, h) // selama berubah ukuran: regangkan dulu, lukis ulang setelah diam
      clearTimeout(tunda)
      if (lama[0]) tunda = setTimeout(gambarUlang, 140); else gambarUlang()
    }).observe(el)
    el._kaca = { gambarUlang }
  }
  return { pasang, semua: (akar = document) => akar.querySelectorAll('.kaca').forEach(pasang), bisa }
})()
