#!/usr/bin/env python
# -*- coding: utf-8 -*-
""" Plugin Manager """

import argparse
import re
import sys

from pathlib import Path

FORMATS = ['text', 'chordpro']
KEYS = ['auto', 'c', 'c#', 'db', 'd', 'd#', 'eb', 'e', 'f', 'f#', 'gb', 'g', 'g#', 'ab', 'a', 'a#', 'bb', 'b']
KEYMAPS = {
    'c': ['C', 'D', 'E', 'F', 'G', 'A', 'B'],
    'd': ['D', 'E', 'F#', 'G', 'A', 'B', 'C#'],
    'e': ['E', 'F#', 'G#', 'A', 'B', 'C#', 'D#'],
    'f': ['F', 'G', 'A', 'Bb', 'C', 'D', 'E'],
    'g': ['G', 'A', 'B', 'C', 'D', 'E', 'F#'],
    'a': ['A', 'B', 'C#', 'D', 'E', 'F#', 'G#'],
}

class ConvertError(Exception):
    pass

def init_parser():
    parser = argparse.ArgumentParser(description="crd2nash - convert chords to nashville numbers")
    parser.add_argument(
        "file",
        type=Path,
        help="file to convert"
    )
    parser.add_argument(
        "-f", "--format",
        type=str, choices=FORMATS,
        default='chordpro',
        help="format of input file (default = chordpro)"
    )
    parser.add_argument(
        "-k", "--key",
        type=str, choices=KEYS,
        default='c',
        help="key of song (default = c)"
    )
    parser.add_argument(
        "-o", "--output",
        type=Path,
        help="output file. Default is same as input but with .nash extension."
    )
    return parser

def convert_text(input: Path, output: Path, key: str) -> str:
     raise NotImplementedError("Function not supported.")

def convert_chordpro(input: Path, output: Path, key: str) -> str:
    with open(input, 'r') as infile, open(output, 'w') as outfile:
        try:
            keymap = KEYMAPS[key]
        except KeyError:
            raise ConvertError(f"Key '{key}' is not supported.")
        lines = infile.readlines()
        for line in lines:
            # TODO: match and replace
            # need to make sure any 7, m, etc. are handled
            # may need a more comprehensive set of maps to include those,
            # as well as any that aren't in the key.
            # I think we should try this with the key of G only until we get
            # it to work.
            outfile.write(line)
            
if __name__ == "__main__":
    parser = init_parser()

    args = parser.parse_args()

    if not args.output:
        args.output = args.file.with_suffix('.nash')
    print(f"Converting chords in {args.file} to Nashville numbers ", end='')
    if args.key == 'auto':
        print("using the key detected automatically.")
    else:
        print(f"using the key of '{args.key.upper()}'.")
    print(f"Output will be written to {args.output}.")
    try:
        if args.format == 'type':
            convert_text(args.file, args.output, args.key)
        else:
            convert_chordpro(args.file, args.output, args.key)
    except (ConvertError, NotImplementedError, FileNotFoundError) as e:       
        print(f"Error converting file: {e}")
        sys.exit(1)

    print(f"File converted.")
