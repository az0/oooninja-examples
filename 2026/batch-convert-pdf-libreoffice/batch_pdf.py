#!/usr/bin/env python3
"""Convert a directory of trusted office documents to PDF on Linux."""

import argparse
from collections import Counter
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile

FORMATS = {'.odt', '.doc', '.docx', '.rtf', '.ods', '.xls', '.xlsx',
           '.odp', '.ppt', '.pptx'}
BATCH_SIZE = 32


def convert(files, staging, profile):
    """Stop the entire private LibreOffice process group on timeout."""
    cmd = ['libreoffice', '-env:UserInstallation=' + profile.as_uri(),
           '--headless', '--convert-to', 'pdf', '--outdir', staging, *files]
    with subprocess.Popen(cmd, start_new_session=True) as process:
        try:
            return process.wait(timeout=300)
        except (subprocess.TimeoutExpired, KeyboardInterrupt):
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            raise


def publish(pdf, output):
    """Require a readable PDF and atomically refuse existing destinations."""
    if not pdf.is_file() or pdf.is_symlink():
        raise ValueError('missing PDF')
    subprocess.run(['qpdf', '--check', pdf], check=True,
                   stdout=subprocess.DEVNULL, timeout=60)
    os.link(pdf, output / pdf.name)


def run(source, output):
    files = sorted(p for p in source.iterdir()
                   if p.suffix.lower() in FORMATS and not p.is_symlink()
                   and p.is_file() and not p.name.startswith(('~$', '.~lock.')))
    if not files:
        print('No supported documents found.', file=sys.stderr)
        return 1

    output.mkdir(parents=True, exist_ok=True)
    names = Counter(p.stem for p in files)
    pending = []
    for path in files:
        target = output / path.with_suffix('.pdf').name
        if names[path.stem] > 1:
            print(f'Conflicting name: {path.name!r}', file=sys.stderr)
        elif target.exists() or target.is_symlink():
            print(f'Already exists: {target.name!r}', file=sys.stderr)
        else:
            pending.append(path)

    failed = len(pending) != len(files)
    saved = 0
    with tempfile.TemporaryDirectory() as work:
        profile = Path(work).resolve() / 'profile'
        for i in range(0, len(pending), BATCH_SIZE):
            batch = pending[i:i + BATCH_SIZE]
            with tempfile.TemporaryDirectory(dir=output) as stage:
                try:
                    status = convert(batch, Path(stage), profile)
                except subprocess.TimeoutExpired:
                    print(f'Timeout, discarding batch starting at {batch[0].name!r}',
                          file=sys.stderr)
                    return 1
                if status:
                    print(f'LibreOffice exited with {status}', file=sys.stderr)
                    failed = True
                for path in batch:
                    pdf = Path(stage) / path.with_suffix('.pdf').name
                    try:
                        publish(pdf, output)
                    except (OSError, ValueError, subprocess.SubprocessError) as exc:
                        print(f'Failed {path.name!r}: {exc}', file=sys.stderr)
                        failed = True
                    else:
                        saved += 1
                        print(f'Saved {pdf.name!r}')
    print(f'Saved {saved} of {len(files)} documents')
    return int(failed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='input folder, top level only')
    parser.add_argument('output', type=Path, help='PDF folder, no overwrites')
    args = parser.parse_args()
    for program in ('libreoffice', 'qpdf'):
        if not shutil.which(program):
            parser.error(f'{program} is required')
    try:
        return run(args.source.absolute(), args.output.absolute())
    except OSError as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    sys.exit(main())
