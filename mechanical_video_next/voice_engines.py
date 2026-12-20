"""Sentence synthesis, explicit capability negotiation and a sealed speech cache."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
from queue import Empty, Queue
import subprocess
from tempfile import TemporaryDirectory
from threading import Thread
import uuid
import wave

from scripts import narration
from scripts.common import ROOT, digest, filehash, writejson
from . import joint_timeline as joint
from .voice_direction import EMOTIONS, finite, require_engine
from .workflow import lock

ENGINE = 'cosyvoice3'
PROFILE = ROOT / 'config/voice-profile.json'
CACHE_VERSION = 3
DEFAULT_MODELS = ROOT / '.voice-data/models'
DEFAULT_CACHE = ROOT / '.voice-data/cache'
WORKER = Path(__file__).with_name('voice_worker.py')
COSY_REQUIRED = ('cosyvoice3.yaml', 'llm.pt', 'flow.pt', 'hift.pt', 'campplus.onnx',
                 'speech_tokenizer_v3.onnx', 'CosyVoice-BlankEN/config.json',
                 'CosyVoice-BlankEN/model.safetensors', 'CosyVoice-BlankEN/tokenizer_config.json',
                 'CosyVoice-BlankEN/merges.txt', 'CosyVoice-BlankEN/vocab.json')
COSY_SOURCE = 'cosyvoice/cli/cosyvoice.py'
LEGACY_ENGINE_SOURCE = '9dec6935e603fb1ed9b6aca528af299cc0ab5826d86c4ba49c61775736f36592'
BASE_INSTRUCTION = 'You are a helpful assistant.'
PERFORMANCE = {
    'neutral': '请用自然的中文口语平稳讲述，短语连贯，按意思停顿。',
    'curious': '请用自然、好奇的口吻提问，语气轻快。',
    'surprised': '请自然地说出这个意外的发现，语气略带惊讶，保持叙述连贯。',
    'explanatory': '请像当面聊天一样自然地解释，连贯地说。',
    'reflective': '请像在提醒身边的人一样，语气亲切自然。',
}


class EngineError(RuntimeError):
    pass


def load_profile(path=PROFILE):
    profile = json.loads(Path(path).read_text())
    engines = profile['engines']
    for name in engines:
        require_engine(name)
    if set(engines) != {ENGINE} or 'fallback_engine' in profile:
        raise ValueError('Migrate the voice profile to the single CosyVoice 3 production route')
    device = os.getenv('MECHANICAL_VOICE_DEVICE')
    if device:
        engines[ENGINE]['device'] = device
    if (type(profile.get('schema_version')) is not int or profile['schema_version'] != 1
            or not all(isinstance(profile[k], str) and profile[k].strip() for k in ('id', 'description'))
            or not engines
            or profile['default_emotion'] not in EMOTIONS
            or not finite(profile['base_speaking_rate'], .8, 1.2)):
        raise ValueError('Invalid voice profile')
    minimum, maximum = profile['emotion_intensity_range']
    if not finite(minimum, 0, 1) or not finite(maximum, minimum, 1):
        raise ValueError('Invalid emotion intensity range')
    for key, maximum in (('pause_before_ms', 1500), ('pause_after_ms', 1500), ('max_emphasis_words', 5)):
        if type(profile[key]) is not int or not 0 <= profile[key] <= maximum:
            raise ValueError('Invalid profile setting: ' + key)
    return profile


def controls(segment, engine):
    require_engine(engine)
    if instruction := segment.get('channel_instruction'):
        return {
            'text': segment['text'],
            'instruction': BASE_INSTRUCTION + ' ' + instruction + '<|endofprompt|>',
            'speed': 1.0,
            'builtin_frontend': True,
        }, []
    # Keep free-form editorial notes separate from the model prompt and spoken text.
    delivery = PERFORMANCE.get(segment.get('emotion')) if segment.get('direct_performance') else None
    unsupported = ['freeform_delivery_style_not_mapped_for_cosyvoice3'] if segment.get('delivery_style') else []
    if delivery is None:
        unsupported.append('performance_instruction_not_applied')
    if segment.get('emotion_intensity'):
        unsupported.append('emotion_intensity_not_mapped_for_cosyvoice3')
    if segment.get('emphasis_words'):
        unsupported.append('word_emphasis_not_mapped_for_cosyvoice3')
    if segment.get('pronunciations'):
        unsupported.append('pronunciation_override_not_mapped_for_cosyvoice3')
    return {
        'text': segment['text'],
        'instruction': BASE_INSTRUCTION + (' ' + delivery if delivery else '') + '<|endofprompt|>',
        'speed': segment['speaking_rate'],
    }, unsupported


class LocalWorker:
    """A single model process per route. The parent never imports ML frameworks."""
    def __init__(self, config, model, log):
        # Keep the venv entry point. Resolving its symlink loses pyvenv.cfg.
        runtime = Path(config['runtime_python']).expanduser().absolute()
        source = Path(config['source_dir']).expanduser().resolve()
        if not runtime.is_file() or not (source / COSY_SOURCE).is_file():
            raise EngineError('Install the isolated CosyVoice 3 runtime and official checkout')
        self.timeout = config.get('timeout_seconds', 360)
        self.log = Path(log)
        self.log.parent.mkdir(parents=True, exist_ok=True)
        self.responses = Queue()
        self.device = config.get('device', 'cpu')
        if self.device not in ('cpu', 'cuda', 'mps'):
            raise EngineError('Unsupported CosyVoice 3 device: ' + self.device)
        command = [str(runtime), '-u', str(WORKER), 'cosyvoice3', str(model), self.device]
        env = dict(os.environ, PYTHONPATH=os.pathsep.join(str(p) for p in
                    (source, source / 'third_party/Matcha-TTS')),
                   HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1')
        env.setdefault('MPLCONFIGDIR', str(self.log.parent / 'matplotlib'))
        if self.device == 'mps':
            env.setdefault('PYTORCH_ENABLE_MPS_FALLBACK', '1')
        with self.log.open('ab') as diagnostic:
            self.process = subprocess.Popen(command, cwd=source, env=env, stdin=subprocess.PIPE,
                                            stdout=subprocess.PIPE, stderr=diagnostic, text=True,
                                            encoding='utf-8')
        self.reader = Thread(target=self._read_responses, daemon=True)
        self.reader.start()

    def _read_responses(self):
        for line in self.process.stdout:
            self.responses.put(line)
        self.responses.put(None)

    def request(self, payload):
        try:
            self.process.stdin.write(json.dumps(payload, ensure_ascii=False) + '\n')
            self.process.stdin.flush()
            raw = self.responses.get(timeout=self.timeout)
            if raw is None:
                raise EngineError(f'Worker exited ({self.process.wait()}). See {self.log}')
            response = json.loads(raw)
            if 'error' in response:
                raise EngineError(f'{response["error"]}. See {self.log}')
            return response
        except (Empty, OSError, ValueError) as error:
            raise EngineError(f'{type(error).__name__} in model worker. See {self.log}') from error

    def close(self):
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
        self.reader.join()
        self.process.stdin.close()
        self.process.stdout.close()


def model_files(model):
    needed = [model / name for name in COSY_REQUIRED]
    missing = [str(path.relative_to(model)) for path in needed if not path.is_file() or not path.stat().st_size]
    if missing:
        raise EngineError(f'Model unavailable at {model}. Missing ' + ', '.join(missing))
    return needed


def reference_audio(spec):
    ref = spec.get('reference') or {}
    if (ref.get('usage') not in ('authorized', 'synthetic')
            or not isinstance(ref.get('evidence'), str) or not ref['evidence'].strip()):
        raise EngineError('An authorized or documented synthetic speaker reference is required')
    try:
        return joint.bound(ref)
    except (OSError, ValueError, KeyError) as error:
        raise EngineError(f'Speaker reference cannot be verified: {error}') from error


class Synthesizer:
    def __init__(self, *, cache=None, models=None, diagnostics=None):
        self.cache = Path(cache or os.getenv('MECHANICAL_VOICE_CACHE') or DEFAULT_CACHE).expanduser().resolve()
        self.models = Path(models or os.getenv('MECHANICAL_VOICE_MODELS') or DEFAULT_MODELS).expanduser().resolve()
        self.diagnostics = Path(diagnostics or self.cache / 'diagnostics').resolve()
        self.setup = {}
        self.worker = None
        self.worker_key = None
        self.resources = ExitStack()
        self.run_lock = ExitStack()
        self.local_locked = False
        self.runtime_log = uuid.uuid4().hex

    def __enter__(self):
        return self

    def __exit__(self, *error):
        self.close()

    def close(self):
        self.resources.close()
        self.worker = self.worker_key = None
        self.run_lock.close()
        self.local_locked = False

    def engine_identity(self, engine, config, processing):
        identity = (engine, digest(config), digest(processing))
        if identity not in self.setup:
            model = (self.models / config.get('model_dir', engine)).resolve()
            files = model_files(model)
            reference = reference_audio(config)
            revision = config.get('runtime_revision')
            source_root = Path(config.get('source_dir', '')).expanduser()
            source = source_root / COSY_SOURCE
            if not revision or not source.is_file():
                raise EngineError(f'Configure the official source checkout and runtime revision for {engine}')
            runtime = Path(config.get('runtime_python', '')).expanduser()
            package_versions = (runtime.parent.parent / 'lib')
            metadata = sorted(package_versions.glob('python*/site-packages/*.dist-info/METADATA'))
            runtime_receipt = {
                'upstream_revision': revision, 'inference_source_sha256': filehash(source),
                'engine_source_sha256': filehash(__file__), 'worker_sha256': filehash(WORKER),
                'narration_processing_sha256': filehash(narration.__file__),
                'processing_profile_sha256': digest(processing),
                'model_id': config['model_id'], 'method': config['method'], 'sample_rate': config['sample_rate'],
                'upstream_python_tree': digest({
                    str(path.relative_to(source_root)): filehash(path) for path in source_root.rglob('*.py')
                    if not any(part.startswith('.') for part in path.relative_to(source_root).parts)
                }),
                'python_sha256': filehash(runtime) if runtime.is_file() else None,
                'packages': [item.parent.name for item in metadata],
                'model_files': {str(path.relative_to(model)): filehash(path) for path in files},
                'weights_bytes': sum(path.stat().st_size for path in model.rglob('*') if path.is_file()),
                'reference_sha256': filehash(reference), 'device': config.get('device', 'cpu'),
            }
            self.setup[identity] = model, reference, runtime_receipt
        return self.setup[identity]

    def synthesize(self, segment, voice_profile, engine):
        args, unsupported = controls(segment, engine)
        if not args['text'].strip() or '<|' in args['text']:
            raise EngineError('Use spoken text without model control tokens')
        config = voice_profile['engines'][engine]
        try:
            model, reference, runtime = self.engine_identity(engine, config, voice_profile['processing'])
            if not self.local_locked:
                self.run_lock.enter_context(lock(self.cache / 'local-model.lock', wait=True))
                self.local_locked = True
        except (OSError, ValueError, RuntimeError) as error:
            raise EngineError(str(error)) from error
        key_input = {'version': CACHE_VERSION, 'applied': args, 'voice': voice_profile['id'],
                     'take': segment.get('take'), 'engine': engine,
                     'runtime': {k: v for k, v in runtime.items() if k != 'weights_bytes'}}
        key = digest(key_input)
        if args['instruction'] == BASE_INSTRUCTION + '<|endofprompt|>':
            # The worker request and audio processing are unchanged for fixed-prompt takes.
            legacy_runtime = dict(key_input['runtime'], engine_source_sha256=LEGACY_ENGINE_SOURCE)
            legacy_key = digest(dict(key_input, runtime=legacy_runtime))
            legacy = self.cache / 'cosyvoice3' / 'sentences' / legacy_key
            if narration.valid(legacy, ('speech.wav', 'receipt.json')):
                cached = json.loads((legacy / 'receipt.json').read_text())
                return legacy / 'speech.wav', dict(cached, cache_hit=True, unsupported=unsupported)
        folder = self.cache / 'cosyvoice3' / 'sentences' / key
        wav = folder / 'speech.wav'
        with lock(self.cache / 'locks' / (key + '.lock'), wait=True):
            if narration.valid(folder, ('speech.wav', 'receipt.json')):
                cached = json.loads((folder / 'receipt.json').read_text())
                return wav, dict(cached, cache_hit=True, unsupported=unsupported)
            folder.mkdir(parents=True, exist_ok=True)
            diag = self.diagnostics / f'{engine}-{key}-{self.runtime_log}.json'
            try:
                with TemporaryDirectory(prefix='tmp-', dir=folder) as scratch:
                    receipt = self._generate(engine, config, model, reference, args, Path(scratch), wav,
                                             key, runtime, voice_profile['processing'], take=segment.get('take'))
                receipt.update(voice_id=voice_profile['id'], take=segment.get('take'))
                writejson(folder / 'receipt.json', receipt)
                narration.seal(folder, ('speech.wav', 'receipt.json'))
            except (OSError, ValueError, RuntimeError, subprocess.SubprocessError, wave.Error) as error:
                self.close()
                writejson(diag, {'segment_id': segment['segment_id'], 'error': str(error), 'key': key})
                raise EngineError(str(error)) from error
        return wav, dict(receipt, cache_hit=False, unsupported=unsupported)

    def _generate(self, engine, config, model, reference, args, scratch, wav, key, runtime, profile, *, take=None):
        worker_key = (engine, model, digest(config), args.get('builtin_frontend', False))
        if self.worker_key != worker_key:
            self.resources.close()
            log = self.diagnostics / f'{engine}-{self.runtime_log}.log'
            self.worker = LocalWorker(config, model, log)
            self.resources.callback(self.worker.close)
            self.worker_key = worker_key
        raw, trimmed, processed = (scratch / name for name in ('raw.wav', 'trim.wav', 'speech.wav'))
        seed = int(digest([args['text'], take])[:8], 16) if args.get('builtin_frontend') else int(key[:8], 16)
        result = self.worker.request(dict(args=args, reference=str(reference), output=str(raw), seed=seed,
                                          sample_rate=config['sample_rate']))
        alignment = narration.silence_trim(raw, trimmed, profile)
        raw_levels = narration.measure_loudness(raw, profile)
        if float(raw_levels['input_tp']) >= 0:
            raise EngineError('CosyVoice source reached full scale. Revise or regenerate the sentence.')
        levels = narration.normalize(trimmed, processed, profile)
        samples = joint.pcm_frames(processed)
        if samples <= 0:
            raise EngineError('Model produced empty speech')
        processed.replace(wav)
        return dict(engine=engine, key=key, applied=args, samples=samples, seed=seed,
                    runtime=runtime, inference=result, alignment=alignment, raw_levels=raw_levels, levels=levels)


def synthesize(segment, voice_profile, engine):
    """Synthesize one sentence. Use a Synthesizer context for multiple sentences."""
    with Synthesizer() as service:
        return service.synthesize(segment, voice_profile, engine)
