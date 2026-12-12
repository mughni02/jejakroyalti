<script setup>
// Deretan angka ringkas dalam satu panel bersekat (bukan kartu-kartu terpisah).
defineProps({
  item: { type: Array, default: () => [] }, // [{ label, nilai, sub?, nada? }]
})
const NADA = { kritis: 'text-kritis-teks', peringatan: 'text-peringatan-teks', baik: 'text-baik-teks' }
</script>

<template>
  <dl
    class="panel grid divide-garis [&>div]:border-garis"
    :style="{ gridTemplateColumns: `repeat(auto-fit, minmax(118px, 1fr))` }"
  >
    <div v-for="s in item" :key="s.label" class="px-4 py-3 border-r last:border-r-0 -mr-px">
      <dt class="text-[12px] text-tinta-3">{{ s.label }}</dt>
      <dd class="mt-0.5 text-[22px] font-semibold tracking-[-0.02em] leading-tight" :class="NADA[s.nada]">
        {{ s.nilai }}
      </dd>
      <dd v-if="s.sub" class="text-[11.5px] text-tinta-3 mt-0.5 truncate">{{ s.sub }}</dd>
    </div>
  </dl>
</template>
