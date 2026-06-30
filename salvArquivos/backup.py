import argparse
import fnmatch
import json
import logging
import os
import shutil
import csv
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import List, Set


@dataclass
class IgnoreConfig:
    files: List[str]
    folders: List[str]


@dataclass
class BackupConfig:
    source_folders: List[str]
    destination_folders: List[str]
    file_versions_to_keep: int
    ignore: IgnoreConfig


def load_config(config_path: str) -> BackupConfig:
    with open(config_path, "r", encoding="utf-8") as f:
        raw = json.load(f)

    source_folders = raw.get("source_folders", [])
    destination_folders = raw.get("destination_folders", [])
    # Cada snapshot representa uma versao do arquivo; por isso, este valor
    # controla quantas versoes por arquivo ficam disponiveis.
    file_versions_to_keep = int(raw.get("file_versions_to_keep", raw.get("versions_to_keep", 5)))

    ignore_raw = raw.get("ignore", {})
    ignore = IgnoreConfig(
        files=list(ignore_raw.get("files", [])),
        folders=list(ignore_raw.get("folders", [])),
    )

    if not source_folders:
        raise ValueError("'source_folders' deve conter ao menos uma pasta.")
    if not destination_folders:
        raise ValueError("'destination_folders' deve conter ao menos uma pasta.")
    if file_versions_to_keep < 1:
        raise ValueError("'file_versions_to_keep' (ou 'versions_to_keep') deve ser >= 1.")

    return BackupConfig(
        source_folders=[str(x) for x in source_folders],
        destination_folders=[str(x) for x in destination_folders],
        file_versions_to_keep=file_versions_to_keep,
        ignore=ignore,
    )


def is_ignored_file(file_name: str, rel_path: str, patterns: List[str]) -> bool:
    return any(
        fnmatch.fnmatch(file_name, pattern) or fnmatch.fnmatch(rel_path, pattern)
        for pattern in patterns
    )


def is_ignored_folder(folder_name: str, rel_path: str, patterns: List[str]) -> bool:
    return any(
        folder_name == pattern
        or fnmatch.fnmatch(folder_name, pattern)
        or fnmatch.fnmatch(rel_path, pattern)
        for pattern in patterns
    )


def unique_label(source_folder: str, used: Set[str]) -> str:
    base = Path(source_folder).name or source_folder.replace(":", "").replace("\\", "_")
    label = "".join(c if c.isalnum() or c in "._-" else "_" for c in base).strip("._") or "source"

    if label not in used:
        used.add(label)
        return label

    idx = 2
    while f"{label}_{idx}" in used:
        idx += 1
    final = f"{label}_{idx}"
    used.add(final)
    return final


def same_file_state(src: Path, prev: Path) -> bool:
    try:
        src_stat = src.stat()
        prev_stat = prev.stat()
    except OSError:
        return False

    # Compara tamanho e mtime em nanos para evitar recopia de arquivo sem mudanca.
    return src_stat.st_size == prev_stat.st_size and src_stat.st_mtime_ns == prev_stat.st_mtime_ns


def archive_existing_file(
    destination_file: Path,
    versions_file_dir: Path,
    keep: int,
    dry_run: bool,
) -> int:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    archive_name = f"{destination_file.name}.{timestamp}.bak"
    archive_path = versions_file_dir / archive_name

    if dry_run:
        logging.info("[DRY-RUN] Criaria versao antiga: %s", archive_path)
    else:
        versions_file_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(destination_file, archive_path)

    archives = sorted(versions_file_dir.glob(f"{destination_file.name}.*.bak"), key=lambda p: p.name)
    old_archives = archives[:-keep] if len(archives) > keep else []

    for old in old_archives:
        if dry_run:
            logging.info("[DRY-RUN] Removeria versao antiga de arquivo: %s", old)
        else:
            old.unlink(missing_ok=True)

    return 1


def copy_source(
    source: Path,
    target_root: Path,
    versions_to_keep: int,
    ignore: IgnoreConfig,
    extension_counter: Counter,
    extension_size_counter: Counter,
    collect_extensions: bool,
    dry_run: bool,
) -> tuple[int, int, int, int, int]:
    copied_files = 0
    copied_dirs = 0
    skipped_files = 0
    unchanged_files = 0
    versioned_files = 0

    for root, dirs, files in os.walk(source):
        root_path = Path(root)
        rel_root = root_path.relative_to(source)
        rel_root_str = "" if rel_root == Path(".") else str(rel_root).replace("\\", "/")

        kept_dirs = []
        for d in dirs:
            rel_dir = f"{rel_root_str}/{d}" if rel_root_str else d
            if not is_ignored_folder(d, rel_dir, ignore.folders):
                kept_dirs.append(d)
        dirs[:] = kept_dirs

        for d in dirs:
            copied_dirs += 1
            if not dry_run:
                (target_root / rel_root / d).mkdir(parents=True, exist_ok=True)

        for name in files:
            rel_file = f"{rel_root_str}/{name}" if rel_root_str else name
            if is_ignored_file(name, rel_file, ignore.files):
                continue

            src = root_path / name
            dst = target_root / rel_root / name

            if collect_extensions:
                ext = Path(name).suffix.lower() or "(sem_ext)"
                extension_counter[ext] += 1
                try:
                    extension_size_counter[ext] += src.stat().st_size
                except OSError:
                    pass

            if dst.exists() and same_file_state(src, dst):
                unchanged_files += 1
                continue

            if not dry_run:
                dst.parent.mkdir(parents=True, exist_ok=True)

            if dst.exists():
                versions_dir = target_root / ".versions" / rel_root
                try:
                    versioned_files += archive_existing_file(
                        destination_file=dst,
                        versions_file_dir=versions_dir,
                        keep=versions_to_keep,
                        dry_run=dry_run,
                    )
                except OSError as ex:
                    skipped_files += 1
                    logging.warning("Falha ao versionar arquivo %s: %s", dst, ex)
                    continue

            copied_files += 1

            if dry_run:
                continue

            try:
                shutil.copy2(src, dst)
            except PermissionError:
                skipped_files += 1
                logging.warning("Sem permissao para copiar: %s", src)
            except OSError as ex:
                skipped_files += 1
                logging.warning("Falha ao copiar %s: %s", src, ex)

    return copied_files, copied_dirs, skipped_files, unchanged_files, versioned_files


