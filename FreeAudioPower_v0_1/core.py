"""Núcleo de Free Audio Power. Independiente de la interfaz."""
from __future__ import annotations

import asyncio
import hashlib
import json
import re
import shutil
import subprocess
import time
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from threading import Event
from typing import Callable

VERSION = "0.1.0"
class Stopped(Exception):
    pass

@dataclass(frozen=True)
class Options:
    start: int
    end: int
    engine: str = "edge"
    voice: str = "es-CL-LorenzoNeural"
    speed: int = 0
    format: str = "mp3"
    bitrate: int = 96
    pages_per_track: int = 10
    clean_headers: bool = False

@dataclass
class PageText:
    number: int
    text: str

@dataclass(frozen=True)
class Fragment:
    number: int
    page: int
    track: int
    text: str

def inspect_pdf(path: Path) -> tuple[int, list[PageText]]:
    from pypdf import PdfReader
    with path.open("rb") as f:
        reader = PdfReader(f, strict=False)
        if reader.is_encrypted:
            raise ValueError("PDF protegido: desbloquéalo con autorización antes de importarlo.")
        pages = [PageText(i, (page.extract_text() or "").strip())
                 for i, page in enumerate(reader.pages, 1)]
    return len(pages), pages

def clean_pages(pages: list[PageText], enabled: bool) -> list[PageText]:
    """Solo elimina encabezados/pies idénticos repetidos; no resume."""
    if not enabled or len(pages) < 3:
        return pages
    lines = [p.text.splitlines() for p in pages]
    first = Counter(a[0].strip() for a in lines if len(a) >= 3 and a[0].strip())
    last = Counter(a[-1].strip() for a in lines if len(a) >= 3 and a[-1].strip())
    threshold = max(3, (len(pages) + 1) // 2)
    out = []
    for p, a in zip(pages, lines):
        a = a.copy()
        if len(a) >= 3 and first[a[0].strip()] >= threshold:
            a.pop(0)
        if len(a) >= 2 and last[a[-1].strip()] >= threshold:
            a.pop()
        out.append(PageText(p.number, "\n".join(a)))
    return out

def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("\u00ad", "").replace("\x00", "")).strip()

def split_text(text: str, maximum: int) -> list[str]:
    """Conserva el texto normalizado: corta por puntuación, espacio y, si es imprescindible, carácter."""
    text = normalize(text)
    result = []
    while len(text) > maximum:
        window = text[:maximum+1]
        hits = list(re.finditer(r"[.!?;:]\s+", window))
        cut = hits[-1].end() if hits and hits[-1].end() >= maximum * .35 else -1
        if cut <= 0:
            cut = window.rfind(" ", 0, maximum+1)
        if cut <= 0:
            cut = maximum
        result.append(text[:cut].strip())
        text = text[cut:].lstrip()
    if text:
        result.append(text)
    return result

def validate_options(options: Options, count: int) -> None:
    if not 1 <= options.start <= options.end <= count:
        raise ValueError("Rango de páginas inválido.")
    if options.engine not in ("edge", "kokoro"):
        raise ValueError("Motor desconocido.")
    if options.format not in ("mp3", "wav") or options.bitrate not in (64, 96, 128, 192):
        raise ValueError("Formato o tasa de bits incorrecta.")
    if options.pages_per_track < 0 or not -30 <= options.speed <= 50:
        raise ValueError("Configuración de pistas o velocidad inválida.")

def make_fragments(pages: list[PageText], options: Options) -> list[Fragment]:
    validate_options(options, len(pages))
    selected = clean_pages(pages, options.clean_headers)[options.start-1:options.end]
    # Kokoro tiene un contexto fonético corto. Evitar párrafos extensos.
    maximum = 350 if options.engine == "kokoro" else 1500
    result = []
    for p in selected:
        track = (p.number - options.start) // options.pages_per_track + 1 if options.pages_per_track else 1
        for part in split_text(p.text, maximum):
            result.append(Fragment(len(result)+1, p.number, track, part))
    if not result:
        raise ValueError("No se encontró texto legible en el rango. Esta versión no incluye OCR.")
    return result

