#!/usr/bin/env python3

# Copyright (c) 2023-2026 Nordic Semiconductor ASA
# SPDX-License-Identifier: Apache-2.0

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path, PurePath

import jsonschema
import yaml
from jsonschema.exceptions import best_match

try:
    from yaml import CSafeLoader as SafeLoader
except ImportError:
    from yaml import SafeLoader


SOC_SCHEMA_PATH = str(Path(__file__).parent / '..' / 'schemas' / 'soc-schema.yaml')
with open(SOC_SCHEMA_PATH) as f:
    soc_schema = yaml.load(f.read(), Loader=SafeLoader)

validator_class = jsonschema.validators.validator_for(soc_schema)
validator_class.check_schema(soc_schema)
soc_validator = validator_class(soc_schema)

SOC_YML = 'soc.yml'

class Systems:
    @staticmethod
    def normalise(input):
        return input.replace("-", "_").upper()

    def __init__(self, folder='', soc_yaml=None):
        self._socs = []

        if soc_yaml is None:
            return

        data = yaml.load(soc_yaml, Loader=SafeLoader)
        errors = list(soc_validator.iter_errors(data))
        if errors:
            sys.exit('ERROR: Malformed soc YAML file: \n'
                        f'{soc_yaml}\n'
                        f'{best_match(errors).message} in {best_match(errors).json_path}')

        for f in data.get('family', []):
            self._socs.append('SOC_FAMILY_' + self.normalise(f['name']))
            for s in f.get('series', []):
                self._socs.append('SOC_SERIES_' + self.normalise(s['name']))
                for soc in s.get('socs', []):
                    self._socs.append('SOC_' + self.normalise(soc['name']))
            for soc in f.get('socs', []):
                self._socs.append('SOC_' + self.normalise(soc['name']))

        for s in data.get('series', []):
            self._socs.append('SOC_SERIES_' + self.normalise(s['name']))
            for soc in s.get('socs', []):
                self._socs.append('SOC_' + self.normalise(soc['name']))

#        for soc in data.get('socs', []):
#            if soc.get('name') is not None:
#                self._socs.append(Soc(soc['name'], [c['name'] for c in soc.get('cpuclusters', [])]))
#            elif soc.get('extend') is not None:
#                self._extended_socs.append(Soc(soc['extend'],
#                                           [c['name'] for c in soc.get('cpuclusters', [])]))
#            else:
#                # This should not happen if schema validation passed
#                sys.exit(f'ERROR: Malformed "socs" section in SoC file: {soc_yaml}\n'
#                         f'SoC entry must have either "name" or "extend" property.')
#        print(self._socs)

    @staticmethod
    def from_file(socs_file):
        '''Load SoCs from a soc.yml file.
        '''
        try:
            with open(socs_file) as f:
                socs_yaml = f.read()
        except FileNotFoundError:
            sys.exit(f'ERROR: socs.yml file not found: {socs_file.as_posix()}')

        return Systems(str(socs_file.parent), socs_yaml)

#    def extend(self, systems):
#        self._families.extend(systems.get_families())
#        self._series.extend(systems.get_series())

#        for es in self._extended_socs[:]:
#            for s in systems.get_socs():
#                if s.name == es.name:
#                    s.extend(es)
#                    self._extended_socs.remove(es)
#                    break
#        self._socs.extend(systems.get_socs())
#
#        for es in systems.get_extended_socs():
#            for s in self._socs:
#                if s.name == es.name:
#                    s.extend(es)
#                    break
#            else:
#                self._extended_socs.append(es)

    def get_defines(self):
        return self._socs

@dataclass
class Soc:
    name: str
    cpuclusters: list[str]

    def extend(self, soc):
        if self.name == soc.name:
            self.cpuclusters.extend(soc.cpuclusters)


def unique_paths(paths):
    # Using dict keys ensures both uniqueness and a deterministic order.
    yield from dict.fromkeys(map(Path.resolve, paths)).keys()


def parse_args():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    add_args(parser)
    return parser.parse_args()


def add_args(parser):
    default_fmt = '{name}'

    parser.add_argument("--soc-root", dest='soc_roots', default=[],
                        type=Path, action='append',
                        help='add a SoC root, may be given more than once')

if __name__ == '__main__':
    args = parse_args()

    yml_files = []
    for root in unique_paths(args.soc_roots):
        yml_files.extend(sorted((root / 'soc').rglob(SOC_YML)))

    for soc_yml in yml_files:
        if soc_yml.is_file():
            defines = Systems.from_file(soc_yml).get_defines()

            for d in defines:
                print(d)
