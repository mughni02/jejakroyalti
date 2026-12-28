// Status Neo4j, GDS, dan LLM untuk panel Tampilan dan pesan peringatan.
import { computed } from 'vue'
import { kesehatan } from './muat.js'

export const barisStatus = computed(() => {
  const d = kesehatan.data
  if (!kesehatan.dimuat) return [{ nama: 'Backend', nilai: 'memeriksa…', nada: 'netral' }]
  if (!d) return [{ nama: 'Backend', nilai: 'tidak terhubung', nada: 'kritis' }]
  if (d.mock) {
    return [
      { nama: 'Data', nilai: 'CSV data/final', nada: 'info' },
      { nama: 'Neo4j', nilai: 'tidak dipakai', nada: 'netral' },
      { nama: 'LLM', nilai: 'jawaban contoh', nada: 'netral' },
    ]
  }
  return [
    { nama: 'Neo4j', nilai: d.neo4j?.terhubung ? d.neo4j.versi : 'terputus', nada: d.neo4j?.terhubung ? 'baik' : 'kritis' },
    { nama: 'GDS', nilai: d.neo4j?.gds_versi ?? 'tidak terpasang', nada: d.neo4j?.gds_versi ? 'baik' : 'peringatan' },
    { nama: 'LLM', nilai: d.llm?.siap ? (d.llm.model_utama || '').split('/').pop() : 'API key kosong', nada: d.llm?.siap ? 'baik' : 'peringatan' },
  ]
})

// Kalimat peringatan kalau ada yang tidak jalan, atau null kalau semua siap
export const masalahStatus = computed(() => {
  if (!kesehatan.dimuat) return null
  if (!kesehatan.data) return kesehatan.galat || 'Backend tidak terhubung.'
  if (kesehatan.data.mock) return null
  if (!kesehatan.data.neo4j?.terhubung) return 'Neo4j terputus. Nyalakan Docker Desktop, lalu jalankan npm run dev.'
  if (!kesehatan.data.llm?.siap) return 'Chatbot belum bisa menjawab: API key di file .env masih kosong.'
  return null
})
