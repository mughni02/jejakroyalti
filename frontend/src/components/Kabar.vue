<script setup>
import { pesan } from '../lib/kabar.js'
import Kaca from './Kaca.vue'
</script>

<template>
  <Kaca class="melayang kabar" :class="pesan.tampil && 'tampil'" role="status" :tebal="14" :kuat="50">{{ pesan.teks }}</Kaca>
</template>
