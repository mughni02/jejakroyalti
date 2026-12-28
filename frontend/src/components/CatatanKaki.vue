<script setup>
// Catatan simulasi + sitasi data (LaguQA CC BY-NC 4.0 wajib dicantumkan).
defineProps({ ringkas: Boolean })
</script>

<template>
  <footer class="text-center text-[12px] leading-relaxed text-tinta-2">
    <p class="text-balance">Data lisensi, pemutaran, sengketa, dan nilai rupiah adalah simulasi. Bukan nasihat hukum.</p>
    <p v-if="!ringkas" class="text-balance text-tinta-3">
      Sumber data: MusicBrainz (CC0), LaguQA oleh Hendianto (2026) di Kaggle (CC BY-NC 4.0), dan data sintetis.
    </p>
  </footer>
</template>
