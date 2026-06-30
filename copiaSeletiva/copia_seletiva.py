#!/usr/bin/env python3
"""Copia pastas e subpastas aplicando regras de exclusao definidas em arquivo."""

from __future__ import annotations

import argparse
import os
from dataclasses import dataclass, field
from pathlib import Path
import shutil
from typing import Iterable


@dataclass
class ExclusionRules:
    """Regras de exclusao para nomes de pastas."""

    exact_names: set[str] = field(default_factory=set)
    starts_with: list[str] = field(default_factory=list)
    contains: list[str] = field(default_factory=list)

    def should_exclude(self, folder_name: str) -> bool:
        name = folder_name.lower()

        if name in self.exact_names:
            return True

        if any(name.startswith(prefix) for prefix in self.starts_with):
            return True

        if any(fragment in name for fragment in self.contains):
            return True

        return False


@dataclass
class CopyConfig:
    """Configuracao completa carregada do arquivo de parametros."""

    rules: ExclusionRules
    source: Path | None = None
    destination: Path | None = None


def load_config(params_file: Path) -> CopyConfig:
    """Carrega configuracao e regras do arquivo de parametros.

    Formatos aceitos por linha (case-insensitive):
    - name:android
    - prefix:_
    - contains:old
    - source:E:/origem
    - destination:E:/destino

    Sinonimos aceitos:
    - origem -> source
    - destino -> destination

    Linhas vazias e iniciadas com # sao ignoradas.
    Linhas sem prefixo sao tratadas como name:<linha>.
    """
    rules = ExclusionRules()
    source: Path | None = None
    destination: Path | None = None

    if not params_file.exists():
        raise FileNotFoundError(f"Arquivo de parametros nao encontrado: {params_file}")

    for raw_line in params_file.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue

        key = "name"
        value = line

        if ":" in line:
            possible_key, possible_value = line.split(":", 1)
            possible_key = possible_key.strip().lower()
            possible_value = possible_value.strip()

            if possible_key in {
                "name",
                "prefix",
                "contains",
                "source",
                "destination",
                "origem",
                "destino",
            } and possible_value:
                key = possible_key
                value = possible_value

        normalized_key = {"origem": "source", "destino": "destination"}.get(key, key)

        if normalized_key in {"source", "destination"}:
            path_value = Path(value).expanduser()
            if normalized_key == "source":
                source = path_value
            else:
                destination = path_value
            continue

        normalized_value = value.lower()
        if normalized_key == "name":
            rules.exact_names.add(normalized_value)
        elif normalized_key == "prefix":
            rules.starts_with.append(normalized_value)
        elif normalized_key == "contains":
            rules.contains.append(normalized_value)

    return CopyConfig(rules=rules, source=source, destination=destination)


def ensure_directory(path: Path) -> None:
    """Garante que o diretorio exista."""
    path.mkdir(parents=True, exist_ok=True)


def copy_filtered_tree(
    source: Path,
    destination: Path,
    rules: ExclusionRules,
    dry_run: bool = False,
) -> tuple[int, int, int]:
    """Copia arvore source para destination aplicando filtro de pastas.

    Retorna: (arquivos_copiados, pastas_ignoradas, itens_sem_permissao)
    """
    if not source.exists() or not source.is_dir():
        raise NotADirectoryError(f"Origem invalida: {source}")

    files_copied = 0
    folders_skipped = 0
    permission_denied = 0

    if not dry_run:
        ensure_directory(destination)

    def handle_walk_error(exc: OSError) -> None:
        nonlocal permission_denied
        if isinstance(exc, PermissionError):
            permission_denied += 1
            print(f"[SEM PERMISSAO] pasta: {exc.filename}")
        else:
            raise exc

    for root, dirs, files in os.walk(source, topdown=True, onerror=handle_walk_error):
        root_path = Path(root)

        kept_dirs: list[str] = []
        for folder in dirs:
            if rules.should_exclude(folder):
                folders_skipped += 1
                print(f"[IGNORADA] pasta: {root_path / folder}")
            else:
                kept_dirs.append(folder)
        dirs[:] = kept_dirs

        relative_root = root_path.relative_to(source)
        target_root = destination / relative_root

        if not dry_run:
            try:
                ensure_directory(target_root)
            except PermissionError:
                permission_denied += 1
                print(f"[SEM PERMISSAO] criar pasta destino: {target_root}")
                dirs[:] = []
                continue

        for file_name in files:
            source_file = root_path / file_name
            target_file = target_root / file_name

            if dry_run:
                print(f"[SIMULACAO] copiar arquivo: {source_file} -> {target_file}")
            else:
                try:
                    shutil.copy2(source_file, target_file)
                    print(f"[COPIADO] arquivo: {source_file} -> {target_file}")
                except PermissionError:
                    permission_denied += 1
                    print(f"[SEM PERMISSAO] arquivo: {source_file}")
                    continue
            files_copied += 1

    return files_copied, folders_skipped, permission_denied


def parse_args(argv: Iterable[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Copia pastas e subpastas para um destino, ignorando diretorios "
            "definidos em um arquivo de parametros."
        )
    )
    parser.add_argument(
        "origem",
        nargs="?",
        type=Path,
        help="Caminho da pasta de origem (opcional se definido no arquivo de parametros)",
    )
    parser.add_argument(
        "destino",
        nargs="?",
        type=Path,
        help="Caminho da pasta de destino (opcional se definido no arquivo de parametros)",
    )
    parser.add_argument(
        "--params",
        type=Path,
        default=Path("parametros_exclusao.txt"),
        help="Arquivo de parametros com regras de exclusao (padrao: parametros_exclusao.txt)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Somente simula a copia, sem gravar arquivos",
    )
    return parser.parse_args(argv)


def main() -> int:
    args = parse_args()

    try:
        config = load_config(args.params)

        source = args.origem or config.source
        destination = args.destino or config.destination
        if source is None or destination is None:
            raise ValueError(
                "Origem e destino devem ser informados via argumentos ou no arquivo de parametros."
            )

        files_copied, folders_skipped, permission_denied = copy_filtered_tree(
            source=source,
            destination=destination,
            rules=config.rules,
            dry_run=args.dry_run,
        )
    except Exception as exc:  # noqa: BLE001
        print(f"Erro: {exc}")
        return 1

    mode = "SIMULACAO" if args.dry_run else "EXECUCAO"
    print("\nResumo:")
    print(f"Modo: {mode}")
    print(f"Arquivos processados: {files_copied}")
    print(f"Pastas ignoradas: {folders_skipped}")
    print(f"Itens sem permissao (pulados): {permission_denied}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
