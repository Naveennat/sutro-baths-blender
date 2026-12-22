"""Original 48 kHz mix for The Lost Sutro Baths. Run with 'mux' to join picture."""
from pathlib import Path
import subprocess
import sys

import imageio_ffmpeg
import numpy as np
from scipy import signal
from scipy.io import wavfile


root = Path(__file__).resolve().parents[1] / 'assets'
wav = root / 'Sutro1896-Hall.wav'
movie = root / 'Sutro1896-Cinema.mp4'
rate = 48000
size = 10 * rate
clock = np.arange(size) / rate
rng = np.random.default_rng(189603)
rand = rng.uniform
tau = 2 * np.pi


def band(x, lo, hi):
    return signal.sosfilt(signal.butter(3, (lo, hi), btype='bandpass',
                                        fs=rate, output='sos'), x)


def unit(x):
    return x / max(1e-10, np.mean(x*x)**.5)


def noise(n, low, high):
    return unit(band(rng.normal(size=n), low, high))


def ramp(t):
    return .5 - .5*np.cos(np.pi*np.clip(t, 0, 1))


def phase(freq):
    return tau * np.cumsum(freq) / rate


def stereo():
    return np.zeros((size, 2))


def place(bus, start, x, pan):
    i = round(start * rate)
    a, b = max(0, i), min(size, i + len(x))
    if b > a:
        bus[a:b] += x[a-i:b-i, None] * np.sqrt([1-pan, 1+pan])


def room(bus, decay, wet):
    # Early reflections from glass and tile; a darker, diffuse tail.
    out = stereo()
    n = int(rate*decay)
    t = np.arange(n)/rate
    for c in range(2):
        ir = noise(n, 125, 4200) * np.exp(-6.9*t/decay) * ramp((t-.023)/.07)
        ir /= np.linalg.norm(ir)
        for d, g in ((.028,.28),(.054,-.25),(.091,.18),(.113,.13),(.164,-.09)):
            ir[round((d+rand(-.005,.005))*rate)] += g
        x = bus[:,c]*.69 + bus[:,1-c]*.31
        out[:,c] = signal.fftconvolve(x, ir)[:size]
    return (1-wet)*bus + wet*out


def strings():
    # A small divided string section: D major, B minor, G6, A7, D6.
    music = stereo()
    def bow(start, stop, midi, gain, pan, count):
        t = np.arange(int((stop-start+.62)*rate))/rate
        hz = 440 * 2**((midi-69)/12)
        for _ in range(count):
            tone = hz * 2**(rand(-6,6)/1200)
            vibrato = np.sin(tau*rand(4.5,5.7)*t + rand(0,tau))
            p = phase(tone*(1 + .0029*vibrato*ramp(t/.42)
                            + .0009*np.sin(tau*rand(.5,1.2)*t)))
            x = np.zeros_like(t)
            for h in range(1, 15):
                resonance = 1+.66*np.exp(-((h*hz-490)/160)**2)
                x += np.sin(h*p + rand(0,tau))*resonance*np.exp(-h*hz/3400)/h**1.47
            x += .021*noise(len(t), 750, 5400)
            env = ramp(t/rand(.16,.42)) * ramp((stop-start+.62-t)/.7)
            env *= .91 + .09*np.sin(tau*rand(.33,.85)*t+rand(0,tau))
            place(music, start+rand(-.025,.025), x*env*gain/np.sqrt(count),
                  pan+rand(-.18,.18))
    for a, b, notes in [
            (-.5, 2.34, (38, 57, 62, 66)), (2.34, 4.65, (35, 54, 62, 69)),
            (4.65, 6.22, (43, 55, 59, 64)), (6.22, 7.76, (45, 55, 61, 64)),
            (7.76, 9.6, (38, 57, 64, 66))]:
        for j, note in enumerate(notes):
            bow(a, b, note, (1.2,.69,.61,.47)[j], (.25,-.22,.48,-.42)[j], 3)
    for a, b, note in [(.35,1.56,69),(1.56,2.29,73),(2.29,3.98,74),
                       (3.98,4.6,73),(4.6,5.52,71),(5.52,6.15,69),
                       (6.15,7.69,64),(7.69,9.44,66)]:
        bow(a, b, note, .78, -.18, 3)
    return unit(room(music, 2.5, .38))


