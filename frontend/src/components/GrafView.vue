<script setup>
import { computed, onBeforeUnmount, onMounted, ref, shallowRef, watch } from 'vue'
import cytoscape from 'cytoscape'
import dagre from 'cytoscape-dagre'
import { useRouter } from 'vue-router'
import { ArrowUpRight, Maximize2, ZoomIn, ZoomOut, X } from 'lucide-vue-next'
import { gayaLabel, warnaCss } from '../lib/warna.js'
import { ikonNode } from '../lib/ikon-node.js'
import { tema } from '../lib/tema.js'
import { TENANG } from '../lib/gerak.js'
import { halamanNode, tujuanNode } from '../lib/tujuan.js'

if (!cytoscape.__dagreTerpasang) {
  cytoscape.use(dagre)
  cytoscape.__dagreTerpasang = true
}

/*
  Graf Cytoscape dari `elements` kontrak API: { nodes: [{id,label,nama,sub?,jenis?,tanda?}], edges: [{source,target,tipe}] }
  tata: 'pohon' (dagre kanan→kiri, akar di kiri) | 'jalur' (garis lurus sesuai urutan node) | 'cose' (bebas)
*/
const props = defineProps({
  elements: { type: Object, default: null },
  tata: { type: String, default: 'cose' },
  tinggi: { type: String, default: '440px' },
  polos: Boolean, // tanpa bingkai sendiri (dipakai di dalam kartu lain)
  sebar: Boolean, // node menyebar dari tengah saat pertama digambar
  besar: Boolean, // graf memenuhi jendela: node dan huruf boleh lebih besar
  // Kalau diisi, klik node membuka halaman yang membahasnya; teks ini jadi label tombol kembalinya.
  kembali: { type: String, default: '' },
})
const emit = defineEmits(['mini']) // gambar kecil graf ini: { titik, garis }, dipakai di daftar pertanyaan
const router = useRouter()

const wadah = ref(null)
const elLegenda = ref(null)
const cy = shallowRef(null)
const dipilih = ref(null) // node yang diklik
const disorot = ref(null) // node di bawah kursor
const terpilih = computed(() => disorot.value ?? dipilih.value)
const galatPindah = ref('')
let pengamat = null

const FONT = '"Plus Jakarta Sans Variable", system-ui, sans-serif'
const MONO = '"JetBrains Mono Variable", ui-monospace, monospace'
const KUNCI_INTERNAL = new Set(['warna', 'ikon', 'teks', 'lebarTeks', 'ukuran', 'cincin', 'id', 'label', 'nama', 'sub', 'tanda', 'disebut'])

const jumlahNode = computed(() => props.elements?.nodes?.length ?? 0)

const legenda = computed(() => {
  const nodes = props.elements?.nodes ?? []
  const label = [...new Set(nodes.map((n) => n.label))].map((l) => ({ kunci: l, ...gayaLabel(l) }))
  const tambahan = []
  if (nodes.some((n) => n.jenis === 'asli') && !nodes.some((n) => n.disebut)) tambahan.push({ kunci: 'asli', teks: 'Rekaman asli', gaya: 'tebal' })
  if (nodes.some((n) => n.jenis === 'sampling')) tambahan.push({ kunci: 'sampling', teks: 'Sampling', gaya: 'putus' })
  if (nodes.some((n) => n.tanda === 'pelanggaran'))
    tambahan.push({ kunci: 'pelanggaran', teks: 'Tanpa lisensi aktif', gaya: 'kritis' })
  if (nodes.some((n) => n.disebut)) tambahan.push({ kunci: 'disebut', teks: 'Disebut di jawaban', gaya: 'tebal' })
  return { label, tambahan }
})

// Ukuran node: yang dicari (akar, asal, tujuan) paling besar, lalu rekaman asli dan yang bermasalah.
function ukuranNode(n, jumlah) {
  const dasar = jumlah > 70 ? 18 : jumlah > 32 ? 24 : 28
  if (['akar', 'asal', 'tujuan'].includes(n.tanda)) return dasar + 14
  return n.jenis === 'asli' || n.tanda === 'pelanggaran' ? dasar + 6 : dasar
}

// Di pohon cover semua judulnya sama dengan lagunya, jadi yang ditulis cukup nama pelakunya
function tulisan(n, judulAkar) {
  if (!n.sub) return n.nama ?? ''
  if (props.tata === 'pohon' && n.nama === judulAkar) return n.sub
  return `${n.nama}\n${n.sub}`
}

