<script setup>
import { computed, onBeforeUnmount, onMounted, ref, shallowRef, watch } from 'vue'
import cytoscape from 'cytoscape'
import dagre from 'cytoscape-dagre'
import { useRouter } from 'vue-router'
import { ArrowUpRight, Maximize2, ZoomIn, ZoomOut, X } from 'lucide-vue-next'
import { gayaLabel, warnaCss } from '../lib/warna.js'
import { tema } from '../lib/tema.js'
import { halamanNode, tujuanNode } from '../lib/tujuan.js'

if (!cytoscape.__dagreTerpasang) {
  cytoscape.use(dagre)
  cytoscape.__dagreTerpasang = true
}

/*
  Graf Cytoscape dari `elements` kontrak API: { nodes: [{id,label,nama,sub?,jenis?,tanda?}], edges: [{source,target,tipe}] }
  tata: 'pohon' (dagre kanan→kiri, akar di kiri) | 'jalur' (garis lurus sesuai urutan node) | 'cose' | 'konsentris'
*/
const props = defineProps({
  elements: { type: Object, default: null },
  tata: { type: String, default: 'cose' },
  tinggi: { type: String, default: '440px' },
  polos: Boolean, // tanpa bingkai sendiri (dipakai di dalam kartu lain)
  // Kalau diisi, klik node membuka halaman yang membahasnya; teks ini jadi label tombol kembalinya.
  kembali: { type: String, default: '' },
})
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
const KUNCI_INTERNAL = new Set(['warna', 'bentuk', 'teks', 'id', 'label', 'nama', 'sub', 'tanda', 'disebut'])

const jumlahNode = computed(() => props.elements?.nodes?.length ?? 0)

const legenda = computed(() => {
  const nodes = props.elements?.nodes ?? []
  const label = [...new Set(nodes.map((n) => n.label))].map((l) => ({ kunci: l, ...gayaLabel(l) }))
  const tambahan = []
  if (nodes.some((n) => n.jenis === 'asli')) tambahan.push({ kunci: 'asli', teks: 'Rekaman asli', gaya: 'tebal' })
  if (nodes.some((n) => n.jenis === 'sampling')) tambahan.push({ kunci: 'sampling', teks: 'Sampling', gaya: 'putus' })
  if (nodes.some((n) => n.tanda === 'pelanggaran'))
    tambahan.push({ kunci: 'pelanggaran', teks: 'Tanpa lisensi aktif', gaya: 'kritis' })
  if (nodes.some((n) => n.disebut)) tambahan.push({ kunci: 'disebut', teks: 'Disebut di jawaban', gaya: 'disebut' })
  return { label, tambahan }
})

function keElemen(el) {
  const nodes = (el?.nodes ?? []).map((n) => {
    const g = gayaLabel(n.label)
    return {
      data: { ...n, id: String(n.id), warna: g.warna, bentuk: g.bentuk, teks: n.sub ? `${n.nama}\n${n.sub}` : n.nama ?? '' },
    }
  })
  const ada = new Set(nodes.map((n) => n.data.id))
  const edges = (el?.edges ?? [])
    .filter((e) => ada.has(String(e.source)) && ada.has(String(e.target)))
    .map((e, i) => ({
      data: { id: `e${i}-${e.source}-${e.tipe}-${e.target}`, source: String(e.source), target: String(e.target), tipe: e.tipe },
    }))
  return { nodes, edges }
}

// Kartu bukti lebih sempit daripada Jelajah Lagu: jarak dirapatkan dan huruf dibesarkan supaya tetap terbaca
const sempit = () => (wadah.value?.clientWidth ?? 999) < 760
const tegak = () => (wadah.value?.clientWidth ?? 999) < 520

