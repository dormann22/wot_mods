"""Local speech recognition (faster-whisper). Nothing leaves the machine."""
import os
import sysconfig

import elemzo  # read_wav: 16 kHz mono float samples

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(HERE, 'tools', 'models', 'large-v3')


def _add_cuda_dlls():
    nvidia = os.path.join(sysconfig.get_paths()['purelib'], 'nvidia')
    for lib in ('cublas', 'cudnn'):
        folder = os.path.join(nvidia, lib, 'bin')
        if os.path.isdir(folder):
            os.add_dll_directory(folder)
            os.environ['PATH'] = folder + os.pathsep + os.environ['PATH']


class Recognizer:
    def __init__(self):
        self.model = None
        self.device = ''

    def _load(self, device, compute):
        from faster_whisper import WhisperModel
        self.model = WhisperModel(MODEL, device=device, compute_type=compute, local_files_only=True)
        self.device = device

    def _run(self, path, language):
        # pass samples, not the path: the installed PyAV cannot be used by faster-whisper's decoder
        segments, info = self.model.transcribe(elemzo.read_wav(path), language=language, beam_size=5,
                                               condition_on_previous_text=False)
        return ' '.join(s.text.strip() for s in segments).strip(), info.language

    def transcribe(self, path, language=None):
        """-> (text, language code). Uses the graphics card, else the processor."""
        if self.model is None:
            _add_cuda_dlls()
            try:
                self._load('cuda', 'int8_float16')
            except Exception:
                self._load('cpu', 'int8')
        try:
            return self._run(path, language)
        except Exception:
            if self.device == 'cpu':
                raise
            self._load('cpu', 'int8')  # graphics card busy or libraries missing
            return self._run(path, language)
