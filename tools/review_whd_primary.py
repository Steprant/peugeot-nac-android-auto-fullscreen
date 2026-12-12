"""Offline geometry comparison for the external revision 8. Reads one pinned
JSON file. Only display arithmetic runs, in isolated synthetic ARM memory.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R8,
                               UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP)

from tools.projection_reference import Layout, Profile

PIN = 'f81c8f6d11f050ad1d4880814e2ef70c3f892fe3c17e2f659927dae8a0b468d4'
INPUT = Path(__file__).resolve().parents[1] / 'docs/validation/automatic-profile-results.json'


def primary(chunks, visible, frame, screen, variant):
    """Run the automatic margin and primary size calculations only.

    The caller supplies the recorded frame choice. The display-class getter
    returns the test enum. Execution stops before density and logging. The
    primary HMI branch is selected directly, without emulating list selection.
    """
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    obj, stack, output = 0x10000, 0x20000, 0x30000
    getter = 0x37e273ec
    for page in (obj, stack, output, getter & ~0xfff, 0x37ebc000, 0x37ebd000):
        cpu.mem_map(page, 4096)
    for name in ('automatic_profile', 'ecran_45_whd_720p_hook', 'fallback_mode3',
                 'hmi_primary', 'hmi_tail'):
        part = chunks[name]
        cpu.mem_write(int(part['elf_address'], 16), bytes.fromhex(part[variant]))

    def get_class(uc, address, size, data):
        uc.reg_write(UC_ARM_REG_R0, screen)
        uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR))

    def run(start, end):
        cpu.emu_start(start, end, count=256)
        if cpu.reg_read(UC_ARM_REG_PC) != end:
            raise RuntimeError('Unexpected exit in primary display calculation')

    cpu.hook_add(UC_HOOK_CODE, get_class, begin=getter, end=getter)
    cpu.reg_write(UC_ARM_REG_SP, stack)
    cpu.reg_write(UC_ARM_REG_R4, obj)
    cpu.reg_write(UC_ARM_REG_R8, visible[1])
    cpu.mem_write(obj + 8, struct.pack('<II', 2, 1))
    cpu.mem_write(stack + 0x28, struct.pack('<I', visible[0]))
    cpu.mem_write(stack + 0x50, struct.pack('<II', *frame))
    run(int(chunks['automatic_profile']['elf_address'], 16), 0x37ebd9dc)
    margins = struct.unpack('<II', cpu.mem_read(obj + 0x28, 8))
    # Separate call, independently modelled output pointers.
    cpu.reg_write(UC_ARM_REG_R5, obj)
    cpu.mem_write(stack + 0x3c, struct.pack('<4I', *range(output, output + 16, 4)))
    cpu.mem_write(output, b'\xff' * 16)
    run(int(chunks['hmi_primary']['elf_address'], 16), 0x37ebcbc4)
    return margins, struct.unpack('<4I', cpu.mem_read(output, 16))


def primary_inputs():
    """Same recorded inputs for the portable implementation and the external review."""
    recording = json.loads(INPUT.read_bytes())
    if len(recording['comparisons']) != 84:
        raise ValueError('Expected all 84 primary controls')
    inputs = [(r['request'], r['visible'], r['screen_enum'], r['original']['native_parameters'])
              for r in recording['comparisons']]
    inputs.append(('WHD_without_1080p', [1920, 720], 4, recording['fallback_720p']['native_parameters']))
    return inputs


def review(plan_path):
    raw = plan_path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PIN:
        raise ValueError('Expected the reviewed public revision 8 display plan')
    chunks = {c['label']: c for c in json.loads(raw)['chunks']}
    inputs = primary_inputs()
    differences = []
    targets = 0
    for name, visible, screen, data in inputs:
        frame = data['frame_width'], data['frame_height']
        original = primary(chunks, visible, frame, screen, 'before_hex')
        recorded = (data['width_margin'], data['height_margin'])
        if original != (recorded, recorded + frame):
            raise AssertionError(f'Original control mismatch in {name}, display {screen}')
        actual = primary(chunks, visible, frame, screen, 'after_hex')
        target = visible == [1920, 720] and screen in (4, 5)
        expected = original
        if target:
            targets += 1
            profile = Profile.panoramic(frame)
            logical = Layout.fit(profile).logical_frame
            expected = ((profile.width_margin, profile.height_margin),
                        (0, logical.height - 720, logical.width, logical.height))
        if actual != expected:
            differences.append({'request': name, 'visible': visible, 'screen_class': screen,
                                'target': target, 'selected_frame': frame, 'margins': actual[0],
                                'expected_hmi': expected[1], 'actual_hmi': actual[1]})
    return {'scope': 'Isolated automatic margin and primary HMI fragments with recorded frame selection',
            'display_plan_sha256': PIN, 'cases': len(inputs), 'target_cases': targets,
            'target_mismatches': sum(d['target'] for d in differences),
            'control_mismatches': sum(not d['target'] for d in differences),
            'differences': differences, 'all_match': not differences,
            'full_list_audit_run': False, 'physical_nac_tested': False, 'installation_verified': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('plan', type=Path, help='External revision 8 automatic_profile_plan.json')
    result = review(parser.parse_args().plan)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result['all_match'] else 1)
