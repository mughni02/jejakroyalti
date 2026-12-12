<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import TabelHasil from './TabelHasil.vue'

/*
  Grafik kolom berkelompok (kategori × seri), SVG.
  kategori: [{ kunci, label }], seri: [{ kunci, label, warna }], nilai(kategoriKunci, seriKunci) → angka
  Satu sumbu Y, garis bantu tipis, kolom ≤ 24px dengan celah 2px, sudut atas membulat 4px, tooltip per kolom.
*/
const props = defineProps({
  kategori: { type: Array, default: () => [] },
  seri: { type: Array, default: () => [] },
  nilai: { type: Function, required: true },
  format: { type: Function, default: (v) => new Intl.NumberFormat('id-ID').format(v) },
  tinggi: { type: Number, default: 260 },
})

const wadah = ref(null)
const lebar = ref(640)
const mode = ref('grafik')
const melayang = ref(null)
let pengamat = null

onMounted(() => {
  pengamat = new ResizeObserver(([e]) => (lebar.value = Math.max(320, e.contentRect.width)))
  pengamat.observe(wadah.value)
})
onBeforeUnmount(() => pengamat?.disconnect())

const KIRI = 52
const BAWAH = 28
const ATAS = 10

function tickBagus(maks, jumlah = 4) {
  if (maks <= 0) return [0, 1]
  const kasar = maks / jumlah
  const p = 10 ** Math.floor(Math.log10(kasar))
  const f = kasar / p
  const langkah = (f <= 1 ? 1 : f <= 2 ? 2 : f <= 2.5 ? 2.5 : f <= 5 ? 5 : 10) * p
  const atas = Math.ceil(maks / langkah) * langkah
  const t = []
  for (let v = 0; v <= atas + 1e-9; v += langkah) t.push(Math.round(v * 1e6) / 1e6)
  return t
}
const fmtSumbu = (v) => (v >= 10000 ? new Intl.NumberFormat('id-ID', { notation: 'compact' }).format(v) : new Intl.NumberFormat('id-ID').format(v))

const geo = computed(() => {
  const w = lebar.value
  const h = props.tinggi
  const plotW = w - KIRI - 8
  const plotH = h - BAWAH - ATAS
  const semua = props.kategori.flatMap((k) => props.seri.map((s) => props.nilai(k.kunci, s.kunci) ?? 0))
  const ticks = tickBagus(Math.max(0, ...semua))
  const atas = ticks[ticks.length - 1] || 1
  const y = (v) => ATAS + plotH - (v / atas) * plotH
  const band = plotW / Math.max(1, props.kategori.length)
  const n = props.seri.length
  const lb = Math.min(24, (band * 0.62 - (n - 1) * 2) / n)
  const kolom = []
  props.kategori.forEach((k, ki) => {
    const lebarGrup = n * lb + (n - 1) * 2
    const x0 = KIRI + ki * band + (band - lebarGrup) / 2
    props.seri.forEach((s, si) => {
      const v = props.nilai(k.kunci, s.kunci) ?? 0
      const x = x0 + si * (lb + 2)
      const yy = y(v)
      const tinggi = ATAS + plotH - yy
      const r = Math.min(4, tinggi, lb / 2)
      const d =
        tinggi <= 0
          ? ''
          : `M${x},${ATAS + plotH} V${yy + r} Q${x},${yy} ${x + r},${yy} H${x + lb - r} Q${x + lb},${yy} ${x + lb},${yy + r} V${ATAS + plotH} Z`
      kolom.push({ id: `${k.kunci}-${s.kunci}`, d, x, lb, yy, v, k, s })
    })
  })
  return { w, h, plotH, ticks: ticks.map((t) => ({ v: t, y: y(t) })), band, kolom }
})

const barisTabel = computed(() =>
  props.kategori.map((k) => ({
    kunci: k.kunci,
    label: k.label,
    ...Object.fromEntries(props.seri.map((s) => [s.kunci, props.nilai(k.kunci, s.kunci) ?? 0])),
  })),
)
</script>

<template>
  <div>
    <div class="flex items-center justify-between gap-3 mb-2">
      <ul class="flex flex-wrap gap-x-4 gap-y-1 text-[12px] text-tinta-2">
        <li v-for="s in seri" :key="s.kunci" class="inline-flex items-center gap-1.5">
          <span class="size-2.5 rounded-[3px]" :style="{ background: s.warna }" />{{ s.label }}
        </li>
      </ul>
      <div class="segmen">
        <button :aria-pressed="mode === 'grafik'" @click="mode = 'grafik'">Grafik</button>
        <button :aria-pressed="mode === 'tabel'" @click="mode = 'tabel'">Tabel</button>
      </div>
    </div>

    <div v-show="mode === 'grafik'" ref="wadah" class="relative">
      <svg :width="geo.w" :height="geo.h" class="block" role="img" aria-label="Grafik kolom">
        <g>
          <g v-for="t in geo.ticks" :key="t.v">
            <line :x1="KIRI" :x2="geo.w - 8" :y1="t.y" :y2="t.y" :class="t.v === 0 ? 'stroke-garis-kuat' : 'stroke-garis'" stroke-width="1" />
            <text :x="KIRI - 8" :y="t.y + 3.5" text-anchor="end" font-size="11" class="fill-tinta-3 tabular-nums">
              {{ fmtSumbu(t.v) }}
            </text>
          </g>
        </g>
        <g v-for="(k, ki) in kategori" :key="k.kunci">
          <text
            :x="KIRI + ki * geo.band + geo.band / 2"
            :y="geo.h - 9"
            text-anchor="middle"
            font-size="12"
            class="fill-tinta-2"
          >
            {{ k.label }}
          </text>
        </g>
        <g>
          <g v-for="c in geo.kolom" :key="c.id" @mouseenter="melayang = c" @mouseleave="melayang = null">
            <!-- area sentuh lebih besar dari kolom -->
            <rect :x="c.x - 1" :y="ATAS" :width="c.lb + 2" :height="geo.plotH" fill="transparent" />
            <path :d="c.d" :fill="c.s.warna" :opacity="melayang && melayang.id !== c.id ? 0.45 : 1" />
          </g>
        </g>
      </svg>
      <div
        v-if="melayang"
        class="absolute z-10 pointer-events-none rounded-md bg-tinta text-kertas text-[11.5px] px-2 py-1 whitespace-nowrap -translate-x-1/2"
        :style="{ left: melayang.x + melayang.lb / 2 + 'px', top: Math.max(0, melayang.yy - 34) + 'px' }"
      >
        {{ melayang.k.label }} · {{ melayang.s.label }} · <span class="font-semibold">{{ format(melayang.v) }}</span>
      </div>
    </div>

    <TabelHasil
      v-if="mode === 'tabel'"
      :kolom="[
        { kunci: 'label', judul: 'Kategori' },
        ...seri.map((s) => ({ kunci: s.kunci, judul: s.label, kanan: true, format: (v) => format(v) })),
      ]"
      :baris="barisTabel"
      kunci-baris="kunci"
    />
  </div>
</template>
