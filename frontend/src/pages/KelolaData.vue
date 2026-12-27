<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { X, Trash2 } from 'lucide-vue-next'
import { api } from '../api/klien.js'
import { useMuat } from '../lib/muat.js'
import { fmtBulan, fmtRupiah, fmtTanggal, JENIS_REKAMAN, STATUS_LISENSI, BULAN_ACUAN } from '../lib/format.js'
import KepalaHalaman from '../components/KepalaHalaman.vue'
import PencarianEntitas from '../components/PencarianEntitas.vue'
import BlokCypher from '../components/BlokCypher.vue'
import Lencana from '../components/Lencana.vue'
import KeadaanMuat from '../components/KeadaanMuat.vue'

const AKSI = [
  { kunci: 'cover', judul: 'Tambah rekaman cover', operasi: 'CREATE', ket: 'Rekaman baru + relasi MEREKAM, COVER_DARI, MEMBAWAKAN' },
  { kunci: 'lisensi', judul: 'Tambah lisensi', operasi: 'CREATE', ket: 'Lisensi pengumuman, cover, atau sampling' },
  { kunci: 'pemutaran', judul: 'Catat pemutaran', operasi: 'MERGE', ket: 'Tambah jumlah putar tempat usaha per bulan' },
  { kunci: 'status', judul: 'Ubah status lisensi', operasi: 'SET', ket: 'Aktif, kedaluwarsa, atau dicabut' },
  { kunci: 'hapus', judul: 'Hapus data input UI', operasi: 'DELETE', ket: 'Hanya data yang dibuat dari halaman ini' },
]
const aksi = ref('cover')

// hasil operasi tulis terakhir
const hasil = ref(null)
const galat = ref(null)
const menyimpan = ref(false)
async function simpan(fungsi) {
  menyimpan.value = true
  galat.value = null
  hasil.value = null
  try {
    hasil.value = await fungsi()
    inputUi.jalankan()
  } catch (e) {
    galat.value = e.message
  } finally {
    menyimpan.value = false
  }
}
watch(aksi, () => {
  hasil.value = null
  galat.value = null
})

// data pendukung
const daftarLabel = ref([])
const daftarLmk = ref([])
onMounted(async () => {
  const [l, k] = await Promise.all([api.get('/label').catch(() => []), api.get('/lmk').catch(() => [])])
  daftarLabel.value = l
  daftarLmk.value = k
})
const inputUi = useMuat(() => api.get('/kelola/input-ui'))
onMounted(() => inputUi.jalankan())
const jumlahInputUi = computed(() => {
  const d = inputUi.data.value
  return d ? d.rekaman.length + d.lisensi.length + d.pemutaran.length : 0
})

// ---------------------------------------------------------------- 1. tambah cover
const cover = reactive({ lagu: null, asal: '', judul: '', pelaku: [], pelakuCari: null, label_id: '', gaya: '', tahun: 2026 })
const turunanLagu = useMuat((id) => api.get(`/lagu/${encodeURIComponent(id)}/turunan`))
watch(
  () => cover.lagu,
  (l) => {
    cover.asal = ''
    if (l) {
      turunanLagu.jalankan(l.id)
      if (!cover.judul) cover.judul = `${l.nama} (Cover)`
    }
  },
)
watch(
  () => cover.pelakuCari,
  (m) => {
    if (m && !cover.pelaku.some((p) => p.id === m.id)) cover.pelaku.push(m)
    if (m) setTimeout(() => (cover.pelakuCari = null))
  },
)
const opsiAsal = computed(() => turunanLagu.data.value?.rekaman ?? [])
const coverSiap = computed(() => cover.lagu && cover.asal && cover.judul.trim() && cover.pelaku.length)
const kirimCover = () =>
  simpan(() =>
    api.post('/rekaman', {
      judul: cover.judul.trim(),
      lagu_id: cover.lagu.id,
      asal_rekaman_id: cover.asal,
      jenis: 'cover',
      pelaku_ids: cover.pelaku.map((p) => p.id),
      label_id: cover.label_id || null,
      gaya: cover.gaya.trim() || null,
      tahun: cover.tahun ? Number(cover.tahun) : null,
    }),
  )

