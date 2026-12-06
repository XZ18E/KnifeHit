"""Аудио: звуки и музыка с раздельным отключением. Никогда не роняет игру:
нет аудиоустройства или файла — просто тишина."""
import logging
import random
import pygame
import config as C

log = logging.getLogger("knifehit.audio")

SFX_NAMES = ["throw", "hit1", "hit2", "hit3", "clash", "apple", "click", "win", "lose",
             "phase", "boss_intro", "boss_defeat", "unlock", "whoosh"]


class AudioManager:
    def __init__(self, save):
        self.save = save
        self.available = False
        self.sounds = {}
        self.music_loaded = False
        try:
            pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
            pygame.mixer.set_num_channels(16)
            self.available = True
        except (pygame.error, NotImplementedError) as e:
            log.warning("Аудио недоступно: %s", e)
            return
        self._ensure_files()
        for name in SFX_NAMES:
            path = C.SOUND_DIR / f"{name}.wav"
            try:
                self.sounds[name] = pygame.mixer.Sound(str(path))
            except (pygame.error, FileNotFoundError, OSError) as e:
                log.warning("Нет звука %s: %s", name, e)
        self.apply_settings()
        self._load_music()

    def _ensure_files(self):
        """Если звуков нет (например, удалили папку) — синтезируем заново."""
        missing = [n for n in SFX_NAMES if not (C.SOUND_DIR / f"{n}.wav").exists()] \
            or not (C.SOUND_DIR / "music.wav").exists()
        if missing:
            try:
                from systems import sound_synth
                sound_synth.generate_all(C.SOUND_DIR)
            except Exception as e:                       # noqa: BLE001
                log.warning("Не удалось синтезировать звуки: %s", e)

    def _load_music(self):
        try:
            pygame.mixer.music.load(str(C.SOUND_DIR / "music.wav"))
            self.music_loaded = True
        except (pygame.error, FileNotFoundError, OSError) as e:
            log.warning("Нет музыки: %s", e)

    # ------------------------------------------------------------
    @property
    def s(self):
        return self.save.data["settings"]

    def apply_settings(self):
        if not self.available:
            return
        try:
            pygame.mixer.music.set_volume(self.s["music_volume"] if self.s["music"] else 0.0)
        except pygame.error:
            pass
        for snd in self.sounds.values():
            snd.set_volume(self.s["sfx_volume"])

    def play(self, name, volume=1.0):
        if not self.available or not self.s["sfx"]:
            return
        if name == "hit":
            name = random.choice(("hit1", "hit2", "hit3"))
        snd = self.sounds.get(name)
        if snd:
            snd.set_volume(self.s["sfx_volume"] * volume)
            snd.play()

    def play_music(self):
        if not self.available or not self.music_loaded:
            return
        try:
            if not pygame.mixer.music.get_busy():
                pygame.mixer.music.play(-1)
            self.apply_settings()
        except pygame.error:
            pass

    def set_music_enabled(self, on):
        self.s["music"] = bool(on)
        self.save.mark()
        self.apply_settings()
        if on:
            self.play_music()

    def set_sfx_enabled(self, on):
        self.s["sfx"] = bool(on)
        self.save.mark()

    def set_music_volume(self, v):
        self.s["music_volume"] = max(0.0, min(1.0, v))
        self.save.mark()
        self.apply_settings()

    def set_sfx_volume(self, v):
        self.s["sfx_volume"] = max(0.0, min(1.0, v))
        self.save.mark()
        self.apply_settings()

    def pause_music(self, paused):
        if self.available:
            try:
                (pygame.mixer.music.pause if paused else pygame.mixer.music.unpause)()
            except pygame.error:
                pass
