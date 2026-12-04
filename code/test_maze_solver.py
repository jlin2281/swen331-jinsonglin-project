"""Tests for path validity and expected algorithm behavior."""

from __future__ import annotations

import unittest

try:
    from .maze import Maze
    from .run_experiments import check_path
    from .search_algorithms import (
        ALGORITHMS,
        a_star_search,
        breadth_first_search,
        depth_first_search,
        greedy_best_first_search,
        uniform_cost_search,
    )
except ImportError:
    from maze import Maze
    from run_experiments import check_path
    from search_algorithms import (
        ALGORITHMS,
        a_star_search,
        breadth_first_search,
        depth_first_search,
        greedy_best_first_search,
        uniform_cost_search,
    )


class MazeSolverTests(unittest.TestCase):
    def test_part1_bfs_and_dfs_find_a_valid_path(self) -> None:
        maze = Maze("small", ("S..", ".#.", "..G"))
        bfs = breadth_first_search(maze)
        dfs = depth_first_search(maze)
        self.assertTrue(bfs.found)
        self.assertEqual(bfs.path_length, 4)
        self.assertEqual(bfs.path_cost, 4)
        self.assertTrue(dfs.found)
        self.assertEqual(dfs.path[0], maze.start)
        self.assertEqual(dfs.path[-1], maze.goal)

    def test_part2_cost_searches_avoid_expensive_short_path(self) -> None:
        maze = Maze("weighted", ("S9G", "111"))
        bfs = breadth_first_search(maze)
        greedy = greedy_best_first_search(maze)
        ucs = uniform_cost_search(maze)
        astar = a_star_search(maze)
        self.assertEqual(bfs.path_cost, 10)
        self.assertEqual(greedy.path_cost, 10)
        self.assertEqual(ucs.path_cost, 4)
        self.assertEqual(astar.path_cost, 4)
        for result in (bfs, greedy, ucs, astar):
            check_path(maze, result)

    def test_all_methods_handle_a_blocked_goal(self) -> None:
        maze = Maze("blocked", ("S#G",))
        for name, search in ALGORITHMS.items():
            with self.subTest(algorithm=name):
                result = search(maze)
                self.assertFalse(result.found)
                self.assertEqual(result.path, ())
                self.assertIsNone(result.path_cost)
                self.assertIsNone(result.path_length)
                self.assertEqual(result.states_expanded, 1)

    def test_goal_does_not_count_as_expanded(self) -> None:
        maze = Maze("adjacent", ("SG",))
        for name, search in ALGORITHMS.items():
            with self.subTest(algorithm=name):
                result = search(maze)
                check_path(maze, result)
                self.assertTrue(result.found)
                self.assertEqual(result.path_length, 1)
                self.assertEqual(result.states_expanded, 1)


if __name__ == "__main__":
    unittest.main()