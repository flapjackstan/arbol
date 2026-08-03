"""Command line interface, in the style of the Linux ``tree`` command.

The controller in the MVC split: it reads arguments, has :class:`JsonBuilder`
produce the data, and hands the result to :class:`ArbolTerminalView` to draw.
No walking or drawing logic belongs here.
"""

import json
import shutil
from pathlib import Path

import typer

import arbol
from arbol.arbol_terminal_view import ArbolTerminalView
from arbol.json_builder import JsonBuilder

app = typer.Typer(add_completion=False, help="Draw a directory as a tree.")


def _version_callback(requested: bool) -> None:
    if requested:
        typer.echo(f"arbol {arbol.__version__}")
        raise typer.Exit()


@app.command()
def main(
    path: Path = typer.Argument(
        Path("."),
        help="Directory to draw, or a JSON file. Defaults to the current directory.",
    ),
    level: int | None = typer.Option(
        None,
        "--level",
        "-L",
        help="Maximum display depth. Counts levels below the root.",
    ),
    show_all: bool = typer.Option(
        False,
        "--all",
        "-a",
        help="Show hidden entries: dot names, and dunder folders like __pycache__.",
    ),
    ignore: list[str] | None = typer.Option(
        None,
        "--ignore",
        "-I",
        help=(
            "Wildcard pattern to skip, matched against an entry's name at any "
            "depth. A trailing / restricts it to directories, | separates "
            "alternates. Repeatable."
        ),
    ),
    output: Path | None = typer.Option(
        None,
        "--output",
        "-o",
        help="Save the intermediate JSON here instead of a temporary file.",
    ),
    version: bool = typer.Option(
        False,
        "--version",
        "-V",
        callback=_version_callback,
        is_eager=True,
        help="Show the version and exit.",
    ),
) -> None:
    """Draw PATH as a tree.

    PATH is a directory to walk, or a JSON file holding any tree-shaped data —
    it does not have to describe a filesystem.

    Hidden entries are skipped by default — dot names, and dunder folders like
    __pycache__. Pass -a to show them.

    Example, keeping build residue out but showing everything else:

    \b
        arbol .          # the usual case, no pattern needed
        arbol . -a       # including hidden entries
        arbol . -I '*.pyc'   # plus a pattern of your own
    """
    if path.is_dir():
        _draw_directory(
            path,
            level=level,
            ignore=ignore,
            output=output,
            show_all=show_all,
        )
    elif path.is_file():
        _draw_json_file(
            path,
            level=level,
            ignore=ignore,
            output=output,
            show_all=show_all,
        )
    else:
        typer.echo(f"arbol: {path}: No such file or directory", err=True)
        raise typer.Exit(code=1)


def _draw_directory(
    path: Path,
    level: int | None,
    ignore: list[str] | None,
    output: Path | None,
    show_all: bool,
) -> None:
    """Walk a directory, write it as JSON, and draw the result."""
    try:
        builder = JsonBuilder(ignore_patterns=ignore, level=level, show_all=show_all)
    except ValueError as error:
        typer.echo(f"arbol: {error}", err=True)
        raise typer.Exit(code=1) from error

    json_path = builder.write_directory(path, output_path=output)
    try:
        data = JsonBuilder.load(json_path)
        # Label the root with the path as given, the way `tree` does.
        typer.echo(ArbolTerminalView().render(data, label=str(path)))
    finally:
        # A temporary file is this command's own scratch space, so clean it up.
        # An explicit --output is the user's file and is left alone.
        if output is None:
            shutil.rmtree(json_path.parent, ignore_errors=True)


def _draw_json_file(
    path: Path,
    level: int | None,
    ignore: list[str] | None,
    output: Path | None,
    show_all: bool,
) -> None:
    """Draw a JSON file's tree data as it stands.

    The data need not describe a filesystem — any nesting of dicts, lists and
    strings works. Nothing is walked, so the walk options do not apply, and the
    root is labelled by the document's own ``ROOT`` rather than the file path.
    """
    walk_options = (
        ("--level", level is not None),
        ("--ignore", bool(ignore)),
        ("--all", show_all),
        ("--output", output is not None),
    )
    unsupported = [name for name, given in walk_options if given]
    if unsupported:
        typer.echo(
            f"arbol: {', '.join(unsupported)} only applies when drawing a directory",
            err=True,
        )
        raise typer.Exit(code=1)

    try:
        data = JsonBuilder.load(path)
    except json.JSONDecodeError as error:
        typer.echo(f"arbol: {path}: not valid JSON: {error}", err=True)
        raise typer.Exit(code=1) from error
    except TypeError as error:
        typer.echo(f"arbol: {path}: {error}", err=True)
        raise typer.Exit(code=1) from error
    except OSError as error:
        typer.echo(f"arbol: {path}: {error}", err=True)
        raise typer.Exit(code=1) from error

    typer.echo(ArbolTerminalView().render(data))
