<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { pasangKaca } from '../lib/kaca.js'

// Permukaan kaca cair. Isi ditulis di slot bawaan; slot "lapis" untuk lapisan tambahan di bawah isi.
const props = defineProps({
  tag: { type: String, default: 'div' },
  tebal: { type: Number, default: 20 }, // lebar tepi yang membiaskan, px
  kuat: { type: Number, default: 90 }, // seberapa jauh latar bergeser
})
const akar = ref(null)
const tepi = ref(null)
const isi = ref(null)
let kaca = null

onMounted(() => (kaca = pasangKaca(akar.value, { tepi: tepi.value, isi: isi.value }, props)))
onBeforeUnmount(() => kaca?.lepas())
defineExpose({ el: akar, segarkan: () => kaca?.segarkan() })
</script>

<template>
  <component :is="tag" ref="akar" class="kaca">
    <i ref="tepi" class="k k-tepi" aria-hidden="true" />
    <i ref="isi" class="k k-isi" aria-hidden="true" />
    <i class="k k-kilau" aria-hidden="true" />
    <slot name="lapis" />
    <div class="muatan"><slot /></div>
  </component>
</template>
