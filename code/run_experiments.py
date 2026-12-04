"""Run every algorithm on every project maze and save comparison files."""

from __future__ import annotations

import argparse
import csv
import platform
from dataclasses import replace
from pathlib import Path
from statistics import mean, median
from typing import Callable

try:
    from .maze import Maze, load_maze
    from .search_algorithms import ALGORITHMS, SearchResult
except ImportError:
    from maze import Maze, load_maze
    from search_algorithms import ALGORITHMS, SearchResult


PROJECT_ROOT = Path(__file__).resolve().parents[1]
MAZE_FOLDER = PROJECT_ROOT / "data" / "mazes"
RESULTS_FOLDER = PROJECT_ROOT / "results"
WARMUPS = 2
REPEATS = 21


def check_path(maze: Maze, result: SearchResult) -> None:
    """Check the endpoints, moves, length, and cost of a returned path."""
    if not result.found:
        return
    label = f"{maze.name}, {result.algorithm}"
    if not result.path or result.path[0] != maze.start or result.path[-1] != maze.goal:
        raise ValueError(f"Wrong path endpoints for {label}.")

    cost = 0
    for current, following in zip(result.path, result.path[1:]):
        neighbors = dict(maze.neighbors(current))
        if following not in neighbors:
            raise ValueError(f"Illegal step from {current} to {following} for {label}.")
        cost += neighbors[following]

    if result.path_length != len(result.path) - 1 or result.path_cost != cost:
        raise ValueError(f"Wrong path length or cost for {label}.")


def measure(maze: Maze, search: Callable[[Maze], SearchResult]) -> SearchResult:
    for _ in range(WARMUPS):
        search(maze)
    runs = [search(maze) for _ in range(REPEATS)]
    check_path(maze, runs[0])
    return replace(runs[0], runtime_ms=median(run.runtime_ms for run in runs))


def run_experiments(output: Path = RESULTS_FOLDER) -> None:
    maze_paths = sorted(MAZE_FOLDER.glob("*.json"))
    if not maze_paths:
        raise FileNotFoundError("No maze files found. Run generate_mazes.py first.")

    records = []
    groups: dict[tuple[str, str], list[SearchResult]] = {}
    for maze_path in maze_paths:
        maze = load_maze(maze_path)
        maze_type = "weighted" if set("23456789").intersection("".join(maze.rows)) else "unweighted"
        runs = {key: measure(maze, search) for key, search in ALGORITHMS.items()}

        if len({result.found for result in runs.values()}) != 1:
            raise ValueError(f"Search methods disagree about whether {maze.name} can be solved.")
        if runs["ucs"].path_cost != runs["astar"].path_cost:
            raise ValueError(f"UCS and A* disagree on the lowest path cost for {maze.name}.")
        if maze_type == "unweighted" and runs["bfs"].path_cost != runs["ucs"].path_cost:
            raise ValueError(f"BFS and UCS disagree on the lowest path cost for {maze.name}.")

        for result in runs.values():
            groups.setdefault((result.algorithm, maze_type), []).append(result)
            records.append({
                "maze": maze.name,
                "maze_type": maze_type,
                "algorithm": result.algorithm,
                "found": result.found,
                "path_length": result.path_length,
                "path_cost": result.path_cost,
                "states_expanded": result.states_expanded,
                "runtime_ms": f"{result.runtime_ms:.6f}",
            })

    output.mkdir(parents=True, exist_ok=True)
    results_path = output / "experiment_results.csv"
    with results_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=records[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)

    summary_rows = []
    for (algorithm_name, maze_type), group in groups.items():
        costs = [result.path_cost for result in group if result.path_cost is not None]
        lengths = [result.path_length for result in group if result.path_length is not None]
        summary_rows.append({
            "algorithm": algorithm_name,
            "maze_type": maze_type,
            "mazes_solved": f"{len(costs)}/{len(group)}",
            "average_path_cost": f"{mean(costs):.2f}" if costs else "",
            "average_path_length": f"{mean(lengths):.2f}" if lengths else "",
            "average_states_expanded": f"{mean(result.states_expanded for result in group):.2f}",
            "average_runtime_ms": f"{mean(result.runtime_ms for result in group):.6f}",
        })
    summary_path = output / "summary_results.csv"
    with summary_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=summary_rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(summary_rows)

    notes = [
        "Experiment summary",
        "",
        f"{len(maze_paths)} mazes, {len(records)} maze-method pairs.",
        f"Timing: {WARMUPS} warmups and {REPEATS} timed runs per pair. Raw CSV: median runtime.",
        "Summary runtime: mean of the per-maze medians, in milliseconds.",
        "Timing includes search and path recovery. It excludes file loading and drawing.",
        "A state is expanded when its neighbors are examined. The goal is not counted.",
        f"Environment: {platform.system()} {platform.machine()}, Python {platform.python_version()}.",
    ]
    (output / "analysis_notes.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")
    print(f"Validated {sum(record['found'] for record in records)}/{len(records)} returned paths.")
    print(f"Saved {len(records)} maze-method pairs ({REPEATS} timed runs each) to {results_path}")
    print(f"Saved summary to {summary_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=RESULTS_FOLDER, help="Folder for result files")
    run_experiments(parser.parse_args().output)