function opsiTata(nodes) {
  if (props.tata === 'pohon') return { name: 'dagre', rankDir: 'RL', nodeSep: sempit() ? 36 : 20, rankSep: sempit() ? 125 : 210, edgeSep: 6, padding: 28 }
  if (props.tata === 'jalur') {
    const posisi = Object.fromEntries(nodes.map((n, i) => [n.data.id, tegak() ? { x: 0, y: i * 72 } : { x: i * 190, y: 0 }]))
    return { name: 'preset', positions: (node) => posisi[node.id()], padding: 40 }
  }
  // tanpa relasi sama sekali (mis. daftar tempat usaha): susun rapi dalam kisi, label tidak bertabrakan
  if (!(props.elements?.edges?.length)) {
    const kolom = nodes.length <= 6 ? nodes.length : Math.ceil(Math.sqrt(nodes.length * 2.2))
    const posisi = Object.fromEntries(nodes.map((n, i) => [n.data.id, { x: (i % kolom) * 190, y: Math.floor(i / kolom) * 96 }]))
    return { name: 'preset', positions: (node) => posisi[node.id()], padding: 40 }
  }
  if (props.tata === 'konsentris') return { name: 'concentric', padding: 28, minNodeSpacing: 22 }
  // graf besar diberi jarak lebih lebar supaya label tidak bertumpuk
  const n = nodes.length
  return { name: 'cose', padding: 30, animate: false, randomize: false, nodeRepulsion: () => 9000 + n * 900, idealEdgeLength: () => 80 + Math.min(n, 60) * 1.6, nodeOverlap: 24 }
}

function buatGaya() {
  const TINTA = warnaCss('tinta'), TINTA_2 = warnaCss('tinta-2')
  const AKSEN = warnaCss('aksen'), GRAF = warnaCss('graf'), KRITIS = warnaCss('kritis'), TEPI = warnaCss('tepi')
  return [
  {
    selector: 'node',
    style: {
      'background-color': 'data(warna)',
      shape: 'data(bentuk)',
      width: 16,
      height: 16,
      'border-width': 2,
      'border-color': GRAF,
      label: 'data(teks)',
      'font-family': FONT,
      'font-size': 10,
      'font-weight': 500,
      color: TINTA,
      'text-valign': 'bottom',
      'text-halign': 'center',
      'text-margin-y': 5,
      'text-wrap': 'wrap',
      'text-max-width': 150,
      'line-height': 1.3,
      'text-background-color': GRAF,
      'text-background-opacity': 0.75,
      'text-background-padding': 1.5,
      'text-background-shape': 'round-rectangle',
      'overlay-opacity': 0,
    },
  },
  { selector: 'node[jenis = "asli"]', style: { 'border-color': TINTA, 'border-width': 2.5 } },
  { selector: 'node[jenis = "sampling"]', style: { 'border-color': TINTA, 'border-width': 2, 'border-style': 'dashed' } },
  {
    selector: 'node[?disebut]',
    style: { 'underlay-color': AKSEN, 'underlay-opacity': 0.35, 'underlay-padding': 7, 'underlay-shape': 'ellipse', 'font-weight': 700 },
  },
  { selector: 'node[tanda = "pelanggaran"]', style: { 'border-color': KRITIS, 'border-width': 3.5 } },
  {
    selector: 'node[tanda = "akar"], node[tanda = "asal"], node[tanda = "tujuan"]',
    style: { width: 26, height: 26, 'font-weight': 700, 'font-size': 11, 'border-color': TINTA },
  },
  // jalur mendatar: semua node sama besar dengan cincin terang
  { selector: 'node.jalur', style: { width: 28, height: 28, 'font-size': 11.5, 'font-weight': 600, 'border-color': TINTA, 'text-margin-y': 8 } },
  {
    selector: 'node:selected',
    style: { 'underlay-color': TINTA, 'underlay-opacity': 0.1, 'underlay-padding': 7, 'underlay-shape': 'ellipse' },
  },
  {
    selector: 'edge',
    style: {
      width: 1.2,
      'line-color': TEPI,
      'target-arrow-color': TEPI,
      'target-arrow-shape': 'triangle',
      'arrow-scale': 0.75,
      'curve-style': 'bezier',
      'overlay-opacity': 0,
    },
  },
  {
    selector: 'edge.berlabel',
    style: {
      label: 'data(tipe)',
      'font-family': MONO,
      'font-size': 8,
      color: TINTA_2,
      'text-rotation': 'autorotate',
      'text-background-color': GRAF,
      'text-background-opacity': 0.9,
      'text-background-padding': 1.5,
    },
  },
  // mode pohon: label di kanan node (seperti pohon folder) supaya saudara yang bertumpuk tidak saling tindih
  {
    selector: 'node.pohon',
    style: { 'text-halign': 'right', 'text-valign': 'center', 'text-margin-x': 7, 'text-margin-y': 0, 'text-max-width': 175 },
  },
  { selector: 'node.pohon.sempit', style: { 'font-size': 12.5, 'text-max-width': 122 } },
  {
    selector: 'node.pohon[tanda = "akar"]',
    style: { 'text-halign': 'center', 'text-valign': 'top', 'text-margin-x': 0, 'text-margin-y': -7 },
  },
  {
    selector: 'node.pohon[jenis = "asli"]',
    style: { 'text-halign': 'center', 'text-valign': 'bottom', 'text-margin-x': 0, 'text-margin-y': 6 },
  },
  // jalur di layar HP: tegak lurus ke bawah, nama di kanan node
  { selector: 'node.tegak', style: { 'text-halign': 'right', 'text-valign': 'center', 'text-margin-x': 10, 'text-margin-y': 0, 'text-max-width': 190 } },
  { selector: 'edge.tegak', style: { 'text-rotation': 'none' } },
  { selector: 'edge[tipe = "SAMPLING_DARI"]', style: { 'line-style': 'dashed' } },
  { selector: 'edge.sorot', style: { 'line-color': TINTA_2, 'target-arrow-color': TINTA_2, width: 1.7 } },
  { selector: '.redup', style: { opacity: 0.16 } },
]
}

