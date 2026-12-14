import json
import os

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from openai import AsyncOpenAI, OpenAIError
from pydantic import BaseModel, Field, ValidationError

load_dotenv()

api_key = os.getenv("GROQ_API_KEY")
base_url = os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1")
model_name = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

if not api_key or api_key == "isi_dengan_api_key_groq_kamu":
    raise RuntimeError("Atur GROQ_API_KEY di file .env sebelum menjalankan API")

client = AsyncOpenAI(api_key=api_key, base_url=base_url)
app = FastAPI(title="Meeting & Lecture Notes Actionizer")


class NotesRequest(BaseModel):
    text: str = Field(..., min_length=10, description="Teks catatan rapat atau kuliah mentah")


class NotesResponse(BaseModel):
    summary: str = Field(description="Ringkasan singkat isi catatan dalam 2-3 kalimat")
    decisions: list[str] = Field(description="Daftar keputusan penting yang disepakati")
    action_items: list[str] = Field(description="Daftar tugas atau tindak lanjut")


SYSTEM_PROMPT = """
Role: Kamu adalah asisten pencatat rapat dan perkuliahan yang teliti dan objektif.
Task: Ekstrak informasi inti dari catatan mentah menjadi ringkasan, poin keputusan, dan daftar tugas (action items).
Context: Input berupa catatan tidak terstruktur dari diskusi rapat tim atau materi kuliah.
Constraint:
- Hanya gunakan informasi yang tertulis di dalam teks input; jangan mengarang fakta atau tugas baru.
- Gunakan bahasa Indonesia yang jelas, ringkas, dan langsung ke inti.
- Jika tidak ada keputusan atau tugas eksplisit dalam teks, kembalikan list kosong [].
- Jangan isi decisions atau action_items dengan string seperti "Tidak ada keputusan" atau "Tidak ada tugas"; gunakan array kosong [].
- Materi kuliah, penjelasan umum, dan rencana yang belum diputuskan bukan keputusan atau instruksi tugas.
- Hanya masukkan decisions jika benar-benar disepakati secara final; jangan masukkan wacana, usulan, atau hal yang masih menunggu konfirmasi.
- Hanya masukkan action_items jika berupa tugas atau komitmen yang jelas dan pasti; abaikan rencana tentatif seperti "mungkin", "kalau sempat", atau "rencananya".
- Jangan tambahkan teks pembuka, penutup, atau markdown ```json di luar objek JSON.
Output Format: Kembalikan HANYA objek JSON valid dengan struktur persis berikut:
{
  "summary": "string ringkasan 2-3 kalimat",
  "decisions": ["poin keputusan 1", "poin keputusan 2"],
  "action_items": ["tugas 1 (PIC & deadline jika ada)", "tugas 2"]
}
"""


def clean_json_response(raw_text: str) -> str:
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()
    return cleaned


@app.get("/")
def home():
    return {
        "message": "Meeting & Lecture Notes Actionizer API is running",
        "provider": "Groq API",
        "model": model_name,
    }


@app.post("/analyze", response_model=NotesResponse)
async def analyze_notes(request: NotesRequest):
    try:
        response = await client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": request.text},
            ],
            temperature=0.2,
        )
    except OpenAIError as exc:
        raise HTTPException(status_code=502, detail="Gagal menghubungi Groq API.") from exc

    try:
        raw_content = response.choices[0].message.content or ""
        parsed_json = json.loads(clean_json_response(raw_content))
        return NotesResponse.model_validate(parsed_json)
    except (IndexError, json.JSONDecodeError, ValidationError, ValueError) as exc:
        raise HTTPException(status_code=502, detail="Output dari LLM bukan JSON sesuai skema.") from exc
