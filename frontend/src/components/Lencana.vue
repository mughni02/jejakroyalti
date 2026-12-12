<script setup>
import { computed } from 'vue'
import { CircleCheck, TriangleAlert, OctagonAlert, CircleMinus, Info } from 'lucide-vue-next'

// Lencana status: warna status SELALU disertai ikon + teks (tidak hanya warna).
const props = defineProps({
  nada: { type: String, default: 'netral' }, // baik | peringatan | kritis | info | netral
  teks: { type: String, default: '' },
  ikon: { type: Boolean, default: true },
})

const GAYA = {
  baik: { kelas: 'bg-baik-latar text-baik-teks', ikon: CircleCheck, warnaIkon: 'text-baik' },
  peringatan: { kelas: 'bg-peringatan-latar text-peringatan-teks', ikon: TriangleAlert, warnaIkon: 'text-peringatan' },
  kritis: { kelas: 'bg-kritis-latar text-kritis-teks', ikon: OctagonAlert, warnaIkon: 'text-kritis' },
  info: { kelas: 'bg-info-latar text-info-teks', ikon: Info, warnaIkon: 'text-info' },
  netral: { kelas: 'bg-sorot text-tinta-2', ikon: CircleMinus, warnaIkon: 'text-tinta-3' },
}
const g = computed(() => GAYA[props.nada] ?? GAYA.netral)
</script>

<template>
  <span
    class="inline-flex items-center gap-1 h-[22px] px-1.5 rounded-[5px] text-[11.5px] font-semibold whitespace-nowrap align-middle"
    :class="g.kelas"
  >
    <component :is="g.ikon" v-if="ikon" class="size-3.5 shrink-0" :class="g.warnaIkon" :stroke-width="2.2" />
    <slot>{{ teks }}</slot>
  </span>
</template>