function keElemen(el) {
  const jumlah = el?.nodes?.length ?? 0
  const judulAkar = el?.nodes?.find((n) => n.tanda === 'akar')?.nama
  const adaDisebut = el?.nodes?.some((n) => n.disebut)
  const nodes = (el?.nodes ?? []).map((n) => ({
    data: {
      ...n,
      id: String(n.id),
      warna: gayaLabel(n.label).warna,
      ikon: ikonNode[n.label] ?? ikonNode.Rekaman,
      ukuran: ukuranNode(n, jumlah),
      cincin: adaDisebut ? !!n.disebut : n.jenis === 'asli',
      teks: tulisan(n, judulAkar),
      lebarTeks: 124,
    },
  }))
  const ada = new Set(nodes.map((n) => n.data.id))
  const edges = (el?.edges ?? [])
    .filter((e) => ada.has(String(e.source)) && ada.has(String(e.target)))
    .map((e, i) => ({
      data: { id: `e${i}-${e.source}-${e.tipe}-${e.target}`, source: String(e.source), target: String(e.target), tipe: e.tipe },
    }))
  return { nodes, edges }
}

const tegak = () => (wadah.value?.clientWidth ?? 999) < 520

function opsiTata(nodes) {
  if (props.tata === 'pohon') return { name: 'dagre', rankDir: 'RL', nodeSep: 16, rankSep: 160, edgeSep: 6 }
  const preset = (posisi) => ({ name: 'preset', positions: (node) => posisi[node.id()] })
  if (props.tata === 'jalur') return preset(Object.fromEntries(nodes.map((n, i) => [n.data.id, tegak() ? { x: 0, y: i * 72 } : { x: i * 165, y: 0 }])))
  // tanpa relasi sama sekali (mis. daftar tempat usaha): susun rapi dalam kisi
  if (!props.elements?.edges?.length) {
    const kolom = nodes.length <= 6 ? nodes.length : Math.ceil(Math.sqrt(nodes.length * 2.2))
    return preset(Object.fromEntries(nodes.map((n, i) => [n.data.id, { x: (i % kolom) * 150, y: Math.floor(i / kolom) * 80 }])))
  }
  const urut = rantai()
  if (urut) return preset(Object.fromEntries(urut.map((id, i) => [id, { x: i * 130, y: (i % 2) * 84 }])))
  const n = nodes.length
  return { name: 'cose', animate: false, randomize: false, nodeRepulsion: () => 26000 + n * 1600, idealEdgeLength: () => 95 + Math.min(n, 60) * 1.4, nodeOverlap: 40 }
}

// Kalau graf hanya satu rantai (A–B–C–…), kembalikan urutan node-nya supaya bisa digambar dari kiri ke kanan
function rantai() {
  const n = cy.value.nodes()
  if (n.length < 3 || n.length > 9) return null
  const ujung = n.filter((x) => x.neighborhood('node').length === 1)
  if (ujung.length !== 2 || n.some((x) => x.neighborhood('node').length > 2)) return null
  const urut = [ujung[0]]
  while (urut.length < n.length) {
    const lanjut = urut.at(-1).neighborhood('node').filter((x) => !urut.some((u) => u.id() === x.id()))
    if (!lanjut.length) return null
    urut.push(lanjut[0])
  }
  return urut.map((x) => x.id())
}

