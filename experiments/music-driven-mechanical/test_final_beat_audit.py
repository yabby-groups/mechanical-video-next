import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from scipy.io import wavfile

from final_beat_audit import accents, audit, compare, cut_candidates, pulse_grid, verify_landmarks


class FinalBeatAuditTests(unittest.TestCase):
    def setUp(self):
        y, x = np.indices((108,192))
        self.first = (40 + 140*((x<75) & (y>20) & (y<85))).astype(np.uint8)
        self.second = (40 + 140*((y<45) & (x>50) & (x<160))).astype(np.uint8)

    def test_motion_and_exposure_have_different_signatures_from_cuts(self):
        shifted = np.roll(self.first,18,axis=1)
        flash = np.clip(shifted.astype(int)+32,0,255).astype(np.uint8)
        sequence = [self.first]*7 + [shifted]*6 + [flash] + [shifted]*6 + [self.second]*7
        rows = cut_candidates(np.stack(sequence),np.arange(len(sequence))/30)
        self.assertEqual([r['frame'] for r in rows if r['kind']=='hard_cut'],[20])
        self.assertEqual(next(r['kind'] for r in rows if r['frame']==7),
                         'registered_motion_candidate')
        self.assertTrue(any(r['kind']=='light_or_flash_candidate' for r in rows))

    def test_bass_coherence_distinguishes_tempo_and_half_beats(self):
        analysis = dict(tempo_candidates=[dict(bpm=60,correlation=.62),dict(bpm=120,correlation=.6)],
                        low_frequency_impacts=[dict(time=.18+i*.5,strength=1+(i%4==0))
                                               for i in range(24)],
                        onsets=[dict(time=.18+i*.5,strength=.9,low_frequency_strength=1)
                                for i in range(24)]+[
                                    dict(time=.43,strength=.45,low_frequency_strength=.05),
                                    dict(time=.34,strength=.42,low_frequency_strength=.02)])
        grid = pulse_grid(analysis)
        self.assertAlmostEqual(grid['bpm'],120,places=1)
        events = {r['time']:r for r in accents(analysis,grid)}
        self.assertEqual(events[.18]['kind'],'strong_pulse')
        self.assertEqual(events[.43]['kind'],'half_beat')
        self.assertEqual(events[.34]['kind'],'ornamental_transient')
        self.assertIsNone(pulse_grid(dict(analysis,low_frequency_impacts=[])))

    def test_landmark_reports_bounds_without_fabricating_a_frame(self):
        rows = [{'event':{'object':'rotor','music_time':.5}}]
        evidence = dict(media_sha256='verified',observations={'rotor':{'frame_interval':[14,16]}})
        pts = np.arange(30)/30
        events = [{'kind':'strong_pulse','time':.5}]
        verify_landmarks(rows,evidence,events,pts,'verified')
        self.assertIsNone(rows[0]['actual_frame'])
        self.assertTrue(rows[0]['observed_offset_interval_seconds'][0] < 0 <
                        rows[0]['observed_offset_interval_seconds'][1])
        with self.assertRaisesRegex(ValueError,'match the decoded MP4'):
            verify_landmarks(rows,evidence,events,pts,'unrelated')

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'FFmpeg required')
    def test_encoded_cut_and_sound_are_measured_despite_a_wrong_plan(self):
        rate = 48000
        with TemporaryDirectory() as folder:
            root = Path(folder)
            wave = np.zeros(rate*5)
            for beat in np.arange(.22,4.8,.5):
                steps = np.arange(5760)/rate
                start = round(rate*beat)
                wave[start:start+len(steps)] += .6*np.sin(2*np.pi*60*steps)*np.exp(-40*steps)
            wav = root/'sound.wav'
            wavfile.write(wav,rate,np.int16(wave*32760))
            timeline = root/'timeline.json'
            timeline.write_text(json.dumps(dict(fps=30,events=[
                dict(type='Cut Event',object='reveal',frame=64,music_time=64/30),
            ])))
            def encode(cut):
                path = root/f'film-{cut}.mp4'
                pixels = np.stack([self.first]*cut+[self.second]*(150-cut))
                subprocess.run([
                    'ffmpeg','-v','error','-f','rawvideo','-pix_fmt','gray','-s','192x108',
                    '-r','30','-i','-','-i',str(wav),'-c:v','libx264','-pix_fmt','yuv420p',
                    '-c:a','aac',str(path),
                ],input=pixels.tobytes(),check=True,capture_output=True)
                return audit(path,wav,timeline)

            old, new = encode(63), encode(67)
            self.assertEqual([cut['frame'] for cut in old['actual_cuts']],[63])
            self.assertEqual([cut['frame'] for cut in new['actual_cuts']],[67])
            self.assertEqual(new['actual_cuts'][0]['plan_frame_delta'],3)
            self.assertIsNotNone(new['actual_cuts'][0]['target_audio_event'])
            self.assertAlmostEqual(new['actual_cuts'][0]['target_audio_event']['time'],2.22,delta=.055)
            result = compare(old,new)[0]
            self.assertLess(abs(result['new_signed_error']),abs(result['old_signed_error_to_new_target']))
            self.assertEqual(new['perceptual_sync'],'UNKNOWN')


if __name__ == '__main__':
    unittest.main()
