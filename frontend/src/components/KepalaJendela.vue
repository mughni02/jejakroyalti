<script setup>
import { X } from 'lucide-vue-next'
import { useRouter } from 'vue-router'

// Baris judul jendela: ikon atau gambar kecil, judul, keterangan, tombol tambahan, dan tombol tutup.
defineProps({
  judul: { type: String, required: true },
  ket: { type: String, default: '' },
})
const router = useRouter()
</script>

<template>
  <header class="kepala-jendela">
    <slot name="gambar" />
    <div class="flex-1 min-w-0">
      <h1 class="truncate text-[16px] font-bold leading-snug tracking-[-0.01em]">{{ judul }}</h1>
      <p v-if="ket" class="truncate text-[13px] text-tinta-2">{{ ket }}</p>
    </div>
    <slot />
    <button type="button" class="bulat" title="Tutup" :aria-label="`Tutup ${judul}`" @click="router.push('/')">
      <X class="size-[18px]" :stroke-width="2.1" />
    </button>
  </header>
</template>