function buatGaya() {
  const TINTA = warnaCss('tinta'), TINTA_2 = warnaCss('tinta-2')
  const GRAF = warnaCss('graf'), KRITIS = warnaCss('kritis'), TEPI = warnaCss('tepi')
  return [
  {
    selector: 'node',
    style: {
      'background-color': 'data(warna)',
      'background-image': 'data(ikon)',
      'background-width': '52%',
      'background-height': '52%',
      shape: 'ellipse',
      width: 'data(ukuran)',
      height: 'data(ukuran)',
      'border-width': 1.2,
      'border-color': '#fff',
      'border-opacity': 0.55,
      label: 'data(teks)',
      'font-family': FONT,
      'font-size': 11.5,
      'font-weight': 600,
      color: TINTA,
      'text-valign': 'bottom',
      'text-halign': 'center',
      'text-margin-y': 5,
      'text-wrap': 'wrap',
      'text-max-width': 'data(lebarTeks)',
      'line-height': 1.25,
      'text-outline-color': GRAF,
      'text-outline-width': 2.2,
      'text-outline-opacity': 0.72,
      'overlay-opacity': 0,
    },
  },
  { selector: 'node[jenis = "sampling"]', style: { 'border-color': TINTA, 'border-opacity': 1, 'border-width': 2, 'border-style': 'dashed' } },
  // cincin terang: node yang disebut di jawaban, atau rekaman asli kalau tidak ada yang disebut
  { selector: 'node[?cincin]', style: { 'outline-color': TINTA, 'outline-width': 2, 'outline-offset': 2.5, 'outline-opacity': 0.9, 'font-weight': 700 } },
  // tanpa lisensi aktif: cincin merah tebal
  { selector: 'node[tanda = "pelanggaran"]', style: { 'outline-color': KRITIS, 'outline-width': 3.5, 'outline-offset': 2.5, 'outline-opacity': 1, 'font-weight': 700 } },
  { selector: 'node[tanda = "akar"], node[tanda = "asal"], node[tanda = "tujuan"]', style: { 'font-weight': 700, 'font-size': 13 } },
  { selector: 'node.jalur', style: { 'text-margin-y': 8 } },
  { selector: 'node:selected', style: { 'underlay-color': TINTA, 'underlay-opacity': 0.16, 'underlay-padding': 9, 'underlay-shape': 'ellipse' } },
  {
    selector: 'edge',
    style: {
      width: 1.4,
      'line-color': TEPI,
      'target-arrow-color': TEPI,
      'target-arrow-shape': 'triangle',
      'arrow-scale': 0.8,
      'target-distance-from-node': 3,
      'curve-style': 'bezier',
      'overlay-opacity': 0,
    },
  },
  {
    selector: 'edge.berlabel, edge.berlabel-sorot',
    style: {
      label: 'data(tipe)',
      'font-family': MONO,
      'font-size': 9.5,
      'font-weight': 600,
      color: TINTA_2,
      'text-rotation': 'autorotate',
      'text-outline-color': GRAF,
      'text-outline-width': 2.5,
      'text-outline-opacity': 0.9,
    },
  },
  { selector: 'node.kanan', style: { 'text-halign': 'right', 'text-valign': 'center', 'text-margin-x': 6, 'text-margin-y': 0 } },
  { selector: 'node.kiri', style: { 'text-halign': 'left', 'text-valign': 'center', 'text-margin-x': -6, 'text-margin-y': 0 } },
  { selector: 'node.atas', style: { 'text-valign': 'top', 'text-margin-y': -5 } },
  { selector: 'node.tanpa-tulisan', style: { 'text-opacity': 0, 'text-outline-opacity': 0 } },
  { selector: 'node.dekat', style: { 'text-opacity': 1, 'text-outline-opacity': 0.72, 'z-index': 9 } },
  // mode pohon: label di kanan node (seperti pohon folder) supaya saudara yang bertumpuk tidak saling tindih
  {
    selector: 'node.pohon',
    style: { 'text-halign': 'right', 'text-valign': 'center', 'text-margin-x': 8, 'text-margin-y': 0 },
  },
  // node yang punya cover lagi: tulisannya duduk di atas garis, tidak ditembus garis
  { selector: 'node.pohon.beranak', style: { 'text-valign': 'top', 'text-margin-y': (n) => n.data('ukuran') / 2 - 3 } },
  {
    selector: 'node.pohon[tanda = "akar"]',
    style: { 'text-halign': 'center', 'text-valign': 'top', 'text-margin-x': 0, 'text-margin-y': -9 },
  },
  {
    selector: 'node.pohon[jenis = "asli"]',
    style: { 'text-halign': 'center', 'text-valign': 'bottom', 'text-margin-x': 0, 'text-margin-y': 10 },
  },
  // jalur di layar HP: tegak lurus ke bawah, nama di kanan node
  { selector: 'node.tegak', style: { 'text-halign': 'right', 'text-valign': 'center', 'text-margin-x': 10, 'text-margin-y': 0 } },
  { selector: 'edge.tegak', style: { 'text-rotation': 'none' } },
  { selector: 'edge[tipe = "SAMPLING_DARI"]', style: { 'line-style': 'dashed' } },
  { selector: 'edge.sorot', style: { 'line-color': TINTA_2, 'target-arrow-color': TINTA_2, width: 1.7 } },
  { selector: '.redup', style: { opacity: 0.16 } },
]
}