// ---------------------------------------------------------------- 2. tambah lisensi
const lis = reactive({
  jenis: 'cover',
  pemegang_tipe: 'Musisi',
  pemegang: null,
  rekaman: null,
  lmk_id: 'LMK-01',
  berlaku_dari: '2026-12-01',
  berlaku_hingga: '2027-11-30',
  nilai_rp: 1500000,
})
watch(
  () => lis.jenis,
  (j) => {
    lis.pemegang_tipe = j === 'pengumuman' ? 'Pengguna' : 'Musisi'
    lis.pemegang = null
    lis.rekaman = null
  },
)
watch(
  () => lis.pemegang_tipe,
  () => (lis.pemegang = null),
)
const jenisPemegang = computed(() => ({ Pengguna: 'pengguna', Label: 'label', Musisi: 'musisi' })[lis.pemegang_tipe])
const lisSiap = computed(
  () => lis.pemegang && lis.lmk_id && lis.berlaku_dari && lis.berlaku_hingga && lis.nilai_rp > 0 && (lis.jenis === 'pengumuman' || lis.rekaman),
)
const kirimLisensi = () =>
  simpan(() =>
    api.post('/lisensi', {
      jenis: lis.jenis,
      pemegang_tipe: lis.pemegang_tipe,
      pemegang_id: lis.pemegang.id,
      rekaman_id: lis.jenis === 'pengumuman' ? null : lis.rekaman.id,
      lagu_id: lis.jenis === 'pengumuman' ? null : lis.rekaman.lagu_id,
      lmk_id: lis.lmk_id,
      berlaku_dari: lis.berlaku_dari,
      berlaku_hingga: lis.berlaku_hingga,
      nilai_rp: Number(lis.nilai_rp),
    }),
  )

// ---------------------------------------------------------------- 3. catat pemutaran
const putar = reactive({ pengguna: null, rekaman: null, bulan: BULAN_ACUAN, jumlah: 10 })
const putarSiap = computed(() => putar.pengguna && putar.rekaman && putar.bulan && putar.jumlah > 0)
const kirimPutar = () =>
  simpan(() =>
    api.post('/pemutaran', {
      pengguna_id: putar.pengguna.id,
      rekaman_id: putar.rekaman.id,
      bulan: putar.bulan,
      jumlah: Number(putar.jumlah),
    }),
  )

// ---------------------------------------------------------------- 4. ubah status lisensi
const ubah = reactive({ lisensi: null, status: 'aktif' })
watch(
  () => ubah.lisensi,
  (l) => {
    if (l) ubah.status = l.status === 'aktif' ? 'kedaluwarsa' : 'aktif'
  },
)
const kirimStatus = async () => {
  await simpan(() => api.patch(`/lisensi/${encodeURIComponent(ubah.lisensi.id)}`, { status: ubah.status }))
  if (hasil.value?.data && ubah.lisensi) ubah.lisensi = { ...ubah.lisensi, status: hasil.value.data.status }
}

// ---------------------------------------------------------------- 5. hapus
const konfirmasi = ref(null)
function hapus(jenis, item) {
  const kunci = `${jenis}:${item.rekaman_id ?? item.lisensi_id ?? ''}:${item.pengguna_id ?? ''}:${item.bulan ?? ''}`
  if (konfirmasi.value !== kunci) {
    konfirmasi.value = kunci
    setTimeout(() => konfirmasi.value === kunci && (konfirmasi.value = null), 4000)
    return
  }
  konfirmasi.value = null
  if (jenis === 'rekaman') simpan(() => api.hapus(`/rekaman/${encodeURIComponent(item.rekaman_id)}`))
  else if (jenis === 'lisensi') simpan(() => api.hapus(`/lisensi/${encodeURIComponent(item.lisensi_id)}`))
  else simpan(() => api.hapus('/pemutaran', { pengguna_id: item.pengguna_id, rekaman_id: item.rekaman_id, bulan: item.bulan }))
}
const kunciKonfirmasi = (jenis, item) =>
  `${jenis}:${item.rekaman_id ?? item.lisensi_id ?? ''}:${item.pengguna_id ?? ''}:${item.bulan ?? ''}`
</script>

