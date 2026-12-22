"""Free Audio Power 0.1 — interfaz de escritorio."""
from __future__ import annotations

import asyncio
import json
import os
import queue
import subprocess
import sys
import tempfile
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from core import Options, Stopped, convert, get_engine, inspect_pdf, make_fragments, normalize, write_json

BG = "#15171c"
PANEL = "#20232b"
INPUT = "#2a2e38"
TEXT = "#f1f3f6"
MUTED = "#abb2bf"
ACCENT = "#facc15"
EDGE = {
    "Lorenzo · Chile": "es-CL-LorenzoNeural",
    "Catalina · Chile": "es-CL-CatalinaNeural",
    "Jorge · México": "es-MX-JorgeNeural",
    "Dalia · México": "es-MX-DaliaNeural",
    "Elena · Argentina": "es-AR-ElenaNeural",
    "Tomás · Argentina": "es-AR-TomasNeural",
    "Álvaro · España": "es-ES-AlvaroNeural",
    "Elvira · España": "es-ES-ElviraNeural",
}
KOKORO = {"Dora · Español": "ef_dora", "Alex · Español": "em_alex", "Santa · Español": "em_santa"}
ENGINES = {"Edge TTS · En línea": "edge", "Kokoro · Local (opcional)": "kokoro"}
PREFS = Path(os.getenv("LOCALAPPDATA") or Path.home() / ".config") / "FreeAudioPower" / "preferencias.json"

def open_file(path: Path):
    if sys.platform == "win32":
        os.startfile(str(path))
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)])

