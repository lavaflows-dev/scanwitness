from __future__ import annotations

import numpy as np
import pytest


@pytest.fixture
def asymmetric_cloud() -> np.ndarray:
    rng = np.random.default_rng(22)
    body = rng.uniform((-1.5, -0.8, -0.2), (1.4, 1.1, 0.5), size=(650, 3))
    tower = rng.uniform((0.45, 0.2, 0.5), (0.9, 0.75, 1.8), size=(190, 3))
    wall = rng.uniform((-1.45, -0.75, 0.45), (-0.9, 0.85, 1.25), size=(160, 3))
    return np.vstack((body, tower, wall))


@pytest.fixture
def close_cloud_pair(asymmetric_cloud: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    angle = np.deg2rad(1.2)
    rotation = np.array(
        (
            (np.cos(angle), -np.sin(angle), 0.0),
            (np.sin(angle), np.cos(angle), 0.0),
            (0.0, 0.0, 1.0),
        )
    )
    test = asymmetric_cloud @ rotation.T + np.array((0.035, -0.025, 0.012))
    return asymmetric_cloud, test
