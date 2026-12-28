// Mengambil bentuk ikon garis (lucide) yang juga dipakai web, disimpan sebagai data kecil untuk preview.
// Jalankan: node desain/liquid-glass/buat_simbol.mjs
import fs from 'node:fs'
const asal = new URL('../../frontend/node_modules/lucide-vue-next/dist/esm/icons/', import.meta.url)
const dipakai = {
  obrolan: 'message-circle', langkah: 'list-ordered', cypher: 'braces', tabel: 'table-2', graf: 'waypoints',
  ulang: 'rotate-ccw', tutup: 'x', info: 'info', kirim: 'arrow-up', model: 'cpu', tanya: 'list-checks', aman: 'shield-check',
  besar: 'maximize-2', kecil: 'minimize-2', matahari: 'sun', bulan: 'moon', centang: 'check',
  Lagu: 'music', Rekaman: 'disc-3', Musisi: 'mic-vocal', Label: 'factory', Pengguna: 'store', LMK: 'landmark',
}
const hasil = {}
for (const [nama, berkas] of Object.entries(dipakai)) {
  const isi = fs.readFileSync(new URL(berkas + '.js', asal), 'utf8')
  const larik = isi.match(/createLucideIcon\("[^"]+", (\[[\s\S]*\])\);/)[1]
  hasil[nama] = new Function('return ' + larik)()
    .map(([t, a]) => { const { key, ...s } = a; return `<${t} ${Object.entries(s).map(([k, v]) => `${k}="${v}"`).join(' ')}/>` }).join('')
}
fs.writeFileSync(new URL('bersama/simbol.js', import.meta.url), '// Dibuat otomatis oleh buat_simbol.mjs (ikon lucide, lisensi ISC).\nwindow.SIMBOL = ' + JSON.stringify(hasil, null, 1) + '\n')
console.log(Object.keys(hasil).length, 'simbol')
