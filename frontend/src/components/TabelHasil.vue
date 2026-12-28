<script setup>
import { computed, ref } from 'vue'
import { ArrowUp, ArrowDown } from 'lucide-vue-next'

/*
  Tabel data padat.
  kolom: [{ kunci, judul, kanan?, mono?, format?(nilai, baris), lebar?, urut? (default true) }]
  baris: [objek]
  Slot per sel: #sel-<kunci>="{ baris, nilai }"
*/
const props = defineProps({
  kolom: { type: Array, required: true },
  baris: { type: Array, default: () => [] },
  tinggiMaks: { type: String, default: '' },
  pesanKosong: { type: String, default: 'Tidak ada baris.' },
  kunciBaris: { type: [String, Function], default: null },
  dapatDipilih: Boolean,
  terpilih: { type: [String, Number], default: null },
})
const emit = defineEmits(['pilih'])

const urutKunci = ref(null)
const urutNaik = ref(true)

function klikKepala(k) {
  if (k.urut === false) return
  if (urutKunci.value === k.kunci) urutNaik.value = !urutNaik.value
  else {
    urutKunci.value = k.kunci
    urutNaik.value = !k.kanan // kolom angka: mulai dari terbesar
  }
}

const barisTampil = computed(() => {
  if (!urutKunci.value) return props.baris
  const k = urutKunci.value
  const arah = urutNaik.value ? 1 : -1
  return [...props.baris].sort((a, b) => {
    const x = a[k]
    const y = b[k]
    if (x == null && y == null) return 0
    if (x == null) return 1
    if (y == null) return -1
    if (typeof x === 'number' && typeof y === 'number') return (x - y) * arah
    return String(x).localeCompare(String(y), 'id', { numeric: true }) * arah
  })
})

function kunci(b, i) {
  if (typeof props.kunciBaris === 'function') return props.kunciBaris(b)
  if (props.kunciBaris) return b[props.kunciBaris]
  return i
}

function tampil(k, b) {
  const v = b[k.kunci]
  if (k.format) return k.format(v, b)
  if (v == null || v === '') return '—'
  if (Array.isArray(v)) return v.length ? v.join(', ') : '—'
  if (typeof v === 'object') return JSON.stringify(v)
  if (typeof v === 'number') return new Intl.NumberFormat('id-ID', { maximumFractionDigits: 4 }).format(v)
  return String(v)
}
</script>

<template>
  <div class="overflow-auto" :style="tinggiMaks ? { maxHeight: tinggiMaks } : null">
    <table class="w-full text-[13px] border-collapse">
      <thead class="sticky top-0 z-[1] bg-panel/85 backdrop-blur-md">
        <tr>
          <th
            v-for="k in kolom"
            :key="k.kunci"
            scope="col"
            class="h-11 px-3 first:pl-5 last:pr-5 font-semibold text-[12.5px] text-tinta-2 whitespace-nowrap border-b border-garis select-none"
            :class="[k.kanan ? 'text-right' : 'text-left', k.urut !== false && 'cursor-pointer hover:text-tinta']"
            :style="k.lebar ? { width: k.lebar } : null"
            :aria-sort="urutKunci === k.kunci ? (urutNaik ? 'ascending' : 'descending') : undefined"
            @click="klikKepala(k)"
          >
            <span class="inline-flex items-center gap-1" :class="k.kanan && 'flex-row-reverse'">
              {{ k.judul }}
              <component
                :is="urutNaik ? ArrowUp : ArrowDown"
                v-if="urutKunci === k.kunci"
                class="size-3 text-tinta"
                :stroke-width="2.4"
              />
            </span>
          </th>
        </tr>
      </thead>
      <tbody>
        <tr
          v-for="(b, i) in barisTampil"
          :key="kunci(b, i)"
          class="border-b border-garis last:border-b-0 transition-colors"
          :class="[
            dapatDipilih && 'cursor-pointer hover:bg-sorot/70',
            terpilih != null && terpilih === kunci(b, i) && 'bg-aksen-latar',
          ]"
          @click="dapatDipilih && emit('pilih', b)"
        >
          <td
            v-for="k in kolom"
            :key="k.kunci"
            class="h-11 px-3 py-2 first:pl-5 last:pr-5 align-middle"
            :class="[k.kanan && 'text-right tabular-nums', k.mono && 'font-mono text-[12px] text-tinta-2']"
          >
            <slot :name="'sel-' + k.kunci" :baris="b" :nilai="b[k.kunci]">{{ tampil(k, b) }}</slot>
          </td>
        </tr>
        <tr v-if="!barisTampil.length">
          <td :colspan="kolom.length" class="py-8 text-center text-tinta-3">{{ pesanKosong }}</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
