"""Run with Blender 4.5 on Sutro1896-Cinema.blend; append -- verify to audit."""
import bpy
import hashlib
from pathlib import Path
import sys


project = Path(bpy.data.filepath)
assert project.name == 'Sutro1896-Cinema.blend'
root = project.parent
s = bpy.context.scene
mix = root / 'Sutro1896-Hall.wav'
credits = root / 'Sutro1896-Credits.txt'
name = 'Lands End | score and pool ambience'
editor = s.sequence_editor_create()
r = s.render

if 'verify' not in sys.argv:
    assert not list(editor.strips_all), 'Expected an empty edit before adding the mix'
    strip = editor.strips.new_sound(name, str(mix), 1, 1)
    strip.sound.pack()
    strip.sound.filepath = '//' + mix.name
    assert strip.sound.packed_file and strip.sound.packed_file.size == mix.stat().st_size
    assert strip.frame_final_duration == 240
    bpy.data.texts.new(credits.name).write(credits.read_text(encoding='utf-8'))
    r.use_sequencer = True
    r.ffmpeg.audio_mixrate = 48000
    r.ffmpeg.audio_channels = 'STEREO'
    r.ffmpeg.audio_bitrate = 256
    s.frame_set(1)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(project), compress=True)
else:
    assert (s.frame_start,s.frame_end,r.fps,r.fps_base) == (1,240,24,1)
    assert (r.resolution_x,r.resolution_y,r.resolution_percentage) == (3840,2160,100)
    assert r.engine == 'CYCLES' and s.cycles.samples >= 256 and s.cycles.time_limit == 0
    assert s.cycles.denoiser == 'OPENIMAGEDENOISE' and s.cycles.use_denoising
    assert s.view_settings.view_transform == 'AgX'
    assert r.use_motion_blur and s.camera.data.dof.use_dof
    assert r.use_sequencer and r.ffmpeg.audio_codec == 'AAC'
    assert len(s.collection.children) == 9
    # The sequencer retains a media path even when the Sound ID is packed.
    assert all(Path(p) == mix for p in bpy.utils.blend_paths(absolute=True))
    assert not bpy.data.libraries and not bpy.data.images
    assert len(editor.strips_all) == 1
    strip = editor.strips_all[name]
    assert strip.type == 'SOUND' and not strip.mute
    assert (strip.frame_final_start, strip.frame_final_end) == (1,241)
    packed = strip.sound.packed_file
    assert packed and packed.size == 1920044
    reference = mix if mix.exists() else root / 'Sutro1896-Verify.wav'
    if reference.exists():
        assert hashlib.sha256(packed.data).digest() == hashlib.sha256(reference.read_bytes()).digest()
    assert bpy.data.texts[credits.name].as_string().strip() == credits.read_text(encoding='utf-8').strip()
    print('Verified credits and packed audio:', packed.size, 'bytes')
    print('Scene:', len(s.objects), 'objects;', len(s.collection.children), 'collections')
    print('Cycles:', s.cycles.device, s.cycles.samples, s.cycles.denoiser, s.view_settings.view_transform)
    for f in (1,49,121,193,240):
        s.frame_set(f)
        print(f, 'camera in metres', tuple(round(v, 2) for v in s.camera.location))
