import numpy as np


def fabrik_step(joints, target, lengths, iters=4):
    joints[-1] = target.copy()
    for _ in range(iters):
        for i in range(len(joints) - 2, -1, -1):
            d = joints[i] - joints[i + 1]
            dist = np.linalg.norm(d) + 1e-6
            joints[i] = joints[i + 1] + (d / dist) * lengths[i]
        for i in range(1, len(joints)):
            d = joints[i] - joints[i - 1]
            dist = np.linalg.norm(d) + 1e-6
            joints[i] = joints[i - 1] + (d / dist) * lengths[i - 1]
    return joints
