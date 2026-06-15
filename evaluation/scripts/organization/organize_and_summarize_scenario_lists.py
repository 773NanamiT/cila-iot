#!/usr/bin/env python3
import argparse
import os
import re
import csv
from collections import Counter, defaultdict
import shutil

SCENARIO_RE = re.compile(r's\d{3}')


def read_scenarios_from_txt(path):
    try:
        text = open(path, 'r', encoding='utf-8').read()
    except Exception:
        return []
    found = SCENARIO_RE.findall(text)
    return found


def ensure_dir(p):
    if not os.path.exists(p):
        os.makedirs(p, exist_ok=True)


def main(base_dir, top_n=50):
    base_dir = os.path.abspath(base_dir)
    if not os.path.isdir(base_dir):
        print(f"Base dir not found: {base_dir}")
        return

    # collect method folders
    methods = [d for d in os.listdir(base_dir) if os.path.isdir(os.path.join(base_dir, d))]
    methods = [m for m in methods if not m.startswith('.')]
    print(f"Found method folders: {methods}")

    label_counters = {"TP": Counter(), "FP": Counter(), "FN": Counter(), "TN": Counter()}
    # Also keep per-method-per-label mapping of scenariolist files
    per_method_files = defaultdict(list)

    for method in methods:
        method_path = os.path.join(base_dir, method)
        files = [f for f in os.listdir(method_path) if os.path.isfile(os.path.join(method_path, f))]
        # also include nested scenario files (in case already organized)
        for f in files:
            lower = f.lower()
            if lower.endswith('.txt') and ('_tp' in lower or '_fp' in lower or '_fn' in lower or '_tn' in lower):
                # determine label
                if '_tp' in lower:
                    label = 'TP'
                elif '_fp' in lower:
                    label = 'FP'
                elif '_fn' in lower:
                    label = 'FN'
                elif '_tn' in lower:
                    label = 'TN'
                else:
                    continue
                p = os.path.join(method_path, f)
                scen_ids = read_scenarios_from_txt(p)
                for s in scen_ids:
                    label_counters[label][s] += 1
                per_method_files[method].append(p)
        # search nested subdirs too
        for root, dirs, files in os.walk(method_path):
            for f in files:
                lower = f.lower()
                if lower.endswith('.txt') and ('_tp' in lower or '_fp' in lower or '_fn' in lower or '_tn' in lower):
                    p = os.path.join(root, f)
                    if p in per_method_files[method]:
                        continue
                    if '_tp' in lower:
                        label = 'TP'
                    elif '_fp' in lower:
                        label = 'FP'
                    elif '_fn' in lower:
                        label = 'FN'
                    elif '_tn' in lower:
                        label = 'TN'
                    else:
                        continue
                    scen_ids = read_scenarios_from_txt(p)
                    for s in scen_ids:
                        label_counters[label][s] += 1
                    per_method_files[method].append(p)

    # Prepare summary dir
    summary_dir = os.path.join(base_dir, 'summary')
    ensure_dir(summary_dir)

    # Write top lists
    for label, counter in label_counters.items():
        top = counter.most_common(top_n)
        txt_out = os.path.join(summary_dir, f'top_{label}.txt')
        csv_out = os.path.join(summary_dir, f'top_{label}.csv')
        with open(txt_out, 'w', encoding='utf-8') as wf:
            for s, c in top:
                wf.write(f"{s}\n")
        with open(csv_out, 'w', encoding='utf-8', newline='') as cf:
            writer = csv.writer(cf)
            writer.writerow(['scenario_id', 'count'])
            for s, c in top:
                writer.writerow([s, c])
        print(f"Wrote top {label} -> {txt_out}, {csv_out}")

    # Now reorganize files inside each method folder into kind subfolders
    kinds = ['hard', 'soft', 'cons', 'adjust']
    for method in methods:
        method_path = os.path.join(base_dir, method)
        # list files at top-level of the method folder
        entries = os.listdir(method_path)
        for entry in entries:
            full = os.path.join(method_path, entry)
            if os.path.isfile(full):
                low = entry.lower()
                # try to parse kind from prefix like 'hard_TP.txt' or 'soft_TP_results.csv'
                for kind in kinds:
                    if low.startswith(kind + '_'):
                        target_dir = os.path.join(method_path, kind)
                        ensure_dir(target_dir)
                        dest = os.path.join(target_dir, entry)
                        # if dest exists, keep both by appending suffix
                        if os.path.exists(dest):
                            base, ext = os.path.splitext(entry)
                            i = 1
                            while os.path.exists(os.path.join(target_dir, f"{base}_{i}{ext}")):
                                i += 1
                            dest = os.path.join(target_dir, f"{base}_{i}{ext}")
                        shutil.move(full, dest)
                        print(f"Moved {full} -> {dest}")
                        break
        # also handle files already in nested folders (no-op)

    # Additionally, for each method/kind, ensure *_results.csv files and txt are grouped
    # Also create combined per-method-per-kind CSVs if possible (concatenate all *_results.csv within that kind)
    for method in methods:
        method_path = os.path.join(base_dir, method)
        for kind in kinds:
            kind_dir = os.path.join(method_path, kind)
            if not os.path.isdir(kind_dir):
                continue
            results_files = [os.path.join(kind_dir, f) for f in os.listdir(kind_dir) if f.endswith('_results.csv')]
            if not results_files:
                continue
            combined_path = os.path.join(kind_dir, f'{kind}_combined_results.csv')
            # concatenate while preserving header (assume same header)
            header_written = False
            with open(combined_path, 'w', encoding='utf-8', newline='') as outf:
                writer = None
                for rf in results_files:
                    try:
                        with open(rf, 'r', encoding='utf-8') as inf:
                            reader = csv.reader(inf)
                            rows = list(reader)
                            if not rows:
                                continue
                            if not header_written:
                                writer = csv.writer(outf)
                                writer.writerow(rows[0])
                                header_written = True
                            # write data rows
                            for row in rows[1:]:
                                writer.writerow(row)
                    except Exception as e:
                        print(f"Failed to read {rf}: {e}")
            print(f"Created combined results for {method}/{kind}: {combined_path}")

    print('Done.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--base', help='Base scenario_lists directory', required=True)
    parser.add_argument('--top', type=int, default=50, help='Top N scenarios to list')
    args = parser.parse_args()
    main(args.base, args.top)
