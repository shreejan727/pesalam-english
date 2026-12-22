"""Original soft keys, bass, percussion and scene cues. No sample downloads."""
from array import array
from functools import lru_cache
import math
import random
import wave

RATE = 24000


@lru_cache(maxsize=128)
def sample(kind, hz):
    rng = random.Random(29)
    duration = {"keys": .88, "bass": .48, "kick": .19, "hat": .066, "clap": .13,
                "pop": .12, "bell": .52, "sweep": .22}[kind]
    out = array("f")
    last = 0
    for i in range(int(RATE * duration)):
        t = i / RATE
        u = t / duration
        a = math.tau * hz * t
        if kind == "keys":
            v = math.sin(a + .6 * math.sin(2*a)*math.exp(-14*t)) + .22*math.sin(2.003*a)
        elif kind == "bass":
            v = math.sin(a) + .35*math.sin(2*a)
        elif kind == "kick":
            v = math.sin(a + 12*(1-math.exp(-36*t)))
        elif kind == "bell":
            v = math.sin(a) + .3*math.sin(2.01*a)
        elif kind == "pop":
            v = math.sin(a * (1-.27*u))
        elif kind == "sweep":
            v = math.sin(a*(1+u)) * math.sin(math.pi*u)**2 * 3
        else:
            noise = rng.uniform(-1,1)
            v = noise-last if kind=="hat" else noise*.8 + .3*math.sin(a)
            last = noise
        out.append(v * min(1, t*300, (1-u)*15) * math.exp(-3.4*u))
    return out


def score(seconds, timeline, mode, path="pad.wav"):
    mix = array("f", [0]) * int(seconds*RATE)

    def add(at, kind, hz, gain):
        start = max(0, round(at*RATE))
        for i, value in enumerate(sample(kind,hz), start):
            if i >= len(mix):
                break
            mix[i] += value*gain

    beat = 60 / (94, 102, 108)[mode]
    chords = [(48,64,67,71), (45,60,64,67), (41,57,60,64), (43,59,62,69)]
    for n in range(math.ceil(seconds/beat)):
        notes = chords[(n//4+mode)%4]
        root, *keys = [440*2**((p-69)/12) for p in notes]
        at = beat*n
        if n%2 == 0:
            add(at, "kick", 65, .125)
            add(at, "bass", root, .11)
            for j,f in enumerate(keys):
                add(at+.025*j, "keys", f, .055)
        else:
            add(at, "clap", 185, .067)
            add(at+.54*beat, "keys", keys[(n//2)%3], .057)
        add(at+.54*beat, "hat", 0, .032)
    for seg in timeline:
        t = seg["start"]
        kind = seg["kind"]
        if kind=="line":
            if seg.get("close"):
                add(t, "clap", 155, .065)
        elif kind=="question":
            for i in range(3):
                add(t+i,"clap",170+i*10,.09)
        elif kind in ("answer","phrase"):
            add(t-.19,"sweep",119,.105)
            add(t,"kick",78,.20)
            add(t+.14,"keys",392,.08)
        elif kind=="hook":
            add(t,"kick",94,.15)
    with wave.open(path,"wb") as f:
        f.setparams((1,2,RATE,0,"NONE","not compressed"))
        pcm = array("h",(int(32767*max(-1,min(1,v))*min(1,(len(mix)-i)/(.55*RATE)))
                         for i,v in enumerate(mix)))
        f.writeframes(pcm.tobytes())
    return path
