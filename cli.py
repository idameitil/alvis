#!/usr/bin/env python3
"""
Alvis CLI — generate conservation SVGs from the command line.

Simple mode (single group):
    alvis hba.fasta -t 95 -o result.svg
    alvis hba.fasta -t 95 --pdb 1A3N.pdb --chain A -o result.svg

Config mode (multiple groups):
    alvis --config config.json
    alvis --config config.json -o result.svg
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import tempfile
import uuid
import warnings

warnings.filterwarnings('ignore', module='Bio')

from models.types import PdbInfo, GroupConfig
from models.session import Session, parse_pdb_chains, _scan_fasta
from models.analysis import build_result


def _copy_to_session(src_path, session_temp_dir, subdir=None):
    """Copy a file into the session temp dir. Returns the filename."""
    basename = os.path.basename(src_path)
    if subdir:
        dest_dir = os.path.join(session_temp_dir, subdir)
        os.makedirs(dest_dir, exist_ok=True)
    else:
        dest_dir = session_temp_dir
    dest = os.path.join(dest_dir, basename)
    shutil.copy2(src_path, dest)
    return basename


def _resolve_path(path, base_dir):
    """Resolve a path relative to base_dir if not absolute."""
    if os.path.isabs(path):
        return path
    return os.path.join(base_dir, path)


def _build_pdb_info(pdb_path, chain_id, session_temp_dir):
    """Copy PDB into session and build a PdbInfo object."""
    pdb_filename = _copy_to_session(pdb_path, session_temp_dir, subdir='pdb')
    pdb_dest = os.path.join(session_temp_dir, 'pdb', pdb_filename)
    chains = parse_pdb_chains(pdb_dest)

    if not chains:
        print(f"Warning: no protein chains found in {pdb_path}", file=sys.stderr)
        return None

    chain_sequence = None
    if chain_id:
        for c in chains:
            if c.id == chain_id:
                chain_sequence = c.sequence
                break
        if chain_sequence is None:
            available = ', '.join(c.id for c in chains)
            print(f"Warning: chain '{chain_id}' not found in {pdb_path}. "
                  f"Available: {available}", file=sys.stderr)
            return None
    else:
        chain_id = chains[0].id
        chain_sequence = chains[0].sequence

    return PdbInfo(
        filename=pdb_filename,
        chain_id=chain_id,
        chain_sequence=chain_sequence,
        available_chains=chains,
    )


def run_simple(args):
    """Run in simple mode: single FASTA file."""
    fasta_path = os.path.abspath(args.fasta)
    if not os.path.exists(fasta_path):
        print(f"Error: FASTA file not found: {fasta_path}", file=sys.stderr)
        sys.exit(1)

    session = Session(id=str(uuid.uuid4()), temp_dir=tempfile.mkdtemp())

    try:
        fasta_filename = _copy_to_session(fasta_path, session.temp_dir)
        num_seq, aln_len = _scan_fasta(os.path.join(session.temp_dir, fasta_filename))

        pdb_info = None
        if args.pdb:
            pdb_path = os.path.abspath(args.pdb)
            if not os.path.exists(pdb_path):
                print(f"Error: PDB file not found: {pdb_path}", file=sys.stderr)
                sys.exit(1)
            pdb_info = _build_pdb_info(pdb_path, args.chain, session.temp_dir)

        name = args.name or os.path.splitext(fasta_filename)[0]

        session.groups[fasta_filename] = GroupConfig(
            filename=fasta_filename,
            threshold=args.threshold,
            pdb=pdb_info,
            num_sequences=num_seq,
            alignment_length=aln_len,
            display_name=name,
        )

        result = build_result(session)

        output = args.output or 'alvis_output.svg'
        with open(output, 'w') as f:
            f.write(result.svg)

        print(f"SVG written to {output}")

        if result.warnings:
            for w in result.warnings:
                print(f"Warning: {w}", file=sys.stderr)

    finally:
        session.cleanup()


def run_config(args):
    """Run in config mode: JSON configuration file."""
    config_path = os.path.abspath(args.config)
    if not os.path.exists(config_path):
        print(f"Error: config file not found: {config_path}", file=sys.stderr)
        sys.exit(1)

    config_dir = os.path.dirname(config_path)

    with open(config_path) as f:
        config = json.load(f)

    session = Session(id=str(uuid.uuid4()), temp_dir=tempfile.mkdtemp())

    try:
        groups = config.get('groups', [])
        if not groups:
            print("Error: config must contain at least one group", file=sys.stderr)
            sys.exit(1)

        for group in groups:
            fasta_path = _resolve_path(group['fasta'], config_dir)
            if not os.path.exists(fasta_path):
                print(f"Error: FASTA file not found: {fasta_path}", file=sys.stderr)
                sys.exit(1)

            fasta_filename = _copy_to_session(fasta_path, session.temp_dir)
            num_seq, aln_len = _scan_fasta(
                os.path.join(session.temp_dir, fasta_filename)
            )

            pdb_info = None
            if 'pdb' in group:
                pdb_path = _resolve_path(group['pdb'], config_dir)
                if not os.path.exists(pdb_path):
                    print(f"Error: PDB file not found: {pdb_path}", file=sys.stderr)
                    sys.exit(1)
                pdb_info = _build_pdb_info(
                    pdb_path, group.get('chain'), session.temp_dir
                )

            name = group.get('name') or os.path.splitext(fasta_filename)[0]
            threshold = group.get('threshold', 95.0)
            rep_index = group.get('representative')
            if rep_index is not None:
                rep_index = rep_index - 1  # config is 1-indexed, internal is 0-indexed

            session.groups[fasta_filename] = GroupConfig(
                filename=fasta_filename,
                threshold=threshold,
                pdb=pdb_info,
                representative_index=rep_index,
                num_sequences=num_seq,
                alignment_length=aln_len,
                display_name=name,
            )

        # Cross-conservation alignment
        if 'cross_alignment' in config:
            cross_path = _resolve_path(config['cross_alignment'], config_dir)
            if not os.path.exists(cross_path):
                print(f"Error: cross-alignment file not found: {cross_path}",
                      file=sys.stderr)
                sys.exit(1)
            cross_filename = _copy_to_session(cross_path, session.temp_dir)
            session.all_fasta = cross_filename

        if 'cross_threshold' in config:
            session.cross_threshold = config['cross_threshold']

        result = build_result(session)

        output = args.output or config.get('output', 'alvis_output.svg')
        with open(output, 'w') as f:
            f.write(result.svg)

        print(f"SVG written to {output}")

        if result.warnings:
            for w in result.warnings:
                print(f"Warning: {w}", file=sys.stderr)

    finally:
        session.cleanup()


def main():
    parser = argparse.ArgumentParser(
        prog='alvis',
        description='Visualize amino acid conservation across protein sequence alignments.',
    )

    parser.add_argument('fasta', nargs='?',
                        help='FASTA alignment file (simple mode)')
    parser.add_argument('-c', '--config',
                        help='JSON configuration file (config mode)')
    parser.add_argument('-t', '--threshold', type=float, default=95.0,
                        help='Conservation threshold in %% (default: 95)')
    parser.add_argument('-o', '--output',
                        help='Output SVG file (default: alvis_output.svg)')
    parser.add_argument('--pdb',
                        help='PDB file for secondary structure annotation')
    parser.add_argument('--chain',
                        help='PDB chain ID (default: first chain)')
    parser.add_argument('--name',
                        help='Display name for the alignment')

    args = parser.parse_args()

    if args.config:
        if args.fasta:
            parser.error('Cannot use both a FASTA file and --config')
        run_config(args)
    elif args.fasta:
        run_simple(args)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == '__main__':
    main()
