// Gerak buka/tutup jendela. Semua memakai Web Animations supaya halus dan bisa dibalik di tengah jalan.
export const TENANG = matchMedia('(prefers-reduced-motion: reduce)')

// Pegas teredam → easing linear(), jadi pegasnya dihitung sekali dan dijalankan oleh browser
export function pegas(kaku = 190, redam = 20) {
  const titik = []
  let x = 0
  let v = 0
  for (let i = 0; i < 240; i++) {
    if (i % 2 === 0) titik.push(+x.toFixed(4))
    for (let j = 0; j < 4; j++) {
      v += (kaku * (1 - x) - redam * v) / 240
      x += v / 240
    }
    if (Math.abs(1 - x) < 0.001 && Math.abs(v) < 0.01) break
  }
  titik.push(1)
  return { easing: `linear(${titik.join(',')})`, duration: (titik.length - 1) * 2 * (1000 / 60) }
}

// Sekumpulan animasi dengan panjang yang sama, jadi bisa dimainkan maju (buka) dan mundur (tutup) serempak
export class Urutan {
  daftar = []
  tambah(el, bingkai, { delay = 0, duration = 400, easing = 'cubic-bezier(.32,.72,0,1)' } = {}) {
    for (const x of [el].flat()) if (x) this.daftar.push({ x, bingkai, delay, duration, easing })
    return this
  }
  siap() {
    this.total = Math.max(...this.daftar.map((q) => q.delay + q.duration))
    this.daftar = this.daftar.map(({ x, bingkai, delay, duration, easing }) => {
      const g = x.animate(bingkai, { delay, duration, easing, fill: 'both', endDelay: this.total - delay - duration })
      g.pause()
      return g
    })
    return this
  }
  // arah 1 = buka, -1 = tutup. Mengembalikan false kalau di tengah jalan arahnya berubah.
  async mainkan(arah) {
    this.arah = arah
    for (const g of this.daftar) {
      if (arah < 0 && g.playState === 'paused') g.currentTime = this.total
      g.playbackRate = arah < 0 ? -1.45 : 1
      g.play()
    }
    await Promise.all(this.daftar.map((g) => g.finished)).catch(() => {})
    return this.arah === arah
  }
  batal() {
    this.daftar.forEach((g) => g.cancel())
  }
}

/*
  Kaca "dituang" dari ikon: lidah sempit naik dari dok, lalu melebar dari atas ke bawah.
  Hasilnya titik-titik poligon untuk clip-path pada saat t (0..1).
  r = kotak jendela di layar, ikon = { x, w } titik tengah dan lebar ikon di dok.
*/
const mulus = (v) => ((v = Math.min(1, Math.max(0, v))), v * v * (3 - 2 * v))
function lidah(r, ikon, t) {
  const R = 34
  const { width: W, height: H } = r
  const x0 = ikon.x - r.left
  const lebarIkon = ikon.w * 0.42
  const naik = 1 - (1 - Math.min(1, t / 0.62)) ** 3
  const tinggi = Math.max(1, naik * H)
  const baris = [
    ...Array.from({ length: 15 }, (_, i) => (i / 14) * (1 - R / H)),
    ...[0.25, 0.5, 0.72, 0.88, 0.97, 1].map((q) => 1 - R / H + (R / H) * q),
  ]
  const kiri = []
  const kanan = []
  for (const v of baris) {
    const m = mulus((t - 0.16 - (1 - v) * 0.34) / 0.5)
    let a = (x0 - lebarIkon) * (1 - m)
    let b = x0 + lebarIkon + (W - (x0 + lebarIkon)) * m
    const k = (v - (1 - R / H)) / (R / H)
    if (k > 0) {
      const lengkung = Math.min(R, (b - a) / 2) * (1 - Math.sqrt(1 - k * k))
      a += lengkung
      b -= lengkung
    }
    const y = H - v * tinggi
    kiri.push(`${a.toFixed(1)}px ${y.toFixed(1)}px`)
    kanan.push(`${b.toFixed(1)}px ${y.toFixed(1)}px`)
  }
  return [...kiri, ...kanan.reverse()]
}
const isiLidah = (p) => `polygon(${p.join(',')})`
// Cincin tipis mengikuti bentuk lidah: poligon luar dikurangi poligon yang digeser ke dalam
function tepiLidah(p) {
  const n = p.length / 2
  const dalam = p.map((q, i) => {
    const [x, y] = q.split(' ').map(parseFloat)
    return `${(x + (i < n ? 1.8 : -1.8)).toFixed(1)}px ${(y + (i === n - 1 || i === n ? 1.8 : 0)).toFixed(1)}px`
  })
  return `polygon(evenodd,${[...p, p[0], ...dalam, dalam[0]].join(',')})`
}

const lapisan = (el) => [...el.children].filter((x) => x.matches('.k, .muatan') && !x.matches('.k-lidah'))
const TANPA_BAYANG = '0 30px 80px -18px rgb(18 10 4 / 0), 0 8px 22px rgb(18 10 4 / 0)'

export function gerakJendela(jendela, rel, ikon) {
  const r = jendela.getBoundingClientRect()
  const U = new Urutan()
  const bentuk = Array.from({ length: 21 }, (_, i) => lidah(r, ikon, i / 20))
  const cincin = jendela.querySelector(':scope > .k-lidah')
  U.tambah(lapisan(jendela), bentuk.map((p) => ({ clipPath: isiLidah(p) })), { duration: 620, easing: 'linear' })
  U.tambah(cincin, bentuk.map((p) => ({ clipPath: tepiLidah(p) })), { duration: 620, easing: 'linear' })
  U.tambah(cincin, [{ opacity: 1 }, { opacity: 1, offset: 0.8 }, { opacity: 0 }], { duration: 700, easing: 'linear' })
  U.tambah(jendela, [{ boxShadow: TANPA_BAYANG }, { boxShadow: getComputedStyle(jendela).boxShadow }], { delay: 520, duration: 200 })
  U.tambah(jendela.querySelector('.isi-jendela'), [{ opacity: 0 }, { opacity: 1 }], { delay: 350, duration: 270 })
  if (rel) {
    const jarak = r.left - rel.getBoundingClientRect().left
    U.tambah(rel, [{ transform: `translate(${jarak}px, 0) scale(.5)` }, { transform: 'none' }], { delay: 420, ...pegas(230, 21) })
    U.tambah(lapisan(rel), [{ opacity: 0 }, { opacity: 1 }], { delay: 420, duration: 160 })
  }
  return U.siap()
}
