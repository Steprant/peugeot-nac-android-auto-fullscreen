"""Build the standalone ARM layout code and replay recorded video lists on PC."""
import argparse
import hashlib
import itertools
import json
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

from elftools.elf.elffile import ELFFile
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_PROT_EXEC, UC_PROT_READ, UC_PROT_WRITE
from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3,
                               UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP)

from tools.audit_profile_lists import CASES
from tools.projection_reference import Layout, Profile, VIDEO_MODES
from tools.review_whd_primary import primary_inputs

ROOT = Path(__file__).resolve().parents[1]
CAPTURE = ROOT / 'docs/validation/profile-list-audit-v7.json'
HMI = ('width_margin', 'height_margin', 'frame_width', 'frame_height')
NO_TOUCH = 0xffffffff
INVALID = 0xffffffff  # ARM represents the signed status -1 as an unsigned register.
LIST = struct.Struct('<42I')  # six words followed by three 12-word records


def check(ok, message):
    if not ok:
        raise AssertionError(message)


def build(directory, zig):
    obj = directory / 'whd_layout.o'
    cmd = ([str(Path(zig).resolve()), 'cc', '-target', 'arm-linux-gnueabi', '-mcpu=cortex_a9']
           if zig else ['clang', '--target=arm-linux-gnueabi', '-mcpu=cortex-a9'])
    flags = ['-marm', '-ffreestanding', '-fPIC', '-fno-builtin', '-fno-unwind-tables',
             '-fno-jump-tables', '-fno-vectorize', '-fno-slp-vectorize', '-O2', '-g0',
             '-std=c11', '-Wall', '-Wextra', '-Werror']
    subprocess.run([*cmd, *flags, '-c', 'native/whd_layout.c', '-o', str(obj)],
                   cwd=ROOT, check=True, timeout=90)
    return obj


class ArmLayout:
    """Emulate just our two compiled arithmetic functions, with no external calls."""
    CODE, STOP, STACK = 0x10000, 0x10ffc, 0x21000
    DATA = 0x31000 - LIST.size

    def __init__(self, obj):
        with obj.open('rb') as f:
            elf = ELFFile(f)
            check(elf['e_machine'] == 'EM_ARM' and elf.little_endian and elf.elfclass == 32,
                  'Expected 32-bit little-endian ARM')
            code = elf.get_section_by_name('.text').data()
            check(0 < len(code) < self.STOP - self.CODE, 'Unexpected code length')
            for section in elf.iter_sections():
                if section['sh_type'] in ('SHT_REL', 'SHT_RELA'):
                    check(elf.get_section(section['sh_info']).name != '.text',
                          'Object has unresolved text relocations')
            table = elf.get_section_by_name('.symtab')
            self.entries = {key: self.CODE + table.get_symbol_by_name(key)[0]['st_value']
                            for key in ('whd_prepare', 'whd_touch')}
        self.code_sha256 = hashlib.sha256(code).hexdigest()
        self.cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        self.cpu.mem_map(self.CODE, 4096, UC_PROT_READ | UC_PROT_EXEC)
        self.cpu.mem_write(self.CODE, code)
        for end in (self.STACK, self.DATA + LIST.size):
            self.cpu.mem_map(end - 4096, 4096, UC_PROT_READ | UC_PROT_WRITE)

    def call(self, func, *args):
        cpu = self.cpu
        cpu.reg_write(UC_ARM_REG_SP, self.STACK)
        cpu.reg_write(UC_ARM_REG_LR, self.STOP)
        for reg, value in zip((UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3), args):
            cpu.reg_write(reg, value)
        cpu.emu_start(self.entries[func], self.STOP, count=2000)
        check(cpu.reg_read(UC_ARM_REG_PC) == self.STOP and cpu.reg_read(UC_ARM_REG_SP) == self.STACK,
              f'{func} failed to return cleanly')
        return cpu.reg_read(UC_ARM_REG_R0)

    def prepare(self, words):
        self.cpu.mem_write(self.DATA, LIST.pack(*words))
        result = self.call('whd_prepare', self.DATA)
        return result, LIST.unpack(self.cpu.mem_read(self.DATA, LIST.size))

    def touch(self, mode, x, y):
        return self.call('whd_touch', self.DATA, mode, x, y)


