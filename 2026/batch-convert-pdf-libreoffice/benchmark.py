#!/usr/bin/env python3
"""Compare three strategies for converting eight copies of an ODT on Linux."""

import argparse
import csv
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
import statistics
import subprocess
import sys
import tempfile
from time import perf_counter


def convert(profile, files, output):
    subprocess.run(['libreoffice', '-env:UserInstallation=' + profile.as_uri(),
                    '--headless', '--convert-to', 'pdf', '--outdir', output, *files],
                   stdout=subprocess.DEVNULL, check=True, timeout=300)


def pages(pdf):
    subprocess.run(['qpdf', '--check', pdf], check=True, stdout=subprocess.DEVNULL)
    return int(subprocess.check_output(['qpdf', '--show-npages', pdf]))


def measure(mode, profiles, files, output, expected):
    output.mkdir()
    start = perf_counter()
    if mode == 'serial':
        for file in files:
            convert(profiles[0], [file], output)
    elif mode == 'batch':
        convert(profiles[0], files, output)
    else:
        with ThreadPoolExecutor(2) as pool:
            list(pool.map(convert, profiles, [files[:4], files[4:]], [output, output]))
    elapsed = perf_counter() - start
    for file in files:
        pdf = output / file.with_suffix('.pdf').name
        count = pages(pdf)
        if count != expected:
            raise ValueError(f'{pdf.name}: expected {expected} pages, got {count}')
    return elapsed


def benchmark(source, root, rounds):
    files = [root / f'report {i}.odt' for i in range(1, 9)]
    for file in files:
        shutil.copyfile(source, file)
    profiles = [root / 'profile0', root / 'profile1']
    for profile, file in zip(profiles, files):
        convert(profile, [file], root)
    expected = pages(files[0].with_suffix('.pdf'))
    print(f'{expected} pages per document', file=sys.stderr)
    modes = ['serial', 'batch', 'two_workers']
    results = {m: [] for m in modes}
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['round', 'first_method', *(m + '_seconds' for m in modes)])
    for index in range(1, rounds + 1):
        for mode in modes:
            output = root / f'{index}-{mode}'
            results[mode].append(measure(mode, profiles, files, output, expected))
        writer.writerow([index, modes[0], *(f'{v[-1]:.3f}' for v in results.values())])
        sys.stdout.flush()
        modes = modes[1:] + modes[:1]
    for method, values in results.items():
        print(f'{method} median: {statistics.median(values):.3f} s', file=sys.stderr)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('document', type=Path, help='a trusted Writer .odt file')
    parser.add_argument('--rounds', type=int, default=6)
    args = parser.parse_args()
    if args.rounds < 1 or args.document.suffix.lower() != '.odt':
        parser.error('Supply an ODT and a positive number of rounds.')
    with tempfile.TemporaryDirectory() as work:
        benchmark(args.document, Path(work).resolve(), args.rounds)
