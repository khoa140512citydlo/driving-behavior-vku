"""Verify and replay one V2.2 ZIP with an isolated server from the extracted copy."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess
import sys
import time
import traceback
from urllib.request import ProxyHandler, build_opener
from zipfile import ZipFile

from .package22 import MANIFEST, release_paths, verify_archive
from .v22 import WEB, OUT, DATA, read, emit, require, sha, verify_originals


def unpack(archive, manifest, dest):
    verify_archive(archive, manifest)
    dest.mkdir(exist_ok=False)
    with ZipFile(archive) as z:
        for info in z.infolist():
            name = info.filename
            rel = PurePosixPath(name)
            require(not rel.is_absolute() and not {'..','.'}.intersection(rel.parts)
                    and ':' not in name and '\\' not in name and not stat.S_ISLNK(info.external_attr >> 16),
                    'Invalid ZIP path')
            target = (dest/rel).resolve()
            require(target.is_relative_to(dest) and not info.is_dir(), 'Unexpected ZIP path')
            target.parent.mkdir(exist_ok=True, parents=True)
            with z.open(info) as source, target.open('xb') as handle:
                shutil.copyfileobj(source,handle)
            if name != MANIFEST:
                require(sha(target)==manifest['files'][name],f'Bad extracted file {name}')
    require(read(dest/MANIFEST)==manifest, 'Bad extracted manifest')
    for filename, expected in manifest['files'].items():
        if filename.startswith('website/public/data/'):
            require(sha(DATA/Path(filename).name)==expected, 'Playwright data differs from ZIP')


def current_time():
    return datetime.now(timezone.utc).isoformat()


def wait_for_server(process, log):
    # The packaged Python server binds port 0 itself. No check-then-bind port race.
    limit = time.monotonic()+20
    while time.monotonic()<limit:
        output = log.read_text(encoding='utf8',errors='replace')
        match = re.search(r'http://127\.0\.0\.1:([0-9]{1,5})/',output)
        if process.poll() is not None:
            raise RuntimeError(f'Packaged server exited early: {output}')
        if match and 1 <= int(match.group(1)) <= 65535:
            return f'http://127.0.0.1:{match.group(1)}'
        time.sleep(.05)
    raise TimeoutError(f'Packaged server startup timed out, see {log}')


def check_launch(directory, evidence, manifest, result):
    app = (directory/'unpacked/website').resolve()
    node = shutil.which('node')
    require(node, 'Missing Node.js for the development-side Playwright tests')
    args = [str(Path(sys.executable).resolve()),'-I','-B','-u',str(app/'serve.py'),'--port','0']
    cli = WEB/'node_modules/@playwright/test/cli.js'
    suite = [str(Path(node).resolve()),str(cli),'test','--output',str(directory/'playwright-unpacked')]
    server_log = directory/'unpacked-server.log'
    with server_log.open('xb') as stream:
        server = subprocess.Popen(args, cwd=app, stdout=stream,stderr=subprocess.STDOUT)
    result.update(server_command=args, server_pid=server.pid, browser_command=suite)
    try:
        url = wait_for_server(server, server_log)
        result['url'] = url
        print('Running from',app,'at',url,flush=True)
        # Confirm both halves of the Vite distribution are served by this process.
        http = build_opener(ProxyHandler({}))
        for uri in ('/','/data/index.json','/data/lab.json','/data/v22.json'):
            source = 'website/dist/index.html' if uri=='/' else 'website/public'+uri
            with http.open(url+uri,timeout=10) as res:
                require(res.geturl()==url+uri and sha256(res.read()).hexdigest()==manifest['files'][source],
                        f'Wrong server or payload at {uri}')
        env = dict(os.environ, V22_PACKAGED='1', DRIVING_TEST_URL=url, V22_EVIDENCE_DIR=str(evidence))
        # Each Playwright suite installs a context route blocking all origins except
        # DRIVING_TEST_URL. Reads of local source tables are checked at unpack time.
        tested = subprocess.run(suite, cwd=WEB, env=env)
        result['playwright_exit_code'] = tested.returncode
        require(server.poll() is None,'Packaged server stopped during tests')
        return tested.returncode
    finally:
        if server.poll() is None:
            server.terminate()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait(timeout=10)
        result['server_stopped'] = server.poll() is not None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--revision',type=int,default=0)
    parser.add_argument('--run-id',default=datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S_%f'))
    args = parser.parse_args()
    require(re.fullmatch(r'[A-Za-z0-9_-]{1,80}',args.run_id),'Invalid verification ID')
    archive,receipt = release_paths(args.revision)
    run = (OUT/'runs'/args.run_id).resolve()
    evidence = (WEB/'evidence/v22'/args.run_id/'unpacked').resolve()
    require(run.is_relative_to(OUT.resolve()) and evidence.is_relative_to((WEB/'evidence/v22').resolve()),
            'Verification output outside designated folders')
    run.mkdir(parents=True,exist_ok=True)
    report = run/'unpacked.json'
    require(not report.exists() and not (run/'unpacked').exists(), 'Choose a fresh verification ID')
    result = dict(started=current_time(),archive=archive.name,version='2.2',evidence=str(evidence),
                  status='failed',exit_code=1)
    tic = time.perf_counter()
    try:
        record = read(receipt)
        require(record['archive']==archive.name and record['version']=='2.2','Wrong release receipt')
        result['sha256'] = sha(archive)
        require(result['sha256']==record['sha256'], 'ZIP digest mismatch')
        verify_originals()
        unpack(archive,record['manifest'],run/'unpacked')
        evidence.mkdir(parents=True,exist_ok=False)
        code = check_launch(run,evidence,record['manifest'],result)
        require(sha(archive)==result['sha256'],'ZIP changed during test')
        verify_originals()
        result['screenshots'] = {p.name:sha(p) for p in evidence.glob('*.png')}
        if code==0:
            require(result['screenshots'],'No independent screenshots of extracted app')
            result['status'] = 'passed'
        result['exit_code'] = code
        return code
    except BaseException:
        result['error'] = traceback.format_exc()
        raise
    finally:
        result.update(ended=current_time(),seconds=time.perf_counter()-tic)
        emit(report,result)
        print('Unpacked verification:',report, result['status'],flush=True)


if __name__=='__main__':
    sys.exit(main())

