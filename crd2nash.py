#!/usr/bin/env python
# -*- coding: utf-8 -*-
""" Plugin Manager """

import argparse
import re
import sys

from pathlib import Path
from typing import List

FORMATS = ['text', 'chordpro']
KEYS = ['auto', 'c', 'c#', 'db', 'd', 'eb', 'e', 'f', 'f#', 'gb', 'g', 'ab', 'a', 'bb', 'b']
KEYMAPS = {
    'c': ['C', 'D', 'E', 'F', 'G', 'A', 'B'],
    'c#': ['C#', 'D#', 'E#', 'F#', 'G#', 'A#', 'B#'],
    'db': ['Db', 'Eb', 'F', 'Gb', 'Ab', 'Bb', 'C'],
    'd': ['D', 'E', 'F#', 'G', 'A', 'B', 'C#'],
    'eb': ['Eb', 'F', 'G', 'Ab', 'Bb', 'C', 'D'],
    'e': ['E', 'F#', 'G#', 'A', 'B', 'C#', 'D#'],
    'f': ['F', 'G', 'A', 'Bb', 'C', 'D', 'E'],
    'f#': ['F#', 'G#', 'A#', 'B', 'C#', 'D#', 'E#'],
    'gb': ['Gb', 'Ab', 'Bb', 'Cb', 'Db', 'Eb', 'F'],
    'g': ['G', 'A', 'B', 'C', 'D', 'E', 'F#'],
    'ab': ['Ab', 'Bb', 'C', 'Db', 'Eb', 'F', 'G'],
    'a': ['A', 'B', 'C#', 'D', 'E', 'F#', 'G#'],
    'bb': ['Bb', 'C', 'D', 'Eb', 'F', 'G', 'A'],
    'b': ['B', 'C#', 'D#', 'E', 'F#', 'G#', 'A#'],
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
    key_choices = [k for k in KEYMAPS.keys()]
    key_choices.append('auto')
    parser.add_argument(
        "-k", "--key",
        type=str.lower, choices=key_choices,
        default='c',
        help="key of song (default = c)"
    )
    parser.add_argument(
        "-o", "--output",
        type=Path,
        help="output file. Default is same as input but with .nash extension."
    )
    parser.add_argument(
        "-t", "--test",
        type=str,
        help="test converting a chord"
    )
    return parser

def chord_to_nashville(chord: str, keymap: List[str]) -> str:
    # TODO: strip bass note and handle separately

    base_chord = chord.rstrip(''.join(['m', '7', '6', 'sus', '2', '4', 'maj7', '/']))
    try:
        number = ""
        for n, c in enumerate(keymap):
            if c[0] == base_chord[0]: # Letter matches
                number = str(n + 1)
                if '#' in c and not '#' in base_chord:
                    number += 'b'
                if '#' in base_chord and not '#' in c:
                    number += '#'
                if 'b' in c and not 'b' in base_chord:
                    number += '#'
                if 'b' in base_chord and not 'b' in c:
                    number += 'b'
                break

        # No match found, this shouldn't happen (should return exception)
        if not number:
            return('??')

        # need to figure out how to represent this, for now just treat as major
        if 'maj7' in chord:
            return number
            pass

        # Minor - do before any numbers below
        if 'm' in chord:
            number += '-'

        # Note: this ordering is important
        for n in ['6', '7', '2', '4']:
            if n in chord:
                number += f'({n})'  # TODO: better way to represent with ascii?

        # this handles when sus only implies 4th
        if 'sus' in chord and '2' not in number and '4' not in number:
            number += '4'

        # TODO: diminished and augmented

        return number
    
    except ValueError:
        return("??")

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
            for match in re.finditer(r"\[(.*?)\]", line):
                chord = match.group(1)
                print(f"chord found at {match.span()}: {chord}")
                nashville = chord_to_nashville(chord, keymap)
                # TODO: replace
                print(f"conversion: {chord} --> {nashville}")
            outfile.write(line)
            
if __name__ == "__main__":
    parser = init_parser()

    args = parser.parse_args()

    if args.test:
        chord = args.test
        try:
            nashville = chord_to_nashville(chord, KEYMAPS[args.key])
            print(f"conversion: {chord} --> {nashville}")
        except KeyError as e:
            print(f"Key of {args.key.upper()} not supported")
    else:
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
