---
hide:
  - navigation
---

# PsychoAnalyze

**Interactive data simulation and analysis for psychophysics.** Simulate
experiments, fit psychometric functions by maximum likelihood or Bayesian
inference, run adaptive procedures, and analyze thresholds across stimuli,
sessions, and subjects, in Python, from the command line, or in a dashboard
that runs in your browser.

[Open the dashboard](https://psychoanalyze.github.io/psychoanalyze/app/){ .md-button .md-button--primary }
[Get started](getting-started.md){ .md-button }

<div class="grid cards" markdown>

-   **Psychometric functions**

    ---

    Logistic, normal, Gumbel, Weibull, Quick, and more, with guess and lapse
    rates, thresholds at any performance level, and GLM conversions.

    [:octicons-arrow-right-24: Psychometric functions](guide/psychometric.md)

-   **Fits you can trust**

    ---

    Maximum likelihood with Wald or bootstrap intervals and goodness of fit,
    exact grid posteriors, and hierarchical PyMC models that follow the
    Bayesian workflow from prior predictive checks to model comparison.

    [:octicons-arrow-right-24: Bayesian workflow](guide/bayes.md)

-   **Simulation with ground truth**

    ---

    Multi-subject, multi-block experiments with between-unit spread,
    learning, and alternative sampling designs, for planning studies and
    checking that an analysis recovers what generated the data.

    [:octicons-arrow-right-24: Simulation](guide/simulation.md)

-   **Adaptive procedures**

    ---

    Transformed and weighted staircases and the Psi method, with an ask/tell
    interface for running real sessions.

    [:octicons-arrow-right-24: Adaptive procedures](guide/adaptive.md)

-   **Threshold analyses**

    ---

    Weber's law, strength–duration curves, and thresholds over time, with real
    nerve-cuff stimulation data to try them on.

    [:octicons-arrow-right-24: Threshold analyses](guide/analyses.md)

-   **A dashboard for everyone**

    ---

    Simulate, upload, fit, compare, and download results without writing
    code, or record an online session with keyboard shortcuts.

    [:octicons-arrow-right-24: Dashboard guide](dashboard/index.md)

</div>

## In a few lines

```python exec="on" session="home" source="above" html="true"
import psychoanalyze as pa

sim = pa.simulate({"x0": 2.0, "k": 1.5}, n_blocks=3, seed=1)
result = pa.fit(sim.trials)
chart = result.plot()
print(pa.plot.to_bytes(chart, "svg").decode())  # markdown-exec: hide
```

## Psychophysics in brief

[Psychophysics](https://en.wikipedia.org/wiki/Psychophysics) quantifies how
physical stimuli map onto perception. Its central model is the *psychometric
function*, the probability of a response (such as "yes, I felt it") as a
function of stimulus intensity:

$$
\psi(x) = \gamma + (1 - \gamma - \lambda)\,F(x;\,x_0, k)
$$

where $F$ is a sigmoid with threshold $x_0$ and slope $k$, $\gamma$ is the
guess rate, and $\lambda$ the lapse rate. PsychoAnalyze organizes data in the
hierarchy experiments naturally have, from single **trials** to **points**
(counts per intensity), **blocks** (one psychometric function each), and
**sessions** over days, and keeps every table polars-native so the same code
runs in a script, a notebook, or the browser.

## Origins

PsychoAnalyze grew out of research on somatosensory feedback through
peripheral nerve stimulation in the [Moran Lab](https://moranlab.wustl.edu/)
at Washington University in St. Louis.[^1] Data from that study ship with the
package as [datasets](datasets.md).

[^1]: Schlichenmeyer TC, et al. (2022). Detection and discrimination of
    electrical stimuli from an upper limb cuff electrode in *M. mulatta*.
    *Journal of Neural Engineering* 19, 066009.
    <https://doi.org/10.1088/1741-2552/ac9e76>

## Status

PsychoAnalyze 1.0 is in **beta**: the API is settling, and feedback is welcome
as [issues](https://github.com/psychoanalyze/psychoanalyze/issues) or
[discussions](https://github.com/orgs/psychoanalyze/discussions). See the
[changelog](changelog.md) for what changed from the earlier releases, and
[Contributing](contributing.md) to get involved. PsychoAnalyze is released
under the MIT License.