// Paskan graf ke ruang kosong di bawah legenda (cy.fit bawaan tidak tahu ada legenda di atas canvas)
function pasKan() {
  const c = cy.value
  if (!c || !c.elements().length) return
  const TEPI = 26
  const atas = (elLegenda.value?.offsetHeight ?? 0) + 30
  const lebar = c.width() - 2 * TEPI
  const tinggi = c.height() - atas - TEPI
  const bb = c.elements().boundingBox()
  const zoom = Math.max(c.minZoom(), Math.min(lebar / bb.w, tinggi / bb.h, 1.4))
  c.viewport({
    zoom,
    pan: { x: TEPI + lebar / 2 - zoom * (bb.x1 + bb.w / 2), y: atas + tinggi / 2 - zoom * (bb.y1 + bb.h / 2) },
  })
}

function gambar() {
  if (!cy.value) return
  const { nodes, edges } = keElemen(props.elements)
  dipilih.value = disorot.value = null
  galatPindah.value = ''
  cy.value.batch(() => {
    cy.value.elements().remove()
    cy.value.add([...nodes, ...edges])
    if (props.tata === 'pohon') cy.value.nodes().addClass(sempit() ? 'pohon sempit' : 'pohon')
    else if (edges.length <= 40) cy.value.edges().addClass('berlabel')
    if (props.tata === 'jalur') {
      cy.value.nodes().addClass('jalur')
      if (tegak()) cy.value.elements().addClass('tegak')
    }
  })
  if (!nodes.length) return
  cy.value.layout(opsiTata(nodes)).run()
  pasKan()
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
    sekitar.edges().addClass('sorot')
    disorot.value = ev.target.data()
    if (props.kembali && halamanNode(disorot.value)) wadah.value.style.cursor = 'pointer'
  })
  cy.value.on('mouseout', 'node', () => {
    cy.value.elements().removeClass('redup sorot')
    disorot.value = null
    wadah.value.style.cursor = ''
  })
  gambar()
  pengamat = new ResizeObserver(() => cy.value?.resize())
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
      class="absolute left-5 top-4 flex flex-wrap gap-x-3.5 gap-y-1 max-w-[70%] text-[12px] text-tinta-2 pointer-events-none"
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
            'border-[3px] border-info/40 bg-info/30': t.gaya === 'disebut',
          }"
        />{{ t.teks }}
      </span>
    </div>

    <!-- Kontrol zoom -->
    <div v-if="jumlahNode" class="absolute right-4 bottom-4 flex rounded-full border border-garis bg-panel/70 overflow-hidden">
      <button class="grid place-items-center size-8 hover:bg-sorot text-tinta-2" aria-label="Perbesar" @click="perbesar(1.25)">
        <ZoomIn class="size-3.5" />
      </button>
      <button
        class="grid place-items-center size-8 hover:bg-sorot text-tinta-2 border-x border-garis"
        aria-label="Perkecil"
        @click="perbesar(0.8)"
      >
        <ZoomOut class="size-3.5" />
      </button>
      <button class="grid place-items-center size-8 hover:bg-sorot text-tinta-2" aria-label="Paskan ke layar" @click="pasKan">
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