def run_backup(config: BackupConfig, dry_run: bool) -> None:
    started_at = datetime.now()
    total_copied_all_destinations = 0
    extension_counter: Counter[str] = Counter()
    extension_size_counter: Counter[str] = Counter()

    logging.info("Inicio do backup incremental")

    for destination_index, destination in enumerate(config.destination_folders):
        destination_root = Path(destination)
        if not dry_run:
            destination_root.mkdir(parents=True, exist_ok=True)

        logging.info("Destino: %s", destination_root)
        used_labels: Set[str] = set()

        for source in config.source_folders:
            source_path = Path(source)
            if not source_path.exists() or not source_path.is_dir():
                logging.warning("Origem invalida, ignorando: %s", source)
                continue

            label = unique_label(source, used_labels)
            target = destination_root / label

            copied_files, copied_dirs, skipped_files, unchanged_files, versioned_files = copy_source(
                source=source_path,
                target_root=target,
                versions_to_keep=config.file_versions_to_keep,
                ignore=config.ignore,
                extension_counter=extension_counter,
                extension_size_counter=extension_size_counter,
                collect_extensions=(destination_index == 0),
                dry_run=dry_run,
            )

            total_copied_all_destinations += copied_files
            logging.info(
                "Origem %s: %d copiados, %d sem alteracao, %d versoes criadas, %d pastas, %d ignorados por erro",
                label,
                copied_files,
                unchanged_files,
                versioned_files,
                copied_dirs,
                skipped_files,
            )

    logging.info("Backup finalizado. Arquivos processados: %d", total_copied_all_destinations)

    finished_at = datetime.now()
    elapsed_seconds = round((finished_at - started_at).total_seconds(), 2)

    top3 = extension_counter.most_common(3)
    top3_size = extension_size_counter.most_common(3)
    logs_dir = Path("logs")
    top_csv_path = logs_dir / "top.csv"
    top_size_csv_path = logs_dir / "top_by_size.csv"
    run_id = finished_at.strftime("%Y-%m-%d %H:%M:%S")
    started_str = started_at.strftime("%Y-%m-%d %H:%M:%S")
    finished_str = finished_at.strftime("%Y-%m-%d %H:%M:%S")

    if not dry_run:
        logs_dir.mkdir(parents=True, exist_ok=True)

    file_exists = top_csv_path.exists()
    with open(top_csv_path, "a", encoding="utf-8", newline="") as csv_file:
        writer = csv.writer(csv_file)
        if not file_exists:
            writer.writerow(
                [
                    "run_at",
                    "backup_started_at",
                    "backup_finished_at",
                    "elapsed_seconds",
                    "position",
                    "extension",
                    "count",
                ]
            )

        if top3:
            for position, (ext, qty) in enumerate(top3, start=1):
                writer.writerow([run_id, started_str, finished_str, elapsed_seconds, position, ext, qty])
        else:
            writer.writerow([run_id, started_str, finished_str, elapsed_seconds, 1, "(sem_dados)", 0])

    size_file_exists = top_size_csv_path.exists()
    with open(top_size_csv_path, "a", encoding="utf-8", newline="") as csv_file:
        writer = csv.writer(csv_file)
        if not size_file_exists:
            writer.writerow(
                [
                    "run_at",
                    "backup_started_at",
                    "backup_finished_at",
                    "elapsed_seconds",
                    "position",
                    "extension",
                    "total_bytes",
                    "total_mb",
                ]
            )

        if top3_size:
            for position, (ext, total_bytes) in enumerate(top3_size, start=1):
                total_mb = round(total_bytes / (1024 * 1024), 2)
                writer.writerow(
                    [
                        run_id,
                        started_str,
                        finished_str,
                        elapsed_seconds,
                        position,
                        ext,
                        total_bytes,
                        total_mb,
                    ]
                )
        else:
            writer.writerow([run_id, started_str, finished_str, elapsed_seconds, 1, "(sem_dados)", 0, 0])


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Backup versionado por JSON")
    parser.add_argument("--config", default="config.json", help="Caminho do arquivo de configuracao")
    parser.add_argument("--dry-run", action="store_true", help="Simula o backup sem copiar/remover")
    return parser.parse_args()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    args = parse_args()
    config = load_config(args.config)
    run_backup(config=config, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
