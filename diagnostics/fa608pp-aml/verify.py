"""Offline checks for the AML classifier and optional probe inputs."""
import argparse
import hashlib
import re
import subprocess
from pathlib import Path
from zipfile import ZipFile

from classify import classify


def verify_probe(archive, module, kernel, probe_object):
    # Validate the table offsets against the saved bytecode, not a new AML evaluation.
    root=bytes.fromhex('5c 2f 04')+b'_SB_PCI0GPP0'
    with ZipFile(archive) as z:
        aml=z.read('tables/SSDT4')
    assert hashlib.sha256(aml).hexdigest()=='f408a011027c18aca08848b33a55dcb1aa20f94ab21d3beb049638ebf31b17ef'
    for start,length,name,sites in [
        (0x151e,0x3e,b'_PS0',[(9,b'DGPS\0')]),
        (0xda0,0x277,b'_ON_',[(0x4d,b'GSTA\0'),(0x7d,root+b'TDGC\1'),
                               (0x94,root+b'DGCX\x0a\3'),(0xc5,root+b'DGCX\x0a\4')])]:
        lead=aml[start+1]
        count=lead>>6
        size=(lead&15)+sum(aml[start+2+i]<<(4+8*i) for i in range(count))
        body=start+2+count+5
        assert aml[start]==0x14 and aml[body-5:body-1]==name and start+1+size-body==length
        for off,argument in sites:
            assert aml[body+off:body+off+1+len(argument)]==b'\x93'+argument
            if off in (9,0x4d):
                assert aml[body+off-1]==0x92
    imports={s.split()[-1] for s in subprocess.check_output(['nm','-u',module],text=True).splitlines()}
    exports={s.split()[1] for s in (kernel/'Module.symvers').read_text().splitlines()}
    assert imports<=exports and 'register_fprobe_syms' in imports
    assert not any(re.search(r'(?:pci_read|ioread|acpi_evaluate|ec_read|acpi_ex_resolve)',n) for n in imports)
    objects=[kernel/'drivers/acpi/acpica/exoparg2.o', probe_object]
    for t in ('acpi_walk_state','acpi_namespace_node','acpi_object_integer','acpi_object_method','acpi_parse_obj_common'):
        descriptions=[subprocess.check_output(['pahole','-F','dwarf','-C',t,f]) for f in objects]
        assert b'size:' in descriptions[0] and descriptions[0]==descriptions[1]
    print('PASS: 5 AML sites, 5 private E7 layouts, module imports')


def verify_classifier():
    start='device_pm_callback_start: nvidia 0000:01:00.0, parent: 0000:00:01.1, noirq bus [resume]'
    end='acpi_power_path: PEGP _PS0 state=0 ret=0'
    pm='pci_power_up_pmcsr: 0000:01:00.0 state=3 platform_ret=0 config_ret=0 pmcsr=0xffff'
    st='overrun: 0\ncommit overrun: 0\ndropped events: 0\n'*32
    def example(seq):
        rows=[start,*[f'aml_compare: offset=0x{o:x} lhs=0x{a:x} rhs=0x{b:x}' for o,a,b in seq],end,pm]
        return f'# entries-in-buffer/entries-written: {len(rows)}/{len(rows)}\n'+''.join(
            f' kworker/1:2-39 [019] ..... 125.004000: {row}\n' for row in rows)
    A=[(9,0,0)]
    B=[(9,1,0),(77,1,0)]
    pon=[(9,1,0),(77,0,0),(125,0,1)]
    C=[(9,1,0),(77,0,0),(125,1,1),(148,2,3),(197,2,4)]
    for seq,out in ((A,'A'),(B,'B'),(pon,'PON'),(C,'C'),(C[:-1],'indeterminate'),(C[:3]+[(148,3,3)],'indeterminate'),
                    (C[:-1]+[(197,0,4)],'indeterminate'),([],'indeterminate')):
        assert classify(example(seq),st,st,0,0)==out
    for args in [(example(A).replace('_PS0 state=0 ret=0','_PS0 state=0 ret=1'),st,st,0,0),
                 (example(A),st,st,0,1),(example(A),st,st.replace('overrun: 0','overrun: 1',1),0,0),
                 (example(A).replace('4/4','4/7'),st,st,0,0),
                 (example(A).replace('-39 [019] ..... 125.004000: aml_compare','-40 [019] ..... 125.004000: aml_compare'),st,st,0,0)]:
        assert classify(*args)=='indeterminate'
    print('PASS: A/B/C/PON, conflicting or incomplete samples, loss, wrong task, failed _PS0')


def main():
    if not __debug__:
        raise SystemExit("Run without -O to keep the verification assertions enabled.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--probe-inputs", nargs=4, type=Path,
                        metavar=("ACPI_ZIP", "PROBE_KO", "E7_BUILD", "PROBE_OBJECT"))
    args = parser.parse_args()
    if args.probe_inputs:
        verify_probe(*args.probe_inputs)
    verify_classifier()


if __name__ == "__main__":
    main()
