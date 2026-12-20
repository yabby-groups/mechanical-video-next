"""The shared channel recording and measured subtitle placement."""
from difflib import SequenceMatcher
from pathlib import Path
import re
import unicodedata

from scripts.common import ROOT, filehash
from . import joint_timeline as joint
from . import voice_quality
from .voice_direction import plan_direction
from .voice_engines import ENGINE, EngineError
from .voice_quality import normalized

BASIS = 'channel-continuous-v1'
RECOVERY_TAKE = 'channel-recovery-v1'
ASR = dict(runtime_python=ROOT / '.voice-data/runtime/sensevoice-onnx/bin/python',
           model_dir=ROOT / '.voice-data/models/sensevoice-small-onnx')
DIGITS = '零一二三四五六七八九'


def validation_inputs():
    model = ASR['model_dir']
    files = (Path(__file__), Path(joint.__file__), Path(voice_quality.__file__),
             Path(__file__).with_name('voice_asr.py'), model / 'model.int8.onnx', model / 'tokens.txt')
    if not Path(ASR['runtime_python']).is_file() or not all(path.is_file() for path in files):
        raise EngineError('Provision the existing offline SenseVoiceSmall runtime and model for channel narration')
    return {path.name: filehash(path) for path in files}


def cardinal(value, *, leading=True):
    if len(value) > 8 or (len(value) > 1 and value.startswith('0')):
        return ''.join(DIGITS[int(digit)] for digit in value)
    if len(value) > 4:
        high, low = value[:-4], value[-4:]
        return cardinal(high) + '万' + (('零' if low.startswith('0') else '') +
                                          cardinal(str(int(low)), leading=False) if int(low) else '')
    result = ''
    for index, digit in enumerate(value):
        if digit != '0':
            result += DIGITS[int(digit)] + ('', '十', '百', '千')[len(value) - index - 1]
        elif result and not result.endswith('零'):
            result += '零'
    if leading and result.startswith('一十'):
        result = result[1:]
    return result.rstrip('零') or '零'


def spoken(text, pronunciations):
    """Normalize a private copy for speech. The authored wording stays in captions."""
    text = unicodedata.normalize('NFKC', text)
    for term in sorted(pronunciations, key=len, reverse=True):
        pattern = r'(?<![A-Za-z0-9])' + re.escape(term) + r'(?![A-Za-z0-9])'
        text = re.sub(pattern, lambda _: pronunciations[term], text)
    text = re.sub(r'(?<![\d.])\d{1,3}(?:,\d{3})+(?!\d)', lambda match: match[0].replace(',', ''), text)
    number = r'[0-9]+(?:\.[0-9]+)?'
    units = {'mm': '毫米', 'cm': '厘米', 'm': '米', 'kg': '千克', 'g': '克',
             'Hz': '赫兹', 'kHz': '千赫兹', 'MPa': '兆帕', 'N·m': '牛米',
             'rpm': '转每分钟', '°C': '摄氏度', '°': '度'}
    text = re.sub(rf'({number})\s*({"|".join(map(re.escape, units))})(?![A-Za-z])',
                  lambda match: match[1] + units[match[2]], text)
    text = re.sub(rf'({number})\s*%', r'百分之\1', text)
    text = re.sub(r'(?<=[0-9])\s*([:×÷=±∶])\s*(?=[0-9])',
                  lambda match: {':': '比', '∶': '比', '×': '乘以', '÷': '除以', '=': '等于', '±': '正负'}[match[1]],
                  text)
    text = re.sub(r'(?<![\w.])-\s*(?=[0-9])', '负', text)
    text = re.sub(r'([A-Za-z]+[ -]?)([0-9]+)([A-Za-z]*)',
                  lambda match: match[1].rstrip(' -') + ' ' +
                  ''.join(DIGITS[int(digit)] for digit in match[2]) + match[3], text)

    def read_number(match):
        whole, dot, fraction = match[0].partition('.')
        return cardinal(whole) + ('点' + ''.join(DIGITS[int(digit)] for digit in fraction) if dot else '')

    return re.sub(number, read_number, text)


def groups(plan):
    """Adjacent slots on the same concept share a recording and a picture window."""
    result = []
    length = 0
    for row in plan['narration']:
        previous = result[-1][-1] if result else None
        if (previous is None or row['knowledge_ids'] != previous['knowledge_ids']
                or row['start_frame'] - previous['deadline_frame'] > joint.FPS or length >= 140):
            result.append([])
            length = 0
        result[-1].append(row)
        length += len(row['text'])
    return result


def specs(plan, pronunciations):
    result = []
    for rows in groups(plan):
        text = ''.join(row['text'] for row in rows)
        result.append(dict(id=rows[0]['id'], start_frame=rows[0]['start_frame'],
                           deadline_frame=rows[-1]['deadline_frame'], knowledge_ids=rows[0]['knowledge_ids'],
                           text=text, spoken_text=spoken(text, pronunciations)))
    return result


def caption_lines(rows):
    from .text_layout import load_style, measure_text
    style = load_style()
    left, _, right, _ = style['subtitle']['safe_box']

    def fits(text):
        return measure_text(text, style=style)['width'] <= right - left

    lines = []
    for row in rows:
        remaining = row['text']
        while not fits(remaining):
            limit = 1
            while limit < len(remaining) and fits(remaining[:limit + 1]):
                limit += 1
            breaks = list(re.finditer(r'[，。；！？、,:;!?\s]', remaining[:limit]))
            cut = breaks[-1].end() if breaks and breaks[-1].end() >= limit // 2 else limit
            lines.append(remaining[:cut])
            remaining = remaining[cut:]
        if remaining:
            lines.append(remaining)
    return lines


