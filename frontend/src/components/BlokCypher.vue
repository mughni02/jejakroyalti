<script setup>
import { computed, ref } from 'vue'
import { ChevronRight, Copy, Check } from 'lucide-vue-next'

const props = defineProps({
  cypher: { type: [String, Array], default: '' },
  judul: { type: String, default: 'Cypher yang dijalankan' },
  terbuka: { type: Boolean, default: false },
})

const buka = ref(props.terbuka)
const tersalin = ref(-1)
const daftar = computed(() => (Array.isArray(props.cypher) ? props.cypher : [props.cypher]).filter(Boolean))

// Pewarnaan sintaks sederhana: komentar, string, parameter, label/tipe relasi, kata kunci, fungsi.
const POLA = new RegExp(
  [
    String.raw`(\/\/[^\n]*)`,
    String.raw`('(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*")`,
    String.raw`(\$[A-Za-z_]\w*)`,
    String.raw`((?::|\|)[A-Z][A-Za-z_]*)`,
    String.raw`\b(OPTIONAL\s+MATCH|MATCH|WHERE|RETURN|WITH|ORDER\s+BY|LIMIT|SKIP|CREATE|MERGE|SET|DETACH\s+DELETE|DELETE|REMOVE|CALL|YIELD|UNWIND|AS|AND|OR|XOR|NOT|IN|DISTINCT|CASE|WHEN|THEN|ELSE|END|ON\s+CREATE|ON\s+MATCH|IS|NULL|TRUE|FALSE|DESC|ASC|EXPLAIN|FOREACH|UNION|EXISTS|STARTS\s+WITH|CONTAINS)\b`,
    String.raw`\b([a-zA-Z_][\w.]*)(?=\s*\()`,
  ].join('|'),
  'g',
)
const KELAS = ['sx-kom', 'sx-str', 'sx-param', 'sx-label', 'sx-kunci', 'sx-fungsi']

const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
function warnai(kode) {
  let hasil = ''
  let akhir = 0
  for (const m of kode.matchAll(POLA)) {
    hasil += esc(kode.slice(akhir, m.index))
    const grup = m.slice(1).findIndex((g) => g !== undefined)
    hasil += `<span class="${KELAS[grup]}">${esc(m[0])}</span>`
    akhir = m.index + m[0].length
  }
  return hasil + esc(kode.slice(akhir))
}
const terwarnai = computed(() => daftar.value.map((q) => warnai(q.trim())))

async function salin(i) {
  try {
    await navigator.clipboard.writeText(daftar.value[i].trim())
    tersalin.value = i
    setTimeout(() => (tersalin.value = -1), 1500)
  } catch {
    /* clipboard tidak tersedia */
  }
}
</script>

<template>
  <div v-if="daftar.length" class="rounded-md border border-garis bg-panel overflow-hidden">
    <button
      class="w-full flex items-center gap-2 h-9 px-3 text-left text-[12.5px] font-semibold text-tinta-2 hover:text-tinta hover:bg-sorot/60 transition-colors"
      :aria-expanded="buka"
      @click="buka = !buka"
    >
      <ChevronRight class="size-3.5 transition-transform duration-150" :class="buka && 'rotate-90'" />
      {{ judul }}
      <span class="ml-auto font-mono text-[11px] font-normal text-tinta-3">
        {{ daftar.length }} query
      </span>
    </button>
    <div v-if="buka" class="border-t border-garis divide-y divide-garis">
      <div v-for="(q, i) in terwarnai" :key="i" class="relative group bg-sorot/30">
        <button
          class="absolute right-2 top-2 tombol t-kedua t-kecil opacity-0 group-hover:opacity-100 focus:opacity-100"
          :aria-label="'Salin query ' + (i + 1)"
          @click="salin(i)"
        >
          <component :is="tersalin === i ? Check : Copy" class="size-3.5" />
          {{ tersalin === i ? 'Tersalin' : 'Salin' }}
        </button>
        <pre
          class="px-4 py-3 overflow-x-auto text-[12px] leading-[1.65] font-mono text-tinta-2"
        ><code v-html="q" /></pre>
      </div>
    </div>
  </div>
</template>