/*
  Ukuran huruf dan node di layar tetap. Yang menyesuaikan lebar kartu adalah JARAK antar node.
  (Kalau seluruh graf yang diperkecil supaya muat, tulisannya ikut mengecil sampai tidak terbaca.)
*/
function bidang() {
  const atas = (elLegenda.value?.offsetHeight ?? 0) + 24
  return { x: 24, y: atas, w: cy.value.width() - 48, h: cy.value.height() - atas - 48 }
}

const jepit = (v, a, b) => Math.min(b, Math.max(a, v))

function rapikanPohon() {
  const n = cy.value.nodes()
  const { w, h } = bidang()
  const kolom = [...new Set(n.map((x) => Math.round(x.position('x'))))].sort((a, b) => a - b)
  if (kolom.length < 2) return
  const jarak = jepit((w - 60 - 150) / (kolom.length - 1), 118, 230)
  const bb = n.boundingBox({ includeLabels: false })
  const kaliY = jepit((h - 20) / Math.max(1, bb.h), 0.74, 1.35)
  n.forEach((x) => {
    const k = kolom.indexOf(Math.round(x.position('x')))
    const beranak = x.incomers('node').length > 0
    if (beranak) x.addClass('beranak')
    x.data('lebarTeks', x.data('jenis') === 'asli' ? jarak - 6 : beranak ? jarak - x.data('ukuran') / 2 - 26 : k === kolom.length - 1 ? 158 : jepit(jarak - 30, 130, 185))
    x.position({ x: k * jarak, y: (x.position('y') - bb.y1) * kaliY })
  })
}

function rapikanJalur() {
  if (tegak()) return void cy.value.nodes().data('lebarTeks', 190)
  const n = cy.value.nodes()
  const jarak = jepit((bidang().w - 120) / Math.max(1, n.length - 1), 118, 220)
  n.forEach((x, i) => void x.data('lebarTeks', jarak - 18).position({ x: i * jarak, y: 0 }))
}

function rapikanBebas() {
  const n = cy.value.nodes()
  const { w, h } = bidang()
  // ruang tiap node = lingkaran + tulisannya
  const ruang = n.map((x) => {
    const t = x.boundingBox({ includeNodes: false, includeLabels: true, includeOverlays: false })
    const r = x.data('ukuran') / 2 + 6
    return { x, r, l: Math.max(2 * r, t.w || 0) / 2 + 5, b: r + (t.h || 0) + 5 }
  })
  // terlalu ramai untuk ukuran asli: pakai bidang yang lebih luas, lalu graf diperkecil secukupnya
  const penuh = ruang.reduce((a, o) => a + 2 * o.l * (o.r + o.b), 0) / (w * h * 0.5)
  const luas = jepit(Math.sqrt(penuh), 1, 2.4)
  const W = w * luas, H = h * luas
  const bb = n.boundingBox({ includeLabels: false })
  const panjang = cy.value.edges().map((e) => Math.hypot(e.source().position('x') - e.target().position('x'), e.source().position('y') - e.target().position('y')))
  const batas = panjang.length ? 200 / (panjang.reduce((a, b) => a + b, 0) / panjang.length) : 1.1
  const kx = Math.min((W - 110) / Math.max(1, bb.w), batas * 1.15), ky = Math.min((H - 50) / Math.max(1, bb.h), batas)
  for (const o of ruang) {
    o.px = (o.x.position('x') - bb.x1 - bb.w / 2) * kx
    o.py = (o.x.position('y') - bb.y1 - bb.h / 2) * ky
  }
  // dorong node yang ruangnya bertumpuk, sampai semua punya tempat
  for (let k = 0; k < 160; k++) {
    let gerak = false
    for (let i = 0; i < ruang.length; i++)
      for (let j = i + 1; j < ruang.length; j++) {
        const a = ruang[i], b = ruang[j]
        const dx = b.px - a.px, dy = b.py - a.py
        const tx = a.l + b.l - Math.abs(dx), ty = (dy >= 0 ? a.b + b.r : a.r + b.b) - Math.abs(dy)
        if (tx <= 0 || ty <= 0) continue
        gerak = true
        if (tx < ty) { const d = ((dx >= 0 ? 1 : -1) * tx) / 2; a.px -= d; b.px += d }
        else { const d = ((dy >= 0 ? 1 : -1) * ty) / 2; a.py -= d; b.py += d }
      }
    for (const o of ruang) {
      o.px = jepit(o.px, o.l - W / 2, W / 2 - o.l)
      o.py = jepit(o.py, o.r - H / 2, H / 2 - o.b)
    }
    if (!gerak) break
  }
  ruang.forEach((o) => o.x.position({ x: o.px, y: o.py }))
}