def align_captions(lines, text, observation, samples, pronunciations):
    expected = normalized(text)
    tokens = [(char, time)
              for token, time in zip(observation['tokens'], observation['seconds'], strict=True)
              if not token.startswith('<')
              for char in normalized(token)]
    actual = ''.join(char for char, _ in tokens)
    match = SequenceMatcher(None, expected, actual, autojunk=False)
    defects = []
    for tag, left, right, first, stop in match.get_opcodes():
        # A recognition substitution can be dialect or a homophone. Long gaps,
        # repeated material and substantial divergence are stronger evidence.
        if tag == 'insert' and stop - first >= 4:
            defects.append('unexpected or repeated speech')
        elif tag == 'delete' and right - left >= 4:
            defects.append('missing speech')
    if not tokens or (len(expected) >= 6 and match.ratio() < .72):
        defects.append('recognition diverges from narration')
    if any(marker in actual for marker in ('helpfulassistant', '请像当面聊天一样', '连贯地说')):
        if not any(marker in expected for marker in ('helpfulassistant', '请像当面聊天一样', '连贯地说')):
            defects.append('spoken performance instruction')
    timings = [(left + offset, tokens[right + offset][1])
               for left, right, length in match.get_matching_blocks()
               for offset in range(length)]
    # Map original caption boundaries into the private synthesis text.
    prefix = ''
    captions = []
    for line in lines:
        index = len(normalized(spoken(prefix, pronunciations)))
        if not captions:
            sample = 0
        else:
            nearest = min(timings, key=lambda pair: abs(pair[0] - index), default=None)
            if nearest is None or abs(nearest[0] - index) > 3:
                defects.append('subtitle boundary could not be located in the recording')
                sample = 0
            else:
                sample = round(nearest[1] * joint.SAMPLE_RATE)
            if not captions[-1]['offset_samples'] < sample < samples:
                defects.append('subtitle boundaries overlap or leave the recording')
        prefix += line
        captions.append(dict(text=line, offset_samples=sample))
    return captions, list(dict.fromkeys(defects))


def record(plan, output, profile, service, *, source_root):
    channel = profile['channel_narration']
    pronunciations = channel['pronunciations']
    joint.validate(plan, source_root=source_root)
    view = dict(plan, narration=specs(plan, pronunciations))
    authored = groups(plan)
    captions = [caption_lines(rows) for rows in authored]
    takes = {}
    pending = list(zip(view['narration'], captions, strict=True))
    for retry in (False, True):
        generated = []
        failures = []
        for spec, lines in pending:
            request = dict(segment_id=spec['id'], text=spec['spoken_text'],
                           channel_instruction=channel['instruction'])
            if retry:
                request['take'] = RECOVERY_TAKE
            try:
                wav, cache = service.synthesize(request, profile, ENGINE)
                generated.append((spec, lines, wav, cache))
            except EngineError as error:
                failures.append((spec, lines, str(error)))
        if generated:
            readings = voice_quality.recognize_audio([item[2] for item in generated], ASR)
            for (spec, lines, wav, cache), reading in zip(generated, readings, strict=True):
                samples = joint.pcm_frames(wav)
                subtitles, defects = align_captions(lines, spec['spoken_text'], reading, samples, pronunciations)
                rhythm = voice_quality.measure_rhythm(wav, spec['spoken_text'])
                if 'near_silent_pcm' in rhythm['cues']:
                    defects.append('no measurable speech')
                longest = max((end - start for start, end in rhythm['internal_low_level_spans_seconds']), default=0.)
                if longest > channel['max_internal_silence_seconds']:
                    defects.append(f'{longest:.2f}s internal silence')
                rate = rhythm['han_per_active_second']
                if (rhythm['han_characters'] >= 15 and rate is not None
                        and not channel['active_rate_range'][0] <= rate <= channel['active_rate_range'][1]):
                    defects.append(f'sustained reading rate {rate:.1f} characters/s of active speech')
                similarity = cache['inference']['speaker_reference_cosine']
                if similarity < channel['min_speaker_similarity']:
                    defects.append(f'voice similarity {similarity:.2f}')
                if defects:
                    failures.append((spec, lines, ', '.join(defects)))
                else:
                    spec['subtitles'] = subtitles
                    takes[spec['id']] = (wav, cache, 0, 0)
        if not failures:
            break
        if retry:
            details = '; '.join(f"{spec['id']}: {reason}" for spec, _, reason in failures)
            raise EngineError('Channel narration failed after one local retake: ' + details)
        pending = [(spec, lines) for spec, lines, _ in failures]
    # Existing placement and PCM checks apply to the complete recorded group.
    direction = plan_direction(view, [{'story_purpose': '机械讲解', 'segments': [
        {'segment_id': row['id'], 'review_required': False, 'direct_performance': False,
         'pause_before_ms': 0, 'pause_after_ms': 0, 'speaking_rate': 1.0} for row in view['narration']]}],
                               profile, ENGINE, source_root=source_root)
    measured = joint.measure(view, None, output, directed_sentence=lambda row: takes[row['id']],
                             voice=profile['id'], source_root=source_root)
    return dict(measured, plan=plan, voice_direction=direction, synthesis_basis=BASIS,
                actual_engine=ENGINE, selected_engine=ENGINE)
