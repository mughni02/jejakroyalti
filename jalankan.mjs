// Menjalankan JejakRoyalti untuk coding dengan SATU perintah:  npm run dev
//
// 1. Menyalakan Neo4j (Docker) dan menunggu sampai siap.
// 2. Menyiapkan backend/.venv dan frontend/node_modules kalau belum ada.
// 3. Menjalankan backend (FastAPI + agen LLM, port 8000) dan frontend (Vite, port 5173) di satu terminal.
// Tekan Ctrl+C untuk mematikan backend & frontend (Neo4j tetap jalan; matikan dengan `npm run berhenti`).
//
// `npm run tes` → menjalankan pytest backend.
import { spawn, spawnSync } from 'node:child_process'
import { existsSync } from 'node:fs'
import { createConnection } from 'node:net'
import { join } from 'node:path'

const ROOT = import.meta.dirname
const WIN = process.platform === 'win32'
const BACKEND = join(ROOT, 'backend')
const FRONTEND = join(ROOT, 'frontend')
const PY = join(BACKEND, '.venv', WIN ? 'Scripts/python.exe' : 'bin/python')
const WARNA = { info: '\x1b[36m', be: '\x1b[34m', fe: '\x1b[35m', galat: '\x1b[31m', ok: '\x1b[32m', reset: '\x1b[0m' }

const cetak = (teks, w = 'info') => console.log(`${WARNA[w]}▸ ${teks}${WARNA.reset}`)
const berhentiGagal = (teks) => {
  console.error(`${WARNA.galat}✖ ${teks}${WARNA.reset}`)
  process.exit(1)
}

function jalan(cmd, args, opsi = {}) {
  const h = spawnSync(cmd, args, { stdio: 'inherit', shell: WIN, ...opsi })
  return h.status === 0
}

function keluaran(cmd, args) {
  const h = spawnSync(cmd, args, { encoding: 'utf8', shell: WIN })
  return h.status === 0 ? h.stdout.trim() : null
}

const portDipakai = (port) =>
  new Promise((ok) => {
    const s = createConnection({ port, host: '127.0.0.1' })
    s.once('connect', () => (s.destroy(), ok(true)))
    s.once('error', () => ok(false))
  })

const tunggu = (ms) => new Promise((r) => setTimeout(r, ms))

async function siapkanNeo4j() {
  if (!keluaran('docker', ['info', '--format', '{{.ServerVersion}}'])) {
    berhentiGagal('Docker belum berjalan. Buka Docker Desktop dulu, tunggu "Engine running", lalu ulangi.')
  }
  cetak('Menyalakan Neo4j (docker compose up -d neo4j)…')
  if (!jalan('docker', ['compose', 'up', '-d', 'neo4j'], { cwd: ROOT })) berhentiGagal('Gagal menyalakan Neo4j.')
  const id = keluaran('docker', ['compose', 'ps', '-q', 'neo4j'])
  for (let i = 0; i < 90; i++) {
    const status = keluaran('docker', ['inspect', '-f', '{{.State.Health.Status}}', id])
    if (status === 'healthy') return cetak('Neo4j siap.', 'ok')
    if (status === 'unhealthy') berhentiGagal('Neo4j tidak sehat. Lihat log: docker compose logs neo4j')
    if (i % 5 === 0) cetak(`Menunggu Neo4j (${status})…`)
    await tunggu(2000)
  }
  berhentiGagal('Neo4j belum siap setelah 3 menit. Lihat log: docker compose logs neo4j')
}

function siapkanBackend() {
  if (existsSync(PY)) return
  cetak('Membuat virtualenv backend/.venv dan memasang paket (sekali saja)…')
  const python = WIN ? 'python' : 'python3'
  if (!jalan(python, ['-m', 'venv', '.venv'], { cwd: BACKEND })) berhentiGagal('Gagal membuat virtualenv. Pastikan Python ≥ 3.11 terpasang.')
  if (!jalan(PY, ['-m', 'pip', 'install', '-r', 'requirements.txt'], { cwd: BACKEND, shell: false })) berhentiGagal('Gagal memasang paket Python.')
}

function siapkanFrontend() {
  if (existsSync(join(FRONTEND, 'node_modules'))) return
  cetak('Memasang paket frontend (npm install, sekali saja)…')
  if (!jalan('npm', ['install'], { cwd: FRONTEND })) berhentiGagal('Gagal memasang paket frontend.')
}

function mulai(nama, cmd, args, cwd) {
  const p = spawn(cmd, args, { cwd, shell: WIN && cmd === 'npm', env: { ...process.env, FORCE_COLOR: '1' } })
  const awalan = `${WARNA[nama]}[${nama}]${WARNA.reset} `
  const salur = (aliran, ke) => {
    let sisa = ''
    aliran.on('data', (d) => {
      const baris = (sisa + d.toString()).split(/\r?\n/)
      sisa = baris.pop()
      for (const b of baris) if (b.trim()) ke.write(awalan + b + '\n')
    })
  }
  salur(p.stdout, process.stdout)
  salur(p.stderr, process.stderr)
  return p
}

function matikan(proses) {
  for (const p of proses) {
    if (!p.pid || p.exitCode !== null) continue
    if (WIN) spawnSync('taskkill', ['/pid', String(p.pid), '/T', '/F'], { stdio: 'ignore' })
    else p.kill('SIGTERM')
  }
}

async function utama() {
  if (!existsSync(join(ROOT, '.env'))) {
    berhentiGagal('File .env belum ada. Salin .env.example menjadi .env lalu isi NEO4J_PASSWORD dan OPENROUTER_API_KEY.')
  }
  if (process.argv[2] === 'tes') {
    siapkanBackend()
    process.exit(jalan(PY, ['-m', 'pytest'], { cwd: BACKEND, shell: false }) ? 0 : 1)
  }
  for (const [port, nama] of [[8000, 'backend'], [5173, 'frontend']]) {
    if (await portDipakai(port)) {
      berhentiGagal(`Port ${port} (${nama}) sudah dipakai. Matikan proses lain atau container lama (docker compose stop backend frontend).`)
    }
  }
  await siapkanNeo4j()
  siapkanBackend()
  siapkanFrontend()

  cetak('Menjalankan backend (http://localhost:8000/docs) dan frontend (http://localhost:5173)…')
  const proses = [
    mulai('be', PY, ['-m', 'uvicorn', 'app.main:app', '--reload', '--port', '8000'], BACKEND),
    mulai('fe', 'npm', ['run', 'dev', '--', '--port', '5173', '--strictPort'], FRONTEND),
  ]
  const selesai = () => {
    cetak('Mematikan backend & frontend… (Neo4j tetap jalan; `npm run berhenti` untuk mematikannya)')
    matikan(proses)
    process.exit(0)
  }
  process.on('SIGINT', selesai)
  process.on('SIGTERM', selesai)
  for (const p of proses) {
    p.on('exit', (kode) => {
      if (kode !== 0 && kode !== null) {
        console.error(`${WARNA.galat}✖ Salah satu proses berhenti (kode ${kode}). Mematikan yang lain.${WARNA.reset}`)
        matikan(proses)
        process.exit(1)
      }
    })
  }

  for (let i = 0; i < 60; i++) {
    if ((await portDipakai(8000)) && (await portDipakai(5173))) {
      console.log(`\n${WARNA.ok}  ✔ JejakRoyalti siap → http://localhost:5173${WARNA.reset}  (API: http://localhost:8000/docs · Ctrl+C untuk berhenti)\n`)
      return
    }
    await tunggu(1000)
  }
}

utama()
