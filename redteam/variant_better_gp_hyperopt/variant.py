"""Better variant ("stronger model"): fit the GP objective models' kernel
hyperparameters by marginal likelihood instead of fixing the length scale at
0.25 and the amplitude at 1.0. Everything else is the reference method.
"""

import sys

import numpy as np
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import ConstantKernel, Matern, WhiteKernel

import method.active_mosh as am
from method import rt_runner


def fit_gps_ml(X_obs, Y_obs, seed):
    gps = []
    for j in range(Y_obs.shape[1]):
        kernel = (
            ConstantKernel(1.0, constant_value_bounds=(1e-2, 1e2))
            * Matern(length_scale=np.ones(X_obs.shape[1]) * 0.25, length_scale_bounds=(0.03, 5.0), nu=2.5)
            + WhiteKernel(1e-5, noise_level_bounds=(1e-8, 1e-2))
        )
        gp = GaussianProcessRegressor(kernel=kernel, normalize_y=True, alpha=1e-6,
                                      random_state=seed, n_restarts_optimizer=0)
        gp.fit(X_obs, Y_obs[:, j])
        gps.append(gp)
    return gps


am.fit_gps = fit_gps_ml

if __name__ == "__main__":
    rt_runner.main(sys.argv[1:])
