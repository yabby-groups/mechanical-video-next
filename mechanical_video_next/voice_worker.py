"""Run in a separately installed upstream environment, communicating via JSON lines."""
from contextlib import redirect_stdout
import json
import platform
import resource
import sys
import time
import traceback


def initialize(model, device, *, builtin_frontend=False):
    if builtin_frontend:
        # Keep the production text frontend independent of optional downloads.
        optional = ('wetext', 'ttsfrd')
        loaded = {name: sys.modules[name] for name in optional if name in sys.modules}
        sys.modules.update(dict.fromkeys(optional))
        try:
            return initialize(model, device)
        finally:
            for name in optional:
                sys.modules.pop(name)
            sys.modules.update(loaded)
    import torch
    from cosyvoice.cli import cosyvoice

    if device != 'mps' and device != ('cuda' if torch.cuda.is_available() else 'cpu'):
        raise RuntimeError('CosyVoice 3 upstream selects CUDA or CPU automatically')
    if device != 'mps':
        return cosyvoice.CosyVoice3(model_dir=model, load_trt=False, load_vllm=False, fp16=False)
    if not torch.backends.mps.is_available():
        raise RuntimeError('Apple GPU is unavailable to this CosyVoice 3 process')

    from unittest.mock import patch

    torch.set_num_threads(min(4, torch.get_num_threads()))

    class MappedCosyVoice3Model(cosyvoice.CosyVoice3Model):
        def load(self, llm_model, flow_model, hift_model):
            # Keep CPU weights file-backed so macOS can reclaim them without
            # first writing another full copy of the checkpoint into swap.
            for module, path in ((self.llm, llm_model), (self.flow, flow_model), (self.hift, hift_model)):
                weights = torch.load(path, map_location=self.device, weights_only=True, mmap=True)
                if module is self.hift:
                    weights = {key.replace('generator.', ''): value for key, value in weights.items()}
                module.load_state_dict(weights, strict=True, assign=True)
                module.eval()

    with patch.object(cosyvoice, 'CosyVoice3Model', MappedCosyVoice3Model), patch.object(
        cosyvoice, 'get_model_type', return_value=MappedCosyVoice3Model
    ):
        tts = cosyvoice.CosyVoice3(model_dir=model, load_trt=False, load_vllm=False, fp16=False)

    # The language model yields integer speech tokens. Keep the upstream
    # acoustic models and sampling on CPU and run only the decoder on Metal.
    llm = tts.model.llm.to(device='mps', dtype=torch.float16)
    infer_tokens = llm.inference
    sample = llm.sampling_ids

    def sample_on_cpu(scores, *args, **kwargs):
        return sample(scores.float().cpu(), *args, **kwargs)

    def infer_on_mps(**inputs):
        return infer_tokens(**{key: value.to('mps') if isinstance(value, torch.Tensor) else value
                               for key, value in inputs.items()})

    llm.sampling_ids = sample_on_cpu
    llm.inference = infer_on_mps
    return tts


def infer(tts, request):
    import random
    import numpy
    import torch
    import torchaudio

    seed = request['seed']
    random.seed(seed)
    numpy.random.seed(seed)
    torch.manual_seed(seed)
    if request.get('sample_rate', tts.sample_rate) != tts.sample_rate:
        raise RuntimeError(f'Unexpected model sample rate {tts.sample_rate}')
    args = request['args']
    with torch.inference_mode():
        speaker = (request['reference'], args['instruction'])
        if speaker not in tts.frontend.spk2info:
            tts.add_zero_shot_spk(args['instruction'], request['reference'], speaker)
        chunks = [row['tts_speech'] for row in tts.inference_instruct2(
            args['text'], args['instruction'], request['reference'], zero_shot_spk_id=speaker, stream=False, speed=args['speed']
        )]
        if not chunks:
            raise RuntimeError('CosyVoice 3 returned no speech')
        waveform = torch.cat(chunks, dim=1)
        peak = waveform.abs().max().item()
        if not torch.isfinite(waveform).all() or peak == 0:
            raise RuntimeError('CosyVoice returned silent or invalid samples')
        gain = min(1.0, .92 / peak)
        torchaudio.save(request['output'], waveform * gain, tts.sample_rate)
        reference = tts.frontend.spk2info[speaker]['flow_embedding']
        generated = tts.frontend._extract_spk_embedding(request['output'])
        return {'speaker_reference_cosine': torch.nn.functional.cosine_similarity(reference, generated).item(),
                'model_sample_peak': peak, 'pre_quantization_gain': gain}


def main():
    model, device = sys.argv[2:]
    tts = None
    for line in sys.stdin:
        try:
            request = json.loads(line)
            load_time = 0.
            with redirect_stdout(sys.stderr):
                if tts is None:
                    started = time.perf_counter()
                    tts = initialize(model, device, builtin_frontend=request['args'].get('builtin_frontend', False))
                    load_time = time.perf_counter() - started
                started = time.perf_counter()
                acoustic = infer(tts, request)
                seconds = time.perf_counter() - started
            peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            response = dict(inference_seconds=seconds, initialization_seconds=load_time,
                            process_peak_rss_bytes=peak if platform.system() == 'Darwin' else peak * 1024,
                            device=device, **acoustic)
        except Exception as error:
            traceback.print_exc(file=sys.stderr)
            response = {'error': f'{type(error).__name__}: {error}'}
        print(json.dumps(response, ensure_ascii=False), flush=True)


def recognize(model, output, inputs):
    from pathlib import Path
    from funasr import AutoModel

    recognizer = AutoModel(model=model, device='cpu', disable_update=True)
    rows = [recognizer.generate(input=path, language='zh', use_itn=True)[0]['text'] for path in inputs]
    Path(output).write_text(json.dumps(rows, ensure_ascii=False))


if __name__ == '__main__':
    if sys.argv[1] == 'sensevoice':
        model, output, *inputs = sys.argv[2:]
        recognize(model, output, inputs)
    elif sys.argv[1] == 'cosyvoice3':
        main()
    else:
        raise SystemExit('Unsupported voice worker command. Use cosyvoice3 or sensevoice.')
