#!/usr/bin/env python
# -*- coding: utf-8 -*-
""" Plugin Manager """

import argparse
import re
import sys

from pathlib import Path
from typing import Tuple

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
        "input",
        type=Path,
        help="input file or directory to convert"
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
        default='auto',
        help="key of song. Default is 'auto', which uses first chord as key."
    )
    parser.add_argument(
        "-o", "--output",
        type=Path,
        help="output file. Default is same as input but with .nash extension. For bulk conversions, "
             "argument is the name of the destination directory, and the files will retain the original "
             "base name with _nashville appended. In this case the default output is the input directory"
             "with '_nashville' appended to it. "
    )
    parser.add_argument(
        "-t", "--test",
        type=str,
        help="test converting a chord"
    )
    parser.add_argument(
        "-n", "--nolyrics",
        action="store_true",
        help="do not include lyrics in output"
    )
    parser.add_argument(
        "-d", "--debug",
        action="store_true",
        help="run in debug mode"
    )
    return parser

def get_relative_major(base_chord: str) -> str:
    # get the third and flatten it:
    for k, v in KEYMAPS.items():
        if v[5].lower() == base_chord.lower():
            return k.lower()
    raise ConvertError("Key error - Could not determine relative major.")

def chord_to_nashville(chord: str, key: str) -> Tuple[str, str]:

    def _get_number(_chord, keymap):
        for n, c in enumerate(keymap):
            if c[0] == _chord[0]: # Letter matches
                number = str(n + 1)
                if '#' in c and not '#' in _chord:
                    number += 'b'
                if '#' in _chord and not '#' in c:
                    number += '#'
                if 'b' in c and not 'b' in _chord:
                    number += '#'
                if 'b' in _chord and not 'b' in c:
                    number += 'b'
                return number
        return 'None'

    bass_note = ""
    if '/' in chord:
        chord, _, bass_note = chord.partition("/")

    # determine if this is a minor chord
    minor = 'm' in chord and not 'dim' in chord and not 'maj' in chord

    # strip words and non-accent symbols out
    base_chord = chord.rstrip(
        ''.join(['sus', 'm', 'min', 'maj', 'dim', 'aug', 'm', 'add', '7', '6', '2', '4', '11', '13', '+'])
    )

    # determine_key if auto
    if key == 'auto':
        if minor:
            key = get_relative_major(base_chord)
        else:
            key = base_chord.lower()
    try:
        number = _get_number(base_chord, KEYMAPS[key])
        # No match found, this shouldn't happen (should return exception)
        if not number:
            return '?', key

        # need to figure out how to represent this, for now just treat as major
        if 'maj7' in chord:
            return number, key

        # Minor/diminished/augmented - do before any numbers below
        if minor:
            number += '-'
        elif 'dim' in chord:
            number += '*'  # todo - make a degree sign:
        elif 'aug' in chord or '+' in chord:
            number += '+' 

        # Note: this ordering is important
        for n in ['6', '7', '2', '4']:
            if n in chord:
                number += f'({n})'  # TODO: better way to represent with ascii?

        for n in ['9', '11', '13']:
            if n in chord:              
                if 'add' in chord:
                    number += '&'
                number += f'({n})'

        # this handles when sus only implies 4th
        if 'sus' in chord and '2' not in number and '4' not in number:
            number += '(4)'

        # Add bass note:
        if bass_note:
            bass_number = f"/{_get_number(bass_note, KEYMAPS[key])}" or "?"
            number += bass_number

        return number, key
    
    except (KeyError, ValueError, IndexError):
        return "??", key

def convert_text(input: Path, output: Path, key: str) -> str:
     raise NotImplementedError("Function not supported.")

def convert_chordpro(input: Path, output: Path, key: str, replace_inline: bool, debug: bool) -> str:
    with open(input, 'r') as infile, open(output, 'w') as outfile:
        if key != 'auto':
            try:
                keymap = KEYMAPS[key]
            except KeyError:
                raise ConvertError(f"Key '{key}' is not supported.")
        lines = infile.readlines()

        # Chordpro files must start with title tag
        if not lines[0].startswith("{t"):
            raise ConvertError("File is not a Chordpro file.")

        # Process each line
        for line in lines:
            # Check for tag and process
            tagstr = re.search(r"\{(.+:.+)\}", line)
            if tagstr:                
                if debug or True:
                    print(f"Tag Found: {tagstr.group(0)}. ", end='')
                taglist = tagstr.group(0).split(':')
                tag = taglist[0].rstrip()
                value = taglist[1].lstrip()
                if debug or True:
                    print(f"tag = {tag}, value = {value}")
            if key == 'auto' and tag == 'key':
                key = value.lower()
               
            newline = ""
            replacements = []
            for match in re.finditer(r"\[(.*?)\]", line):
                chord = match.group(1)
                if debug:
                    print(f"chord {chord} found at {match.span()}: ", end="")
                nashville, key = chord_to_nashville(chord, key)
                if debug:
                    print(f"converted to {nashville}")
                replacements.append(f"{nashville}")
            if replace_inline:
                if replacements:
                    repl_iter = iter(replacements)
                    newline = re.sub(r"\[(.*?)\]", lambda match: f"[{next(repl_iter)}]", line)
                else:
                    newline = line
            else:
                if line.startswith("{"):
                    newline = line
                elif replacements:
                    newline = f"{'   '.join([r for r in replacements])}\n"
            if newline:
                outfile.write(newline)

if __name__ == "__main__":
    parser = init_parser()

    args = parser.parse_args()

    if args.test:
        chord = args.test
        if args.key == 'auto':
            print("Error: You must specify a key")
            sys.exit(1)
        try:
            nashville = chord_to_nashville(chord, args.key)
            print(f"{chord} converted to --> {nashville}")
        except KeyError as e:
            print(f"Key of {args.key.upper()} not supported")
    else:
        if not args.output:
            args.output = args.input.with_stem(f"{args.input.stem}_nashville")
        print(f"Converting chords in {args.input} to Nashville numbers ", end='')
        if args.key == 'auto':
            print("using the key detected automatically.")
        else:
            print(f"using the key of '{args.key.upper()}'.")
        print(f"Output will be written to {args.output}.")
        error = False
        bulk_convert = not args.input.is_file()
        try:
            if bulk_convert:
                files = [p for p in args.input.iterdir() if p.is_file()]
                args.output.mkdir(exist_ok=True)
                for file in files:
                    try:
                        filename = file.with_stem(f"{file.stem}_nashville").name
                        output = Path(args.output / filename)
                        if args.debug:
                            print(f"Input file: {file}. Output file: {output}")
                        if args.format == 'type':
                            convert_text(args.input, args.output, args.key)
                        else:
                            convert_chordpro(file, output, args.key, not args.nolyrics, args.debug)
                        print(f"{file} converted.{'\n' if args.debug else ''}")
                    except (ConvertError, UnicodeDecodeError, NotImplementedError, FileNotFoundError, ConvertError) as e:       
                        print(f"Error converting {file}: {e}\n")
            else:
                try:
                    if args.format == 'type':
                        convert_text(args.input, args.output, args.key)
                    else:
                        convert_chordpro(args.input, args.output, args.key, not args.nolyrics)
                    print(f"File converted.\n")
                    
                except (NotImplementedError, FileNotFoundError, ConvertError) as e:       
                    print(f"Error converting file: {e}\n")
                    sys.exit(1)

        except (NotImplementedError, FileNotFoundError) as e:       
            print(f"Error converting file(s): {e}\n")
            sys.exit(1)