// Taruh tulisan di sisi node yang tidak bertabrakan. Kalau semua sisi penuh, tulisannya baru muncul saat node disentuh.
const SISI = ['bawah', 'kanan', 'kiri', 'atas']
function aturTulisan() {
  const semua = cy.value.nodes()
  if (semua.length > 90) return
  const bulatan = semua.map((x) => {
    const p = x.position()
    const r = x.data('ukuran') / 2 + 5
    return { id: x.id(), x1: p.x - r, x2: p.x + r, y1: p.y - r, y2: p.y + r }
  })
  const terisi = []
  const penting = (x) => (x.data('tanda') ? 100 : 0) + (x.data('disebut') ? 50 : 0) + x.degree()
  const kena = (a, b) => a.x1 < b.x2 && a.x2 > b.x1 && a.y1 < b.y2 && a.y2 > b.y1
  for (const x of semua.sort((a, b) => penting(b) - penting(a))) {
    const sisi = SISI.find((s) => {
      x.removeClass(SISI.join(' ')).addClass(s)
      const k = x.boundingBox({ includeNodes: false, includeLabels: true, includeOverlays: false })
      const bentrok = terisi.some((t) => kena(k, t)) || bulatan.some((b) => b.id !== x.id() && kena(k, b))
      if (!bentrok) terisi.push(k)
      return !bentrok
    })
    if (!sisi) x.removeClass(SISI.join(' ')).addClass('bawah tanpa-tulisan')
  }
}

function menyebar() {
  const n = cy.value.nodes()
  const bb = n.boundingBox({ includeLabels: false })
  const pusat = { x: bb.x1 + bb.w / 2, y: bb.y1 + bb.h / 2 }
  cy.value.edges().forEach((e) => e.style('opacity', 0).delay(260).animate({ style: { opacity: 1 } }, { duration: 320 }))
  n.forEach((x, i) => {
    const tuju = { ...x.position() }
    x.position(pusat).style('opacity', 0)
    x.delay(Math.min(i * 22, 420)).animate({ position: tuju, style: { opacity: 1 } }, { duration: 620, easing: 'spring(230, 21)' })
  })
}

// Paskan graf ke ruang kosong di bawah legenda (cy.fit bawaan tidak tahu ada legenda di atas canvas)
function pasKan() {
  const c = cy.value
  if (!c || !c.elements().length) return
  const { x, y, w, h } = bidang()
  const bb = c.elements().boundingBox()
  const zoom = Math.max(c.minZoom(), Math.min(w / bb.w, h / bb.h, props.besar ? 1.25 : 1.08))
  c.viewport({
    zoom,
    pan: { x: x + w / 2 - zoom * (bb.x1 + bb.w / 2), y: y + h / 2 - zoom * (bb.y1 + bb.h / 2) },
  })
}

let sudahMenyebar = false
let lebarGambar = 0 // lebar kartu saat graf terakhir disusun
function gambar() {
  if (!cy.value) return
  lebarGambar = wadah.value.clientWidth
  if (!lebarGambar) return // kartunya sedang tersembunyi: digambar begitu terlihat
  const { nodes, edges } = keElemen(props.elements)
  dipilih.value = disorot.value = null
  galatPindah.value = ''
  cy.value.batch(() => {
    cy.value.elements().remove()
    cy.value.add([...nodes, ...edges])
    if (props.tata === 'pohon') cy.value.nodes().addClass('pohon')
    else if (props.tata === 'jalur' || edges.length <= 8) cy.value.edges().addClass('berlabel')
    if (props.tata === 'jalur') {
      cy.value.nodes().addClass('jalur')
      if (tegak()) cy.value.elements().addClass('tegak')
    }
  })
  if (!nodes.length) return
  cy.value.elements().stop(true).removeStyle('opacity')
  cy.value.layout(opsiTata(nodes)).run()
  if (props.tata === 'pohon') rapikanPohon()
  else if (props.tata === 'jalur') rapikanJalur()
  else {
    rapikanBebas()
    aturTulisan()
  }
  pasKan()
  kirimMini()
  if (props.sebar && !sudahMenyebar && !TENANG.matches) menyebar()
  sudahMenyebar = true
}

