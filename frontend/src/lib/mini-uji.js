// Bentuk graf bukti tiga pertanyaan uji, diambil dari hasil evaluasi (eval/hasil). Dipakai sebagai gambar kecil di daftar.
// titik: [x, y, label, bermasalah?], garis: [indeks titik asal, indeks titik tujuan]
export const MINI_UJI = {
  Q1: {
    titik: [[0.5,0.33,"Rekaman"],[0.67,0.33,"Rekaman"],[0,0.33,"Rekaman"],[0.17,0.33,"Rekaman"],[0.33,0.33,"Rekaman"],[0.83,0.33,"Rekaman"],[0.5,0,"Rekaman"],[0.5,0.67,"Rekaman",1],[0.5,1,"Rekaman"],[1,0.33,"Rekaman"]],
    garis: [[0,6],[1,6],[2,6],[3,6],[4,6],[5,6],[7,0],[8,7],[9,6]],
  },
  Q2: {
    titik: [[0.56,0.56,"Pengguna"],[0.65,0.78,"Rekaman"],[0.79,0.94,"Lagu"],[0.37,0.67,"Rekaman"],[0.21,0.61,"Lagu"],[0.6,0.3,"Rekaman"],[0.66,0.08,"Lagu"],[0.41,0.49,"Rekaman"],[0.28,0.35,"Lagu"],[0.76,0.57,"Rekaman"],[0.92,0.48,"Lagu"],[0.06,0.54,"Musisi"],[0,0.36,"LMK"],[0.81,0,"Musisi"],[0.95,0.09,"LMK"],[0.13,0.26,"Musisi"],[1,0.29,"Musisi"],[0.66,0.6,"Musisi"],[0.66,0.41,"LMK"],[0.35,0.87,"Musisi"],[0.73,0.23,"Musisi"],[0.5,0.34,"Musisi"],[0.8,0.4,"Musisi"],[0.66,1,"Label"],[0.24,0.79,"Label"],[0.48,0.7,"Label"],[0.58,0.87,"LMK"],[0.74,0.78,"Label"]],
    garis: [[0,1],[1,2],[0,3],[3,4],[0,5],[5,6],[0,7],[7,8],[0,9],[9,10],[11,4],[11,12],[13,6],[13,14],[15,8],[15,12],[16,10],[16,14],[17,1],[17,18],[19,3],[20,5],[20,18],[21,7],[21,18],[22,9],[22,18],[23,1],[24,3],[25,7],[25,26],[27,9],[27,26]],
  },
  Q3: {
    titik: [[0,0.86,"Label"],[0.2,0.34,"Rekaman"],[0.4,0.8,"Lagu"],[0.6,0.18,"Musisi"],[0.8,0.66,"Lagu"],[1,0.1,"Musisi"]],
    garis: [[0,1],[1,2],[3,2],[3,4],[5,4]],
  },
}