def gallery():
    voices = stereo()
    # Short vowel formants with independent syllable timing, no recorded speech.
    for _ in range(32):
        pitch, pan = rand(104,237), rand(-.9,.9)
        at = rand(-.6,1.)
        while at < 10:
            for _ in range(rng.integers(3,9)):
                dur = rand(.12,.32)
                t = np.arange(round(dur*rate))/rate
                f = pitch*rand(.89,1.12)*(1+rand(-.18,.18)*t/dur)
                p = phase(f)
                source = signal.sawtooth(p,.23)
                v = np.zeros_like(t)
                for ctr, amp in zip(rng.choice([(560,950),(340,2000),(720,1300),
                                                (400,830),(540,1680)]), (1,.46)):
                    v += amp*band(source, ctr*.78, ctr*1.19)
                v += .014*noise(len(t),1600,3650)
                v *= np.sin(np.pi*t/dur)**1.35
                place(voices, at, v*rand(.3,1), pan)
                at += dur + rand(-.04,.035)
            at += rand(.29,1.8)
    for c in range(2):
        voices[:,c] = band(voices[:,c],135,2250)
    return unit(room(voices, 3.1, .81))


def water():
    splash = stereo()
    for i, at in enumerate([.55,1.7,2.34,3.49,4.2,4.83,5.49,6.31,6.94,7.6,8.5,9.31]):
        pan = rand(-.77,.77)
        t = np.arange(rate)/rate
        g = rand(.32,.73) if i != 7 else 1
        for lo, hi, fall, delay, amp in [(100,540,14,0,.72),(460,2600,8,.018,.91),
                                          (2400,8400,6,.052,.44)]:
            x = noise(len(t),lo,hi)*np.exp(-fall*t)*ramp(t/.048)
            place(splash,at+delay,x*amp*g,pan)
        for _ in range(65):
            t = np.arange(5500)/rate
            freq = rand(450,3800)
            x = np.sin(phase(freq*(1+rand(3,13)*t))) * np.exp(-rand(37,110)*t)
            place(splash,at+rand(.05,.57),g*x*ramp(t/.002)*rand(.035,.23),
                  pan+rand(-.17,.17))
    near = .38 + .9*np.exp(-((clock-6.46)/1.8)**2)
    return unit(room(splash, 2.85, .54))*near[:,None]


def coast():
    waves, gulls = stereo(), stereo()
    for c in range(2):
        envelope = .32 + .56*(.5+.5*np.cos(tau*(clock-.9-.24*c)/5.7))**2
        waves[:,c] = noise(size,59,350)*envelope + .24*noise(size,340,1900)*envelope**2
        waves[:,c] += .098*noise(size,600,4100)
    for at, length, f, pan in [(1.14,.68,1130,-.68),(1.97,.38,960,-.59),
                               (8.31,.79,1040,-.37)]:
        t = np.arange(round(length*rate))/rate
        u = t/length
        pitch = np.interp(u,[0,.14,.23,.64,1],[.56,.87,1,.9,.56])
        p = phase(f*(pitch+.014*np.sin(2*np.pi*28*t)+.003*rng.normal(size=len(t))))
        x = (np.sin(p)+.34*np.sin(2*p)+.13*np.sin(3*p))*ramp(u/.18)*ramp((1-u)/.62)
        place(gulls,at,x,pan)
    return unit(waves), unit(room(gulls,2.5,.58))


def score():
    waves, gulls = coast()
    mix = .048*strings() + .024*gallery() + .021*water() + .016*waves + .004*gulls
    mix *= (ramp(clock/.27)*ramp((10-clock)/.75))[:,None]
    mix = .86*np.tanh(mix*1.78)
    assert np.isfinite(mix).all() and mix.shape == (480000,2)
    print('48 kHz mix: peak / rms dBFS',20*np.log10([abs(mix).max(),np.mean(mix**2)**.5]))
    wavfile.write(wav,rate,np.rint(32767*mix).astype('<i2'))


if __name__ == '__main__':
    if 'mux' in sys.argv:
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-nostdin','-hide_banner','-y',
                        '-i',str(root/'Sutro-picture.mp4'),'-i',str(wav),
                        '-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac',
                        '-b:a','256k','-t','10','-movflags','+faststart',
                        '-metadata','title=The Lost Sutro Baths | San Francisco, 1896',
                        '-metadata','comment=Interpretive reconstruction | UHD raster edition',
                        str(movie)],check=True)
    else:
        score()