<template>
  <div>
    <KepalaHalaman
      judul="Kelola Data"
      deskripsi="Tambah dan ubah data lewat form. LLM tidak pernah menulis ke database, dan hanya data dari halaman ini yang bisa dihapus."
    />

    <div class="tepi-halaman pb-10 grid lg:grid-cols-[minmax(260px,340px)_minmax(0,1fr)] gap-6 items-start">
      <!-- Daftar aksi -->
      <nav class="panel !rounded-[28px] p-3 lg:sticky lg:top-6 space-y-0.5" aria-label="Pilih operasi">
        <button v-for="a in AKSI" :key="a.kunci" class="baris-pilih flex items-center gap-3" :aria-current="aksi === a.kunci" @click="aksi = a.kunci">
          <span class="min-w-0 flex-1">
            <span class="flex items-center gap-2 text-[14px] font-medium">
              {{ a.judul }}
              <span v-if="a.kunci === 'hapus' && jumlahInputUi" class="text-[11.5px] px-1.5 rounded-full bg-aksen-tombol text-white tabular-nums">{{ jumlahInputUi }}</span>
            </span>
            <span class="block mt-0.5 text-[12.5px] text-tinta-2 leading-snug">{{ a.ket }}</span>
          </span>
          <code class="font-mono text-[11.5px] text-tinta-2">{{ a.operasi }}</code>
        </button>
      </nav>

      <div class="min-w-0 space-y-5">
        <!-- 1. Tambah cover -->
        <form v-if="aksi === 'cover'" class="panel !rounded-[28px] p-5 lg:p-7 space-y-5" @submit.prevent="kirimCover">
          <div class="grid md:grid-cols-2 gap-4">
            <div>
              <label class="label-isian" for="c-lagu">Lagu yang dicover</label>
              <PencarianEntitas id="c-lagu" v-model="cover.lagu" jenis="lagu" placeholder="Judul lagu…" />
            </div>
            <div>
              <label class="label-isian" for="c-asal">Rekaman sumber (COVER_DARI)</label>
              <select id="c-asal" v-model="cover.asal" class="input" :disabled="!cover.lagu || turunanLagu.memuat.value">
                <option value="" disabled>{{ cover.lagu ? (turunanLagu.memuat.value ? 'Memuat…' : 'Pilih rekaman') : 'Pilih lagu dulu' }}</option>
                <option v-for="r in opsiAsal" :key="r.rekaman_id" :value="r.rekaman_id">
                  G{{ r.generasi }} · {{ r.judul }} — {{ r.pelaku.join(', ') || 'tanpa pelaku' }} ({{ JENIS_REKAMAN[r.jenis] }})
                </option>
              </select>
            </div>
          </div>
          <div class="grid md:grid-cols-[minmax(0,1fr)_160px_110px] gap-4">
            <div>
              <label class="label-isian" for="c-judul">Judul rekaman baru</label>
              <input id="c-judul" v-model="cover.judul" class="input" placeholder="mis. Bengawan Solo (Versi Akustik)" />
            </div>
            <div>
              <label class="label-isian" for="c-gaya">Gaya</label>
              <input id="c-gaya" v-model="cover.gaya" class="input" placeholder="akustik" />
            </div>
            <div>
              <label class="label-isian" for="c-tahun">Tahun</label>
              <input id="c-tahun" v-model="cover.tahun" type="number" min="1900" max="2100" class="input tabular-nums" />
            </div>
          </div>
          <div class="grid md:grid-cols-2 gap-4">
            <div>
              <label class="label-isian" for="c-pelaku">Pelaku (MEMBAWAKAN)</label>
              <PencarianEntitas id="c-pelaku" v-model="cover.pelakuCari" jenis="musisi" placeholder="Tambah musisi…" />
              <div v-if="cover.pelaku.length" class="mt-2 flex flex-wrap gap-1.5">
                <span
                  v-for="p in cover.pelaku"
                  :key="p.id"
                  class="inline-flex items-center gap-1 h-8 pl-3.5 pr-1.5 rounded-full border border-garis bg-kartu text-[12.5px]"
                >
                  {{ p.nama }}
                  <button
                    type="button"
                    class="grid place-items-center size-5 rounded-full hover:bg-sorot text-tinta-3 hover:text-tinta"
                    :aria-label="'Hapus ' + p.nama"
                    @click="cover.pelaku = cover.pelaku.filter((x) => x.id !== p.id)"
                  >
                    <X class="size-3" />
                  </button>
                </span>
              </div>
            </div>
            <div>
              <label class="label-isian" for="c-label">Label (MERILIS, opsional)</label>
              <select id="c-label" v-model="cover.label_id" class="input">
                <option value="">— tanpa label —</option>
                <option v-for="l in daftarLabel" :key="l.label_id" :value="l.label_id">{{ l.nama }}</option>
              </select>
            </div>
          </div>
          <div class="flex flex-wrap items-center gap-x-4 gap-y-2 pt-1">
            <button class="tombol t-utama" :disabled="!coverSiap || menyimpan">
              {{ menyimpan ? 'Menyimpan…' : 'Tambah rekaman cover' }}
            </button>
            <span class="text-[13px] text-tinta-2">Tanpa lisensi cover, rekaman ini akan ditandai sebagai cover tanpa lisensi aktif.</span>
          </div>
        </form>

        <!-- 2. Tambah lisensi -->
        <form v-else-if="aksi === 'lisensi'" class="panel !rounded-[28px] p-5 lg:p-7 space-y-5" @submit.prevent="kirimLisensi">
          <div class="flex flex-wrap gap-6">
            <div>
              <span class="label-isian">Jenis lisensi</span>
              <div class="segmen">
                <button v-for="j in ['pengumuman', 'cover', 'sampling']" :key="j" type="button" :aria-pressed="lis.jenis === j" @click="lis.jenis = j">
                  {{ j }}
                </button>
              </div>
            </div>
            <div>
              <span class="label-isian">Pemegang</span>
              <div class="segmen">
                <button
                  v-for="t in lis.jenis === 'pengumuman' ? ['Pengguna'] : ['Musisi', 'Label']"
                  :key="t"
                  type="button"
                  :aria-pressed="lis.pemegang_tipe === t"
                  @click="lis.pemegang_tipe = t"
                >
                  {{ t === 'Pengguna' ? 'Tempat usaha' : t }}
                </button>
              </div>
            </div>
          </div>
          <div class="grid md:grid-cols-2 gap-4">
            <div>
              <label class="label-isian" for="l-pemegang">Nama pemegang (MEMEGANG)</label>
              <PencarianEntitas id="l-pemegang" :key="lis.pemegang_tipe" v-model="lis.pemegang" :jenis="jenisPemegang" />
            </div>
            <div v-if="lis.jenis !== 'pengumuman'">
              <label class="label-isian" for="l-rekaman">Rekaman yang diizinkan (MENGIZINKAN)</label>
              <PencarianEntitas id="l-rekaman" :key="lis.jenis" v-model="lis.rekaman" jenis="rekaman" :params="{ jenis: lis.jenis }" placeholder="Judul rekaman atau pelaku…" />
            </div>
          </div>
          <div class="grid md:grid-cols-4 gap-4">
            <div>
              <label class="label-isian" for="l-lmk">Diterbitkan oleh</label>
              <select id="l-lmk" v-model="lis.lmk_id" class="input">
                <option v-for="k in daftarLmk" :key="k.lmk_id" :value="k.lmk_id">{{ k.nama }}</option>
              </select>
            </div>
            <div>
              <label class="label-isian" for="l-dari">Berlaku dari</label>
              <input id="l-dari" v-model="lis.berlaku_dari" type="date" class="input tabular-nums" />
            </div>
            <div>
              <label class="label-isian" for="l-hingga">Berlaku hingga</label>
              <input id="l-hingga" v-model="lis.berlaku_hingga" type="date" class="input tabular-nums" />
            </div>
            <div>
              <label class="label-isian" for="l-nilai">Nilai per tahun (Rp)</label>
              <input id="l-nilai" v-model="lis.nilai_rp" type="number" min="0" step="50000" class="input tabular-nums" />
            </div>
          </div>
          <div class="flex flex-wrap items-center gap-x-4 gap-y-2 pt-1">
            <button class="tombol t-utama" :disabled="!lisSiap || menyimpan">{{ menyimpan ? 'Menyimpan…' : 'Buat lisensi' }}</button>
            <span class="text-[13px] text-tinta-2">Nilai rupiah adalah simulasi.</span>
          </div>
        </form>

        <!-- 3. Catat pemutaran -->
        <form v-else-if="aksi === 'pemutaran'" class="panel !rounded-[28px] p-5 lg:p-7 space-y-5" @submit.prevent="kirimPutar">
          <div class="grid md:grid-cols-2 gap-4">
            <div>
              <label class="label-isian" for="p-pengguna">Tempat usaha</label>
              <PencarianEntitas id="p-pengguna" v-model="putar.pengguna" jenis="pengguna" placeholder="Nama kafe, hotel, karaoke…" />
            </div>
            <div>
              <label class="label-isian" for="p-rekaman">Rekaman yang diputar</label>
              <PencarianEntitas id="p-rekaman" v-model="putar.rekaman" jenis="rekaman" placeholder="Judul rekaman atau pelaku…" />
            </div>
          </div>
          <div class="grid grid-cols-2 md:grid-cols-[180px_140px] gap-4">
            <div>
              <label class="label-isian" for="p-bulan">Bulan</label>
              <input id="p-bulan" v-model="putar.bulan" type="month" class="input tabular-nums" />
            </div>
            <div>
              <label class="label-isian" for="p-jumlah">Jumlah putar</label>
              <input id="p-jumlah" v-model="putar.jumlah" type="number" min="1" class="input tabular-nums" />
            </div>
          </div>
          <div class="flex flex-wrap items-center gap-x-4 gap-y-2 pt-1">
            <button class="tombol t-utama" :disabled="!putarSiap || menyimpan">{{ menyimpan ? 'Menyimpan…' : 'Catat pemutaran' }}</button>
            <span class="text-[13px] text-tinta-2">MERGE: kalau sudah ada untuk bulan yang sama, jumlahnya ditambahkan.</span>
          </div>
        </form>

        <!-- 4. Ubah status -->
        <form v-else-if="aksi === 'status'" class="panel !rounded-[28px] p-5 lg:p-7 space-y-5" @submit.prevent="kirimStatus">
          <div class="max-w-xl">
            <label class="label-isian" for="s-lisensi">Lisensi</label>
            <PencarianEntitas id="s-lisensi" v-model="ubah.lisensi" jenis="lisensi" placeholder="Nomor lisensi, pemegang, atau judul…" />
          </div>
          <dl v-if="ubah.lisensi" class="grid sm:grid-cols-4 gap-4 text-[13px] border-y border-garis py-3">
            <div>
              <dt class="mb-1 text-[13px] text-tinta-3">Status kini</dt>
              <dd><Lencana v-bind="STATUS_LISENSI[ubah.lisensi.status] ?? { teks: ubah.lisensi.status }" /></dd>
            </div>
            <div>
              <dt class="mb-1 text-[13px] text-tinta-3">Jenis</dt>
              <dd>{{ ubah.lisensi.jenis }}</dd>
            </div>
            <div>
              <dt class="mb-1 text-[13px] text-tinta-3">Pemegang</dt>
              <dd class="truncate">{{ ubah.lisensi.pemegang ?? '—' }}</dd>
            </div>
            <div>
              <dt class="mb-1 text-[13px] text-tinta-3">Berlaku</dt>
              <dd class="tabular-nums">{{ fmtTanggal(ubah.lisensi.berlaku_dari) }} – {{ fmtTanggal(ubah.lisensi.berlaku_hingga) }}</dd>
            </div>
            <div class="sm:col-span-4 text-tinta-2">
              Objek: <span class="text-tinta">{{ ubah.lisensi.objek }}</span> · nilai {{ fmtRupiah(ubah.lisensi.nilai_rp) }}
            </div>
          </dl>
          <div>
            <span class="label-isian">Status baru</span>
            <div class="segmen">
              <button v-for="st in ['aktif', 'kedaluwarsa', 'dicabut']" :key="st" type="button" :aria-pressed="ubah.status === st" @click="ubah.status = st">
                {{ STATUS_LISENSI[st].teks }}
              </button>
            </div>
          </div>
          <div class="flex flex-wrap items-center gap-x-4 gap-y-2 pt-1">
            <button class="tombol t-utama" :disabled="!ubah.lisensi || ubah.status === ubah.lisensi?.status || menyimpan">
              {{ menyimpan ? 'Menyimpan…' : 'Simpan status' }}
            </button>
            <span class="text-[13px] text-tinta-2">Status lisensi memengaruhi deteksi cover tanpa lisensi dan status dana royalti.</span>
          </div>
        </form>

        <!-- 5. Hapus data input UI -->
        <section v-else-if="aksi === 'hapus'" class="panel overflow-hidden">
          <KeadaanMuat class="p-5" :memuat="inputUi.memuat.value && !inputUi.data.value" :galat="inputUi.galat.value" @ulang="inputUi.jalankan()">
            <div v-if="inputUi.data.value">
              <div v-if="!jumlahInputUi" class="px-6 py-12 text-center text-[13.5px] text-tinta-2">
                Belum ada data dari input UI. Tambahkan cover, lisensi, atau pemutaran dulu.
              </div>
              <template v-else>
                <div v-for="grup in [
                  { kunci: 'rekaman', judul: 'Rekaman', isi: inputUi.data.value.rekaman },
                  { kunci: 'lisensi', judul: 'Lisensi', isi: inputUi.data.value.lisensi },
                  { kunci: 'pemutaran', judul: 'Pemutaran', isi: inputUi.data.value.pemutaran },
                ].filter((g) => g.isi.length)" :key="grup.kunci">
                  <div class="px-4 h-9 flex items-center border-b border-garis bg-sorot text-[13px] text-tinta-2">{{ grup.judul }} ({{ grup.isi.length }})</div>
                  <ul class="divide-y divide-garis border-b border-garis">
                    <li v-for="item in grup.isi" :key="kunciKonfirmasi(grup.kunci, item)" class="flex items-center gap-3 px-4 py-2.5 text-[13px]">
                      <div class="min-w-0 flex-1">
                        <template v-if="grup.kunci === 'rekaman'">
                          <div class="font-medium truncate">{{ item.judul }}</div>
                          <div class="text-[11.5px] text-tinta-3 font-mono">{{ item.rekaman_id }} · lagu {{ item.lagu_judul }}</div>
                        </template>
                        <template v-else-if="grup.kunci === 'lisensi'">
                          <div class="font-medium">{{ item.no_lisensi }} <span class="font-normal text-tinta-2">· {{ item.jenis }} · {{ item.status }}</span></div>
                          <div class="text-[11.5px] text-tinta-3 font-mono">{{ item.lisensi_id }}</div>
                        </template>
                        <template v-else>
                          <div class="font-medium truncate">{{ item.pengguna_nama }} → {{ item.rekaman_judul }}</div>
                          <div class="text-[11.5px] text-tinta-3">{{ fmtBulan(item.bulan) }} · {{ item.jumlah }} kali</div>
                        </template>
                      </div>
                      <button
                        class="tombol t-kecil"
                        :class="konfirmasi === kunciKonfirmasi(grup.kunci, item) ? 't-bahaya' : 't-hantu'"
                        :disabled="menyimpan"
                        @click="hapus(grup.kunci, item)"
                      >
                        <Trash2 class="size-3.5" />
                        {{ konfirmasi === kunciKonfirmasi(grup.kunci, item) ? 'Yakin hapus?' : 'Hapus' }}
                      </button>
                    </li>
                  </ul>
                </div>
              </template>
            </div>
          </KeadaanMuat>
        </section>

        <!-- Hasil operasi -->
        <div v-if="galat" class="flex items-start gap-2.5 rounded-md border border-kritis/35 bg-kritis-latar px-3.5 py-3 text-[13px] text-kritis-teks" role="alert">
          <Lencana nada="kritis" teks="Gagal" />
          <span class="pt-0.5">{{ galat }}</span>
        </div>
        <div v-if="hasil" class="space-y-3" aria-live="polite">
          <div class="flex flex-wrap items-center gap-2 text-[13px]">
            <Lencana nada="baik" teks="Berhasil" />
            <span>{{ hasil.pesan }}</span>
          </div>
          <BlokCypher :cypher="hasil.cypher" terbuka />
          <p class="text-[12px] text-tinta-3">
            Data berubah, jadi hasil GDS (PageRank, komunitas, betweenness) kini usang. Hitung ulang lewat tombol di halaman Analitik.
          </p>
        </div>
      </div>
    </div>
  </div>
</template>