class App:
    def __init__(self, root):
        self.root = root
        root.title("Free Audio Power · 0.1")
        root.geometry("980x780")
        root.minsize(780, 680)
        root.configure(bg=BG)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.events = queue.Queue()
        self.busy = False
        self.stop = threading.Event()
        self.pdf = None
        self.pages = []
        self.last_project = None
        self.controls = []
        self.edge_voices = EDGE.copy()
        self.destroying = False
        self.setup_style()
        self.engine = tk.StringVar(value=next(iter(ENGINES)))
        self.voice = tk.StringVar(value=next(iter(EDGE)))
        self.speed = tk.IntVar(value=0)
        self.start = tk.StringVar(value="1")
        self.end = tk.StringVar(value="1")
        self.track = tk.StringVar(value="10")
        self.fmt = tk.StringVar(value="MP3")
        self.bitrate = tk.StringVar(value="96")
        self.clean = tk.BooleanVar(value=False)
        self.output = tk.StringVar(value=str(Path.home() / "Documents" / "FreeAudioPower"))
        self.file_name = tk.StringVar(value="Selecciona un documento PDF")
        self.details = tk.StringVar(value="Todavía no hay un documento analizado.")
        self.status = tk.StringVar(value="Listo para importar.")
        self.percent = tk.StringVar(value="0%")
        self.estimate = tk.StringVar(value="—")
        self.speed_label = tk.StringVar(value="0% · Normal")
        self.read_prefs()
        self.build()
        for v in (self.start, self.end, self.speed, self.clean):
            v.trace_add("write", self.update_estimate)
        self.root.after(100, self.poll)

    def setup_style(self):
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure(".", font=("Segoe UI", 10), background=BG, foreground=TEXT)
        style.configure("TFrame", background=BG)
        style.configure("Panel.TFrame", background=PANEL)
        style.configure("TLabel", background=BG, foreground=TEXT)
        style.configure("Panel.TLabel", background=PANEL, foreground=TEXT)
        style.configure("Muted.TLabel", background=BG, foreground=MUTED)
        style.configure("PanelMuted.TLabel", background=PANEL, foreground=MUTED)
        style.configure("Brand.TLabel", background=BG, foreground=ACCENT, font=("Segoe UI", 23, "bold"))
        style.configure("Title.TLabel", background=PANEL, foreground=TEXT, font=("Segoe UI", 12, "bold"))
        style.configure("TButton", background=INPUT, foreground=TEXT, borderwidth=0, padding=(12,8))
        style.map("TButton", background=[("active", "#3a404d"), ("disabled", "#24262c")], foreground=[("disabled", "#666b75")])
        style.configure("Accent.TButton", background=ACCENT, foreground="#181818", font=("Segoe UI",11,"bold"), padding=(16,12))
        style.map("Accent.TButton", background=[("active", "#ffe475"), ("disabled", "#615826")])
        style.configure("TEntry", fieldbackground=INPUT, foreground=TEXT, insertcolor=TEXT, bordercolor=INPUT, padding=6)
        style.configure("TCombobox", fieldbackground=INPUT, foreground=TEXT, background=INPUT, arrowcolor=TEXT, bordercolor=INPUT, padding=5)
        style.map("TCombobox", fieldbackground=[("readonly", INPUT)], foreground=[("readonly", TEXT)])
        style.configure("TCheckbutton", background=PANEL, foreground=TEXT, indicatorbackground=INPUT)
        style.map("TCheckbutton", background=[("active", PANEL)], foreground=[("disabled", MUTED)])
        style.configure("Horizontal.TScale", background=PANEL, troughcolor=INPUT)
        style.configure("Horizontal.TProgressbar", background=ACCENT, troughcolor=INPUT, borderwidth=0)
        self.root.option_add("*TCombobox*Listbox.background", INPUT)
        self.root.option_add("*TCombobox*Listbox.foreground", TEXT)
        self.root.option_add("*TCombobox*Listbox.selectBackground", "#555044")

    def section(self, parent, row, title):
        frame = ttk.Frame(parent, style="Panel.TFrame", padding=14)
        frame.grid(row=row, column=0, sticky="nsew", pady=(0,12))
        ttk.Label(frame, text=title, style="Title.TLabel").grid(row=0, column=0, columnspan=4, sticky="w", pady=(0,9))
        return frame

    def control(self, widget):
        self.controls.append((widget, str(widget.cget("state")) if "state" in widget.keys() else "normal"))
        return widget

    def build(self):
        root = self.root
        root.columnconfigure(0, weight=1)
        root.rowconfigure(1, weight=1)
        header = ttk.Frame(root, padding=(24,14,24,8))
        header.grid(row=0, column=0, sticky="ew")
        header.columnconfigure(0, weight=1)
        ttk.Label(header, text="FREE AUDIO POWER", style="Brand.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(header, text="PDF → AUDIO   /   Versión 0.1", style="Muted.TLabel").grid(row=1, column=0, sticky="w")
        ttk.Label(header, text="POR FIERRO DUQUE", style="Muted.TLabel").grid(row=0, column=1, sticky="e")
        body = ttk.Frame(root, padding=(24,4,24,0))
        body.grid(row=1, column=0, sticky="nsew")
        body.columnconfigure(0, weight=1)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)
        left = ttk.Frame(body)
        right = ttk.Frame(body)
        left.grid(row=0, column=0, sticky="nsew", padx=(0,6))
        right.grid(row=0, column=1, sticky="nsew", padx=(6,0))
        left.columnconfigure(0, weight=1)
        right.columnconfigure(0, weight=1)
        right.rowconfigure(1, weight=1)
        source = self.section(left, 0, "Documento")
        source.columnconfigure(0, weight=1)
        ttk.Label(source, textvariable=self.file_name, style="Panel.TLabel", wraplength=330).grid(row=1,column=0,sticky="w")
        ttk.Label(source, textvariable=self.details, style="PanelMuted.TLabel", wraplength=330).grid(row=2,column=0,sticky="w",pady=(4,9))
        self.control(ttk.Button(source, text="Seleccionar PDF", command=self.select_pdf)).grid(row=3,column=0,sticky="ew")
        settings = self.section(left, 1, "Voz y narración")
        settings.columnconfigure(0, weight=1)
        ttk.Label(settings, text="Motor de voz", style="PanelMuted.TLabel").grid(row=1,column=0,sticky="w")
        cmb = self.control(ttk.Combobox(settings,textvariable=self.engine,values=list(ENGINES),state="readonly"))
        cmb.grid(row=2,column=0,sticky="ew",pady=(2,8))
        cmb.bind("<<ComboboxSelected>>", self.change_engine)
        ttk.Label(settings, text="Narrador", style="PanelMuted.TLabel").grid(row=3,column=0,sticky="w")
        self.voice_box = self.control(ttk.Combobox(settings,textvariable=self.voice,values=list(EDGE),state="readonly"))
        self.voice_box.grid(row=4,column=0,sticky="ew",pady=(2,7))
        self.control(ttk.Button(settings,text="Actualizar voces en línea",command=self.refresh_voices)).grid(row=5,column=0,sticky="ew",pady=(0,7))
        self.mot = ttk.Label(settings,text="",style="PanelMuted.TLabel",wraplength=340)
        self.mot.grid(row=6,column=0,sticky="w",pady=(0,8))
        ttk.Label(settings,textvariable=self.speed_label,style="Panel.TLabel").grid(row=7,column=0,sticky="w")
        self.control(tk.Scale(settings, from_=-30,to=50,orient="horizontal",variable=self.speed, resolution=5,
                              showvalue=False,bg=PANEL,fg=TEXT,highlightthickness=0,troughcolor=INPUT,
                              activebackground=ACCENT,bd=0)).grid(row=8,column=0,sticky="ew")
        self.control(ttk.Button(settings,text="Escuchar muestra (reproductor del sistema)",command=self.preview)).grid(row=9,column=0,sticky="ew",pady=(4,0))
        output = self.section(right,0,"Exportación")
        output.columnconfigure(1,weight=1)
        for row, label, var, choices in [(1,"Formato",self.fmt,["MP3","WAV"]),(2,"Calidad MP3 (kbps)",self.bitrate,["64","96","128","192"]),
                                          (3,"Páginas por pista",self.track,["0","1","5","10","20","25","50"])]:
            ttk.Label(output,text=label,style="PanelMuted.TLabel").grid(row=row,column=0,sticky="w",padx=(0,8),pady=4)
            self.control(ttk.Combobox(output,textvariable=var,values=choices,state="readonly",width=10)).grid(row=row,column=1,sticky="ew",pady=4)
        ttk.Label(output,text="0 = un solo archivo.",style="PanelMuted.TLabel").grid(row=4,column=0,columnspan=2,sticky="w")
        ranges=ttk.Frame(output,style="Panel.TFrame")
        ranges.grid(row=5,column=0,columnspan=2,sticky="ew",pady=(10,3))
        for c,v,label in [(0,self.start,"Desde"),(2,self.end,"Hasta")]:
            ttk.Label(ranges,text=label,style="PanelMuted.TLabel").grid(row=0,column=c,padx=(0,6))
            self.control(ttk.Entry(ranges,textvariable=v,width=7)).grid(row=0,column=c+1,padx=(0,10))
        self.control(ttk.Checkbutton(output,text="Quitar encabezados/pies idénticos repetidos",variable=self.clean)).grid(row=6,column=0,columnspan=2,sticky="w",pady=(4,8))
        ttk.Label(output,text="Ruta de salida",style="PanelMuted.TLabel").grid(row=7,column=0,columnspan=2,sticky="w")
        self.control(ttk.Entry(output,textvariable=self.output)).grid(row=8,column=0,columnspan=2,sticky="ew",pady=(3,5))
        self.control(ttk.Button(output,text="Elegir carpeta",command=self.choose_output)).grid(row=9,column=0,columnspan=2,sticky="ew")
        ttk.Label(output,textvariable=self.estimate,style="PanelMuted.TLabel",wraplength=350).grid(row=10,column=0,columnspan=2,sticky="w",pady=(8,0))
        preview = self.section(right,1,"Texto extraído · primera página seleccionada")
        preview.columnconfigure(0,weight=1)
        preview.rowconfigure(1,weight=1)
        self.preview_text=tk.Text(preview,bg=INPUT,fg=TEXT,font=("Segoe UI",10),wrap="word",height=7,relief="flat",padx=9,pady=9,state="disabled")
        self.preview_text.grid(row=1,column=0,sticky="nsew")
        scrollbar=ttk.Scrollbar(preview,orient="vertical",command=self.preview_text.yview)
        scrollbar.grid(row=1,column=1,sticky="ns")
        self.preview_text.configure(yscrollcommand=scrollbar.set)
        footer=ttk.Frame(root,padding=(24,8,24,18))
        footer.grid(row=2,column=0,sticky="ew")
        footer.columnconfigure(0,weight=1)
        ttk.Label(footer,textvariable=self.status,style="Muted.TLabel",wraplength=700).grid(row=0,column=0,sticky="w")
        ttk.Label(footer,textvariable=self.percent,foreground=ACCENT).grid(row=0,column=1,sticky="e")
        self.bar=ttk.Progressbar(footer,mode="determinate",maximum=100)
        self.bar.grid(row=1,column=0,columnspan=2,sticky="ew",pady=(6,10))
        actions=ttk.Frame(footer)
        actions.grid(row=2,column=0,columnspan=2,sticky="ew")
        actions.columnconfigure(0,weight=1)
        self.go=self.control(ttk.Button(actions,text="GENERAR / REANUDAR AUDIO",style="Accent.TButton",command=self.generate))
        self.go.grid(row=0,column=0,sticky="ew",padx=(0,6))
        self.pause=ttk.Button(actions,text="Detener y guardar",command=self.pause_job,state="disabled")
        self.pause.grid(row=0,column=1,padx=4)
        self.open_btn=ttk.Button(actions,text="Abrir salida",command=self.open_output)
        self.open_btn.grid(row=0,column=2,padx=(4,0))
        self.change_engine(keep=True)
        self.update_estimate()

    def read_prefs(self):
        try:
            p=json.loads(PREFS.read_text(encoding="utf-8"))
            for key in ("engine","voice","speed","track","fmt","bitrate","clean","output"):
                if key in p: getattr(self,key).set(p[key])
            if self.engine.get() not in ENGINES: self.engine.set(next(iter(ENGINES)))
        except (OSError, ValueError, tk.TclError):
            pass

    def save_prefs(self):
        try:
            PREFS.parent.mkdir(parents=True,exist_ok=True)
            write_json(PREFS,{k:getattr(self,k).get() for k in ("engine","voice","speed","track","fmt","bitrate","clean","output")})
        except OSError:
            pass

    def change_engine(self, _evt=None, keep=False):
        local=ENGINES[self.engine.get()]=="kokoro"
        choices=KOKORO if local else self.edge_voices
        self.voice_box.configure(values=list(choices))
        if not keep or self.voice.get() not in choices: self.voice.set(next(iter(choices)))
        self.mot.config(text="Procesamiento en tu PC. Descarga inicial del modelo necesaria." if local else
                        "El servicio de Microsoft recibe el texto para generar voz; requiere Internet.")
        self.update_estimate()

    def choose_output(self):
        p=filedialog.askdirectory(title="Carpeta para audiolibros")
        if p: self.output.set(p)

    def select_pdf(self):
        p=filedialog.askopenfilename(title="Seleccionar PDF",filetypes=[("Documentos PDF","*.pdf")])
        if not p: return
        path=Path(p)
        self.begin("Analizando PDF…")
        def work():
            n,pages=inspect_pdf(path)
            self.events.put(("imported",path,n,pages))
        self.run(work)

    def set_preview(self,s):
        self.preview_text.configure(state="normal")
        self.preview_text.delete("1.0","end")
        self.preview_text.insert("1.0",s[:5000])
        self.preview_text.configure(state="disabled")

    def update_estimate(self,*_):
        if not hasattr(self,"preview_text"): return
        self.speed_label.set(f"{self.speed.get():+d}% · {'Normal' if self.speed.get()==0 else 'Velocidad'}")
        try:
            a,b=int(self.start.get()),int(self.end.get())
            if not 1<=a<=b<=len(self.pages): raise ValueError
            p=self.pages[a-1:b]
            # Precalcular palabras sin hacer inferencia.
            words=sum(len(normalize(x.text).split()) for x in p)
            blanks=sum(not normalize(x.text) for x in p)
            mins=round(words/(150*(1+self.speed.get()/100)))
            self.estimate.set(f"~{words:,} palabras · ~{mins//60} h {mins%60:02d} min de escucha"+(f" · {blanks} pág. sin texto" if blanks else ""))
            self.set_preview(p[0].text or "(Página sin texto extraíble; OCR no incluido.)")
        except (ValueError,tk.TclError):
            self.estimate.set("Selecciona un rango válido.")
            self.set_preview("")

    def options(self):
        e=ENGINES[self.engine.get()]
        voices=KOKORO if e=="kokoro" else self.edge_voices
        return Options(int(self.start.get()),int(self.end.get()),engine=e,voice=voices[self.voice.get()],
                       speed=self.speed.get(),format=self.fmt.get().lower(),bitrate=int(self.bitrate.get()),
                       pages_per_track=int(self.track.get()),clean_headers=self.clean.get())

    def online_ok(self,opt):
        return opt.engine!="edge" or messagebox.askyesno("Privacidad · Edge TTS",
            "El texto seleccionado se enviará al servicio externo de síntesis de voz de Microsoft.\n"
            "No utilices esta opción para documentos confidenciales.\n\n¿Continuar?")

    def generate(self):
        if not self.pdf: return messagebox.showwarning("Documento","Selecciona un PDF primero.")
        try:
            opt=self.options()
            frags=make_fragments(self.pages,opt)
            if not self.output.get().strip(): raise ValueError("Selecciona una carpeta de salida.")
            dest=Path(self.output.get()).expanduser()
            if not self.online_ok(opt): return
            empty=[str(p.number) for p in self.pages[opt.start-1:opt.end] if not normalize(p.text)]
            if empty and not messagebox.askyesno("Páginas sin texto",
                f"Se omitirán {len(empty)} páginas sin texto (OCR pendiente). Ejemplos: {', '.join(empty[:20])}. ¿Continuar?"): return
        except (ValueError,KeyError) as e:
            return messagebox.showerror("Configuración",str(e))
        self.save_prefs()
        pdf,pages=self.pdf,self.pages.copy()
        self.begin(f"Preparando {len(frags)} fragmentos…",pausable=True)
        self.bar["value"]=0
        self.percent.set("0%")
        def work():
            result=convert(pdf,dest,opt,pages,self.stop,lambda d,t,m:self.events.put(("progress",d,t,m)))
            self.events.put(("completed",result))
        self.run(work)

    def preview(self):
        try:
            opt=self.options()
            if not self.online_ok(opt): return
        except (ValueError,KeyError):
            return messagebox.showerror("Configuración","Revisa las opciones.")
        # Solo si el usuario lo desea y conoce el destino externo.
        sample="Hola. Estás escuchando una muestra de Free Audio Power. La inteligencia artificial puede transformar documentos en audio para facilitar el estudio."
        self.begin("Generando muestra de voz…")
        def work():
            p=Path(tempfile.mkdtemp(prefix="FreeAudioPower_"))/"muestra.mp3"
            get_engine(opt.engine).synthesize(sample,p,opt)
            self.events.put(("sample",p))
        self.run(work)

    def refresh_voices(self):
        if ENGINES[self.engine.get()]!="edge":
            return messagebox.showinfo("Voces","El modelo Kokoro incluye sus tres voces en español.")
        self.begin("Consultando catálogo de voces…")
        def work():
            import edge_tts
            voices=asyncio.run(asyncio.wait_for(edge_tts.list_voices(),timeout=30))
            result={f"{v['ShortName']} · {v['Gender']}":v['ShortName'] for v in voices if v.get("Locale","").startswith("es-")}
            if not result: raise RuntimeError("No se recuperaron voces en español.")
            self.events.put(("voices",result))
        self.run(work)

    def begin(self,status,pausable=False):
        self.busy=True
        self.stop.clear()
        self.status.set(status)
        for widget,_ in self.controls: widget.configure(state="disabled")
        self.pause.configure(state="normal" if pausable else "disabled")

    def finish(self):
        self.busy=False
        for widget,state in self.controls: widget.configure(state=state)
        self.pause.configure(state="disabled")
        if self.destroying:
            self.save_prefs()
            self.root.destroy()

    def run(self, fn):
        def wrapper():
            try: fn()
            except Stopped as e: self.events.put(("paused",Path(str(e))))
            except Exception as e: self.events.put(("error",str(e) or type(e).__name__))
        threading.Thread(target=wrapper,daemon=True).start()

    def pause_job(self):
        self.stop.set()
        self.pause.configure(state="disabled")
        self.status.set("Deteniendo después del fragmento en curso…")

    def poll(self):
        try:
            while True:
                ev=self.events.get_nowait()
                kind=ev[0]
                if kind=="progress":
                    _,d,t,msg=ev
                    pct=int(d*100/max(t,1))
                    self.bar["value"]=pct
                    self.percent.set(f"{pct}%")
                    self.status.set(msg)
                    continue
                if kind=="imported":
                    _,self.pdf,n,self.pages=ev
                    self.file_name.set(self.pdf.name)
                    blanks=sum(not normalize(p.text) for p in self.pages)
                    self.details.set(f"{n} páginas · {blanks} sin texto extraíble")
                    self.start.set("1")
                    self.end.set(str(n))
                    self.last_project=None
                    self.bar["value"]=0
                    self.percent.set("0%")
                    self.update_estimate()
                    self.status.set("Documento analizado. Configura la narración.")
                elif kind=="completed":
                    self.last_project=ev[1]
                    self.status.set("Conversión finalizada. Abre la salida para escuchar.")
                    self.bar["value"]=100
                    self.percent.set("100%")
                    if not self.destroying: messagebox.showinfo("Audiolibro listo",str(ev[1]/"Audio"))
                elif kind=="paused":
                    self.last_project=ev[1]
                    self.status.set("Progreso guardado. Usa Generar / Reanudar con las mismas opciones.")
                elif kind=="sample":
                    self.status.set("Muestra generada.")
                    try: open_file(ev[1])
                    except Exception as ex: messagebox.showinfo("Muestra",f"Abre manualmente: {ev[1]}\n{ex}")
                elif kind=="voices":
                    self.edge_voices.update(ev[1])
                    self.change_engine(keep=True)
                    self.status.set(f"Catálogo actualizado: {len(ev[1])} voces en español.")
                elif kind=="error":
                    self.status.set("Proceso interrumpido. Los fragmentos guardados se conservan.")
                    if not self.destroying: messagebox.showerror("No se pudo completar",ev[1])
                self.finish()
                if self.destroying: return
        except queue.Empty:
            pass
        self.root.after(100,self.poll)

    def open_output(self):
        try:
            p=self.last_project/"Audio" if self.last_project else Path(self.output.get()).expanduser()
            p.mkdir(parents=True,exist_ok=True)
            open_file(p)
        except Exception as e: messagebox.showerror("Carpeta",str(e))

    def close(self):
        if self.busy:
            if messagebox.askyesno("Cerrar","¿Detener al finalizar la operación actual y cerrar?"):
                self.destroying=True
                self.pause_job()
        else:
            self.save_prefs()
            self.root.destroy()

if __name__=="__main__":
    root=tk.Tk()
    App(root)
    root.mainloop()