// Titik-titik graf ini dalam ukuran 0..1, untuk gambar kecil di daftar pertanyaan
function kirimMini() {
  const n = cy.value.nodes()
  const bb = n.boundingBox({ includeLabels: false, includeOverlays: false })
  const skala = 1 / Math.max(bb.w, bb.h, 1)
  const geser = { x: (1 - bb.w * skala) / 2, y: (1 - bb.h * skala) / 2 }
  const urutan = Object.fromEntries(n.map((x, i) => [x.id(), i]))
  emit('mini', {
    titik: n.map((x) => {
      const p = x.position()
      const xy = [(p.x - bb.x1) * skala + geser.x, (p.y - bb.y1) * skala + geser.y].map((v) => +v.toFixed(2))
      return x.data('tanda') === 'pelanggaran' ? [...xy, x.data('label'), 1] : [...xy, x.data('label')]
    }),
    garis: cy.value.edges().map((e) => [urutan[e.data('source')], urutan[e.data('target')]]),
  })
}

// Buka halaman yang membahas node ini. Node tanpa halaman (LMK, lisensi, …) cukup menampilkan keterangannya.
async function buka(node) {
  galatPindah.value = ''
  try {
    const ke = await tujuanNode(node)
    if (ke) router.push({ ...ke, state: { dariGraf: props.kembali } })
  } catch (e) {
    galatPindah.value = `Halaman tidak bisa dibuka: ${e.message}`
  }
}

onMounted(async () => {
  try {
    await document.fonts?.ready
  } catch {
    /* abaikan */
  }
  cy.value = cytoscape({
    container: wadah.value,
    style: buatGaya(),
    minZoom: 0.25,
    maxZoom: 2.5,
    boxSelectionEnabled: false,
  })
  cy.value.on('tap', 'node', (ev) => {
    dipilih.value = ev.target.data()
    if (props.kembali) buka(dipilih.value)
  })
  cy.value.on('tap', (ev) => {
    if (ev.target === cy.value) dipilih.value = null
  })
  cy.value.on('mouseover', 'node', (ev) => {
    const sekitar = ev.target.closedNeighborhood()
    cy.value.elements().not(sekitar).addClass('redup')
    sekitar.edges().addClass(props.tata === 'pohon' ? 'sorot' : 'sorot berlabel-sorot')
    sekitar.nodes().addClass('dekat')
    disorot.value = ev.target.data()
    if (props.kembali && halamanNode(disorot.value)) wadah.value.style.cursor = 'pointer'
  })
  cy.value.on('mouseout', 'node', () => {
    cy.value.elements().removeClass('redup sorot berlabel-sorot dekat')
    disorot.value = null
    wadah.value.style.cursor = ''
  })
  gambar()
  pengamat = new ResizeObserver(() => {
    cy.value?.resize()
    const w = wadah.value?.clientWidth
    if (w && Math.abs(w - lebarGambar) > 24) gambar()
  })
  pengamat.observe(wadah.value)
})

onBeforeUnmount(() => {
  pengamat?.disconnect()
  cy.value?.destroy()
})

watch(() => [props.elements, props.tata], gambar, { flush: 'post' })

watch(
  () => tema.mode,
  () => {
    if (!cy.value) return
    cy.value.batch(() => {
      cy.value.nodes().forEach((n) => n.data('warna', gayaLabel(n.data('label')).warna))
    })
    cy.value.style(buatGaya())
  },
  { flush: 'post' },
)

const perbesar = (f) => {
  if (!cy.value) return
  cy.value.zoom({ level: cy.value.zoom() * f, renderedPosition: { x: cy.value.width() / 2, y: cy.value.height() / 2 } })
}

const infoTambahan = computed(() =>
  terpilih.value
    ? Object.entries(terpilih.value).filter(([k, v]) => !KUNCI_INTERNAL.has(k) && v != null && v !== '')
    : [],
)
</script>

