<script setup>
import { computed } from 'vue'
import { gayaLabel } from '../lib/warna.js'

/*
  Tampilan "jejak": node → relasi → node → … (elemen khas JejakRoyalti).
  langkah: [{ dari: {id,label,nama}, tipe, arah: 'maju'|'mundur', ke: {id,label,nama} }]
*/
const props = defineProps({
  langkah: { type: Array, default: () => [] },
})

const node = computed(() => (props.langkah.length ? [props.langkah[0].dari, ...props.langkah.map((l) => l.ke)] : []))
</script>

<template>
  <ol class="flex flex-wrap items-center gap-y-3 text-[13px]" aria-label="Urutan jalur">
    <template v-for="(n, i) in node" :key="n.id + '-' + i">
      <li class="flex items-center">
        <div
          class="flex items-center gap-2 h-9 pl-3 pr-3.5 rounded-full border bg-kartu"
          :class="i === 0 || i === node.length - 1 ? 'border-aksen-garis' : 'border-garis'"
        >
          <span class="size-2.5 rounded-full shrink-0" :style="{ background: gayaLabel(n.label).warna }" />
          <span class="font-semibold max-w-[220px] truncate" :title="n.nama">{{ n.nama }}</span>
          <span class="text-[11px] text-tinta-3">{{ gayaLabel(n.label).nama }}</span>
        </div>
      </li>
      <li v-if="i < langkah.length" class="flex items-center px-1.5" aria-hidden="false">
        <span class="flex flex-col items-center">
          <span class="font-mono text-[10px] text-tinta-3 leading-none mb-1">{{ langkah[i].tipe }}</span>
          <svg width="64" height="10" viewBox="0 0 64 10" class="text-tinta-3" aria-hidden="true">
            <line x1="2" y1="5" x2="62" y2="5" stroke="currentColor" stroke-width="1.2" />
            <path v-if="langkah[i].arah !== 'mundur'" d="M56 1.5 L62 5 L56 8.5" fill="none" stroke="currentColor" stroke-width="1.2" />
            <path v-else d="M8 1.5 L2 5 L8 8.5" fill="none" stroke="currentColor" stroke-width="1.2" />
          </svg>
        </span>
        <span class="sr-only">{{ langkah[i].tipe }} ({{ langkah[i].arah }})</span>
      </li>
    </template>
  </ol>
</template>
