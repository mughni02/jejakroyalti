<script setup>
defineProps({
  judul: { type: String, required: true },
  deskripsi: { type: String, default: '' },
})
</script>

<template>
  <header class="px-6 lg:px-8 pt-7 pb-5 flex flex-wrap items-end justify-between gap-4">
    <div class="min-w-0">
      <h1 class="text-[22px] leading-tight font-bold tracking-[-0.02em]">{{ judul }}</h1>
      <p v-if="deskripsi" class="mt-1 text-[13.5px] text-tinta-2 max-w-[68ch]">{{ deskripsi }}</p>
    </div>
    <div v-if="$slots.default" class="flex items-center gap-2 flex-wrap"><slot /></div>
  </header>
</template>