def write_json(path: Path, obj) -> None:
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    temp.replace(path)

def sha_file(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def project_path(pdf: Path, destination: Path, options: Options, fragments: list[Fragment]) -> Path:
    # El hash del contenido impide reutilizar clips de archivos, voces o textos distintos.
    digest = hashlib.sha256()
    digest.update(sha_file(pdf).encode())
    digest.update(json.dumps(asdict(options), sort_keys=True).encode())
    digest.update(VERSION.encode())
    for fragment in fragments:
        digest.update(json.dumps(asdict(fragment), ensure_ascii=False).encode())
    stem = re.sub(r'[^\w .-]', "_", pdf.stem, flags=re.UNICODE).strip(" .")[:55] or "Documento"
    return destination / f"{stem}_{digest.hexdigest()[:12]}"

def ffmpeg_exe() -> str:
    if exe := shutil.which("ffmpeg"):
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except (ImportError, RuntimeError) as exc:
        raise RuntimeError("FFmpeg no está disponible. Ejecuta INSTALAR.bat.") from exc

def ffmpeg(args: list[str], cwd: Path | None = None) -> None:
    proc = subprocess.run([ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-y", *args],
                          cwd=cwd, capture_output=True, text=True, errors="replace",
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if proc.returncode:
        raise RuntimeError("Error FFmpeg: " + proc.stderr.strip()[-1500:])

class EdgeEngine:
    def synthesize(self, text: str, dest: Path, opt: Options) -> None:
        try:
            import edge_tts
        except ImportError as exc:
            raise RuntimeError("Instala Edge TTS con INSTALAR.bat.") from exc
        async def make():
            await asyncio.wait_for(edge_tts.Communicate(
                text, opt.voice, rate=f"{opt.speed:+d}%").save(str(dest)), timeout=120)
        asyncio.run(make())

class KokoroEngine:
    def __init__(self):
        try:
            from kokoro import KPipeline
            import soundfile as sf
        except ImportError as exc:
            raise RuntimeError("Instala el motor local con INSTALAR_KOKORO.bat.") from exc
        self.sf = sf
        # CPU por defecto: no requiere una instalación especial de CUDA.
        self.pipeline = KPipeline(lang_code="e", device="cpu")

    def synthesize(self, text: str, dest: Path, opt: Options) -> None:
        import numpy as np
        arrays = []
        for _, _, audio in self.pipeline(text, voice=opt.voice, speed=1 + opt.speed/100):
            if audio is not None:
                arrays.append(np.asarray(audio.detach().cpu() if hasattr(audio, "detach") else audio, dtype=np.float32))
        if not arrays:
            raise RuntimeError("Kokoro no devolvió audio.")
        wav = dest.with_suffix(".wav")
        try:
            self.sf.write(str(wav), np.concatenate(arrays), 24000)
            ffmpeg(["-i", str(wav), "-ac", "1", "-ar", "24000", "-c:a", "libmp3lame", "-b:a", "96k", str(dest)])
        finally:
            wav.unlink(missing_ok=True)

def get_engine(name: str):
    return EdgeEngine() if name == "edge" else KokoroEngine()

def clip_valid(path: Path, expected: dict | None) -> bool:
    if not expected or not path.is_file() or path.stat().st_size < 128:
        return False
    return path.stat().st_size == expected.get("size") and sha_file(path) == expected.get("sha256")

def artifact(path: Path) -> dict:
    return {"size": path.stat().st_size, "sha256": sha_file(path)}

def build_track(cache: Path, files: list[Path], output: Path, options: Options) -> None:
    listing = cache / "concat.txt"
    listing.write_text("".join(f"file '{p.name}'\n" for p in files), encoding="utf-8")
    part = output.with_name(output.stem + ".part" + output.suffix)
    codec = ["-c:a", "libmp3lame", "-b:a", f"{options.bitrate}k"] if options.format == "mp3" else ["-c:a", "pcm_s16le"]
    try:
        ffmpeg(["-f", "concat", "-safe", "1", "-i", listing.name, "-ac", "1", "-ar", "24000",
                *codec, str(part.resolve())], cwd=cache)
        if not part.exists() or part.stat().st_size < 128:
            raise RuntimeError("La pista generada está vacía.")
        part.replace(output)
    finally:
        part.unlink(missing_ok=True)
        listing.unlink(missing_ok=True)

def convert(pdf: Path, destination: Path, options: Options, pages: list[PageText],
            stop: Event, progress: Callable[[int, int, str], None],
            engine_factory=get_engine) -> Path:
    fragments = make_fragments(pages, options)
    project = project_path(pdf, destination, options, fragments)
    cache = project / "_progreso"
    audios = project / "Audio"
    cache.mkdir(parents=True, exist_ok=True)
    audios.mkdir(exist_ok=True)
    manifest = project / "proyecto.json"
    if manifest.exists():
        data = json.loads(manifest.read_text(encoding="utf-8"))
    else:
        data = {"version": VERSION, "pdf": str(pdf), "opciones": asdict(options),
                "fragmentos": {}, "pistas": {}, "sin_texto": [
                    p.number for p in pages[options.start-1:options.end] if not normalize(p.text)]}
        write_json(manifest, data)
    completed = data["fragmentos"]
    tracks = sorted({f.track for f in fragments})
    valid = {f.number for f in fragments if clip_valid(cache / f"{f.number:06d}.mp3", completed.get(str(f.number)))}
    done = len(valid)
    total = len(fragments) + len(tracks)
    progress(done, total, f"Recuperados: {done}/{len(fragments)} fragmentos.")
    engine = None
    for f in fragments:
        if stop.is_set():
            raise Stopped(str(project))
        clip = cache / f"{f.number:06d}.mp3"
        if f.number in valid:
            continue
        if engine is None:
            progress(done, total, "Iniciando motor de voz…")
            engine = engine_factory(options.engine)
        temp = cache / f"{f.number:06d}.part.mp3"
        for attempt in range(3 if options.engine == "edge" else 1):
            try:
                temp.unlink(missing_ok=True)
                progress(done, total, f"Página {f.page} · fragmento {f.number}/{len(fragments)}")
                engine.synthesize(f.text, temp, options)
                if not temp.is_file() or temp.stat().st_size < 128:
                    raise RuntimeError("El motor no generó audio.")
                # Comprobar que el clip realmente se puede decodificar.
                ffmpeg(["-i", str(temp.resolve()), "-f", "null", "-"])
                temp.replace(clip)
                break
            except Exception:
                temp.unlink(missing_ok=True)
                if attempt == (2 if options.engine == "edge" else 0):
                    raise
                progress(done, total, "Servicio de voz no disponible. Reintentando…")
                if stop.wait(2 ** attempt):
                    raise Stopped(str(project))
        completed[str(f.number)] = artifact(clip)
        # Si un fragmento se ha regenerado, su pista se debe regenerar.
        data["pistas"].pop(str(f.track), None)
        write_json(manifest, data)
        done += 1
        progress(done, total, f"Guardado fragmento {f.number}/{len(fragments)}.")
    for track in tracks:
        if stop.is_set():
            raise Stopped(str(project))
        group = [f for f in fragments if f.track == track]
        output = audios / f"Pista_{track:03d}_pag_{group[0].page:03d}-{group[-1].page:03d}.{options.format}"
        if not clip_valid(output, data["pistas"].get(str(track))):
            progress(done, total, f"Exportando pista {track}…")
            build_track(cache, [cache / f"{f.number:06d}.mp3" for f in group], output, options)
            data["pistas"][str(track)] = artifact(output)
            write_json(manifest, data)
        done += 1
        progress(done, total, f"Pista {track} guardada.")
    return project
