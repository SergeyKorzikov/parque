"""Verify identity, order and selective predictions against local exports."""
import json
import sys
from pathlib import Path
from vision import load


def compare(path, *files):
    test = load(path, lambda data: None)['B']
    expected = [(key, label) for key, _, label, _ in test]
    for filename in files:
        matrix = [[0, 0, 0], [0, 0, 0]]
        with open(filename, encoding='utf8') as stream:
            for (key, label), line in zip(expected, stream, strict=True):
                row = json.loads(line)
                day, clock, slot = key.split('_')
                if (row['parkingId'], row['captureLocal']) != ('B:'+slot, day+'_'+clock):
                    raise ValueError(key)
                matrix[label][['free', 'occupied', 'unknown'].index(row['status'])] += 1
        print(Path(filename).name, len(test), matrix)


if __name__ == '__main__':
    compare(*sys.argv[1:])