<template>
  <div class="relative overflow-hidden" :class="!polos && 'kartu-graf rounded-[24px]'" :style="{ height: tinggi }">
    <!-- Cytoscape memaksa position: relative pada wadahnya, jadi pakai ukuran eksplisit (bukan absolute inset-0) -->
    <div ref="wadah" class="w-full h-full" />

    <div v-if="!jumlahNode" class="absolute inset-0 grid place-items-center text-[13px] text-tinta-3">
      Tidak ada graf untuk ditampilkan.
    </div>

    <!-- Legenda -->
    <div
      v-if="jumlahNode"
      ref="elLegenda"
      class="absolute left-5 top-3 flex flex-wrap gap-x-3.5 gap-y-1 max-w-[86%] text-[12.5px] font-semibold pointer-events-none"
    >
      <span v-for="l in legenda.label" :key="l.kunci" class="inline-flex items-center gap-1.5">
        <span class="size-2.5 rounded-full" :style="{ background: l.warna }" />{{ l.nama }}
      </span>
      <span v-for="t in legenda.tambahan" :key="t.kunci" class="inline-flex items-center gap-1.5">
        <span
          class="size-2.5 rounded-full"
          :class="{
            'border-2 border-tinta': t.gaya === 'tebal',
            'border-[1.5px] border-dashed border-tinta': t.gaya === 'putus',
            'border-[2.5px] border-kritis': t.gaya === 'kritis',
          }"
        />{{ t.teks }}
      </span>
    </div>

    <!-- Kontrol zoom -->
    <div v-if="jumlahNode" class="absolute right-4 bottom-4 flex rounded-full bg-kartu overflow-hidden">
      <button class="grid place-items-center size-9 hover:bg-sorot text-tinta" aria-label="Perbesar" @click="perbesar(1.25)">
        <ZoomIn class="size-3.5" />
      </button>
      <button
        class="grid place-items-center size-9 hover:bg-sorot text-tinta border-x border-garis"
        aria-label="Perkecil"
        @click="perbesar(0.8)"
      >
        <ZoomOut class="size-3.5" />
      </button>
      <button class="grid place-items-center size-9 hover:bg-sorot text-tinta" aria-label="Paskan ke layar" @click="pasKan">
        <Maximize2 class="size-3.5" />
      </button>
    </div>

    <!-- Info node terpilih -->
    <div
      v-if="terpilih"
      class="absolute left-4 bottom-4 w-[280px] max-w-[calc(100%-32px)] rounded-[16px] border border-garis bg-panel shadow-[0_12px_32px_-12px_rgba(var(--bayangan),0.45)] p-3.5 text-[12px]"
      :class="disorot && 'pointer-events-none'"
    >
      <div class="flex items-center gap-1.5 text-tinta-3">
        <span class="size-2 rounded-full" :style="{ background: terpilih.warna }" />
        {{ gayaLabel(terpilih.label).nama }}
        <button class="ml-auto -mr-1 grid place-items-center size-5 rounded hover:bg-sorot" v-if="!disorot" aria-label="Tutup" @click="dipilih = null">
          <X class="size-3.5" />
        </button>
      </div>
      <div class="mt-1 text-[13.5px] font-semibold leading-snug">{{ terpilih.nama }}</div>
      <div v-if="terpilih.sub" class="text-tinta-2">{{ terpilih.sub }}</div>
      <dl v-if="!disorot" class="mt-2 space-y-0.5">
        <div class="flex gap-2">
          <dt class="text-tinta-3 w-14 shrink-0">id</dt>
          <dd class="font-mono text-[11px] text-tinta-2 break-all">{{ terpilih.id }}</dd>
        </div>
        <div v-for="[k, v] in infoTambahan" :key="k" class="flex gap-2">
          <dt class="text-tinta-3 w-14 shrink-0">{{ k }}</dt>
          <dd class="text-tinta-2 break-words">{{ v }}</dd>
        </div>
      </dl>
      <p v-if="galatPindah" class="mt-2 text-kritis-teks">{{ galatPindah }}</p>
      <p v-else-if="kembali && halamanNode(terpilih)" class="mt-2 flex items-center gap-1 font-semibold text-info-teks">
        <ArrowUpRight class="size-3.5" /> Klik untuk membuka {{ halamanNode(terpilih) }}
      </p>
    </div>
  </div>
</template>
