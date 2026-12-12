<template>
  <!-- Tanda "jejak": tiga node yang tersambung, node terakhir berwarna = tujuan penelusuran.
       Warna kotak & garis memakai variabel tema, jadi otomatis terbalik di mode gelap. -->
  <svg viewBox="0 0 32 32" aria-hidden="true">
    <rect width="32" height="32" rx="7" style="fill: var(--color-tinta)" />
    <path d="M8 22 L15 12 L24 17" fill="none" style="stroke: var(--color-kertas)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />
    <circle cx="8" cy="22" r="2.6" style="fill: var(--color-kertas)" />
    <circle cx="15" cy="12" r="2.6" style="fill: var(--color-kertas)" />
    <circle cx="24" cy="17" r="3.4" fill="#f47230" />
  </svg>
</template>
