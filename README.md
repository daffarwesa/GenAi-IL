# GenAI Application

## Project Information

**Nama Project:** Meeting & Lecture Notes Actionizer

**Use Case:** Ekstraksi ringkasan, keputusan, dan tindak lanjut dari catatan rapat atau kuliah yang tidak terstruktur.

**Deskripsi Singkat:** Backend FastAPI menggunakan Groq API (`openai/gpt-oss-120b`) untuk mengubah catatan menjadi JSON terstruktur.

## Tech Stack

- Python 3.13, FastAPI, Pydantic
- OpenAI Python SDK (klien OpenAI-compatible), Groq API (`openai/gpt-oss-120b`)
- `python-dotenv`

## Application Flow

```text
User Input -> FastAPI -> Groq LLM API -> Structured Output
```

1. Pengguna mengirim `{"text": "..."}` ke `POST /analyze`.
2. FastAPI dan Pydantic memeriksa bahwa `text` ada dan minimal 10 karakter.
3. `AsyncOpenAI` mengirim system prompt dan catatan ke Groq dengan `temperature=0.2`.
4. Respons model dibersihkan dari wrapper markdown jika ada, di-parse sebagai JSON, divalidasi oleh `NotesResponse`, lalu dikembalikan sebagai tiga field.

## Setup

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

Buat `.env` di root proyek (file ini diabaikan oleh Git):

```env
GROQ_API_KEY=<key dari Groq Console>
GROQ_BASE_URL=https://api.groq.com/openai/v1
GROQ_MODEL=openai/gpt-oss-120b
```

Ganti nilai contoh dengan key sendiri, jangan commit atau bagikan key. Jalankan `fastapi dev main.py` dari virtual environment; Swagger UI tersedia di `http://127.0.0.1:8000/docs`.

## API Endpoint

`POST /analyze` memproses catatan; `GET /` mengembalikan status layanan dan model. Input kurang dari 10 karakter ditolak dengan `422`; gangguan API/model atau keluaran yang tidak sesuai skema mengembalikan `502`.

## Example Request

```json
{
  "text": "Catatan rapat tim produk 14 Desember: Rilis aplikasi versi 1.2 ditunda ke tanggal 20 Desember karena modul pembayaran masih ada bug di halaman checkout. Andi diminta memperbaiki bug API pembayaran paling lambat 17 Desember. Rina akan menyiapkan banner pengumuman rilis baru untuk Instagram sebelum 19 Desember. Selain itu, tim sepakat memakai server staging baru mulai besok pagi."
}
```

## Example Response

Respons aktual `POST /analyze` (HTTP 200):

```json
{
  "summary": "Rilis aplikasi versi 1.2 ditunda hingga 20 Desember karena bug pada modul pembayaran. Andi akan memperbaiki bug API pembayaran paling lambat 17 Desember, sementara Rina menyiapkan banner pengumuman rilis untuk Instagram sebelum 19 Desember. Tim juga memutuskan untuk beralih ke server staging baru mulai besok pagi.",
  "decisions": [
    "Rilis aplikasi versi 1.2 ditunda ke 20 Desember",
    "Penggunaan server staging baru mulai besok pagi"
  ],
  "action_items": [
    "Andi: memperbaiki bug API pembayaran (deadline 17 Desember)",
    "Rina: menyiapkan banner pengumuman rilis untuk Instagram (deadline 19 Desember)"
  ]
}
```

# Structured Output

```json
{
  "summary": "string",
  "decisions": ["string"],
  "action_items": ["string"]
}
```

### Kenapa memilih field-field tersebut?

- `summary` memberi gambaran inti catatan dalam 2-3 kalimat.
- `decisions` memisahkan keputusan final dari pembahasan biasa.
- `action_items` mencatat tugas konkret, termasuk PIC dan tenggat jika disebutkan.

# Prompt Experiment

Ketiga prompt diuji live dengan input yang sama:

```text
Catatan rapat tim produk 14 Desember: Rilis aplikasi versi 1.2 ditunda ke tanggal 20 Desember karena modul pembayaran masih ada bug di halaman checkout. Andi diminta memperbaiki bug API pembayaran paling lambat 17 Desember. Rina akan menyiapkan banner pengumuman rilis baru untuk Instagram sebelum 19 Desember. Selain itu, tim sepakat memakai server staging baru mulai besok pagi.
```

## Prompt A

```text
Summarize this meeting note.
```

### Actual Output A

**Ringkasan Rapat Tim Produk (14 Desember)**

- **Penundaan rilis:** Versi 1.2 aplikasi ditunda ke **20 Desember** karena masih ada bug pada modul pembayaran di halaman checkout.
- **Tugas Andi:** Memperbaiki bug API pembayaran **paling lambat 17 Desember**.
- **Tugas Rina:** Menyiapkan banner pengumuman rilis baru untuk Instagram **sebelum 19 Desember**.
- **Keputusan tambahan:** Tim akan beralih ke **server staging baru mulai besok pagi**.

