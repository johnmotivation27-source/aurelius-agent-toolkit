"""Command line: deterministic JSON output, no network or skill execution."""
import argparse
import json
import sys
from pathlib import Path
from . import __version__
from .core import InputError, regular_bytes, lint, snapshot, diff
from .evaluate import suite_id, compare


def unique(pairs):
    result={}
    for k,v in pairs:
        if k in result: raise InputError('Duplicate JSON object key.')
        result[k]=v
    return result


def read_json(path):
    try:
        return json.loads(regular_bytes(path).decode('utf8'),object_pairs_hook=unique,parse_constant=lambda _: (_ for _ in ()).throw(InputError('Non-finite JSON number.')))
    except (UnicodeError,json.JSONDecodeError,RecursionError) as exc: raise InputError('Invalid JSON input.') from exc


def output(value, path=None):
    body=json.dumps(value,indent=2,ensure_ascii=True,allow_nan=False,sort_keys=True)+'\n'
    if path:
        try:
            with path.open('x',encoding='utf8') as file: file.write(body)
        except OSError as exc: raise InputError('Cannot create report; existing files are never overwritten.') from exc
    else: print(body,end='')


def main(argv=None):
    parser=argparse.ArgumentParser(prog='aurelius',description='Offline review gates for agent skills.')
    parser.add_argument('--version',action='version',version=__version__)
    sub=parser.add_subparsers(dest='command',required=True)
    l=sub.add_parser('lint'); l.add_argument('skill',type=Path); l.add_argument('--strict',action='store_true')
    s=sub.add_parser('snapshot'); s.add_argument('skill',type=Path); s.add_argument('--out',type=Path)
    d=sub.add_parser('diff'); d.add_argument('before',type=Path); d.add_argument('after',type=Path)
    i=sub.add_parser('suite-id'); i.add_argument('suite',type=Path)
    c=sub.add_parser('compare'); c.add_argument('suite',type=Path); c.add_argument('baseline',type=Path); c.add_argument('candidate',type=Path)
    args=parser.parse_args(argv)
    try:
        if args.command=='lint':
            report=lint(args.skill); output(report)
            return int(not report['ok'] or (args.strict and bool(report['findings'])))
        if args.command=='snapshot':
            if args.out and args.out.resolve().is_relative_to(args.skill.resolve()): raise InputError('Store manifests outside the skill directory.')
            output(snapshot(args.skill),args.out); return 0
        if args.command=='diff': output(diff(read_json(args.before),read_json(args.after))); return 0
        if args.command=='suite-id': output({'suite_id':suite_id(read_json(args.suite))}); return 0
        if args.command=='compare':
            report=compare(read_json(args.suite),read_json(args.baseline),read_json(args.candidate)); output(report)
            return int(report['verdict'] in {'regressed','insufficient'})
    except (InputError,OSError,RecursionError,ValueError) as exc:
        # Do not echo arbitrary JSON contents or input filenames in errors.
        print(json.dumps({'error':str(exc) if isinstance(exc,InputError) else 'Invalid input or filesystem error.'}),file=sys.stderr)
        return 2
    return 2

if __name__=='__main__': raise SystemExit(main())