def input_words(visible, screen, original):
    check(original['list_returned'] and 1 <= len(original['records']) <= 3,
          'Missing stock list')
    words = [*visible, screen, 1, 1, len(original['records'])]
    for record, hmi in zip(original['records'], original['hmi_sizes'], strict=True):
        check(len(record) == 8, 'Bad stock record')
        words.extend([*record, *(hmi[key] for key in HMI)])
    # Nonzero padding catches writes past the active list.
    return tuple(words + [0xabcdef01] * (42 - len(words)))


def expected(words):
    result = list(words)
    for i in range(6, 6 + 12 * words[5], 12):
        profile = Profile.panoramic(VIDEO_MODES[words[i] - 1])
        layout = Layout.fit(profile)
        frame = layout.logical_frame
        result[i+1:i+3] = profile.width_margin, profile.height_margin
        result[i+8:i+12] = (frame.width - layout.destination.width,
                            frame.height - layout.destination.height, frame.width, frame.height)
    return tuple(result)


def replay(arm, cases):
    summary = []
    for case, (name, visible, screen, wide, frames) in zip(cases, CASES, strict=True):
        check((case['case'], tuple(case['visible_size']), case['screen_enum']) == (name, visible, screen),
              'Recording differs from test matrix')
        original = input_words(visible, screen, case['original'])
        if wide:
            check(original[6::12][:original[5]] == tuple(range(len(frames or VIDEO_MODES), 0, -1)),
                  'Unexpected stock mode list')
        status, out = arm.prepare(original)
        check(status == int(wide), name + ': wrong eligibility')
        check(out == (expected(original) if wide else original), name + ': unexpected output')
        check(arm.prepare(out) == (status, out), name + ': second call changed the result')
        summary.append({'case': name, 'action': 'panoramic' if wide else 'unchanged'})
    return summary


def primary_checks(arm):
    """Replay the recorded primary calls, including the 1280x480 margin collision."""
    inputs = primary_inputs()
    targets = 0
    for name, visible, screen, data in inputs:
        record = [data[k] for k in ('resolution', 'width_margin', 'height_margin', 'frame_rate',
                                    'dpi', 'field_38', 'real_dpi_mock_result', 'field_40')]
        words = input_words(visible, screen, {'list_returned': True, 'records': [record],
                                             'hmi_sizes': [data]})
        target = name in ('WHD_full', 'WHD_without_1080p') and screen in (4, 5)
        targets += int(target)
        check(arm.prepare(words) == (int(target), expected(words) if target else words),
              f'Primary mismatch for {name} class {screen}')
    return {'passed': len(inputs), 'panoramic': targets, 'unchanged': len(inputs) - targets}


def controls(arm, base):
    checks = 0
    for pos, value, status in (
            (0, 1919, 0), (0, 1921, 0), (1, 721, 0), (2, 0, 0), (2, 6, 0), (3, 0, 0),
            (3, 2, 0), (4, 0, 0), (4, 2, 0), (5, 0, INVALID), (5, 4, INVALID),
            (6, 0, INVALID), (18, 4, INVALID), (30, 2, INVALID), (30, 0xffffffff, INVALID)):
        changed = base[:pos] + (value,) + base[pos+1:]
        check(arm.prepare(changed) == (status, changed), f'Non-atomic change at word {pos}')
        check(arm.touch(3, 100, 100) == NO_TOUCH, 'Invalid list accepted touch')
        checks += 1
    check(arm.call('whd_prepare', 0) == INVALID and arm.call('whd_touch', 0, 3, 0, 0) == NO_TOUCH,
          'Null argument handling')
    variants = 0
    for screen, size in itertools.product((4, 5), (1, 2, 3)):
        for modes in itertools.permutations((1, 2, 3), size):
            entries = tuple(v for mode in modes for v in base[6+12*(3-mode):18+12*(3-mode)])
            # Exercise arbitrary auxiliary values, including the mock DPI field.
            rows = tuple(v ^ 0x13572468 if 3 <= i % 12 < 8 else v for i, v in enumerate(entries))
            words = (1920, 720, screen, 1, 1, size) + rows + (0x12345678,) * (36 - len(rows))
            check(arm.prepare(words) == (1, expected(words)), f'Unexpected mode result {modes}')
            for absent in {1, 2, 3}.difference(modes):
                check(arm.touch(absent, 0, 0) == NO_TOUCH, 'Touch for unavailable mode')
            variants += 1
    return {'unchanged_or_invalid_lists': checks, 'ordered_mode_subsets': variants,
            'null_arguments_checked': True}


