"""
Procedural chiptune SFX engine: NES-style sound generation via numpy.
No audio files required - all sounds synthesized in real-time.
"""
from __future__ import annotations
import pygame


class ChiptuneEngine:
    """Generates NES-style SFX using square, triangle, and noise waves"""
    
    RATE = 44100
    BIT_DEPTH = -16
    CHANNELS = 2

    def __init__(self):
        self._sounds: dict[str, pygame.mixer.Sound | None] = {}
        self._enabled = False
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            self._build_all()
            self._enabled = True
        except Exception as e:
            print(f"[SFX] Synthesis failed ({e}); audio disabled.")

    def play(self, name: str, vol: float = 1.0) -> None:
        """Play a sound effect by name"""
        if self._enabled and name in self._sounds:
            sound = self._sounds[name]
            if sound:
                sound.set_volume(max(0.0, min(1.0, vol)))
                sound.play()

    def _make(self, wave, amp: float = 0.4) -> pygame.mixer.Sound:
        """Convert numpy array to pygame Sound"""
        import numpy as np
        _, bit_depth, channels = pygame.mixer.get_init()
        
        # Normalize and clip
        data = np.clip(wave * amp, -1.0, 1.0)
        
        # Convert to PCM
        if bit_depth == -16:
            pcm = (data * 32767).astype(np.int16)
        else:
            pcm = ((data + 1.0) * 127).astype(np.uint8)
        
        # Interleave channels
        arr = np.ascontiguousarray(
            np.stack([pcm, pcm], axis=1) if channels == 2 else pcm
        )
        return pygame.sndarray.make_sound(arr)

    def _build_all(self) -> None:
        """Synthesize all game SFX"""
        import numpy as np
        
        R = self.RATE
        
        # ─── Waveform Generators ───
        
        def _t(duration):
            """Time array"""
            return np.linspace(0, duration, int(R * duration), endpoint=False)
        
        def _sq(t, freq, duty=0.5):
            """Square wave"""
            return np.where((t * freq) % 1.0 < duty, 1.0, -1.0).astype(np.float32)
        
        def _tri(t, freq):
            """Triangle wave"""
            ph = (t * freq) % 1.0
            return (2 * np.abs(2 * ph - 1) - 1).astype(np.float32)
        
        def _nz(t):
            """Noise (seeded)"""
            return np.random.default_rng(42).uniform(-1.0, 1.0, len(t)).astype(np.float32)
        
        # ─── ADSR Envelope ───
        
        def _env(t, attack=0.005, decay=0.0, sustain=1.0, release=0.05):
            """ADSR envelope"""
            n = len(t)
            e = np.ones(n, np.float32)
            ai = int(attack * R)
            di = int(decay * R)
            ri = int(release * R)
            
            if ai:
                e[:ai] = np.linspace(0, 1, ai)
            if di and ai + di < n:
                e[ai:ai + di] = np.linspace(1, sustain, di)
            
            e[ai + di:max(ai + di, n - ri)] = sustain
            
            if ri:
                e[max(0, n - ri):] = np.linspace(sustain, 0, min(ri, n))
            
            return e
        
        # ─── Sound Builders ───
        
        def sq(freq, duration, duty=0.5, attack=0.003, release=0.04, amp=0.35):
            """Square wave sound"""
            t = _t(duration)
            return self._make(_sq(t, freq, duty) * _env(t, attack, 0, 1, release), amp)
        
        def seq(notes, duration, wave="sq", duty=0.5, amp=0.35):
            """Sequence of notes"""
            out = np.zeros(int(R * duration), np.float32)
            pos = 0
            
            for freq, frac in notes:
                n = int(frac * duration * R)
                t = np.linspace(0, frac * duration, n, endpoint=False)
                w = _sq(t, freq, duty) if wave == "sq" else _tri(t, freq)
                e = _env(t, 0.003, 0, 1.0, 0.04)
                chunk = len(out) - pos
                out[pos:pos + min(n, chunk)] = w[:min(n, chunk)] * e[:min(n, chunk)]
                pos += n
            
            return self._make(out, amp)
        
        # ─── Note Frequencies ───
        
        C4, G4 = 261.6, 392.0
        C5, E5, G5, A5, B5 = 523.3, 659.3, 784.0, 880.0, 987.8
        C6, E6 = 1046.5, 1318.5
        Fs5 = 740.0
        
        # ─── Sound Library ───
        
        S = {}
        
        # UI Sounds
        S["cursor"] = sq(G5, 0.06, 0.25, amp=0.22)
        S["menu_move"] = sq(E5, 0.06, 0.25, amp=0.20)
        S["select"] = seq([(C5, 0.4), (E5, 0.6)], 0.12, amp=0.35)
        S["cancel"] = seq([(E5, 0.4), (C5, 0.6)], 0.14, amp=0.30)
        S["confirm"] = seq([(C5, 0.35), (G5, 0.65)], 0.13, wave="tri", amp=0.32)
        S["menu_confirm"] = seq([(G4, 0.4), (C5, 0.6)], 0.16, amp=0.38)
        
        # Combat Sounds
        S["attack"] = seq([(A5, 0.3), (Fs5, 0.4), (E5, 0.3)], 0.14, duty=0.3, amp=0.38)
        S["end_turn"] = seq([(C4, 0.5), (G4, 0.5)], 0.18, amp=0.28)
        
        t = _t(0.12)
        S["hit"] = self._make((_nz(t) * 0.7 + _sq(t, 120) * 0.3) * _env(t, 0.001, 0.04, 0.3, 0.06), 0.40)
        
        S["miss"] = seq([(B5, 0.4), (G5, 0.35), (E5, 0.25)], 0.18, wave="tri", amp=0.25)
        
        t = _t(0.22)
        S["crit"] = self._make(
            (_sq(t, C5) * 0.4 + _sq(t, E5) * 0.3 + _sq(t, G5) * 0.3) * _env(t, 0.002, 0.06, 0.6, 0.08),
            0.42
        )
        
        S["defeat"] = seq([(G5, 0.25), (E5, 0.25), (C5, 0.25), (G4, 0.25)], 0.40, wave="tri", amp=0.36)
        S["level_up"] = seq([(C5, 0.18), (E5, 0.18), (G5, 0.18), (C6, 0.18), (E6, 0.28)], 0.52, amp=0.42)
        
        # Victory
        t = _t(0.90)
        S["chapter_win"] = self._make(
            (_sq(t, C5) * 0.35 + _tri(t, E5) * 0.30 + _sq(t, G5) * 0.25 + _tri(t, C6) * 0.10) * 
            _env(t, 0.01, 0.1, 0.8, 0.25),
            0.44
        )
        
        self._sounds = S


SFX: ChiptuneEngine | None = None  # Set by TacticsGame.__init__
