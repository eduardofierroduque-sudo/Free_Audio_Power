"""Pruebas reproducibles. No realizan solicitudes TTS ni necesitan Kokoro."""
from pathlib import Path
import shutil
import tempfile
import unittest
from threading import Event
from core import Options, Stopped, ffmpeg, convert, inspect_pdf, make_fragments, normalize, split_text

class FakeEngine:
    """Emite una señal de audio de prueba, nunca voz real."""
    def __init__(self, template, stopper=None, limit=0):
        self.template=template
        self.stopper=stopper
        self.limit=limit
        self.calls=0
    def synthesize(self,text,dest,opt):
        self.calls+=1
        shutil.copyfile(self.template,dest)
        if self.stopper and self.calls==self.limit:
            self.stopper.set()

class CoreTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pdf=Path(__file__).with_name("Prueba_100_paginas.pdf")
        cls.n,cls.pages=inspect_pdf(cls.pdf)

    def test_100_pages_and_text(self):
        self.assertEqual(self.n,100)
        self.assertTrue(all(normalize(p.text) for p in self.pages))
        opt=Options(1,100,pages_per_track=10)
        f=make_fragments(self.pages,opt)
        self.assertEqual({x.page for x in f},set(range(1,101)))
        self.assertEqual({x.track for x in f},set(range(1,11)))
        for page in self.pages:
            self.assertEqual(" ".join(x.text for x in f if x.page==page.number),normalize(page.text))
        print(f"100 páginas, {sum(len(p.text.split()) for p in self.pages)} palabras, {len(f)} fragmentos.")

    def test_split_limits_and_text(self):
        t="Texto de prueba. " * 120
        f=split_text(t,350)
        self.assertTrue(all(len(x)<=350 for x in f))
        self.assertEqual(" ".join(f),normalize(t))

    def test_resume_full_pdf(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            template=root/"mock.mp3"
            ffmpeg(["-f","lavfi","-i","sine=frequency=440:duration=0.12","-ac","1","-ar","24000","-b:a","96k",str(template)])
            opt=Options(1,100,pages_per_track=10)
            total=len(make_fragments(self.pages,opt))
            stop=Event()
            fake=FakeEngine(template,stop,3)
            with self.assertRaises(Stopped):
                convert(self.pdf,root,opt,self.pages,stop,lambda *a:None,lambda _:fake)
            self.assertEqual(fake.calls,3)
            resumed=FakeEngine(template)
            result=convert(self.pdf,root,opt,self.pages,Event(),lambda *a:None,lambda _:resumed)
            self.assertEqual(resumed.calls,total-3)
            self.assertEqual(len(list((result/"Audio").glob("*.mp3"))),10)
            for output in (result/"Audio").glob("*.mp3"):
                ffmpeg(["-i",str(output),"-f","null","-"])
            cached=FakeEngine(template)
            convert(self.pdf,root,opt,self.pages,Event(),lambda *a:None,lambda _:cached)
            self.assertEqual(cached.calls,0)
            print(f"Recuperación 3/{total}, {resumed.calls} regenerados, 10 pistas MP3 decodificables, segunda ejecución: cero síntesis.")
            wav_opt=Options(1,2,format="wav",pages_per_track=0)
            wavproj=convert(self.pdf,root,wav_opt,self.pages,Event(),lambda *a:None,lambda _:FakeEngine(template))
            waves=list((wavproj/"Audio").glob("*.wav"))
            self.assertEqual(len(waves),1)
            ffmpeg(["-i",str(waves[0]),"-f","null","-"])
            print("Exportación WAV validada.")

if __name__=="__main__":
    unittest.main(verbosity=2)