def measure(arm, base, video):
    status, words = arm.prepare(base)
    check(status == 1, 'Expected a panoramic layout')
    profiles = []
    for idx in range(6, 6 + 12 * words[5], 12):
        mode, mw, mh = words[idx:idx+3]
        profile = Profile(VIDEO_MODES[mode-1], mw, mh)
        layout = Layout.fit(profile)
        points = [(x, 359) for x in range(1920)] + [(959, y) for y in range(720)]
        points.extend(itertools.product((0, 1919), (0, 719)))
        for x, y in points:
            fx, fy = layout.panel_to_frame(x, y)
            check(arm.touch(mode, x, y) == (fy << 16 | fx), f'Touch error {mode} at {(x, y)}')
        for x, y in ((1920, 0), (0, 720), (NO_TOUCH, 0), (0, NO_TOUCH)):
            check(arm.touch(mode, x, y) == NO_TOUCH, 'Outside touch accepted')
        row = {'mode': mode, 'geometry': layout.describe(), 'axis_and_corner_checks': len(points),
               'outside_checks': 4}
        if video:
            from tools.prove_reference_video import encode, detected_crops, render_and_measure
            with tempfile.TemporaryDirectory() as work:
                stream = Path(work) / 'frame.h264'
                # Generate markers using the independent reference, crop using the ARM result.
                encode(video, Layout.fit(Profile.panoramic(profile.frame)), stream)
                row['measured_crop_whxy'] = detected_crops(video, stream, profile.source)
                row['rendering'] = render_and_measure(video, stream, Path(work) / 'panel.rgb', layout)
        profiles.append(row)
    check(LIST.unpack(arm.cpu.mem_read(arm.DATA, LIST.size)) == words, 'Touch modified the list')
    for pos in (4, 8, 15):
        bad = list(words)
        bad[pos] = 0
        arm.cpu.mem_write(arm.DATA, LIST.pack(*bad))
        check(arm.touch(3, 0, 0) == NO_TOUCH, 'Stale or inconsistent geometry accepted')
    return profiles


def audit(obj, video=None):
    capture = CAPTURE.read_bytes()
    cases = json.loads(capture)['cases']
    arm = ArmLayout(obj)
    results = replay(arm, cases)
    base = input_words((1920, 720), 4, next(c['original'] for c in cases if c['case'] == 'exact_WHD_enum_4'))
    return {'scope': 'Standalone C geometry on emulated ARM, recorded original lists as input',
            'capture_sha256': hashlib.sha256(capture).hexdigest(), 'arm_text_sha256': arm.code_sha256,
            'replay_cases_passed': len(results), 'cases': results, 'primary_cases': primary_checks(arm),
            'controls': controls(arm, base),
            'profiles': measure(arm, base, video), 'firmware_code_executed': False,
            'revision_7_retested': False, 'phone_tested': False, 'physical_nac_tested': False,
            'installation_verified': False, 'installable': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--zig', help='Path to Zig 0.13.0 instead of clang')
    parser.add_argument('--video', action='store_true', help='Also measure decoded H.264 with FFmpeg')
    args = parser.parse_args()
    ffmpeg = shutil.which('ffmpeg') if args.video else None
    if args.video and not ffmpeg:
        parser.error('FFmpeg is required for --video')
    with tempfile.TemporaryDirectory() as folder:
        print(json.dumps(audit(build(Path(folder), args.zig), ffmpeg), indent=2))