## Prompt B

```text
Role: Kamu adalah asisten pencatat rapat.
Task: Rangkum catatan rapat berikut menjadi ringkasan, poin keputusan, dan daftar tugas.
Context: Input berupa catatan rapat tim produk yang tidak terstruktur.
```

### Actual Output B

**Ringkasan Rapat (14 Desember)**
Tim produk membahas status rilis versi 1.2, menemukan bahwa modul pembayaran masih mengandung bug sehingga rilis ditunda hingga 20 Desember. Keputusan diambil untuk memperbaiki bug API pembayaran, menyiapkan materi promosi, dan beralih ke server staging baru mulai besok pagi.

### Keputusan
1. **Penjadwalan ulang rilis** - Versi 1.2 akan diluncurkan pada **20 Desember**.
2. **Penggunaan server** - Tim akan beralih ke **server staging baru** mulai **besok pagi**.
3. **Materi promosi** - Banner pengumuman rilis akan diposting di Instagram sebelum tanggal **19 Desember**.

### Daftar Tugas

| No | Tugas | Penanggung Jawab | Deadline | Keterangan |
|----|-------|------------------|----------|------------|
| 1 | Perbaiki bug API pembayaran (halaman checkout) | **Andi** | **17 Desember** | Pastikan modul pembayaran berfungsi tanpa error. |
| 2 | Siapkan banner pengumuman rilis untuk Instagram | **Rina** | **19 Desember** | Banner harus siap sebelum tanggal rilis. |
| 3 | Migrasi ke server staging baru | Tim Infrastruktur / Semua anggota | **Besok pagi** | Pastikan semua layanan dapat dijalankan di server baru. |
| 4 | Koordinasi final testing setelah perbaikan bug | Tim QA | **18 Desember** | Verifikasi bahwa bug pembayaran sudah teratasi sebelum rilis. |
| 5 | Update jadwal rilis di semua kanal komunikasi | PM / Tim Komunikasi | **18 Desember** | Informasikan perubahan tanggal rilis ke stakeholder. |

*Catatan:* Semua anggota diminta untuk melaporkan progres harian melalui channel Slack agar timeline tetap terjaga.

## Prompt C

Prompt C yang dipakai saat eksperimen (sebelum pengetatan kasus diskusi ambigu):

