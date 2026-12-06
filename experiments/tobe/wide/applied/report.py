"""Build review tables and real assembler inputs from two measured JSON runs."""
import argparse
import csv
import json
from pathlib import Path
from .programs import kernels, fft, audio_block


def export(old, rows, dest):
    dest.mkdir(parents=True,exist_ok=True)
    with (dest/'form-usage.csv').open('w',newline='') as file:
        writer=csv.writer(file)
        writer.writerow(['wire_key','mnemonic','original_retired','applied_primary_retired',
                         'applied_kernel_count','applied_kernels','alternative_retired'])
        for key,entry in old['form_usage'].items():
            uses=[r['name'] for r in rows if r['retired'].get(key)]
            alternatives=sum(r[col].get(key,0) for r in rows for col in ('baseline_retired','short_guard_retired') if col in r)
            writer.writerow([key,entry['name'],entry['retired'],sum(r['retired'].get(key,0) for r in rows),
                             len(uses),' '.join(uses),alternatives])
    with (dest/'kernel-comparison.csv').open('w',newline='') as file:
        writer=csv.writer(file)
        writer.writerow(['kernel','cases','primary_bytes','alternative_bytes','short_guard_bytes',
                         'mean_primary_retired','mean_alternative_retired','mean_short_guard_retired',
                         'guard_executed','guard_skipped','fft_max_abs_error'])
        for r in rows:
            means=[sum(r[k].values())/r['cases'] if r.get(k) else '' for k in
                   ('retired','baseline_retired','short_guard_retired')]
            writer.writerow([r['name'],r['cases'],r['bytes'],r['baseline_bytes'],r.get('short_guard_bytes'),
                             *means,r['guard'].get('execute',''),r['guard'].get('skip',''),r.get('worst_abs_error','')])
    folder=dest/'assembly';folder.mkdir(exist_ok=True)
    for k in kernels:
        for name,body in [(k.name,k.code),(k.name+'-baseline',k.baseline),(k.name+'-short-guard',k.short_guard)]:
            if body:(folder/(name+'.zlx')).write_text(body+'\n')
    (folder/'biquad_block64.zlx').write_text(audio_block(64)+'\n')
    for n in (8,16):
        for w in (32,64):
            (folder/f'fft{n}_fp{w}.zlx').write_text(fft(n,w)+'\n')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('original',type=Path);parser.add_argument('applied',type=Path);parser.add_argument('out',type=Path)
    a=parser.parse_args()
    export(json.loads(a.original.read_text()),json.loads(a.applied.read_text()),a.out)
