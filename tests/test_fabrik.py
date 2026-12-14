import numpy as np

from effects.fabrik import fabrik_step


def test_fabrik_preserves_bone_lengths_and_reaches_target():
    joints = np.array([[0., 0.], [1., 0.], [2., 0.], [3., 0.]], dtype=np.float32)
    lengths = np.array([1., 1., 1.], dtype=np.float32)
    target = np.array([2.2, 1.2], dtype=np.float32)
    result = fabrik_step(joints.copy(), target, lengths, iters=12)
    actual = np.linalg.norm(np.diff(result, axis=0), axis=1)
    assert np.allclose(actual, lengths, atol=2e-3)
    assert np.linalg.norm(result[-1] - target) < 0.1