~~~text
Role: Kamu adalah asisten pencatat rapat dan perkuliahan yang teliti dan objektif.
Task: Ekstrak informasi inti dari catatan mentah menjadi ringkasan, poin keputusan, dan daftar tugas (action items).
Context: Input berupa catatan tidak terstruktur dari diskusi rapat tim atau materi kuliah.
Constraint:
- Hanya gunakan informasi yang tertulis di dalam teks input; jangan mengarang fakta atau tugas baru.
- Gunakan bahasa Indonesia yang jelas, ringkas, dan langsung ke inti.
- Jika tidak ada keputusan atau tugas eksplisit dalam teks, kembalikan list kosong [].
- Jangan isi decisions atau action_items dengan string seperti "Tidak ada keputusan" atau "Tidak ada tugas"; gunakan array kosong [].
- Materi kuliah, penjelasan umum, dan rencana yang belum diputuskan bukan keputusan atau instruksi tugas.
- Jangan tambahkan teks pembuka, penutup, atau markdown ```json di luar objek JSON.
Output Format: Kembalikan HANYA objek JSON valid dengan struktur persis berikut:
{
  "summary": "string ringkasan 2-3 kalimat",
  "decisions": ["poin keputusan 1", "poin keputusan 2"],
  "action_items": ["tugas 1 (PIC & deadline jika ada)", "tugas 2"]
}
~~~

### Actual Output C

```json
{
  "summary": "Rilis aplikasi versi 1.2 ditunda hingga 20 Desember karena bug pada modul pembayaran. Tim memutuskan menggunakan server staging baru mulai besok pagi, dan menetapkan tugas perbaikan bug serta pembuatan banner pengumuman.",
  "decisions": [
    "Rilis aplikasi versi 1.2 ditunda ke 20 Desember",
    "Menggunakan server staging baru mulai besok pagi"
  ],
  "action_items": [
    "Andi memperbaiki bug API pembayaran paling lambat 17 Desember",
    "Rina menyiapkan banner pengumuman rilis baru untuk Instagram sebelum 19 Desember"
  ]
}
```

# Prompt Evaluation

**Prompt C** paling siap dipakai karena mengatur batasan fakta dan format JSON secara eksplisit. Prompt A menghasilkan ringkasan bebas, bukan field terstruktur. Prompt B mengelompokkan informasi, tetapi masih berupa markdown dan menambahkan tugas yang tidak ada di input, misalnya pengujian oleh QA, pembaruan semua kanal, dan laporan harian Slack. Prompt C menghasilkan JSON sesuai skema dan hanya mencatat keputusan serta tugas yang tertulis.

# Failure Case

### Input yang menghasilkan output kurang baik

```text
Diskusi santai tim proyek 14 Des: Tadi sempat kepikiran kayaknya enak kalau pakai PostgreSQL aja dibanding MySQL, tapi belum diputusin sih nunggu konfirmasi dosen dulu. Terus kalau sempat, nanti Rina mungkin bantu cek desain UI-nya minggu depan.
```

### Actual Output sebelum perbaikan

Satu dari dua panggilan live ke `POST /analyze` dengan prompt sebelumnya menghasilkan HTTP 200 dan respons berikut:

```json
{
  "summary": "Tim mempertimbangkan beralih ke PostgreSQL dari MySQL namun keputusan masih menunggu konfirmasi dosen. Rina direncanakan untuk memeriksa desain UI pada minggu depan.",
  "decisions": [],
  "action_items": ["Rina: cek desain UI (deadline minggu depan)"]
}
```

### Menurut kalian apa masalah dari output tersebut?

Rina hanya *mungkin* membantu *kalau sempat*, tetapi model memperlakukannya sebagai tugas pasti. Keputusan database tetap diperlakukan dengan benar sebagai wacana. Panggilan kedua dengan prompt lama sudah menghasilkan array kosong, sehingga kesalahan ini tidak muncul di setiap respons.

### Apa yang kalian ubah pada prompt / constraint / kode?

Menambahkan dua aturan pada bagian `Constraint` di `SYSTEM_PROMPT` (`main.py`):

```text
- Hanya masukkan decisions jika benar-benar disepakati secara final; jangan masukkan wacana, usulan, atau hal yang masih menunggu konfirmasi.
- Hanya masukkan action_items jika berupa tugas atau komitmen yang jelas dan pasti; abaikan rencana tentatif seperti "mungkin", "kalau sempat", atau "rencananya".
```

### Output setelah diperbaiki

Panggilan pertama sesudah perubahan menghasilkan HTTP 200:

```json
{
  "summary": "Tim membahas kemungkinan beralih ke PostgreSQL dari MySQL, namun keputusan ditunda menunggu konfirmasi dosen. Ada pertimbangan agar Rina memeriksa desain UI pada minggu depan, namun belum dipastikan.",
  "decisions": [],
  "action_items": []
}
```

Dua pengulangan berikutnya juga mengembalikan `decisions: []` dan `action_items: []`. Pengujian ini mengurangi kesalahan yang teramati, tetapi belum menjamin model tidak pernah salah pada input lain.

# Personal Reflection

### 1. Menurut kalian, bagian apa yang paling sulit dari project ini?

Menjaga agar model menghasilkan JSON valid sekaligus membedakan wacana informal dari komitmen atau keputusan final. Output model bisa bervariasi meski input dan prompt sama.

### 2. Bagian kode mana yang paling banyak dibantu oleh AI?

Kerangka FastAPI dan schema Pydantic, skrip eksperimen prompt, serta helper `clean_json_response`.

### 3. Bagaimana bagian tersebut bekerja?

Pydantic menolak input yang kurang dari 10 karakter dengan `422`. `analyze_notes` mengirim system prompt dan teks pengguna secara asynchronous ke Groq, membersihkan wrapper markdown jika ada, mengubah respons menjadi JSON, lalu memvalidasinya terhadap `NotesResponse`. Gangguan API dan keluaran model yang tidak valid ditangani sebagai `502`.

### 4. Apa kekurangan terbesar jika digunakan oleh user sungguhan?

Belum ada autentikasi untuk endpoint, penanganan transkrip yang terlalu panjang, retry untuk rate limit, atau jaminan kebenaran semantik output model.

### 5. Jika provider LLM diganti, apa yang perlu diubah?

Saat ini nama variabel environment dan pesan error masih spesifik Groq; keduanya perlu disesuaikan bersama API key, base URL, dan nama model. Provider yang tidak OpenAI-compatible juga memerlukan penyesuaian klien atau request.

### 6. Apa satu improvement terpenting berikutnya?

Memecah action item menjadi objek dengan tugas, PIC, dan deadline agar dapat divalidasi dan dilacak secara terpisah.

# AI Usage

**AI tools yang digunakan:** OpenCode (AI coding assistant). Cantumkan tool lain hanya jika memang digunakan saat pengerjaan pribadi.

**AI membantu bagian apa?** Penyusunan schema Pydantic, endpoint FastAPI, variasi prompt, skrip pengujian, debugging konfigurasi, dan dokumentasi.

**Bagian apa yang ditentukan atau diperbaiki setelah melihat hasil AI?** Pemilihan tiga field sesuai use case, migrasi provider ke Groq dan model yang tersedia, serta pengetatan constraint berdasarkan failure case live yang tercatat di atas.
