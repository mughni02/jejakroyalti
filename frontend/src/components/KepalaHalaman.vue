<script setup>
defineProps({
  judul: { type: String, required: true },
  deskripsi: { type: String, default: '' },
})
</script>

<template>
  <header class="tepi-halaman pt-6 lg:pt-11 pb-7 flex flex-wrap items-end justify-between gap-4">
    <div class="min-w-0">
      <h1 class="text-[26px] lg:text-[32px] leading-tight font-semibold tracking-[-0.02em]">{{ judul }}</h1>
      <p v-if="deskripsi" class="mt-1.5 text-[15px] text-tinta-2 max-w-[68ch]">{{ deskripsi }}</p>
    </div>
    <div v-if="$slots.default" class="flex items-center gap-2 flex-wrap"><slot /></div>
  </header>
</template>
