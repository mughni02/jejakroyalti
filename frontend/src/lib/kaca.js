/*
  Mesin kaca cair (liquid glass). Dipakai lewat komponen <Kaca>.
  Setiap kaca punya tiga lapisan di belakang isinya:
    k-tepi  : tepi tebal yang MEMBIASKAN latar. Peta gesernya dihitung dari bentuk elemen, seperti lensa cembung.
    k-isi   : bagian tengah yang memburamkan latar.
    k-kilau : garis cahaya di pinggir.
  Pembiasan memakai backdrop-filter: url(#...), didukung Chrome dan Edge. Browser lain otomatis memakai blur biasa.
  Jangan memberi opacity, filter, mask, atau clip-path pada elemen .kaca itu sendiri: itu memutus backdrop-filter anaknya.
  Untuk animasi, gerakkan transform di .kaca dan opacity/clip-path di lapisannya (lihat lib/gerak.js).
*/
const NS = 'http://www.w3.org/2000/svg'
const bisa = /Chrome\//.test(navigator.userAgent) && CSS.supports('backdrop-filter', 'url(#a)')

const wadah = document.createElementNS(NS, 'svg')
wadah.setAttribute('width', 0)
wadah.setAttribute('height', 0)
wadah.setAttribute('aria-hidden', 'true')
wadah.style.cssText = 'position:absolute;overflow:hidden'
document.body.prepend(wadah)

function buatEl(nama, atribut, induk) {
  const e = document.createElementNS(NS, nama)
  for (const [k, v] of Object.entries(atribut)) e.setAttribute(k, v)
  induk.append(e)
  return e
}

// Peta geser: merah = arah x, hijau = arah y, 128 = diam.
// Topeng: transparan di pinggir (supaya biasannya terlihat) lalu penuh di tengah.
function lukis(w, h, r, tebal) {
  const s = w * h > 160000 ? 0.5 : 1 // kaca besar cukup setengah resolusi
  const W = Math.max(2, Math.round(w * s))
  const H = Math.max(2, Math.round(h * s))
  const kanvas = () => Object.assign(document.createElement('canvas'), { width: W, height: H })
  const a = kanvas()
  const b = kanvas()
  const ca = a.getContext('2d')
  const cb = b.getContext('2d')
  const da = ca.createImageData(W, H)
  const db = cb.createImageData(W, H)
  for (let j = 0; j < H; j++) {
    for (let i = 0; i < W; i++) {
      const k = (j * W + i) * 4
      const x = (i + 0.5) / s - w / 2
      const y = (j + 0.5) / s - h / 2
      const qx = Math.abs(x) - (w / 2 - r)
      const qy = Math.abs(y) - (h / 2 - r)
      const sudut = Math.hypot(Math.max(qx, 0), Math.max(qy, 0))
      const d = r - sudut - Math.min(Math.max(qx, qy), 0) // jarak ke pinggir, positif di dalam
      let gx = 0
      let gy = 0
      if (d < tebal) {
        const t = Math.min(1, Math.max(0, 1 - d / tebal))
        const m = 1 - Math.sqrt(1 - t * t) // lengkung lensa
        let nx = 0
        let ny = 0
        if (qx > 0 && qy > 0 && sudut) {
          nx = (qx / sudut) * Math.sign(x)
          ny = (qy / sudut) * Math.sign(y)
        } else if (qx > qy) nx = Math.sign(x)
        else ny = Math.sign(y)
        gx = -nx * m
        gy = -ny * m
      }
      da.data[k] = 128 + 127 * gx
      da.data[k + 1] = 128 + 127 * gy
      da.data[k + 2] = 128
      da.data[k + 3] = 255
      const u = Math.min(1, Math.max(0, (d / tebal - 0.12) / 0.88))
      db.data[k + 3] = 255 * u * u * (3 - 2 * u)
    }
  }
  ca.putImageData(da, 0, 0)
  cb.putImageData(db, 0, 0)
  return { peta: a.toDataURL(), topeng: b.toDataURL() }
}

// Merah, hijau, dan biru dibiaskan sedikit berbeda → pinggir pelangi tipis seperti kaca sungguhan
const PELANGI = 0.12
const KANAL = [
  ['m', '1 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 1 0', 1 + PELANGI],
  ['h', '0 0 0 0 0  0 1 0 0 0  0 0 0 0 0  0 0 0 1 0', 1],
  ['b', '0 0 0 0 0  0 0 0 0 0  0 0 1 0 0  0 0 0 1 0', 1 - PELANGI],
]

let nomor = 0

export function pasangKaca(el, { tepi, isi }, { tebal, kuat }) {
  const id = `bias${++nomor}`
  const f = buatEl('filter', { id, x: 0, y: 0, filterUnits: 'userSpaceOnUse', primitiveUnits: 'userSpaceOnUse', 'color-interpolation-filters': 'sRGB' }, wadah)
  const gambar = buatEl('feImage', { x: 0, y: 0, result: 'peta', preserveAspectRatio: 'none' }, f)
  for (const [n, matriks, kali] of KANAL) {
    buatEl('feDisplacementMap', { in: 'SourceGraphic', in2: 'peta', scale: kuat * kali, xChannelSelector: 'R', yChannelSelector: 'G', result: 'g' + n }, f)
    buatEl('feColorMatrix', { in: 'g' + n, type: 'matrix', values: matriks, result: n }, f)
  }
  buatEl('feBlend', { in: 'm', in2: 'h', mode: 'screen', result: 'mh' }, f)
  buatEl('feBlend', { in: 'mh', in2: 'b', mode: 'screen' }, f)

  let lama = [0, 0]
  let tunda = null
  const ukur = (w, h) => {
    for (const e of [f, gambar]) {
      e.setAttribute('width', w)
      e.setAttribute('height', h)
    }
  }
  function segarkan() {
    clearTimeout(tunda)
    const w = el.offsetWidth
    const h = el.offsetHeight
    if (!w || !h || (w === lama[0] && h === lama[1])) return
    const r = Math.min(parseFloat(getComputedStyle(el).borderTopLeftRadius) || 0, w / 2, h / 2)
    const { peta, topeng } = lukis(w, h, Math.max(r, 1), Math.min(tebal, w / 2, h / 2))
    ukur(w, h)
    gambar.setAttribute('href', peta)
    isi.style.maskImage = `url(${topeng})`
    if (bisa) tepi.style.backdropFilter = `url(#${id}) blur(1.2px) brightness(1.1) saturate(1.25)`
    lama = [w, h]
  }
  const mata = new ResizeObserver(() => {
    if (!lama[0]) return segarkan()
    if (el.offsetWidth === lama[0] && el.offsetHeight === lama[1]) return
    ukur(el.offsetWidth, el.offsetHeight) // selama berubah ukuran: regangkan dulu, lukis ulang setelah diam
    clearTimeout(tunda)
    tunda = setTimeout(segarkan, 140)
  })
  mata.observe(el)
  return {
    segarkan,
    lepas() {
      mata.disconnect()
      clearTimeout(tunda)
      f.remove()
    },
  }
}
