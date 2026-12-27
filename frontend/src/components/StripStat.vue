<script setup>
// Deretan angka ringkas: angka besar, keterangan kecil di bawahnya, tanpa kotak.
defineProps({
  item: { type: Array, default: () => [] }, // [{ label, nilai, sub?, nada? }]
})
const NADA = { kritis: 'text-kritis-teks', peringatan: 'text-peringatan-teks', baik: 'text-baik-teks' }
</script>

<template>
  <dl class="grid gap-x-6 gap-y-5" :style="{ gridTemplateColumns: `repeat(auto-fit, minmax(104px, 1fr))` }">
    <div v-for="s in item" :key="s.label" class="flex flex-col-reverse justify-end">
      <dt class="mt-0.5 text-[13px] text-tinta-2">
        {{ s.label }}<span v-if="s.sub" class="block text-[12px] text-tinta-3">{{ s.sub }}</span>
      </dt>
      <dd class="text-[28px] font-semibold tracking-[-0.02em] leading-tight tabular-nums" :class="NADA[s.nada]">{{ s.nilai }}</dd>
    </div>
  </dl>
</template>
