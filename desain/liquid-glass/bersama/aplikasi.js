/* Logika bersama ketiga preview: dok, buka/tutup, percakapan, graf bukti.
   Isi jawaban berasal dari rekaman evaluasi (data.js). Tidak ada panggilan LLM atau backend. */
window.JR = (() => {
  const akar = document.documentElement
  const $ = (s, i = document) => i.querySelector(s)
  const $$ = (s, i = document) => [...i.querySelectorAll(s)]
  const esc = (t) => String(t ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c])
  const simbol = (n) => `<svg class="s" viewBox="0 0 24 24" aria-hidden="true">${window.SIMBOL[n] ?? ''}</svg>`
  const koma = (n, d) => n.toLocaleString('id-ID', d == null ? {} : { minimumFractionDigits: d, maximumFractionDigits: d })
  const tenang = matchMedia('(prefers-reduced-motion: reduce)').matches
  const alamat = new URLSearchParams(location.hash.slice(1))
  const diam = tenang || alamat.has('diam')

  // ---------------------------------------------------------------- data
  const DATA = window.DATA
  const LAIN = [
    'Lagu apa yang paling banyak dicover?',
    'Apakah lisensi Kopi Serai Payung Sekaki masih aktif?',
    'Siapa pencipta lagu Sephia dan lewat LMK mana royaltinya disalurkan?',
    'Tempat usaha mana yang paling sering memutar lagu pada Oktober 2026?',
  ]
  const WARNA = { Lagu: '#2f86e6', Rekaman: '#e2611f', Musisi: '#0a9c7e', Label: '#c07d00', Pengguna: '#d8437f', LMK: '#168a2b' }
  const NAMA_JENIS = { Pengguna: 'Tempat usaha' }
  const ALAT = { cari_entitas: 'Mencari entitas', jalankan_cypher: 'Menjalankan query Cypher', estimasi_royalti: 'Menghitung estimasi royalti' }
  const MODEL = ['claude-haiku-5.5', 'gpt-6-luna']

  const S = { buka: false, riwayat: [], aktif: null, model: 0 }
  let desain, panggung, dok
  const segarkan = (sebab) => desain.gambar(S, sebab)

  // ---------------------------------------------------------------- isi jawaban
  const JUDUL = { maksud: 'Maksud', langkah: 'Langkah', hasil: 'Hasil', catatan: 'Catatan' }
  const kolomRapi = (k) => (k[0].toUpperCase() + k.slice(1)).replaceAll('_', ' ').replace(/ rp$/, ' (Rp)').replace('Lmk', 'LMK')
  const nilaiRapi = (v) => (v == null ? '' : typeof v === 'number' ? koma(v) : /^[a-z]+(_[a-z]+)+$/.test(v) ? v.replaceAll('_', ' ') : v)
  const KUNCI = /\b(MATCH|OPTIONAL|WHERE|RETURN|WITH|ORDER BY|LIMIT|DISTINCT|AS|DESC|AND|OR|NOT|EXISTS|IN|CALL|YIELD|UNWIND|CASE|WHEN|THEN|ELSE|END)\b/g
  const warnaiCypher = (c) => esc(c).split('\n').map((b) => (/^\s*\/\//.test(b) ? `<s>${b}</s>` : b.replace(KUNCI, '<u>$1</u>'))).join('\n')

  const isi = {
    jawaban: (d) => Object.keys(JUDUL).filter((k) => d.bagian[k]).map((k) => `<section class="prosa bagian-${k}"><h3>${JUDUL[k]}</h3>${d.bagian[k]}</section>`).join(''),
    langkah: (d) => `<ol class="deret-langkah">${d.langkah.map((l) => `<li><b class="no">${l.no}</b><div>${ALAT[l.alat] ?? l.alat} <code>${l.alat}</code><span>${esc(l.ringkasan)}</span></div></li>`).join('')}</ol>`,
    cypher: (d) => d.cypher.map((c) => `<pre class="kode">${warnaiCypher(c)}</pre>`).join(''),
    tabel: (d) => {
      const angka = d.tabel.kolom.map((_, i) => d.tabel.baris.every((b) => b[i] == null || typeof b[i] === 'number'))
      return `<div class="gulir-tabel"><table><thead><tr>${d.tabel.kolom.map((k, i) => `<th${angka[i] ? ' class="angka"' : ''}>${esc(kolomRapi(k))}</th>`).join('')}</tr></thead><tbody>${d.tabel.baris.map((b) => `<tr>${b.map((v, i) => `<td${angka[i] ? ' class="angka"' : ''}>${esc(nilaiRapi(v))}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`
    },
    memuat: (e) => `<div class="memuat"><i class="putar"></i>Agen sedang mencari entitas dan menjalankan query…</div>${e.item && e.ke ? `<ol class="deret-langkah" style="margin-top:14px">${e.item.langkah.slice(0, e.ke).map((l) => `<li><b class="no">${l.no}</b><div>${ALAT[l.alat] ?? l.alat}<span>${esc(l.ringkasan)}</span></div></li>`).join('')}</ol>` : ''}`,
    tanpa: () => 'Pertanyaan ini belum punya jawaban rekaman. Preview desain hanya memuat tiga pertanyaan uji. Di web, agen menjawabnya langsung dari Neo4j.',
    meta: (d) => `${d.model}, ${koma(d.detik, 1)} detik, ${koma(d.masuk)} token masuk, ${koma(d.keluar)} token keluar, $${koma(d.usd, 4)}`,
  }
  const TAB = [['jawaban', 'Jawaban'], ['langkah', 'Langkah agen'], ['cypher', 'Cypher'], ['tabel', 'Tabel']]
  const tab = (e) => `<div class="tab" role="tablist">${TAB.map(([k, n]) => `<button role="tab" aria-selected="${e.tampil === k}" data-aksi="tampil" data-nilai="${k}">${n}</button>`).join('')}</div>`
  const biaya = () => '$' + koma(S.riwayat.reduce((a, e) => a + (e.status === 'selesai' ? e.item.usd : 0), 0), 4)
  const aturan = (teks = 'Cypher dari LLM hanya boleh membaca data') => `<p class="aturan">${simbol('aman')}<span>${teks}</span><span class="biaya">Biaya sesi ${biaya()}</span></p>`
  const penulis = (o = {}) => `<form class="penulis" data-aksi="kirim">
      ${o.daftar === false ? '' : `<button type="button" class="pil" data-aksi="panel" aria-expanded="false">${simbol('tanya')}<span class="lbl">Pertanyaan</span><b class="hitung"></b></button>`}
      <button type="button" class="pil" data-aksi="model" title="Ganti model">${simbol('model')}<span class="lbl nama-model"></span></button>
      ${o.reset === false ? '' : `<button type="button" class="pil" data-aksi="reset">${simbol('ulang')}<span class="lbl">Reset</span></button>`}
      <textarea rows="1" aria-label="Pertanyaan" placeholder="${o.contoh ?? 'Tulis pertanyaan Anda'}"></textarea>
      <button class="bulat kirim" aria-label="Kirim pertanyaan" disabled>${simbol('kirim')}</button></form>`
  const panelTanya = () => `<div class="panel-tanya kaca" role="dialog" aria-label="Preview pertanyaan"><div class="muatan gulir"></div></div>`

  function gambarPanel() {
    const m = $('.panel-tanya .muatan', panggung)
    if (!m) return
    const baris = (teks, aksi, nilai, tambahan = '') => `<li><button data-aksi="${aksi}" data-nilai="${nilai}">${esc(teks)}</button>${tambahan}</li>`
    m.innerHTML = (S.riwayat.length ? `<h2>Sudah ditanyakan</h2><ul>${S.riwayat.map((e) => baris(e.item?.judul ?? e.teks, 'lompat', e.id, `<button class="pil" data-aksi="ulangi" data-nilai="${e.id}">${simbol('ulang')}Ulangi</button>`)).join('')}</ul>` : '')
      + `<h2>Pertanyaan contoh</h2><ul>${DATA.map((d) => baris(d.teks, 'tanya', d.kode)).join('')}${LAIN.map((t, i) => baris(t, 'tanya', 'L' + i)).join('')}</ul>`
  }
  function panel(buka) {
    const p = $('.panel-tanya', panggung)
    if (!p) return
    if (buka) gambarPanel()
    p.classList.toggle('tampil', buka)
    p.inert = !buka
    $$('[data-aksi="panel"]', panggung).forEach((b) => b.setAttribute('aria-expanded', buka))
  }

  // Gambar kecil dari graf bukti sungguhan, dipakai sebagai avatar pertanyaan
  function grafMini(d, w = 48, h = w, r = 2.6) {
    const p = r + w * 0.14, q = r + h * 0.14, x = (n) => p + n.x * (w - 2 * p), y = (n) => q + n.y * (h - 2 * q)
    const cari = Object.fromEntries(d.graf.nodes.map((n) => [n.id, n]))
    return `<svg class="mini" viewBox="0 0 ${w} ${h}" width="${w}" height="${h}" aria-hidden="true">${d.graf.edges.map((e) => { const [a, b] = [cari[e.source], cari[e.target]]; return `<line x1="${x(a)}" y1="${y(a)}" x2="${x(b)}" y2="${y(b)}" stroke="currentColor" stroke-opacity=".5" stroke-width="${r * 0.32}"/>` }).join('')}${d.graf.nodes.map((n) => `<circle cx="${x(n)}" cy="${y(n)}" r="${n.masalah ? r * 1.35 : r}" fill="${n.masalah ? '#ff5a36' : WARNA[n.label]}"/>`).join('')}</svg>`
  }

  // ---------------------------------------------------------------- graf bukti: simpul berpegas yang bisa ditarik
  class Graf {
    constructor(el, d, o = {}) {
      Object.assign(this, { el, d, o: { tepi: [44, 70, 60, 70], ukuran: [26, 40], ...o } })
      el.classList.add('graf')
      const derajat = {}
      for (const e of d.graf.edges) { derajat[e.source] = (derajat[e.source] || 0) + 1; derajat[e.target] = (derajat[e.target] || 0) + 1 }
      const maks = Math.max(...Object.values(derajat)), [kecil, besar] = this.o.ukuran
      const satuNama = d.gambar === 'pohon' ? d.judul.replace('Cover ', '') : null
      this.simpul = d.graf.nodes.map((n) => {
        const b = document.createElement('button')
        const ujung = d.gambar === 'jalur' && derajat[n.id] === 1 // di jalur, yang dicari adalah kedua ujungnya
        const u = Math.round(d.gambar === 'jalur' ? (ujung ? besar : kecil + (besar - kecil) * 0.5) : kecil + (besar - kecil) * Math.sqrt((derajat[n.id] - 1) / Math.max(1, maks - 1)))
        const nama = n.nama === satuNama ? n.tahun : n.nama
        b.className = 'simpul' + (n.masalah ? ' masalah' : '')
        b.style.cssText = `--w:${WARNA[n.label]};--d:${n.masalah ? Math.max(u, besar) : u}px`
        b.setAttribute('aria-label', `${NAMA_JENIS[n.label] ?? n.label}: ${n.nama}${n.tahun ? ', ' + n.tahun : ''}${n.masalah ? ', belum berlisensi aktif' : ''}`)
        b.innerHTML = `${simbol(n.label)}<span class="tulisan">${esc(nama)}</span>`
        return { n, b, u, bobot: derajat[n.id] + (n.masalah ? 99 : 0) + (n.jenis === 'asli' ? 50 : 0), x: 0, y: 0, vx: 0, vy: 0, tx: 0, ty: 0, mulai: 0 }
      })
      const cari = Object.fromEntries(this.simpul.map((s) => [s.n.id, s]))
      this.sisi = d.graf.edges.map((e) => ({ a: cari[e.source], b: cari[e.target], tipe: e.tipe }))
      const pakaiTipe = d.gambar === 'jalur'
      const NS = 'http://www.w3.org/2000/svg'
      const svg = document.createElementNS(NS, 'svg'); svg.setAttribute('class', 'garis'); svg.setAttribute('aria-hidden', 'true')
      for (const s of this.sisi) {
        s.g = document.createElementNS(NS, 'line'); svg.append(s.g)
        if (pakaiTipe) { s.t = document.createElementNS(NS, 'text'); s.t.setAttribute('class', 'tipe'); s.t.textContent = s.tipe; svg.append(s.t) }
      }
      el.replaceChildren(svg, ...this.simpul.map((s) => s.b))
      for (const s of this.simpul) this.pasang(s)
      this.tata(true)
      document.fonts.ready.then(() => this.tulisan())
      let pertama = true
      this.mata = new ResizeObserver(() => { if (pertama) return (pertama = false); this.tata(true) })
      this.mata.observe(el)
    }
    tata(langsung) {
      const { width: w, height: h } = { width: this.el.clientWidth, height: this.el.clientHeight }
      const [a, k, b, l] = this.o.tepi
      for (const s of this.simpul) {
        s.tx = s.rx = l + s.n.x * (w - l - k); s.ty = s.ry = a + s.n.y * (h - a - b)
        if (langsung) { s.x = s.tx; s.y = s.ty; s.vx = s.vy = 0 }
      }
      this.taruh(); this.tulisan()
    }
    // Tulisan ditaruh di bawah atau di atas simpul, mana yang tidak bertabrakan. Kalau keduanya bertabrakan, tampil saat disentuh.
    tulisan() {
      const kotak = this.o.larang?.() ?? [] // daerah yang sudah terisi tulisan
      const kena = (r, s, jarak = 1) => { const dx = s.tx - Math.min(r[2], Math.max(r[0], s.tx)), dy = s.ty - Math.min(r[3], Math.max(r[1], s.ty)); return Math.hypot(dx, dy) < s.u / 2 + jarak }
      const w = this.el.clientWidth
      for (const s of [...this.simpul].sort((p, q) => q.bobot - p.bobot)) {
        const t = $('.tulisan', s.b)
        const tetangga = this.sisi.flatMap((e) => (e.a === s ? [e.b] : e.b === s ? [e.a] : []))
        const puncak = tetangga.length > 1 && tetangga.every((q) => q.ty > s.ty + 8)
        const muat = (atas, sempit) => {
          s.b.classList.toggle('sempit', sempit)
          const lw = t.offsetWidth / 2 + 2, lh = t.offsetHeight, y = atas ? s.ty - s.u / 2 - 7 - lh : s.ty + s.u / 2 + 5
          const r = [s.tx - lw, y, s.tx + lw, y + lh]
          return r[0] < 2 || r[2] > w - 2 || r[1] < 2 || this.simpul.some((q) => q !== s && kena(r, q, atas && !puncak ? 14 : 1)) || kotak.some((q) => r[0] < q[2] && r[2] > q[0] && r[1] < q[3] && r[3] > q[1]) ? null : r
        }
        let r = null, atas = false
        for (const [a, sempit] of puncak ? [[true, false], [false, false], [true, true], [false, true]] : [[false, false], [true, false], [false, true], [true, true]]) if ((r = muat((atas = a), sempit))) break
        s.b.classList.toggle('sembunyi', !r); s.b.classList.toggle('tulis-atas', !!r && atas)
        if (r) kotak.push(r)
      }
    }
    taruh() {
      for (const s of this.simpul) s.b.style.transform = `translate(${s.x.toFixed(1)}px,${s.y.toFixed(1)}px)${s.skala == null ? '' : ` scale(${s.skala.toFixed(3)})`}`
      for (const { a, b, g, t } of this.sisi) {
        g.setAttribute('x1', a.x); g.setAttribute('y1', a.y); g.setAttribute('x2', b.x); g.setAttribute('y2', b.y)
        const o = Math.min(a.skala ?? 1, b.skala ?? 1); g.style.opacity = o
        if (t) { t.setAttribute('x', (a.x + b.x) / 2); t.setAttribute('y', (a.y + b.y) / 2 + 4); t.style.opacity = o > 0.95 ? 1 : 0 }
      }
    }
    jalankan() {
      if (this.rangka) return
      let lalu = performance.now()
      const maju = (kini) => {
        const dt = Math.min(0.032, (kini - lalu) / 1000); lalu = kini
        let gerak = false
        for (const s of this.simpul) {
          if (s.mulai > kini) { gerak = true; continue }
          if (s.skala != null) { s.skala = Math.min(1, s.skala + dt * 3.2); if (s.skala === 1) s.skala = null; else gerak = true }
          if (s === this.tarik) { s.x = s.tx; s.y = s.ty; gerak = true; continue }
          const k = 120, c = 13
          s.vx += (k * (s.tx - s.x) - c * s.vx) * dt; s.vy += (k * (s.ty - s.y) - c * s.vy) * dt
          s.x += s.vx * dt; s.y += s.vy * dt
          if (Math.abs(s.tx - s.x) + Math.abs(s.ty - s.y) + Math.abs(s.vx) + Math.abs(s.vy) > 0.4) gerak = true
          else { s.x = s.tx; s.y = s.ty; s.vx = s.vy = 0 }
        }
        this.taruh()
        this.rangka = gerak ? requestAnimationFrame(maju) : 0
      }
      this.rangka = requestAnimationFrame(maju)
    }
    // Simpul menyebar dari satu titik (koordinat layar)
    sebar(px, py, jeda = 24) {
      if (diam) return
      const r = this.el.getBoundingClientRect(), kini = performance.now()
      const urut = [...this.simpul].sort((p, q) => q.bobot - p.bobot)
      urut.forEach((s, i) => { s.x = px - r.left; s.y = py - r.top; s.skala = 0.001; s.mulai = kini + i * jeda })
      this.taruh(); this.jalankan()
    }
    pasang(s) {
      const tetangga = () => new Set(this.sisi.flatMap((e) => (e.a === s ? [e.b] : e.b === s ? [e.a] : [])))
      const sorot = (ya) => {
        if (this.tarik && this.tarik !== s) return
        const t = tetangga().add(s)
        this.el.classList.toggle('sorot', ya)
        for (const q of this.simpul) q.b.classList.toggle('dekat', ya && t.has(q))
        for (const e of this.sisi) e.g.classList.toggle('dekat', ya && (e.a === s || e.b === s))
      }
      s.b.addEventListener('pointerenter', () => sorot(true)); s.b.addEventListener('pointerleave', () => sorot(false))
      s.b.addEventListener('focus', () => s.b.matches(':focus-visible') && sorot(true)); s.b.addEventListener('blur', () => sorot(false))
      let awal = null, geser = false
      s.b.addEventListener('pointerdown', (ev) => { s.b.setPointerCapture(ev.pointerId); awal = [ev.clientX, ev.clientY]; geser = false })
      s.b.addEventListener('pointermove', (ev) => {
        if (!awal) return
        const dx = ev.clientX - awal[0], dy = ev.clientY - awal[1]
        if (!geser && Math.hypot(dx, dy) < 5) return
        geser = true; this.tarik = s
        s.tx = s.rx + dx; s.ty = s.ry + dy
        for (const t of tetangga()) { t.tx = t.rx + dx * 0.28; t.ty = t.ry + dy * 0.28 }
        this.jalankan()
      })
      const lepas = () => { if (!awal) return; awal = null; this.tarik = null; for (const q of this.simpul) { q.tx = q.rx; q.ty = q.ry } this.jalankan() }
      s.b.addEventListener('pointerup', lepas); s.b.addEventListener('pointercancel', lepas)
      s.b.addEventListener('click', () => { if (geser) return (geser = false); kabar(`${s.b.getAttribute('aria-label')}. Di web, klik ini membuka halamannya.`) })
    }
    buang() { this.mata.disconnect(); cancelAnimationFrame(this.rangka) }
  }
  const legenda = (d) => `<div class="legenda">${[...new Set(d.graf.nodes.map((n) => n.label))].map((l) => `<span><i style="--w:${WARNA[l]}"></i>${NAMA_JENIS[l] ?? l}</span>`).join('')}${d.graf.nodes.some((n) => n.masalah) ? '<span><i class="masalah"></i>Belum berlisensi aktif</span>' : ''}</div>`
  const jumlah = (d) => `${d.graf.nodes.length} node, ${d.graf.edges.length} relasi`

  // ---------------------------------------------------------------- percakapan
  let nomor = 0
  function tanya(apa, instan) {
    let teks = apa, item = DATA.find((d) => d.kode === apa)
    if (/^L\d$/.test(apa)) teks = LAIN[+apa[1]]
    item ??= DATA.find((d) => d.teks === teks) ?? DATA.find((d) => new RegExp({ Q1: 'bengawan', Q2: 'kopi kampus', Q3: 'sengketa' }[d.kode], 'i').test(teks))
    if (item) teks = teks === item.kode ? item.teks : teks
    panel(false); $('#kabar').classList.remove('tampil')
    const ada = S.riwayat.find((e) => (item ? e.item === item : e.teks === teks))
    if (ada) { S.aktif = ada; return segarkan('lompat') }
    const e = { id: ++nomor, teks, item, status: 'memuat', ke: 0, tampil: 'jawaban' }
    S.riwayat.push(e); S.aktif = e
    const akhir = () => { if (!S.riwayat.includes(e)) return; e.status = item ? 'selesai' : 'tanpa'; if (S.aktif === e) segarkan('selesai') }
    if (instan) return akhir()
    segarkan('tanya')
    const n = item ? item.langkah.length : 0
    for (let i = 1; i <= n; i++) setTimeout(() => { if (!S.riwayat.includes(e)) return; e.ke = i; if (S.aktif === e) segarkan('langkah') }, 450 + i * 420)
    setTimeout(akhir, 1000 + n * 420)
  }
  const reset = () => { S.riwayat = []; S.aktif = null; panel(false); segarkan('reset') }

  // ---------------------------------------------------------------- pesan singkat
  let pewaktu
  function kabar(teks, lama = 3200) {
    const k = $('#kabar'); $('.muatan', k).textContent = teks
    k.classList.add('tampil'); clearTimeout(pewaktu); pewaktu = setTimeout(() => k.classList.remove('tampil'), lama)
  }

  // ---------------------------------------------------------------- gerak
  // Pegas teredam → easing linear() supaya animasi berjalan di browser, bukan per bingkai di JS
  function pegas(kaku = 190, redam = 20) {
    const titik = []; let x = 0, v = 0
    for (let i = 0; i < 240; i++) {
      if (i % 2 === 0) titik.push(+x.toFixed(4))
      for (let j = 0; j < 4; j++) { v += (kaku * (1 - x) - redam * v) / 240; x += v / 240 }
      if (Math.abs(1 - x) < 0.001 && Math.abs(v) < 0.01) break
    }
    titik.push(1)
    return { easing: `linear(${titik.join(',')})`, duration: (titik.length - 1) * 2 * (1000 / 60) }
  }
  const BAYANG = ['0 30px 80px -18px rgb(18 10 4 / 0), 0 8px 22px rgb(18 10 4 / 0)']
  const lapis = (el) => $$(':scope > .k, :scope > .muatan', el)
  class Urutan {
    a = []
    tambah(el, bingkai, { delay = 0, duration = 400, easing = 'cubic-bezier(.32,.72,0,1)' } = {}) {
      for (const x of [el].flat()) this.a.push({ x, bingkai, delay, duration, easing })
      return this
    }
    siap() {
      const total = Math.max(...this.a.map((q) => q.delay + q.duration))
      this.total = total
      this.a = this.a.map(({ x, bingkai, delay, duration, easing }) => { const g = x.animate(bingkai, { delay, duration, easing, fill: 'both', endDelay: total - delay - duration }); g.pause(); return g })
    }
    async arah(n) {
      this.ke = n
      for (const g of this.a) { if (n < 0 && g.playState === 'paused') g.currentTime = this.total; g.playbackRate = n < 0 ? -1.45 : 1; g.play() }
      await Promise.all(this.a.map((g) => g.finished)).catch(() => {})
      return this.ke === n
    }
    batal() { this.a.forEach((g) => g.cancel()) }
  }
  let U = null
  async function gerakkan(n) {
    if (diam) { panggung.inert = n < 0; return }
    panggung.inert = false
    panggung.style.pointerEvents = n < 0 ? 'none' : ''
    if (!U) {
      const r = $('[data-app="tanya"]', dok).getBoundingClientRect()
      U = new Urutan(); desain.gerak(U, { x: r.left + r.width / 2, y: r.top + r.height / 2, w: r.width }); U.siap()
    }
    const ini = U
    if (!(await ini.arah(n)) || U !== ini) return
    if (n < 0) { panggung.inert = true; panggung.style.pointerEvents = '' }
    ini.batal(); U = null
  }
  function buka(kode) {
    if (S.buka) return
    S.buka = true; akar.classList.add('terbuka'); $('#kabar').classList.remove('tampil')
    if (kode) tanya(kode, true)
    segarkan('buka'); gerakkan(1)
    if (!matchMedia('(pointer: coarse)').matches) setTimeout(() => S.buka && $('.penulis textarea', panggung)?.focus({ preventScroll: true }), diam ? 0 : 520)
  }
  function tutup() {
    if (!S.buka) return
    S.buka = false; akar.classList.remove('terbuka'); panel(false); $('#kabar').classList.remove('tampil')
    desain.tutup?.()
    if (panggung.contains(document.activeElement)) $('[data-app="tanya"]', dok).focus({ preventScroll: true })
    gerakkan(-1)
  }

  // ---------------------------------------------------------------- dok
  const APLIKASI = [
    ['tanya', 'Tanya Royalti'], ['lagu', 'Jelajah Lagu'], ['jalur', 'Jalur Kolaborasi'], ['analitik', 'Analitik'], ['kelola', 'Kelola Data'], null, ['tampilan', 'Tampilan'],
  ]
  function pasangDok() {
    dok = document.createElement('nav'); dok.id = 'dok'; dok.className = 'kaca'; dok.setAttribute('aria-label', 'Aplikasi')
    Object.assign(dok.dataset, { tebal: 26, kuat: 110 })
    dok.innerHTML = `<div class="muatan">${APLIKASI.map((a) => (a ? `<button class="app" data-app="${a[0]}" aria-label="${a[1]}"><img src="aset/ikon-${a[0]}.png" alt="" draggable="false"><span class="nama">${a[1]}</span>${a[0] === 'tanya' ? '<i class="titik"></i>' : ''}</button>` : '<i class="pemisah"></i>')).join('')}</div>`
    document.body.append(dok)
    // Ikon membesar mengikuti kursor, seperti dok macOS
    const app = $$('.app', dok).map((b) => ({ b, w: 0, t: 0 }))
    let dasar = 0, jalan = 0
    const ukur = () => { dasar = parseFloat(getComputedStyle(dok).getPropertyValue('--u')); app.forEach((a) => { a.b.style.removeProperty('--w'); a.w = a.t = dasar }); const c = dok.getBoundingClientRect(); app.forEach((a) => { const r = a.b.getBoundingClientRect(); a.p = r.left + r.width / 2 - (c.left + c.width / 2) }) }
    ukur(); addEventListener('resize', ukur)
    const langkah = () => {
      let gerak = false
      for (const a of app) { a.w += (a.t - a.w) * 0.24; if (Math.abs(a.t - a.w) > 0.2) gerak = true; else a.w = a.t; a.b.style.setProperty('--w', a.w.toFixed(2) + 'px') }
      jalan = gerak ? requestAnimationFrame(langkah) : 0
    }
    const mulai = () => { jalan ||= requestAnimationFrame(langkah) }
    dok.addEventListener('pointermove', (ev) => {
      if (ev.pointerType !== 'mouse' || tenang) return
      const x = ev.clientX - innerWidth / 2
      for (const a of app) { const j = Math.min(1, Math.abs(x - a.p) / 150); a.t = dasar * (1 + 0.42 * Math.cos((j * Math.PI) / 2) ** 2) }
      mulai()
    })
    dok.addEventListener('pointerleave', () => { app.forEach((a) => (a.t = dasar)); mulai() })
    dok.addEventListener('click', (ev) => {
      const b = ev.target.closest('.app'); if (!b) return
      const id = b.dataset.app
      if (id === 'tanya') return S.buka ? tutup() : buka()
      if (id === 'tampilan') return gantiTema()
      b.classList.remove('lompat'); void b.offsetWidth; b.classList.add('lompat')
      kabar(`${b.getAttribute('aria-label')} sudah ada di web. Di preview ini, yang bisa dibuka baru chatbotnya.`)
    })
  }
  function gantiTema() {
    const ke = akar.dataset.tema === 'gelap' ? 'terang' : 'gelap'
    const ubah = () => { akar.dataset.tema = ke; segarkan('tema') }
    if (document.startViewTransition && !diam) document.startViewTransition(ubah); else ubah()
  }

  // ---------------------------------------------------------------- mulai
  function mulai(d) {
    desain = d
    akar.dataset.tema = alamat.get('tema') ?? d.tema
    document.body.insertAdjacentHTML('beforeend', `<div id="latar"><img src="aset/latar.jpg" alt=""></div><main id="panggung" inert>${d.panggung}</main><div id="kabar" class="kaca" role="status" data-tebal="14" data-kuat="50"><div class="muatan"></div></div>`)
    panggung = $('#panggung'); pasangDok()
    $$('.panel-tanya', panggung).forEach((p) => (p.inert = true))
    Kaca.semua()
    d.siap?.()

    const kotak = $('.penulis textarea', panggung), kirim = $('.penulis .kirim', panggung)
    const nama = () => $$('.nama-model', panggung).forEach((e) => (e.textContent = MODEL[S.model]))
    const tinggi = () => { kotak.style.height = '42px'; kotak.style.height = Math.min(120, kotak.scrollHeight) + 'px'; kirim.disabled = !kotak.value.trim() }
    nama(); kotak.addEventListener('input', tinggi)
    kotak.addEventListener('keydown', (ev) => { if (ev.key === 'Enter' && !ev.shiftKey && !ev.isComposing) { ev.preventDefault(); kirimkan() } })
    const kirimkan = () => { const t = kotak.value.trim(); if (!t) return; kotak.value = ''; tinggi(); tanya(t) }
    panggung.addEventListener('submit', (ev) => { ev.preventDefault(); kirimkan() })
    panggung.addEventListener('click', (ev) => {
      const b = ev.target.closest('[data-aksi]')
      if (!b || b.tagName === 'FORM') { if (!ev.target.closest('.panel-tanya')) panel(false); return }
      const v = b.dataset.nilai
      const aksi = {
        tanya: () => tanya(v), lompat: () => { S.aktif = S.riwayat.find((e) => e.id === +v); panel(false); segarkan('lompat') },
        ulangi: () => { const e = v ? S.riwayat.find((x) => x.id === +v) : S.aktif; if (!e) return; S.riwayat = S.riwayat.filter((x) => x !== e); tanya(e.item?.kode ?? e.teks) },
        reset, tutup, tampil: () => { if (S.aktif) { S.aktif.tampil = v; segarkan('tampil') } },
        panel: () => panel(!$('.panel-tanya', panggung).classList.contains('tampil')),
        model: () => { S.model ^= 1; nama() },
      }
      ;(aksi[b.dataset.aksi] ?? d.aksi?.[b.dataset.aksi])?.(b)
    })
    addEventListener('keydown', (ev) => { if (ev.key !== 'Escape') return; if ($('.panel-tanya.tampil', panggung)) panel(false); else tutup() })
    segarkan('awal')
    if (alamat.has('buka')) { buka(alamat.get('buka') || null); if (alamat.get('tampil') && S.aktif) { S.aktif.tampil = alamat.get('tampil'); segarkan('tampil') } }
    akar.dataset.siap = ''
  }
  const hitung = () => { $$('.hitung', panggung).forEach((e) => (e.textContent = S.riwayat.length || '')); $$('.penulis [data-aksi="reset"]', panggung).forEach((e) => (e.hidden = !S.riwayat.length)) }

  return { S, DATA, LAIN, $, $$, esc, simbol, isi, tab, aturan, biaya, penulis, panelTanya, grafMini, Graf, legenda, jumlah, BAYANG, tanya, reset, kabar, pegas, lapis, buka, tutup, mulai, hitung, diam, koma }
})()
