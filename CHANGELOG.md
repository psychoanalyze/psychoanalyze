# CHANGELOG

## Unreleased: 1.0.0 beta

PsychoAnalyze 1.0 rebuilds the package around polars, adds Bayesian inference
and adaptive procedures, and replaces the Dash app with a marimo dashboard that
runs in the browser.

### Breaking changes

- Python 3.12 or newer is required; the package is built from `src/` with uv.
- The pandas-based API of the alpha releases is replaced. Tables are polars
  DataFrames (pandas and Arrow inputs are converted), columns follow a
  documented data contract, and fitting goes through `psychoanalyze.fit`.
- The Dash dashboard, the dbt models, and the Heroku deployment are retired in
  favor of the marimo dashboard, published on GitHub Pages.
- PsychoAnalyze is now released under the MIT License (previously
  GPL-3.0-or-later).

### Added

- Psychometric functions with logistic, normal, Gumbel, reverse Gumbel,
  Weibull, Quick, and hyperbolic secant families; guess and lapse rates;
  inverses, slopes, thresholds at any performance level; GLM conversions.
- A data contract with actionable validation errors and column aliases;
  trials → points aggregation with binomial confidence intervals; result-code
  decoding with catch trials; signal-detection measures; CSV, TSV, Parquet,
  JSON, ZIP, and DuckDB input and output; and PsychoPy trial-by-trial exports,
  converted to trials, from Python and the command line.
- Hierarchical simulation of multi-subject, multi-block experiments with
  ground truth, between-unit spread, learning, and unbalanced designs.
- Maximum-likelihood fitting with fixed or free guess and lapse rates, Wald or
  bootstrap intervals, goodness of fit, and AIC/BIC comparison of families.
- Adaptive procedures: transformed and weighted staircases and the Psi method.
- Bayesian inference: exact grid posteriors in NumPy, and hierarchical PyMC
  models (partial, no, or complete pooling; binomial or beta-binomial) with
  the Bayesian workflow: priors in familiar notation, prior and posterior
  predictive checks, diagnostics with remedies, LOO and WAIC comparison, prior
  sensitivity, shrinkage, reports, NetCDF export, and a fit cache. Condition
  fits estimate threshold differences between experimental conditions, with
  each parameter shared, separate, or fixed across conditions, and compare
  shared against separate thresholds by LOO.
- Threshold analyses: Weber's law, strength–duration curves, and thresholds
  over time, with detection and discrimination data from nerve-cuff
  stimulation experiments bundled as `psychoanalyze.datasets`, and a
  bootstrap likelihood-ratio test of threshold differences between conditions.
- Altair plots for psychometric functions, the Bayesian workflow, adaptive
  runs, and threshold analyses, exportable as SVG, PNG, PDF, HTML, or JSON.
- Command-line tools: `simulate`, `validate`, `points`, `fit`, `compare`,
  `plot`, `adaptive`, `bayes`, `weber`, `strength-duration`, `datasets`, and
  `app`.
- A marimo dashboard for simulation, uploads (PsychoPy exports included),
  example data, online sessions with keyboard shortcuts, maximum-likelihood
  and Bayesian fits, parameter recovery, the Bayesian workflow, condition
  comparisons, threshold analyses, and downloads that record the analysis
  settings; it also runs in the browser through WebAssembly.
- A documentation site with a user guide, a dashboard guide, executable
  specifications, and an API reference.

## v1.0.0-alpha.1 (2023-08-04)

### Chore

* chore: Merge branch &#39;main&#39; into joss-submission ([`bc3ace1`](https://github.com/psychoanalyze/psychoanalyze/commit/bc3ace19ba41e144a8dc26469122bb0fe7606025))

* chore(release): release 0.8.9 ([`fd39993`](https://github.com/psychoanalyze/psychoanalyze/commit/fd399938440f1736d5545b09bd1c796cdaa00b88))

### Dev

* dev: deploy badge setup ([`42085aa`](https://github.com/psychoanalyze/psychoanalyze/commit/42085aa1f72dd53522f3353673cdccdf45c85059))

### Documentation

* docs: match tag in paper to tag in semversion dry run ([`8ca30c9`](https://github.com/psychoanalyze/psychoanalyze/commit/8ca30c9b437d4a9e50541aa8f88f91cb56b36593))

* docs: specify alpha version tag in joss paper ([`4614b9d`](https://github.com/psychoanalyze/psychoanalyze/commit/4614b9df6fe1eef8f35bd5cddcfbad217665410f))

* docs: code of conduct ([`a36fff3`](https://github.com/psychoanalyze/psychoanalyze/commit/a36fff3468773c4b881011f2a69e8f20c6c895ca))

* docs: tidy up ([`eb43e24`](https://github.com/psychoanalyze/psychoanalyze/commit/eb43e24e6ec28ae751c074c1a733e5bc98d0875f))

* docs: split cli command ([`a6513cd`](https://github.com/psychoanalyze/psychoanalyze/commit/a6513cd5d33ea11705302a9a472043317ccd92f2))

* docs: fix tutorial nb on github link ([`b990a1d`](https://github.com/psychoanalyze/psychoanalyze/commit/b990a1d442e43d6fa42e1704e817eabb685c3320))

* docs: include heroku deploy badge ([`1ed40dc`](https://github.com/psychoanalyze/psychoanalyze/commit/1ed40dce2ff73465ef9b97a0293d234da5047394))

* docs: segment notebook section in readme ([`678e21a`](https://github.com/psychoanalyze/psychoanalyze/commit/678e21ab733d4794893dd20222ec38dc59dfac28))

* docs: linkify badges ([`64b0a74`](https://github.com/psychoanalyze/psychoanalyze/commit/64b0a7430db5f48d45699576425ffc42415b0655))

* docs: readme badge fix ([`b08cac1`](https://github.com/psychoanalyze/psychoanalyze/commit/b08cac12e5fa8bae3a906c6ed82a8033ffe62ca6))

* docs: fix readme badges ([`46acb22`](https://github.com/psychoanalyze/psychoanalyze/commit/46acb221819b66dd8dce7f1dbfa5558b0c9eb023))

* docs: update readme ([`f8e039a`](https://github.com/psychoanalyze/psychoanalyze/commit/f8e039ac39f1acd757805f6cabfa6b79adb4e9a5))

### Unknown

* Merge pull request #90 from psychoanalyze/docs/cleanup

docs: tidy up ([`2d02008`](https://github.com/psychoanalyze/psychoanalyze/commit/2d02008412a2fd21700c854e1e8a7bcd0557ad4c))

* Merge pull request #83 from psychoanalyze/readme/cli

docs: split cli command ([`aab8964`](https://github.com/psychoanalyze/psychoanalyze/commit/aab8964748036af6373bcb3dff0c4a12a0f812f0))

* Merge pull request #82 from psychoanalyze/heroku/badge

Heroku/badge ([`4a21691`](https://github.com/psychoanalyze/psychoanalyze/commit/4a21691be3f43f10abf096d14854029dc9ef9e2d))

* Merge pull request #81 from psychoanalyze/heroku/deploybadge

dev: deploy badge setup ([`775cdd5`](https://github.com/psychoanalyze/psychoanalyze/commit/775cdd59984178c369c8625dbd15c7105bd8ed73))

* Merge pull request #80 from psychoanalyze/readme/notebooks

docs: segment notebook section in readme ([`341769c`](https://github.com/psychoanalyze/psychoanalyze/commit/341769c58bb0d628d035b94f0e888448fc44de8a))

* Docs/readme (#77)

* docs: readme badge fix

* docs: readme badge fix

* docs: readme badges again ([`b3422f3`](https://github.com/psychoanalyze/psychoanalyze/commit/b3422f3095b80b3d263413965115ef7509e6cbfa))

* Merge pull request #75 from psychoanalyze/docs/readme

docs: fix readme badges ([`488181b`](https://github.com/psychoanalyze/psychoanalyze/commit/488181b0e8d6475dc27f45f0920d7a3d0f07ec44))

* Merge pull request #74 from psychoanalyze/docs/readme

docs: update readme ([`f3a5f7d`](https://github.com/psychoanalyze/psychoanalyze/commit/f3a5f7d881804de08ebdcb1faaaba31fd5bff94f))

* Merge pull request #73 from psychoanalyze/deps/cleanup

Deps/cleanup ([`7eb11c1`](https://github.com/psychoanalyze/psychoanalyze/commit/7eb11c1cac3598900caf1cbe150b2d2cbebaeaae))


## v0.8.8 (2023-08-04)

### Chore

* chore(release): release 0.8.8 ([`436e06b`](https://github.com/psychoanalyze/psychoanalyze/commit/436e06b04e454ce4e47cc7cdef1a7bcc9ea9bd07))

### Deps

* deps: cleanup ([`13ab75a`](https://github.com/psychoanalyze/psychoanalyze/commit/13ab75a460f91ccd03b6576b2e217cda4eb02edc))

### Fix

* fix: use explicit include for poetry package ([`ba26cee`](https://github.com/psychoanalyze/psychoanalyze/commit/ba26cee27cc4e3933c34c50069613250cf3952f9))

### Unknown

* Merge pull request #72 from psychoanalyze/docs/ipython

Docs/ipython ([`0316325`](https://github.com/psychoanalyze/psychoanalyze/commit/03163256401322cbe3a98eb89318f15a65d7699e))


## v0.8.7 (2023-08-04)

### Chore

* chore(release): release 0.8.7 ([`2484195`](https://github.com/psychoanalyze/psychoanalyze/commit/24841955c3f415a199fcc80db99ecc2a6aecf6e8))

### Dev

* dev: remove to-be-deprecated default python formatter setting vscode ([`1d58776`](https://github.com/psychoanalyze/psychoanalyze/commit/1d587760e609646170a1eb5ae0f14beeaa1a0e1e))

### Fix

* fix: add docstring to check tab completion in ipython ([`820a754`](https://github.com/psychoanalyze/psychoanalyze/commit/820a754901bb7ea223ae34b3bd8e45212571b804))

### Unknown

* Merge pull request #71 from psychoanalyze/release/0.8.6

chore(release): release 0.8.6 ([`a087e64`](https://github.com/psychoanalyze/psychoanalyze/commit/a087e642840452dc9389776c4c5bae729fca2e62))


## v0.8.6 (2023-08-04)

### Chore

* chore(release): release 0.8.6 ([`36952c1`](https://github.com/psychoanalyze/psychoanalyze/commit/36952c1f731392ab91681186425dda54bcb6cadd))

* chore: Merge branch &#39;main&#39; into joss-submission ([`cc6a17c`](https://github.com/psychoanalyze/psychoanalyze/commit/cc6a17c1da9ecdb83601742a504651cd4adf6619))

### Deps

* deps: remove mkdocs ([`0738301`](https://github.com/psychoanalyze/psychoanalyze/commit/0738301c7016e3bd726995ab77baa5ebf1c4fd00))

### Documentation

* docs: Dan edits ([`7f2c6da`](https://github.com/psychoanalyze/psychoanalyze/commit/7f2c6da5fb5484527a5ba0748975332d4af245df))

* docs: jk bibtex doesnt work ([`cb47593`](https://github.com/psychoanalyze/psychoanalyze/commit/cb47593731e865f6e84229740dccc3dfafc99ed9))

* docs: bib to bibtex for pandoc convenience ([`f1d83b1`](https://github.com/psychoanalyze/psychoanalyze/commit/f1d83b17e93fd7dff9d160c6f71451a2313538fc))

* docs: fix loose admonition ([`c8c7f4f`](https://github.com/psychoanalyze/psychoanalyze/commit/c8c7f4fb03db13f8c874429b4d1e0ca5f9f3c788))

* docs: minor fixes to joss paper ([`dddd1dc`](https://github.com/psychoanalyze/psychoanalyze/commit/dddd1dce0545afeb5b2248cafedbea699e90d771))

* docs: adjust to new notebook layout ([`213c25b`](https://github.com/psychoanalyze/psychoanalyze/commit/213c25b179e3016ef8294bee927e057cf62f00af))

### Fix

* fix: circular import ([`2085395`](https://github.com/psychoanalyze/psychoanalyze/commit/208539539c85b1c0921914676849040b2157285c))

### Refactor

* refactor: dash ([`d221633`](https://github.com/psychoanalyze/psychoanalyze/commit/d221633b22b5636cac86722d2ba6b2fcfc7005a4))

### Unknown

* Merge pull request #70 from psychoanalyze/plot

fix: circular import ([`a290217`](https://github.com/psychoanalyze/psychoanalyze/commit/a290217e0ae28b2e52d64604ecf30ec097fd6bd0))

* Merge pull request #69 from psychoanalyze/docs/admonition

docs: fix loose admonition ([`a4e53ff`](https://github.com/psychoanalyze/psychoanalyze/commit/a4e53ffae09b0d978ddd213abea90c2206bceb0a))

* ci(pre-commit)

updates:
- [github.com/astral-sh/ruff-pre-commit: v0.0.280 → v0.0.281](https://github.com/astral-sh/ruff-pre-commit/compare/v0.0.280...v0.0.281) ([`38e9086`](https://github.com/psychoanalyze/psychoanalyze/commit/38e908611e2998cbd461d84adce1be5aab859d21))

* Merge pull request #66 from psychoanalyze/refactor/dash

Refactor/dash ([`c16af9b`](https://github.com/psychoanalyze/psychoanalyze/commit/c16af9b99d7b654c9f927997beb3022f864b3dc6))

* Merge pull request #65 from psychoanalyze/release/0.8.5

Release/0.8.5 ([`268b5b5`](https://github.com/psychoanalyze/psychoanalyze/commit/268b5b57dac0225dcdcb51dfc371b4ba08f4eb29))


## v0.8.5 (2023-07-31)

### Chore

* chore(release): release 0.8.5 ([`dd3251f`](https://github.com/psychoanalyze/psychoanalyze/commit/dd3251fd06bc175d78b8e599264b128476d2552e))

### Fix

* fix: duckdb install ([`c6ee295`](https://github.com/psychoanalyze/psychoanalyze/commit/c6ee295c0d718c226662a7f7281c6556c54be403))

### Unknown

* Merge pull request #64 from psychoanalyze/release/0.8.4

chore(release): release 0.8.4 ([`1c2e64d`](https://github.com/psychoanalyze/psychoanalyze/commit/1c2e64d559c6598853c98f5b28da89b6c556b636))


## v0.8.4 (2023-07-31)

### Chore

* chore(release): release 0.8.4 ([`9ac0d6c`](https://github.com/psychoanalyze/psychoanalyze/commit/9ac0d6c304491516f146c69fe1f5e0b16a449316))

### Ci

* ci: switch to manual releases ([`f2ed7d9`](https://github.com/psychoanalyze/psychoanalyze/commit/f2ed7d99f549ad5de7b661369fc2f7647627172f))

* ci: skip vcs release on semrel action ([`c9b40d0`](https://github.com/psychoanalyze/psychoanalyze/commit/c9b40d0e5b28cf6c440813f8fc400cba341a282a))

* ci: skip-build during sem-release ([`58ad63f`](https://github.com/psychoanalyze/psychoanalyze/commit/58ad63f635989f23b569e64fb9e4f9e97c1809ce))

### Documentation

* docs: minor language fixes ([`501c2e7`](https://github.com/psychoanalyze/psychoanalyze/commit/501c2e76f241d378ed4baa23d81c88b424fad07e))

* docs: first paper draft? ([`712d332`](https://github.com/psychoanalyze/psychoanalyze/commit/712d332aa4b7a237ce0fd70a8240d6f83edc6d29))

* docs: fix matjax syntax ([`6c66440`](https://github.com/psychoanalyze/psychoanalyze/commit/6c664407953d5f0b7a3596d0f47ceb276fe70c26))

* docs: try plain latex ([`f5a237f`](https://github.com/psychoanalyze/psychoanalyze/commit/f5a237f3c52f2319c26b1452ec70a603ee32c1dc))

* docs: add justification, equation ([`e4a20fc`](https://github.com/psychoanalyze/psychoanalyze/commit/e4a20fcfc37d2308cd6d3ca4e2cbb0c02d618f78))

* docs: add refs ([`d672ede`](https://github.com/psychoanalyze/psychoanalyze/commit/d672ededc511c559ed1b4870638839443ee02046))

* docs: test paper build ([`01bc172`](https://github.com/psychoanalyze/psychoanalyze/commit/01bc172e01df22095eab031e38f0663e4a3bbc09))

### Fix

* fix: move notebooks to separate repo ([`2979296`](https://github.com/psychoanalyze/psychoanalyze/commit/2979296a958399331275b1a34d4e2caedc5655a0))

### Nb

* nb: fix dash link to go to root hub link ([`9287dcd`](https://github.com/psychoanalyze/psychoanalyze/commit/9287dcdb506c5136eb17d879cc45fdf03c6a32bc))

### Unknown

* Merge pull request #63 from psychoanalyze/nb/tutorial

fix: move notebooks to separate repo ([`b124b9f`](https://github.com/psychoanalyze/psychoanalyze/commit/b124b9f4ef653ded1b24d714b3270912fc886a2d))

* Merge pull request #62 from psychoanalyze/nb/dash-link

nb: fix dash link to go to root hub link ([`d69a464`](https://github.com/psychoanalyze/psychoanalyze/commit/d69a4640c809bfb359f24df40f2f5900ce3d967a))

* Merge pull request #61 from psychoanalyze/ci/manual-releases

ci: switch to manual releases ([`6d6f85b`](https://github.com/psychoanalyze/psychoanalyze/commit/6d6f85bc7b45050b124fe5756543efe948151ae5))

* Merge pull request #60 from psychoanalyze/semrel/skip-build

ci: skip vcs release on semrel action ([`f90d637`](https://github.com/psychoanalyze/psychoanalyze/commit/f90d6379abe263c97efe2d14fb338a0709e2c471))

* Merge branch &#39;main&#39; into semrel/skip-build ([`6822293`](https://github.com/psychoanalyze/psychoanalyze/commit/6822293d02c7ea39d333ce56f9bccc72e47d730d))

* Merge pull request #59 from psychoanalyze/semrel/skip-build

ci: skip-build during sem-release ([`d3979fb`](https://github.com/psychoanalyze/psychoanalyze/commit/d3979fb25e75e7642003e1f7c2d32ade5e17bae8))

* Merge pull request #58 from psychoanalyze/build/dev-deps

Build/dev deps ([`ad20439`](https://github.com/psychoanalyze/psychoanalyze/commit/ad20439821f1465474aaa4821b9df69815a37a5f))


## v0.8.3 (2023-07-30)

### Chore

* chore(release): release 0.8.3 ([`bb03a8c`](https://github.com/psychoanalyze/psychoanalyze/commit/bb03a8ccb46cd30f38d66ee6b916135562df4dad))

### Deps

* deps: update lockfile ([`7f7c400`](https://github.com/psychoanalyze/psychoanalyze/commit/7f7c400959de247fa9113080af9f470904e02c35))

### Fix

* fix: move some dependencies to dev group ([`cf35e47`](https://github.com/psychoanalyze/psychoanalyze/commit/cf35e47196ec11c106c9afc31d3c040f64fc0161))

### Unknown

* Merge pull request #57 from psychoanalyze/release/0.8.2

Release/0.8.2 ([`92ad95b`](https://github.com/psychoanalyze/psychoanalyze/commit/92ad95bd4e51817ce177cba953b8de6a6e579246))


## v0.8.2 (2023-07-29)

### Chore

* chore(release): release 0.8.2 ([`e493a3a`](https://github.com/psychoanalyze/psychoanalyze/commit/e493a3ab2806e34add74a4df01c41d21068f7bdb))

* chore: python specify patch version ([`47a0d74`](https://github.com/psychoanalyze/psychoanalyze/commit/47a0d74786d7915e623781c19675fe913b14d603))

* chore: Merge branch &#39;main&#39; into semver/force-patch ([`b1735bc`](https://github.com/psychoanalyze/psychoanalyze/commit/b1735bc4796cd2c801594298b49e3176eb0792e0))

### Ci

* ci: pin python-semantic-release gh action version ([`f23aad5`](https://github.com/psychoanalyze/psychoanalyze/commit/f23aad5b1b9f91648848933f17ada0b93e460bbe))

### Dev

* dev: update lockfile ([`ab1945e`](https://github.com/psychoanalyze/psychoanalyze/commit/ab1945e7c28cb6e379f4302adca9f7e535cf9cb2))

### Unknown

* Merge pull request #56 from psychoanalyze/python/patch-config

chore: python specify patch version ([`7e84dfb`](https://github.com/psychoanalyze/psychoanalyze/commit/7e84dfb5010c04637a7d1c3dc9247922b26f6d27))

* Merge pull request #55 from psychoanalyze/build/python-versions

build: allow more python versions in config ([`51d3018`](https://github.com/psychoanalyze/psychoanalyze/commit/51d3018b52ebd8c811225f47b9e4f319d9437c51))

* build: allow more python versions in config ([`376b557`](https://github.com/psychoanalyze/psychoanalyze/commit/376b557be5c414245fe769e547432bb12bd6406a))

* Merge pull request #54 from psychoanalyze/ci/patch

ci: pin python-semantic-release gh action version ([`54550f5`](https://github.com/psychoanalyze/psychoanalyze/commit/54550f5848d2d26e9572d05befdba724e318cb77))

* Merge pull request #53 from psychoanalyze/semver/force-patch

Semver/force patch ([`9dbf827`](https://github.com/psychoanalyze/psychoanalyze/commit/9dbf8278e3b0fd59689539a99a286a96cefa4b32))

* Merge pull request #52 from psychoanalyze/semver/force-patch

chore(release): release 0.8.1 ([`05a5401`](https://github.com/psychoanalyze/psychoanalyze/commit/05a5401a2003af1b72449b2e648569835bedd009))


## v0.8.1 (2023-07-29)

### Chore

* chore(release): release 0.8.1 ([`2c6bbaa`](https://github.com/psychoanalyze/psychoanalyze/commit/2c6bbaaa1eb5fff6052254ccadfd6b7e879a24d8))

* chore(release): release 0.8.0 ([`3c1c24e`](https://github.com/psychoanalyze/psychoanalyze/commit/3c1c24e62ee2cb7a1c18a949c7f119a96b2593c0))

* chore: Merge branch &#39;dev&#39; of https://github.com/psychoanalyze/psychoanalyze into dev ([`1c3c1dc`](https://github.com/psychoanalyze/psychoanalyze/commit/1c3c1dc8a7e375d241696af175a1f22ab9dc0f88))

* chore: merge main; rebase for dev merges from now on! ([`a030f96`](https://github.com/psychoanalyze/psychoanalyze/commit/a030f96f267723e4589e795ff2d3ebc870034cc1))

* chore: remove unused fn ([`4cff93d`](https://github.com/psychoanalyze/psychoanalyze/commit/4cff93ddb6ddb805e771582f8fa9620e6c72ed84))

* chore: Merge branch &#39;dev&#39; of https://github.com/psychoanalyze/psychoanalyze into dev ([`49ec39e`](https://github.com/psychoanalyze/psychoanalyze/commit/49ec39e2b394ec19421a15837b6d4ca132759fef))

* chore: remove legacy tests ([`3871346`](https://github.com/psychoanalyze/psychoanalyze/commit/3871346fa876138a7eeb8ea9f3a62106f98d04c5))

* chore: Merge branch &#39;dev&#39; of https://github.com/psychoanalyze/psychoanalyze into dev ([`71d46cc`](https://github.com/psychoanalyze/psychoanalyze/commit/71d46cc9532e270b33290ca48adcef7e33812204))

* chore: Merge branch &#39;main&#39; of https://github.com/psychoanalyze/psychoanalyze ([`292f747`](https://github.com/psychoanalyze/psychoanalyze/commit/292f74734e8ed504efd7b3551809d5b570a88c2b))

* chore: Merge branch &#39;main&#39; of https://github.com/psychoanalyze/psychoanalyze ([`8ac341a`](https://github.com/psychoanalyze/psychoanalyze/commit/8ac341ade571a433c0360c21ebd40c0c481d18db))

### Ci

* ci: increase semantic-release verbosity ([`9285c14`](https://github.com/psychoanalyze/psychoanalyze/commit/9285c14d881d2be0b0536f53352771f2e7ed41ea))

* ci: auto pr merges for me and not for thee (#46)

* ci: auto pr merges for me and not for thee

* ci: use check success check ([`ddaec05`](https://github.com/psychoanalyze/psychoanalyze/commit/ddaec054c91ce71afca8a0bc87712f37cc30225b))

* ci(Mergify): configuration update (#44)

Signed-off-by: Ty Schlichenmeyer &lt;ty.schlich@gmail.com&gt; ([`dd2b412`](https://github.com/psychoanalyze/psychoanalyze/commit/dd2b412ed32d911a08499db93437635ef8b9607e))

* ci: release to main branch (#39) ([`0b8111e`](https://github.com/psychoanalyze/psychoanalyze/commit/0b8111efb9a2536cc67c18fa68d87342ae8e3364))

* ci: position strict option ([`090eee2`](https://github.com/psychoanalyze/psychoanalyze/commit/090eee2bf2cc6fe6acb4f73e71761beeaa7e66a5))

* ci: add strict command for sem-release (#34) ([`e7675be`](https://github.com/psychoanalyze/psychoanalyze/commit/e7675be411dbedd150b8981939d607487e36a4e7))

* ci: add head arg to gh pr create ([`cea76ef`](https://github.com/psychoanalyze/psychoanalyze/commit/cea76ef7fe92dc5b1bf87a8ac0a92d005363c049))

* ci: token again ([`4205fe7`](https://github.com/psychoanalyze/psychoanalyze/commit/4205fe7e62001399f7afa28374a2ff49c1a68983))

* ci: match token again ([`3cbcb57`](https://github.com/psychoanalyze/psychoanalyze/commit/3cbcb57cc07b3043db806aa7d689b850fd1fd884))

* ci: token again ([`16b1847`](https://github.com/psychoanalyze/psychoanalyze/commit/16b1847ebfc4e5136dbdd0825abe0bb3ad512904))

* ci: match token again ([`e2fa60c`](https://github.com/psychoanalyze/psychoanalyze/commit/e2fa60ccc1e357c1d9c084d8f38d579d50992e6b))

* ci: add head sha to pr branch name ([`47442a0`](https://github.com/psychoanalyze/psychoanalyze/commit/47442a0967197a96675e0abba689ddf339432728))

* ci: try gh token again ([`89e04a8`](https://github.com/psychoanalyze/psychoanalyze/commit/89e04a80ad6f668cd7a5c7cc5c09becb44dfad8c))

* ci: rename gh_token ([`fb04f35`](https://github.com/psychoanalyze/psychoanalyze/commit/fb04f357b26cd9cc08b9b4650489a0242c8c1423))

* ci: allow release from release branch ([`ecca775`](https://github.com/psychoanalyze/psychoanalyze/commit/ecca775508467a73d1bc2b42e848299b23663b0a))

* ci: use 8.0 python-semantic-release syntax ([`d33476d`](https://github.com/psychoanalyze/psychoanalyze/commit/d33476d1db46251d50215bf21c41ae4f2d45e1fe))

* ci: remove old version command ([`cda0eee`](https://github.com/psychoanalyze/psychoanalyze/commit/cda0eee2bb4f24f75d7b495ab647fe58dbb6c975))

* ci: new branch for version release ([`4fe4098`](https://github.com/psychoanalyze/psychoanalyze/commit/4fe409876cdb589b21c8f70012c808139234210e))

* ci: install deps ([`4ecf8c3`](https://github.com/psychoanalyze/psychoanalyze/commit/4ecf8c305de05194240736da8706dc27d55b9356))

* ci: install deps ([`93409b1`](https://github.com/psychoanalyze/psychoanalyze/commit/93409b102a1f63eb1273ba8c765d6cd62b9c6b89))

* ci: install poetry for semantic-release ([`a55f089`](https://github.com/psychoanalyze/psychoanalyze/commit/a55f089b7175ff63167623025db00c10b294706e))

* ci: install poetry for semantic-release ([`6559a87`](https://github.com/psychoanalyze/psychoanalyze/commit/6559a879ccedad8b3017e58bb45a7d8dbe698565))

* ci: release on push to main ([`328173b`](https://github.com/psychoanalyze/psychoanalyze/commit/328173b0cddbd36de2549bfac50113628daf67b9))

* ci: release on push to main ([`0a068c9`](https://github.com/psychoanalyze/psychoanalyze/commit/0a068c9262bc2eec3a345e0c9dcdc20eebd758e9))

* ci: only run release workflow on ci success ([`0e04fdd`](https://github.com/psychoanalyze/psychoanalyze/commit/0e04fddc7494aa25640605d675c3b6f0b3b97b21))

* ci: separate action for release ([`d463831`](https://github.com/psychoanalyze/psychoanalyze/commit/d463831e952d7c3ae23070fb8cb2782f98ce1ecc))

* ci: check out head ref during checkout action for semantic release ([`99fd642`](https://github.com/psychoanalyze/psychoanalyze/commit/99fd642b6278439812217324e2d2583c9e2efbc9))

* ci: force prs to main ([`3c85434`](https://github.com/psychoanalyze/psychoanalyze/commit/3c85434367c2cc624863ff81ee3255bf64523e0d))

* ci: fix typo for &#34;state&#34; ([`cb7f938`](https://github.com/psychoanalyze/psychoanalyze/commit/cb7f938f571f02ec7873a0a650b7a087b072b4c6))

* ci: just check status event ([`25e044c`](https://github.com/psychoanalyze/psychoanalyze/commit/25e044c66d3e1a646dbdd3c2ccbe8869988b5de6))

* ci: try check suite instead of check run ([`e8d468e`](https://github.com/psychoanalyze/psychoanalyze/commit/e8d468e7eb76316e5124d3e08b14d2cb6ad02c3b))

* ci: fix workflow syntax ([`69d9021`](https://github.com/psychoanalyze/psychoanalyze/commit/69d90214910f95b6a9496add7ffe6223ddad2511))

* ci: try conditional workflow run ([`2f6841a`](https://github.com/psychoanalyze/psychoanalyze/commit/2f6841a65a7225d69e1e4f6f7130835300d1ef77))

* ci: try remove dev container and add pre-commit check to ci workflow ([`7dc4ac9`](https://github.com/psychoanalyze/psychoanalyze/commit/7dc4ac943bab6bf8d775d956595d5dd695520df9))

* ci: force pre-commit, use active venv for poetry ([`b3583cc`](https://github.com/psychoanalyze/psychoanalyze/commit/b3583cc169ec8cb9f426f4d7b171ee898d17400f))

* ci: run checks in dev container ([`f78957c`](https://github.com/psychoanalyze/psychoanalyze/commit/f78957c50c9d342824b99541bcd041a890c10f7f))

* ci: try using dev container for env setup ([`ab7f05b`](https://github.com/psychoanalyze/psychoanalyze/commit/ab7f05b123c91c04854c0b874bb95fe9de8b40e2))

* ci: re-add secrets to tasks ([`4736042`](https://github.com/psychoanalyze/psychoanalyze/commit/473604205f6bc5e5fab8b6a5ff44148e9fa79f69))

### Dash

* dash: fix url link to nb ([`881a45b`](https://github.com/psychoanalyze/psychoanalyze/commit/881a45b32bebd27408cd6acb2298aecdf0b655ab))

* dash: remove lambda and gamma inputs ([`c2a434b`](https://github.com/psychoanalyze/psychoanalyze/commit/c2a434b92bbce1c8788bf3deea59d39dc4dc24dc))

### Deps

* deps: update dbt-core (#42) ([`65631ab`](https://github.com/psychoanalyze/psychoanalyze/commit/65631ab537f0c45ee7880c06c0c279f3923f48b7))

* deps: pin poetry ([`807ae08`](https://github.com/psychoanalyze/psychoanalyze/commit/807ae08af81944c57e5550ed87ce58d6c6b6b303))

* deps: update ruff ([`59745d4`](https://github.com/psychoanalyze/psychoanalyze/commit/59745d4ce0fc57c9b0cc860264f3e820133ff2b7))

### Dev

* dev: install gh pr extension in devcontainer ([`0295e9f`](https://github.com/psychoanalyze/psychoanalyze/commit/0295e9fc97bd905fee987eed5d3fecc5d97e2a8b))

* dev: clean up default extensions ([`dbfe890`](https://github.com/psychoanalyze/psychoanalyze/commit/dbfe8901024f349b5b0be0fd13668a79c7de946c))

### Documentation

* docs: isolate deps/make optiona, add content for viz + other (#45) ([`75687eb`](https://github.com/psychoanalyze/psychoanalyze/commit/75687ebe158ad3c8eb3ace2bd37e7bbe4619b616))

* docs(dash): fix url link to go to main not master (#43) ([`1d8a005`](https://github.com/psychoanalyze/psychoanalyze/commit/1d8a005ca3f456514795812fcd057e59aae92357))

* docs: tweak contributing language ([`e33fde0`](https://github.com/psychoanalyze/psychoanalyze/commit/e33fde0e09b73ddafd86859b94ad7bc0a0bc27b0))

* docs: nav ([`83defdd`](https://github.com/psychoanalyze/psychoanalyze/commit/83defdda47d69e634767f4066b78757ee5e11d91))

* docs: finishing touches ([`68601af`](https://github.com/psychoanalyze/psychoanalyze/commit/68601af290e33a6c14973053b9eb6db10e02fca7))

* docs: almost there! ([`4ba0bb5`](https://github.com/psychoanalyze/psychoanalyze/commit/4ba0bb5899b0694964be6a7c97c4992a5b18eb92))

* docs: use icon for docs logo ([`2f401e9`](https://github.com/psychoanalyze/psychoanalyze/commit/2f401e9ca1e9d2672943fee737881a730242588f))

* docs: dashboard guide ([`297ff47`](https://github.com/psychoanalyze/psychoanalyze/commit/297ff4717bf3d22e7697d0f3ed6e364fe7892436))

* docs: home page phrasing ([`8965dc2`](https://github.com/psychoanalyze/psychoanalyze/commit/8965dc21280a1a68c568dfd3dd018765270429cc))

* docs: tweak settings &amp; main page language ([`bf91d31`](https://github.com/psychoanalyze/psychoanalyze/commit/bf91d31ad3a0c1b7be88cb7420b4abe10b381091))

* docs: home page ([`2d1d620`](https://github.com/psychoanalyze/psychoanalyze/commit/2d1d620101a903e52b8231d50e072fa5257326e1))

* docs: dashboard ([`6576fbc`](https://github.com/psychoanalyze/psychoanalyze/commit/6576fbc0b215b36c345c783cfb8bdc9e09661a28))

* docs: notebook tweaks ([`58180e4`](https://github.com/psychoanalyze/psychoanalyze/commit/58180e45b2b974c122b8af7f1e369d56b51c61a1))

* docs: notebooks ([`3af3773`](https://github.com/psychoanalyze/psychoanalyze/commit/3af3773c5a8d4e0082d6df1b494ea55af35f4116))

* docs: more language tweaks ([`e570dd7`](https://github.com/psychoanalyze/psychoanalyze/commit/e570dd7b3873253a59e4dd6711084b5a53724a30))

* docs: fix some language ([`cf61828`](https://github.com/psychoanalyze/psychoanalyze/commit/cf61828a4dce3d6e47e7309e91ecf29972460262))

* docs: match subtitle ([`4e592e1`](https://github.com/psychoanalyze/psychoanalyze/commit/4e592e1d902aff1536a4a70f753fdc1dc097dbc6))

* docs: &#34;On this page&#34; instead of &#34;Table of Contents&#34; ([`7d80840`](https://github.com/psychoanalyze/psychoanalyze/commit/7d808405ef433f167f610e6c82ae75ded89184fb))

### Feature

* feat: cli dash command ([`72de7c8`](https://github.com/psychoanalyze/psychoanalyze/commit/72de7c8b92ee76cdd8306a6e18ab332b7e7e2c5a))

* feat: CLI commands! Just --version for now. ([`4e1391b`](https://github.com/psychoanalyze/psychoanalyze/commit/4e1391bcd07427ae918569825af5149f5ee68347))

### Fix

* fix: use latest release for semantic-release action ([`b0f5ef3`](https://github.com/psychoanalyze/psychoanalyze/commit/b0f5ef3802200ca64d371f28f0193517c03df988))

* fix: hotfix for version bump ([`244ff0a`](https://github.com/psychoanalyze/psychoanalyze/commit/244ff0a6ae7831352c29265961c2ac61cc0873f9))

* fix(hot): subpackage install? (#48) ([`17c2740`](https://github.com/psychoanalyze/psychoanalyze/commit/17c274002b9caed169cc8db964ee3240eb69f650))

* fix: mkdocstrings python handler syntax ([`4654a4b`](https://github.com/psychoanalyze/psychoanalyze/commit/4654a4bee13ed9bd54f8a82a5704ff90edc1e1e6))

* fix: hard code gamma and lambda ([`63c3ef1`](https://github.com/psychoanalyze/psychoanalyze/commit/63c3ef152a387b97379810c6ab69ad42213b0dad))

* fix: cli ([`c99ab68`](https://github.com/psychoanalyze/psychoanalyze/commit/c99ab68f91d52e3a1b76b50eaf3251aff52f8bb3))

### Nb

* nb: change nb to readme (#47) ([`5d6b472`](https://github.com/psychoanalyze/psychoanalyze/commit/5d6b4727ae6796adc5a6cf3547dd90093e7edea6))

### Unknown

* Merge pull request #51 from psychoanalyze/semantic-release/verbosity

ci: increase semantic-release verbosity ([`2168703`](https://github.com/psychoanalyze/psychoanalyze/commit/2168703d6415f579f073833a1b0f76d4ba91df5b))

* Merge pull request #49 from psychoanalyze/hotfix/version-bump

fix: hotfix for version bump ([`290413a`](https://github.com/psychoanalyze/psychoanalyze/commit/290413a179e6435e236aec6c77deb64c34c9b177))

* Merge pull request #41 from psychoanalyze:bugfix/no-ref/notebook-url-link

dash: fix url link to nb ([`60b191c`](https://github.com/psychoanalyze/psychoanalyze/commit/60b191c30552dea9cd2f04b47f6271e0841dfb77))

* Dev (#40)

* ci: release to main branch

* docs: add notebook link ([`255ed16`](https://github.com/psychoanalyze/psychoanalyze/commit/255ed1683f2b8e569ec307fab88a14275ffe2f23))

* Dev (#38)

* ci: add strict command for sem-release

* ci: position strict option

* ci: remove &#34;ci&#34; workflow, not doing anything anymore

* ci: release &amp; publish in separate steps

* ci: use semantic-release template

---------

Signed-off-by: Ty Schlichenmeyer &lt;t.schlic@wustl.edu&gt; ([`2c4bc87`](https://github.com/psychoanalyze/psychoanalyze/commit/2c4bc87f3105059b9d989a4e3276aa0565ebd192))

* Dev (#37)

* ci: add strict command for sem-release

* ci: position strict option

* ci: remove &#34;ci&#34; workflow, not doing anything anymore

* ci: release &amp; publish in separate steps

---------

Signed-off-by: Ty Schlichenmeyer &lt;t.schlic@wustl.edu&gt; ([`9ea2aab`](https://github.com/psychoanalyze/psychoanalyze/commit/9ea2aab4a6c309b095542be13d28969c94f7ab04))

* Dev (#36)

* ci: add strict command for sem-release

* ci: position strict option

* ci: remove &#34;ci&#34; workflow, not doing anything anymore

---------

Signed-off-by: Ty Schlichenmeyer &lt;t.schlic@wustl.edu&gt; ([`d2a5ace`](https://github.com/psychoanalyze/psychoanalyze/commit/d2a5ace304211b8fe7bc7dbeea00dd69a25a997c))

* Dev (#32)

* ci: try gh token again

* ci: add head sha to pr branch name

* ci: match token again

* ci: token again

* ci: add head arg to gh pr create

* ci: give action write perms for pull requests ([`00329d7`](https://github.com/psychoanalyze/psychoanalyze/commit/00329d7537a3b8bfcdc3e71398514c8c6b3e8b36))

* Merge pull request #25 from psychoanalyze/dev

Dev ([`10bc38b`](https://github.com/psychoanalyze/psychoanalyze/commit/10bc38bc6f65b9c6c689d68e93d1321bbb06ee35))

* Merge branch &#39;main&#39; into dev

Signed-off-by: Ty Schlichenmeyer &lt;t.schlic@wustl.edu&gt; ([`c8348bb`](https://github.com/psychoanalyze/psychoanalyze/commit/c8348bb0c3917540e563cf2d2db98be640e35e46))

* Merge branch &#39;main&#39; into dev ([`aff5938`](https://github.com/psychoanalyze/psychoanalyze/commit/aff5938b0f64c185ebdcaaf8f1f2028ba3266808))

* Merge pull request #21 from psychoanalyze/dev

Dev ([`8f1e895`](https://github.com/psychoanalyze/psychoanalyze/commit/8f1e89549dc90fd9cbc9de15c120152b5b908dda))

* Merge pull request #18 from psychoanalyze/pre-commit-ci-update-config

ci(pre-commit) ([`47100f3`](https://github.com/psychoanalyze/psychoanalyze/commit/47100f3e4b269b12b5af8e0f0d99ef95e2e19fb6))

* Merge branch &#39;main&#39; into pre-commit-ci-update-config ([`354fbe8`](https://github.com/psychoanalyze/psychoanalyze/commit/354fbe86843d4eefcab5546e9ab27d8757db5a53))

* Merge pull request #20 from psychoanalyze/dev

Re-merge dev? ([`d9a6605`](https://github.com/psychoanalyze/psychoanalyze/commit/d9a6605898b336600ebbc04c2ed127c1c3044471))

* CLI and major docs updates

New feature! `psychoanalyze` CLI!  🤞 CI and release work the right way ([`f6dff4e`](https://github.com/psychoanalyze/psychoanalyze/commit/f6dff4e941cd3fcc18306cfbeb2d59082c9144ce))

* ci(pre-commit)

updates:
- [github.com/astral-sh/ruff-pre-commit: v0.0.278 → v0.0.280](https://github.com/astral-sh/ruff-pre-commit/compare/v0.0.278...v0.0.280) ([`3aa969d`](https://github.com/psychoanalyze/psychoanalyze/commit/3aa969d66ba750ee52480712600ecfc3dc0ab7f8))

* Merge pull request #16 from psychoanalyze/main

Tidy up GitHub Actions for versioning etc! ([`507e6e3`](https://github.com/psychoanalyze/psychoanalyze/commit/507e6e3724a92bd0c6c5d51ef18f9bafb439d756))

* Merge pull request #14 from psychoanalyze/schlich-patch-1

Update issue templates ([`8c841e6`](https://github.com/psychoanalyze/psychoanalyze/commit/8c841e6cfa3e754e7644692c93be1a596ad0baee))

* Merge branch &#39;main&#39; into schlich-patch-1 ([`eb02860`](https://github.com/psychoanalyze/psychoanalyze/commit/eb02860a36d2f6f6600afc5bd399fe31b6f372e6))

* Merge pull request #15 from psychoanalyze/dev

We&#39;re gonna have to open pull requests like adults now! ([`83ec4b2`](https://github.com/psychoanalyze/psychoanalyze/commit/83ec4b293a0590f690c0e20fb95920b7458678b6))

* [pre-commit.ci] auto fixes from pre-commit.com hooks

for more information, see https://pre-commit.ci ([`b43aa2a`](https://github.com/psychoanalyze/psychoanalyze/commit/b43aa2a7d413fd25b2f1680a9f6d42fcc428ecf2))

* Update issue templates ([`df0c3cd`](https://github.com/psychoanalyze/psychoanalyze/commit/df0c3cd8847ce139df2d657c4e0b6fef68a78748))

* Merge pull request #13 from psychoanalyze/pre-commit-ci-update-config

chore: [pre-commit.ci] pre-commit autoupdate ([`3f367c3`](https://github.com/psychoanalyze/psychoanalyze/commit/3f367c39e4d7f32d1b8a896bca435efad0f805b4))


## v0.7.1 (2023-07-23)

### Chore

* chore(release): release 0.7.1 ([`bd15032`](https://github.com/psychoanalyze/psychoanalyze/commit/bd1503243cb51552bf7176fe80ebdc48cba7ba48))

* chore: Merge branch &#39;main&#39; of https://github.com/psychoanalyze/psychoanalyze ([`c803454`](https://github.com/psychoanalyze/psychoanalyze/commit/c803454a2552374f575a37ae7a46ff80d3419bde))

* chore(release): release 0.7.0 ([`4c9b40f`](https://github.com/psychoanalyze/psychoanalyze/commit/4c9b40f5bf56ee9c5fb4b3ed6c80737b4788f280))

### Ci

* ci: revert to using local runner for semantic-release ([`86966af`](https://github.com/psychoanalyze/psychoanalyze/commit/86966afc11f12175d9d9c2f8cfe7aee5c3797771))

* ci: fix missing steps block key ([`e7861ab`](https://github.com/psychoanalyze/psychoanalyze/commit/e7861ab95aed33f5439bc4bcf44d40eb13e71922))

### Fix

* fix: undo strict since release step is last ([`0287421`](https://github.com/psychoanalyze/psychoanalyze/commit/02874214881a94af6b412a01d54e650b1ff616d1))


## v0.7.0 (2023-07-23)

### Chore

* chore(release): release 0.7.0 ([`6bda47c`](https://github.com/psychoanalyze/psychoanalyze/commit/6bda47c3278322920c9661ddb27b2a65ffa67266))

* chore: remove conda config for faster binder image build ([`957f575`](https://github.com/psychoanalyze/psychoanalyze/commit/957f57544febe5458339eda5763f02780bae909c))

* chore: update version ([`875c767`](https://github.com/psychoanalyze/psychoanalyze/commit/875c76757d4253438b9852fa61b9eb97c5680fc0))

* chore: upgrade version ([`334839c`](https://github.com/psychoanalyze/psychoanalyze/commit/334839cfb85f0139400e3ad7023ce12795773058))

### Ci

* ci: customize semantic-release commit message to fit conventional commit style ([`79821a6`](https://github.com/psychoanalyze/psychoanalyze/commit/79821a62a10408aa7bd37b59ed118a5e997915cf))

### Dash

* dash: procfile typo ([`7aad841`](https://github.com/psychoanalyze/psychoanalyze/commit/7aad8413c94f98ddd21d413e7da16e83b71445c8))

* dash: update procfile ([`bcea14f`](https://github.com/psychoanalyze/psychoanalyze/commit/bcea14f54420ed10301ff381a3a0353185315cfe))

* dash: add slope/intercept formulation ([`c64d83b`](https://github.com/psychoanalyze/psychoanalyze/commit/c64d83b70b6b4997ef99dffac9386a2b47feb674))

* dash: cleanup ([`178da30`](https://github.com/psychoanalyze/psychoanalyze/commit/178da3052c2d2967db00a046f078e04ae2375e69))

* dash: cleanup ([`ed0e9ce`](https://github.com/psychoanalyze/psychoanalyze/commit/ed0e9ce5e12afacc4223611459066dffc62a536f))

### Deps

* deps: docs dependencies ([`96d0b5d`](https://github.com/psychoanalyze/psychoanalyze/commit/96d0b5db4c3d2bd36503fd59fde014e6238e346a))

### Documentation

* docs: fix python version in pyproject classifiers ([`a9ae5bd`](https://github.com/psychoanalyze/psychoanalyze/commit/a9ae5bd4e87f2344137926ad459789adf73cbf03))

* docs: take install instructions out of readme ([`73d17bf`](https://github.com/psychoanalyze/psychoanalyze/commit/73d17bf2f0dafe0121c36d8ec7a96357fcd4381c))

### Feature

* feat: reorganize proj architecture ([`3f0e885`](https://github.com/psychoanalyze/psychoanalyze/commit/3f0e8859a0e125eeeb9faa12071c21c0d1dfa351))

### Fix

* fix: re-release ([`582eeff`](https://github.com/psychoanalyze/psychoanalyze/commit/582eeffae5f7df07b5a2e97a7dbd07da94dfc9f5))

* fix: poetry settings ([`a83a789`](https://github.com/psychoanalyze/psychoanalyze/commit/a83a789980141ef48e18825e070f3f08a0372cbb))

* fix: maintenance &amp; notebooks ([`6757ad6`](https://github.com/psychoanalyze/psychoanalyze/commit/6757ad6cde640888aefa70c9713bf30a3144cf76))

### Style

* style: give favicon white bg ([`aab4a8b`](https://github.com/psychoanalyze/psychoanalyze/commit/aab4a8b2293be7f6fbd83ac06686fbc1faa7eca3))


## v0.6.3 (2023-07-19)

### Dash

* dash: rename columns to match slope + intercept formulation ([`e0da067`](https://github.com/psychoanalyze/psychoanalyze/commit/e0da0671202b2990323a73b62f88d92bc18ef536))

* dash: fix xrange pin ([`d8afa7d`](https://github.com/psychoanalyze/psychoanalyze/commit/d8afa7da36b1e545129745430f46ccd4aefd116a))

* dash: add model trace ([`b135d64`](https://github.com/psychoanalyze/psychoanalyze/commit/b135d6471504839192f73d0f2d39b6921b1cc09e))

* dash: paginate points table ([`ce88a2e`](https://github.com/psychoanalyze/psychoanalyze/commit/ce88a2e9be73a282da68250eaccea391d062a03a))

* dash: add color to block param ([`857907f`](https://github.com/psychoanalyze/psychoanalyze/commit/857907f03c3355f0861290bb504f0ca6f287f750))

* dash: show/hide F(x) ([`1f208d0`](https://github.com/psychoanalyze/psychoanalyze/commit/1f208d00cbe6eb5589789aecb28cd98874414ea2))

### Dev

* dev: release ([`83b5700`](https://github.com/psychoanalyze/psychoanalyze/commit/83b57007a13e7e3b4ca5570d704ccb36c35baf61))

* dev: run black first in pre-commit ([`d4bf4a3`](https://github.com/psychoanalyze/psychoanalyze/commit/d4bf4a324c1b23d7c0611f570f8b4fce93b54c6d))

### Fix

* fix: logistic input transformation ([`2d31caa`](https://github.com/psychoanalyze/psychoanalyze/commit/2d31caa4d7dc5e1a187b45042c5bded2011f34fe))

* fix: scale param ([`0671b72`](https://github.com/psychoanalyze/psychoanalyze/commit/0671b720d9358dd55b0e3714b56e838a5cf57700))

* fix: plot multiple fits ([`d6cb230`](https://github.com/psychoanalyze/psychoanalyze/commit/d6cb230b291a7b1f1c4e2c966d8259cdd866143b))

### Style

* style: move upload box ([`ad9e69d`](https://github.com/psychoanalyze/psychoanalyze/commit/ad9e69dee5fc798bc0613c5015c8688e9ca8d439))

* style: F(x) label ([`a3c1e7a`](https://github.com/psychoanalyze/psychoanalyze/commit/a3c1e7aa03ad411a82f420878c6ec669a0fabc23))

### Test

* test: remove orphaned test ([`b385a86`](https://github.com/psychoanalyze/psychoanalyze/commit/b385a864cfa4c9302bbf1cef706188daa0234a7d))

* test: fix broken test ([`9e3d846`](https://github.com/psychoanalyze/psychoanalyze/commit/9e3d8461728525d496764308f1df880db6a651ca))

### Unknown

* [pre-commit.ci] pre-commit autoupdate

updates:
- [github.com/astral-sh/ruff-pre-commit: v0.0.277 → v0.0.278](https://github.com/astral-sh/ruff-pre-commit/compare/v0.0.277...v0.0.278) ([`6cb272b`](https://github.com/psychoanalyze/psychoanalyze/commit/6cb272b0993d6e231acfe53c1c3b0918e8b73581))


## v0.6.2 (2023-07-16)

### Dash

* dash: cleaner upload toggle ([`0672ab9`](https://github.com/psychoanalyze/psychoanalyze/commit/0672ab992a7755f780f478e27f9704806db81e8b))

* dash: toggle upload space ([`79526ad`](https://github.com/psychoanalyze/psychoanalyze/commit/79526adfcc015fefeed15c9a5513cc1d4ffa87bb))

* dash: default tab simulate ([`238fdbe`](https://github.com/psychoanalyze/psychoanalyze/commit/238fdbe8a9cb1ff94cfa17b8a158bce60685632d))

* dash: clear panels for upload tabl ([`5d6e59d`](https://github.com/psychoanalyze/psychoanalyze/commit/5d6e59da9dfbb2c66368d1f9d3a970097f9b9ad6))

### Fix

* fix: upload data processing ([`da078d9`](https://github.com/psychoanalyze/psychoanalyze/commit/da078d99547e26befdb312df76f12ace613087ce))

### Test

* test: another broken test ([`d7aa616`](https://github.com/psychoanalyze/psychoanalyze/commit/d7aa61697c4c5b0ab45e9b3ac0e454a5e95c5a8d))

* test: fix broken test ([`649f8b7`](https://github.com/psychoanalyze/psychoanalyze/commit/649f8b7902bb4ebc675ed4c80383c88fbba5cdf6))

### Unknown

* 0.6.2

Automatically generated by python-semantic-release ([`d11167c`](https://github.com/psychoanalyze/psychoanalyze/commit/d11167c5aa2b2de51ce8b7174f0d4f924d7df183))


## v0.6.1 (2023-07-15)

### Fix

* fix: logit(hit rate) ([`49d53fa`](https://github.com/psychoanalyze/psychoanalyze/commit/49d53faebb871ac5e9317f5ce56c6171c0f046cd))

### Unknown

* 0.6.1

Automatically generated by python-semantic-release ([`6f26538`](https://github.com/psychoanalyze/psychoanalyze/commit/6f265383b8ba504cf7e4d054b6904432de1807b0))


## v0.6.0 (2023-07-15)

### Feature

* feat: feature-complete panel for basic psychometric curve fitting ([`aaf9e6a`](https://github.com/psychoanalyze/psychoanalyze/commit/aaf9e6aac66d89cabc6a5225f8ad0b7266f2faef))

* feat: feature-complete panel for basic psychometric curve fitting ([`8c61af8`](https://github.com/psychoanalyze/psychoanalyze/commit/8c61af83d06a96da1ee30674677f1596641b34cf))

### Fix

* fix: predicted trace ([`3232471`](https://github.com/psychoanalyze/psychoanalyze/commit/3232471e03b2b1ff811f64cae1e4bbd83633da30))

* fix: show eqn toggle ([`e3871e5`](https://github.com/psychoanalyze/psychoanalyze/commit/e3871e55dd07dee2b93454e40cd92f28e652ea57))

* fix: add intensities to points table ([`bc0f05c`](https://github.com/psychoanalyze/psychoanalyze/commit/bc0f05c22cb4df85404fab21d15781bb03a74c41))

### Performance

* perf: imports ([`90e3fb2`](https://github.com/psychoanalyze/psychoanalyze/commit/90e3fb203043133f5dd3f98863d43695f16be52d))

### Style

* style: tooltip for param checkboxes ([`a3b3482`](https://github.com/psychoanalyze/psychoanalyze/commit/a3b34827dd33a1f26af4b7a826a4a87f1e4c0498))

* style: input component cleanup ([`4da874c`](https://github.com/psychoanalyze/psychoanalyze/commit/4da874c271747ad0cd3f83c1ff6dfc7065cd75c4))

* style: consolidate param input layout ([`2f9e20b`](https://github.com/psychoanalyze/psychoanalyze/commit/2f9e20b609b6360b52e0dcfe24c8898e33229570))

* style: split layout into 3 columns ([`8db9d8d`](https://github.com/psychoanalyze/psychoanalyze/commit/8db9d8d96a4db6c8ac963776ce2802d42d1363e1))

* style: show psi equation ([`64ed0dd`](https://github.com/psychoanalyze/psychoanalyze/commit/64ed0dd3aab1e0dc7483ed6305481a71e2a1dce4))

### Unknown

* 0.6.0

Automatically generated by python-semantic-release ([`dd7c32d`](https://github.com/psychoanalyze/psychoanalyze/commit/dd7c32d9945ebfe9865fa0eaabdf6a4d76ff8302))


## v0.5.0 (2023-07-14)

### Dash

* dash: export data as duckdb, csv, json, parquet ([`4b7f30e`](https://github.com/psychoanalyze/psychoanalyze/commit/4b7f30e31c66820a4744691f9c50720bcc481532))

* dash: download csv button ([`40b73ad`](https://github.com/psychoanalyze/psychoanalyze/commit/40b73ad00925dcf8964ef956d7b4fa4f0424775e))

* dash: remove html and eps from export options ([`9405a20`](https://github.com/psychoanalyze/psychoanalyze/commit/9405a20a92d358f4766d512a7d84c1d05d7d1821))

* dash: add label for plot options ([`43fff1d`](https://github.com/psychoanalyze/psychoanalyze/commit/43fff1d0e4dfee00faa1ec7e0e47d0f7e0ea103d))

### Deps

* deps: kaleido ([`c674f01`](https://github.com/psychoanalyze/psychoanalyze/commit/c674f018a39b43e44457a094458ebc7a6f704238))

### Dev

* dev: enable debug ([`61228df`](https://github.com/psychoanalyze/psychoanalyze/commit/61228df8a7446acc5f9b0d1954e73778bd5cf805))

* dev: Merge branch &#39;main&#39; of https://github.com/psychoanalyze/psychoanalyze ([`c8a76ce`](https://github.com/psychoanalyze/psychoanalyze/commit/c8a76cef52b0fa51835685437e3b9cf60ac96a07))

* dev: enable debug with reloader disabled ([`a556e7e`](https://github.com/psychoanalyze/psychoanalyze/commit/a556e7e4c4885be8366a754a23caf2bd716e3058))

### Feature

* feat: fix x range to model ([`93c5c4e`](https://github.com/psychoanalyze/psychoanalyze/commit/93c5c4eac826037b84ef08aced0c6b8eda653c89))

### Refactor

* refactor: use pattern matching callbacks for x range ([`66aa188`](https://github.com/psychoanalyze/psychoanalyze/commit/66aa188d178b9eebcc2e808e71da47b5da9f9637))

* refactor: zip param values to names ([`3e16d84`](https://github.com/psychoanalyze/psychoanalyze/commit/3e16d848d7ee8fe7985c269818ffbfbbd0f8ac71))

### Style

* style: remove unimplemented modules ([`d42a4b2`](https://github.com/psychoanalyze/psychoanalyze/commit/d42a4b26b4dcfd599e8ff322b60e455927ce763f))

* style: remove unused tabs ([`62a6f8b`](https://github.com/psychoanalyze/psychoanalyze/commit/62a6f8bba93d9a816d2a781a94d7a890bbd177dd))

* style: radio buttons ([`6111fe7`](https://github.com/psychoanalyze/psychoanalyze/commit/6111fe7ae508382b25ce78328c7e9077ac8ba8ee))

* style: add logo &amp; font ([`137fa6d`](https://github.com/psychoanalyze/psychoanalyze/commit/137fa6d2d2587f899966b191f5680f2bd3d2febe))

### Unknown

* 0.5.0

Automatically generated by python-semantic-release ([`8e426cf`](https://github.com/psychoanalyze/psychoanalyze/commit/8e426cfb099922cd4f705e389a2546413dad4970))

* Merge pull request #12 from psychoanalyze/pre-commit-ci-update-config

[pre-commit.ci] pre-commit autoupdate ([`f71b080`](https://github.com/psychoanalyze/psychoanalyze/commit/f71b0809cdbf9ec18aee2b52ba7914578f12601e))

* [pre-commit.ci] pre-commit autoupdate

updates:
- [github.com/astral-sh/ruff-pre-commit: v0.0.276 → v0.0.277](https://github.com/astral-sh/ruff-pre-commit/compare/v0.0.276...v0.0.277)
- [github.com/psf/black: 23.3.0 → 23.7.0](https://github.com/psf/black/compare/23.3.0...23.7.0) ([`f5307c0`](https://github.com/psychoanalyze/psychoanalyze/commit/f5307c00bbb0eea4b59ec1e48e68f6a5c3aaa334))


## v0.4.12 (2023-07-11)

### Fix

* fix: undo Talisman usage ([`1d4efe8`](https://github.com/psychoanalyze/psychoanalyze/commit/1d4efe86315b8a05316862a9804115a09e3ffb99))

### Unknown

* 0.4.12

Automatically generated by python-semantic-release ([`727fac0`](https://github.com/psychoanalyze/psychoanalyze/commit/727fac0aafcf715278b23304c943cae8caf34691))


## v0.4.11 (2023-07-11)

### Ci

* ci: run black on all files ([`aa6e04e`](https://github.com/psychoanalyze/psychoanalyze/commit/aa6e04eb7aa819e72abcb1200a2b241ad8e58b2c))

* ci: add some pandera decorators for pipeline ([`83e239b`](https://github.com/psychoanalyze/psychoanalyze/commit/83e239b550f6c4350e9b8454fac0a106466881be))

### Dash

* dash: persist data cross different views ([`ca2d07c`](https://github.com/psychoanalyze/psychoanalyze/commit/ca2d07c665249f9dd6dfde67b23b584fece157d6))

* dash: show fit params in table ([`ba46f93`](https://github.com/psychoanalyze/psychoanalyze/commit/ba46f939a0cd07706283f1e8b4d022c2c81e999c))

* dash: update title ([`a5cb241`](https://github.com/psychoanalyze/psychoanalyze/commit/a5cb24171c60e2177d74e68b4e93d8a8b21c3625))

* dash: give predicted trace own color/label ([`2705d6d`](https://github.com/psychoanalyze/psychoanalyze/commit/2705d6d880c190d3e40c544d9e88ec052fe4a4b3))

* dash: display fitted values ([`72a3091`](https://github.com/psychoanalyze/psychoanalyze/commit/72a30915915eb446c0f20887ce37331422479adf))

### Dev

* dev: add github cli to devcontainer features ([`8bf721a`](https://github.com/psychoanalyze/psychoanalyze/commit/8bf721ade49a3fbd8c863bd77e02fc98833e5161))

* dev: more python formatter settings ([`75fb542`](https://github.com/psychoanalyze/psychoanalyze/commit/75fb54250e5b18758378d7664ebba167830538ed))

* dev: use python extension black + more extensions ([`21599a0`](https://github.com/psychoanalyze/psychoanalyze/commit/21599a0dc5fb76446bd561129931390d5e76ba7a))

* dev: black settings ([`57555db`](https://github.com/psychoanalyze/psychoanalyze/commit/57555db7149734b0ccf8829407f0c1976fa998a1))

* dev: add jupyter extension to defaults ([`ce70fa6`](https://github.com/psychoanalyze/psychoanalyze/commit/ce70fa65221bcb7da4dc2e33dd710b1b122f16fe))

* dev: add some vscode settings ([`31e72bf`](https://github.com/psychoanalyze/psychoanalyze/commit/31e72bfc35461a6b12242982b39ec9177a62f7bf))

* dev: shorten container name ([`8509885`](https://github.com/psychoanalyze/psychoanalyze/commit/8509885093deecf2b45336bdc521aa6f6c4e9270))

### Documentation

* docs: remove colab badge ([`f467052`](https://github.com/psychoanalyze/psychoanalyze/commit/f4670520c29fe0ad9b47c14e28971a55607e7357))

* docs: correct typo in license statement ([`d83bfa8`](https://github.com/psychoanalyze/psychoanalyze/commit/d83bfa8dfdce4b0fcc4bc5d5e56167c64e7ab9d0))

### Fix

* fix: https via flask-talisman ([`21727bb`](https://github.com/psychoanalyze/psychoanalyze/commit/21727bb671a1787d6aa04d8b454a375bfaade995))

### Refactor

* refactor: use pattern-matching callbacks to manage input args to callbacks ([`60e94c3`](https://github.com/psychoanalyze/psychoanalyze/commit/60e94c3fa136f0a476a8f1a582f3d927862b3c81))

* refactor: dash ([`d419889`](https://github.com/psychoanalyze/psychoanalyze/commit/d41988988ba3ee83fe25602c953a74bfc8cee932))

* refactor: stub out points.generate_index ([`ea2a452`](https://github.com/psychoanalyze/psychoanalyze/commit/ea2a452ebf64b5fea42a6146cea9b7278055d40e))

### Style

* style: dash layout &amp; styling ([`ab08476`](https://github.com/psychoanalyze/psychoanalyze/commit/ab08476f4ff9b40496a761d5cad8ecd4a41d5128))

* style: border radius, component layout ([`16e23f0`](https://github.com/psychoanalyze/psychoanalyze/commit/16e23f08bbe56b07e3d13b61926bcf67f9ccc674))

* style: put dash latex in block ([`47ba5cc`](https://github.com/psychoanalyze/psychoanalyze/commit/47ba5cccd841e4e166c20338e67d62b5178714a0))

### Unknown

* 0.4.11

Automatically generated by python-semantic-release ([`63e5d7b`](https://github.com/psychoanalyze/psychoanalyze/commit/63e5d7b6cc89e614088dc5711676224f4d47ef61))


## v0.4.10 (2023-07-10)

### Dash

* dash: logit view toggle ([`1289b15`](https://github.com/psychoanalyze/psychoanalyze/commit/1289b151a868dd039c2412a7107a9d13ffb798ae))

* dash: linear view ([`4172c29`](https://github.com/psychoanalyze/psychoanalyze/commit/4172c2954eb834b1f7ff3fb6c82bad85836beb45))

* dash: plot model trace ([`b56336a`](https://github.com/psychoanalyze/psychoanalyze/commit/b56336a03eb195a504d7c7bf8ad8080a61961bf3))

### Deps

* deps: update dash ([`ce46d2a`](https://github.com/psychoanalyze/psychoanalyze/commit/ce46d2a24f6ea2f40f206128e9ec74d62950cbe9))

### Dev

* dev: go back to single-container setup, replacing pymc with cmstanpy ([`5c3ae5e`](https://github.com/psychoanalyze/psychoanalyze/commit/5c3ae5efaa74c9d36fdee0d2a83b1bee369b758f))

### Fix

* fix: use trials as data source ([`efe7238`](https://github.com/psychoanalyze/psychoanalyze/commit/efe72382254533663d56786d70df762a975528ba))

### Refactor

* refactor: points plotting ([`8888e51`](https://github.com/psychoanalyze/psychoanalyze/commit/8888e51eb94c200c7585c4b2793f4d4eeb23a066))

* refactor: move logit into logistic calc fn ([`4ced59f`](https://github.com/psychoanalyze/psychoanalyze/commit/4ced59f0237e010c961e4c533fb036f5c7a54b25))

* refactor: put params in a dict ([`18569f9`](https://github.com/psychoanalyze/psychoanalyze/commit/18569f9fd70c2e649ebe218ecea2abf1ffd839bc))

### Style

* style: color model trace blue ([`f3f8f64`](https://github.com/psychoanalyze/psychoanalyze/commit/f3f8f64107d1e428fe14bb4e8a17e771c79b569f))

* style: display points in datatable ([`904fdd7`](https://github.com/psychoanalyze/psychoanalyze/commit/904fdd79e072abd7b514d3c49398755ea7bab2fd))

### Unknown

* 0.4.10

Automatically generated by python-semantic-release ([`d649cb3`](https://github.com/psychoanalyze/psychoanalyze/commit/d649cb3ebb1b9e7cae75588f08b2653b547dc6f5))


## v0.4.9 (2023-07-09)

### Fix

* fix: guess rate &amp; lapse rate ([`2a94512`](https://github.com/psychoanalyze/psychoanalyze/commit/2a94512417d70e521231ccae0c9293cf1cbcdd9b))

### Unknown

* 0.4.9

Automatically generated by python-semantic-release ([`e0ad0c1`](https://github.com/psychoanalyze/psychoanalyze/commit/e0ad0c1083062c8ad5161220e2b107ffe7e7a69d))


## v0.4.8 (2023-07-09)

### Fix

* fix: get intercept and slope params to work ([`c05211d`](https://github.com/psychoanalyze/psychoanalyze/commit/c05211d89e607e3212582fa6771789fb8f0fb867))

### Style

* style: add MOC indicator via dropdown ([`4c2e263`](https://github.com/psychoanalyze/psychoanalyze/commit/4c2e263a85822017e0f739f0deaf9abc1a5544a5))

### Unknown

* 0.4.8

Automatically generated by python-semantic-release ([`bd5438c`](https://github.com/psychoanalyze/psychoanalyze/commit/bd5438cc2fefa889917079888773be2fed1e7861))


## v0.4.7 (2023-07-09)

### Chore

* chore: revert dash app to debug and localhost ([`d2b0a3d`](https://github.com/psychoanalyze/psychoanalyze/commit/d2b0a3d73c848ec165b6f575738254f29514d655))

* chore: add .user.yml to gitignore ([`273471e`](https://github.com/psychoanalyze/psychoanalyze/commit/273471e6d72657986f48835eb475090e766e8cdb))

* chore: remove docs from docker compose for now ([`189e6bb`](https://github.com/psychoanalyze/psychoanalyze/commit/189e6bb85b7f741a2bcd0580df2b51d1c23fdf65))

### Ci

* ci: ignore bandit rule for 0.0.0.0 ([`75db510`](https://github.com/psychoanalyze/psychoanalyze/commit/75db510f52c4bc2139ae0c63ee1ee17e0ca4cfa4))

* ci: ignore bandit rule for 0.0.0.0 ([`af5dcff`](https://github.com/psychoanalyze/psychoanalyze/commit/af5dcff009b8924824dd2dd463afe6858e9198e0))

### Documentation

* docs: put modules before subpackages to match rendered docs ([`196e617`](https://github.com/psychoanalyze/psychoanalyze/commit/196e6171680ab7512ee68fcd89b3e024c8077cd6))

* docs: move block fns to block module from data module ([`d8a6468`](https://github.com/psychoanalyze/psychoanalyze/commit/d8a6468c0a6d3dad6cb4bae9211013563c23a5e9))

* docs: data submodules &amp; rename schemas to types ([`ed8327a`](https://github.com/psychoanalyze/psychoanalyze/commit/ed8327a4b0bc85e9624030e9389de4f4d1359a67))

* docs: better plot docstring ([`3e1da1f`](https://github.com/psychoanalyze/psychoanalyze/commit/3e1da1f1f2f6ee6dba90f79a17847cc31c37f2a4))

* docs: move strength_duration plot fn to module ([`c9747bb`](https://github.com/psychoanalyze/psychoanalyze/commit/c9747bbc0a1ba1108c5b4e773c2e8d2ec6e5de1d))

* docs: start distributing plot methods ([`e404089`](https://github.com/psychoanalyze/psychoanalyze/commit/e404089459d0e4365b1dde1031643b44ca331416))

* docs: outline + link subpackages and modules in top level init ([`55a23dd`](https://github.com/psychoanalyze/psychoanalyze/commit/55a23ddf304f7028eb81f70c75e7eca82c1e999c))

* docs: move copyright/license notices to comments outside of docstrings ([`d9e16bc`](https://github.com/psychoanalyze/psychoanalyze/commit/d9e16bc60a607b616691dfdf5fc78fff4bd18dda))

* docs: add copyright and license notices to all py files ([`4864587`](https://github.com/psychoanalyze/psychoanalyze/commit/4864587cbb5a84240396acc2b7c46319ead0fc91))

* docs: simplify structure ([`0d140fa`](https://github.com/psychoanalyze/psychoanalyze/commit/0d140fa57674863b82b67c28a3d8a3325ea34ac6))

* docs: send object docstrings down the hierarchy ([`b63acce`](https://github.com/psychoanalyze/psychoanalyze/commit/b63acce5ea92146de4615f2b8f7b87b7c1d349f0))

* docs: rearrange api ref page with nw hierarchy ([`b6936be`](https://github.com/psychoanalyze/psychoanalyze/commit/b6936becc17344c4411df8bf9180447adb6a1ff3))

* docs: rename api docs url to lowercase ([`6d2315f`](https://github.com/psychoanalyze/psychoanalyze/commit/6d2315fd54715985a4f241582f7f8907fa95ac3d))

* docs: tooling.md ([`37f9c35`](https://github.com/psychoanalyze/psychoanalyze/commit/37f9c357cde1a79c2064e2cca6969d5f2e50a3bb))

* docs: dashboard module docstring ([`3b7fd44`](https://github.com/psychoanalyze/psychoanalyze/commit/3b7fd44d18949e36496ae6d2e59884d7687669de))

* docs: add missing test file ([`69e988d`](https://github.com/psychoanalyze/psychoanalyze/commit/69e988d39157144c11d7dba9a491eeff7abee387))

* docs: add docstrings for test module ([`f8c57bc`](https://github.com/psychoanalyze/psychoanalyze/commit/f8c57bcfca900213afab3ba09d4ed8bc2f808f20))

* docs: use &#34;reference&#34; instead of &#34;documentation&#34; for api docs ([`9cb7163`](https://github.com/psychoanalyze/psychoanalyze/commit/9cb7163b1610c3e0315690344e65e69a4f7dcdbc))

* docs: add high-level API docs ([`f0a5117`](https://github.com/psychoanalyze/psychoanalyze/commit/f0a51170b75a830a31f07dff63188982e675a8be))

* docs: remove temporary note regarding package management ([`17a8baa`](https://github.com/psychoanalyze/psychoanalyze/commit/17a8baadbd3b963e96f6a1bf2c92b88752c48aa4))

* docs: update dashboard link in readme ([`74d0735`](https://github.com/psychoanalyze/psychoanalyze/commit/74d0735b002b233354b442ea854eca73666cafde))

* docs: add mkdocs container ([`9fa0e2c`](https://github.com/psychoanalyze/psychoanalyze/commit/9fa0e2c241cb6bfdc61c15206cb0d4b1c1b8c6f6))

* docs: use psychoanalyze org for repo link ([`51280bd`](https://github.com/psychoanalyze/psychoanalyze/commit/51280bd5a6577dcda29f575a39a86a150bff4d01))

### Fix

* fix: use n_trials instead of n_trials_per_level ([`3912f13`](https://github.com/psychoanalyze/psychoanalyze/commit/3912f13b672a487475ebf9bae3839272d3813cb2))

### Refactor

* refactor: piecewise index -&gt; result generation ([`f70560a`](https://github.com/psychoanalyze/psychoanalyze/commit/f70560a8c75274704c0c28ab111297c7fd7313db))

* refactor: inline full load path ([`4a9c00b`](https://github.com/psychoanalyze/psychoanalyze/commit/4a9c00b61c1e3c4cbd64ba14adb6603cb6328f92))

* refactor: move logit transform to points module ([`bfc76a7`](https://github.com/psychoanalyze/psychoanalyze/commit/bfc76a7cffa90819e355e19663108b838f265db2))

* refactor: inline index-generation ([`09dfd19`](https://github.com/psychoanalyze/psychoanalyze/commit/09dfd190e57aef00eef5d855681c1648e95a66cd))

* refactor: move hit rate calc to points ([`8f6e8b3`](https://github.com/psychoanalyze/psychoanalyze/commit/8f6e8b35eba2707959ebf15f8538ab908661ebf5))

* refactor: move logistic curve gen to blocks module ([`f81e9fb`](https://github.com/psychoanalyze/psychoanalyze/commit/f81e9fb818c9f34889f7e68e93da8cf9bcb808b4))

* refactor: move pandera types to types module ([`4bbe18b`](https://github.com/psychoanalyze/psychoanalyze/commit/4bbe18b1d74466e39e8d85d49ab4c358e8656c02))

* refactor: move ecdf plot to new ecdf module ([`1ef7bbe`](https://github.com/psychoanalyze/psychoanalyze/commit/1ef7bbe59d67443a5ce0352eeb5f9ea8c13d99d3))

* refactor: distrubute simulate module ([`693e202`](https://github.com/psychoanalyze/psychoanalyze/commit/693e202d6c386543d284e80dbeb82a19434021d2))

* refactor: segment submodules ([`05c3edc`](https://github.com/psychoanalyze/psychoanalyze/commit/05c3edcb6fe3303bbfd919127cbd8548d824d8c5))

### Style

* style: use cards for param inputs ([`b5cd3b0`](https://github.com/psychoanalyze/psychoanalyze/commit/b5cd3b055ce2c8ec0195d1772040016c61d9ce80))

* style: redo dash param component ([`0f970bf`](https://github.com/psychoanalyze/psychoanalyze/commit/0f970bf64b348ad32a5eda7e7016f9a442d57bb9))

### Test

* test: fix namespace collisions ([`2a4d9ba`](https://github.com/psychoanalyze/psychoanalyze/commit/2a4d9baa7f1b8a2bf90ecc86e545b3bfdc1fa79b))

* test: split up plot tests ([`2ea071d`](https://github.com/psychoanalyze/psychoanalyze/commit/2ea071d2228f6665f938de2af294bbe8274987c3))

### Unknown

* 0.4.7

Automatically generated by python-semantic-release ([`5acad21`](https://github.com/psychoanalyze/psychoanalyze/commit/5acad21bb3f83521fd09584a196fcf2af715f158))

* build: add mkdocs to deps ([`121ce3f`](https://github.com/psychoanalyze/psychoanalyze/commit/121ce3f5f045f98e5bc81003a89784ed58a6b630))

* Merge pull request #11 from psychoanalyze/pre-commit-ci-update-config

[pre-commit.ci] pre-commit autoupdate ([`362d537`](https://github.com/psychoanalyze/psychoanalyze/commit/362d537677b186ed4e29e06577c82ff381cf993c))

* [pre-commit.ci] pre-commit autoupdate

updates:
- https://github.com/charliermarsh/ruff-pre-commit → https://github.com/astral-sh/ruff-pre-commit ([`3c99fab`](https://github.com/psychoanalyze/psychoanalyze/commit/3c99fab3d51c2937d84cf90ea79d7d7bdd8d1035))

* Merge pull request #9 from psychoanalyze/pre-commit-ci-update-config

[pre-commit.ci] pre-commit autoupdate ([`4e433d2`](https://github.com/psychoanalyze/psychoanalyze/commit/4e433d21c57f4aae389c3142af4ac386fd35d7ed))

* Merge branch &#39;main&#39; into pre-commit-ci-update-config ([`55119a0`](https://github.com/psychoanalyze/psychoanalyze/commit/55119a0de55576749c967f4b3bebf966c6ae9c78))


## v0.4.6 (2023-07-04)

### Unknown

* 0.4.6

Automatically generated by python-semantic-release ([`7854c07`](https://github.com/psychoanalyze/psychoanalyze/commit/7854c0732cae606ec526f4a8133d3e5c4783d880))

* Merge pull request #10 from psychoanalyze/refactor

Refactor ([`f1baf41`](https://github.com/psychoanalyze/psychoanalyze/commit/f1baf41d02b92bf00b036a7df7ac7a0037609c4c))

* Merge branch &#39;main&#39; into refactor ([`4c71945`](https://github.com/psychoanalyze/psychoanalyze/commit/4c71945d621ca316449ec4d635d3b64150de24ce))


## v0.4.5 (2023-07-04)

### Chore

* chore: add docker extension to devcontainer ([`04455b7`](https://github.com/psychoanalyze/psychoanalyze/commit/04455b782af792523c598a5b1e9e29d65a9c6322))

* chore: restore black formatting to devcontainer ([`50b10f3`](https://github.com/psychoanalyze/psychoanalyze/commit/50b10f36391fc6c193ba01da21c2e5f0aa2f02cd))

* chore: update deps ([`0dd411e`](https://github.com/psychoanalyze/psychoanalyze/commit/0dd411ee9346c81125afda01b7567c7fd2fcc0bb))

* chore: bad yaml setting ([`61f6115`](https://github.com/psychoanalyze/psychoanalyze/commit/61f6115fb7e447d0eb745847f41ad99fc01185aa))

### Ci

* ci: add and adhere to all ruff rules ([`bf5cd21`](https://github.com/psychoanalyze/psychoanalyze/commit/bf5cd21b279deac96d144407d7b15279efabace1))

* ci: use psychoanalyze org for package ([`0d86fab`](https://github.com/psychoanalyze/psychoanalyze/commit/0d86fab88bbc71649c70db379ce3f76e2fdd93a6))

* ci: move tag to its own field ([`29fc29d`](https://github.com/psychoanalyze/psychoanalyze/commit/29fc29d1c1fa5a5ace46ddd93601ad0d11a9ab79))

* ci: switch image repo to gh ([`4d3c3e9`](https://github.com/psychoanalyze/psychoanalyze/commit/4d3c3e9ab29a6b74f8c51151f8bd0f831c5bcd8e))

* ci: revert to mypy external action ([`18de22b`](https://github.com/psychoanalyze/psychoanalyze/commit/18de22b75f6bc2785983ec258f77001067727865))

### Fix

* fix: dashboard ([`9a8f535`](https://github.com/psychoanalyze/psychoanalyze/commit/9a8f535c315cf8433661056d5b15c5f7615debc0))

### Performance

* perf: refactor api ([`2df70de`](https://github.com/psychoanalyze/psychoanalyze/commit/2df70de251f7b7257598219a8d945d9d0d80da14))

### Refactor

* refactor: data generation ([`fade84d`](https://github.com/psychoanalyze/psychoanalyze/commit/fade84d99ab948043b3fe7c6e5300ebd5ba5dec2))

* refactor: move data generation to callback ([`79df5f6`](https://github.com/psychoanalyze/psychoanalyze/commit/79df5f6b63417d245454a7ff797f4e76390112f5))

* refactor: make dash components its own module ([`16ce4d8`](https://github.com/psychoanalyze/psychoanalyze/commit/16ce4d871c8f7a32d6e586ede8321f8b69fa4704))

### Unknown

* 0.4.5

Automatically generated by python-semantic-release ([`cd92de8`](https://github.com/psychoanalyze/psychoanalyze/commit/cd92de8525eeec31d8c4031221bf559fcb9c3981))

* [pre-commit.ci] pre-commit autoupdate

updates:
- [github.com/pre-commit/pre-commit-hooks: v2.3.0 → v4.4.0](https://github.com/pre-commit/pre-commit-hooks/compare/v2.3.0...v4.4.0)
- [github.com/charliermarsh/ruff-pre-commit: v0.0.256 → v0.0.275](https://github.com/charliermarsh/ruff-pre-commit/compare/v0.0.256...v0.0.275)
- [github.com/pre-commit/mirrors-mypy: v0.971 → v1.4.1](https://github.com/pre-commit/mirrors-mypy/compare/v0.971...v1.4.1)
- [github.com/PyCQA/bandit: 1.7.4 → 1.7.5](https://github.com/PyCQA/bandit/compare/1.7.4...1.7.5)
- [github.com/compilerla/conventional-pre-commit: v2.1.1 → v2.3.0](https://github.com/compilerla/conventional-pre-commit/compare/v2.1.1...v2.3.0) ([`298292d`](https://github.com/psychoanalyze/psychoanalyze/commit/298292dd7ac7c17a8768529c168ed492703b9c57))

* build: use lts version of node ([`ff3808b`](https://github.com/psychoanalyze/psychoanalyze/commit/ff3808bfad4794d941974a41aa0c72610faecdff))


## v0.4.4 (2023-06-18)

### Ci

* ci: poetry run for mypy ([`65ceb1f`](https://github.com/psychoanalyze/psychoanalyze/commit/65ceb1f7abafaf02f79446e480932229bf75fcbc))

### Fix

* fix: run pre-commit on all files ([`7d7d17d`](https://github.com/psychoanalyze/psychoanalyze/commit/7d7d17dfd5b3f587799a4807d454bf8c45b0aa42))

### Unknown

* 0.4.4

Automatically generated by python-semantic-release ([`9bd0a22`](https://github.com/psychoanalyze/psychoanalyze/commit/9bd0a22208d40af629ffca9d011c91af14fd6422))


## v0.4.3 (2023-06-18)

### Ci

* ci: fix yml syntax ([`0a0e607`](https://github.com/psychoanalyze/psychoanalyze/commit/0a0e60785fdfa2b7f0c4088a7af6b953b12c506c))

* ci: fix yml syntax ([`1ce5b32`](https://github.com/psychoanalyze/psychoanalyze/commit/1ce5b3203d97c56088cc4cb6765af959a5546c9a))

* ci: re-add poetry &amp; caching ([`c74cd31`](https://github.com/psychoanalyze/psychoanalyze/commit/c74cd318870402336b55d0c0510f7fc311b74b62))

### Fix

* fix: sync version ([`3cb4974`](https://github.com/psychoanalyze/psychoanalyze/commit/3cb4974393dca0d2f27da62c2606534d16ba745b))

### Unknown

* 0.4.3

Automatically generated by python-semantic-release ([`6371900`](https://github.com/psychoanalyze/psychoanalyze/commit/637190082bfcf07e1fff5a02c068629ae8b4d2e3))


## v0.4.2 (2023-06-17)

### Chore

* chore: more updates ([`ad640d4`](https://github.com/psychoanalyze/psychoanalyze/commit/ad640d4c9a1f3542f0d492e4936721bade2f9de3))

* chore: more updates ([`ad6adbf`](https://github.com/psychoanalyze/psychoanalyze/commit/ad6adbf3e3f91c817741b498b2cb64c5dcdbf86c))

* chore: clear print logs ([`eac54c3`](https://github.com/psychoanalyze/psychoanalyze/commit/eac54c32a8ea4ed5c8e116d3c9b58e67d4c80fb7))

* chore: cleanup ([`acf6086`](https://github.com/psychoanalyze/psychoanalyze/commit/acf6086fb05628f4e047e9477a2be9186ef27440))

### Ci

* ci: use pip to install semantic release ([`52f59a9`](https://github.com/psychoanalyze/psychoanalyze/commit/52f59a94f86ef0b434275c401fcdd8b6beee64a1))

* ci: remove security check ([`e0e847c`](https://github.com/psychoanalyze/psychoanalyze/commit/e0e847ce70cd3ea45a1d156246b69beef912a4b7))

* ci: fix sem release yaml ([`3e4715b`](https://github.com/psychoanalyze/psychoanalyze/commit/3e4715b1c4840539fdab85586749d4d23fb57c1f))

* ci: release check ([`18d065e`](https://github.com/psychoanalyze/psychoanalyze/commit/18d065e20547a975416ab57b90acbf61ab2258c8))

* ci: restore working semantic release method ([`bb10f0c`](https://github.com/psychoanalyze/psychoanalyze/commit/bb10f0cb59de9c8b0a9b8c9e67229e4672072f3f))

### Documentation

* docs: add pre-commit.ci badge to readme ([`66e2737`](https://github.com/psychoanalyze/psychoanalyze/commit/66e27375445ce157dc96b7962819313abf6c9f86))

### Fix

* fix: reinstall gunicorn ([`a4f3858`](https://github.com/psychoanalyze/psychoanalyze/commit/a4f3858bf0a2d7c66db6d72435762c4a458aa27b))

### Unknown

* 0.4.2

Automatically generated by python-semantic-release ([`019136b`](https://github.com/psychoanalyze/psychoanalyze/commit/019136b775ac68800abe2346b4d231695e97509d))

* build: major clean up ([`117fa16`](https://github.com/psychoanalyze/psychoanalyze/commit/117fa1621e3f197ee4056f099ed84c5ef2b9bd6b))

* build: major clean up ([`874d618`](https://github.com/psychoanalyze/psychoanalyze/commit/874d6188bf3e6e1db91b0b91d9d91631c1756a07))

* build: path to production server ([`e0de038`](https://github.com/psychoanalyze/psychoanalyze/commit/e0de03872e56fb1abc64ea4447532d5ed7d85113))


## v0.4.1 (2023-06-17)

### Chore

* chore: add python to conda deps ([`b9c37d6`](https://github.com/psychoanalyze/psychoanalyze/commit/b9c37d67b6c922855140df001527ffad818ee360))

* chore: restore black vscode extension to devcontainer ([`1564b1e`](https://github.com/psychoanalyze/psychoanalyze/commit/1564b1e63da47c7b139efbbf3d7c075009f64ed9))

* chore: pin pymc version to match conda and poetry ([`3e17155`](https://github.com/psychoanalyze/psychoanalyze/commit/3e171553021902e9342b233001528afb0b74d221))

* chore: restore devcontainer lifecycle commands ([`09f1ea1`](https://github.com/psychoanalyze/psychoanalyze/commit/09f1ea1b4aebb864b19faee0188283edaf0810f7))

* chore: PYTHONDONTWRITEBITECODE=true ([`8da0f21`](https://github.com/psychoanalyze/psychoanalyze/commit/8da0f2129fce809a3893165130817933e1c88494))

### Ci

* ci: remove bandit from ci too ([`587a5fc`](https://github.com/psychoanalyze/psychoanalyze/commit/587a5fce4904f76888a01caef2aeb004b85c12f0))

* ci: strip down ci steps, trusting pre commit hooks ([`15125e5`](https://github.com/psychoanalyze/psychoanalyze/commit/15125e5fe01b341f995f5508a9f505721a843841))

* ci: move doc build out of main ci run ([`9b1299c`](https://github.com/psychoanalyze/psychoanalyze/commit/9b1299cc1b531e8384a98f956a766840b22a3eec))

### Fix

* fix: callback connections ([`c47fdcf`](https://github.com/psychoanalyze/psychoanalyze/commit/c47fdcf49b9dfa700d316f75b30f8c0d127ec275))

* fix: use strs for subjects ([`c19a18f`](https://github.com/psychoanalyze/psychoanalyze/commit/c19a18f6b4739176eaf5a74e0f6afab447fb3b88))

* fix: split out mkdocs so hot reloader works ([`6099ab6`](https://github.com/psychoanalyze/psychoanalyze/commit/6099ab65c44914a47d483f8693d586726c6a9f10))

### Refactor

* refactor: move dashboard to root dir ([`a7c34fd`](https://github.com/psychoanalyze/psychoanalyze/commit/a7c34fd09583feaff8544988004388dbcac9f174))

### Unknown

* 0.4.1

Automatically generated by python-semantic-release ([`64fd870`](https://github.com/psychoanalyze/psychoanalyze/commit/64fd870e95d3475e730fadd626cbc6a28505d659))


## v0.4.0 (2023-06-08)

### Feature

* feat: model trace on psi plot ([`9ebdb17`](https://github.com/psychoanalyze/psychoanalyze/commit/9ebdb17b10f6849681eb85292bc6889f73688327))

### Refactor

* refactor: psi at points level ([`6567825`](https://github.com/psychoanalyze/psychoanalyze/commit/656782500c78d9f13b731db2b087616b11cb2ed5))

### Style

* style: fix font color ([`aca592e`](https://github.com/psychoanalyze/psychoanalyze/commit/aca592e379ff1908ca7282caae4ad615aeb49ccd))

### Test

* test: add performance logging ([`738b574`](https://github.com/psychoanalyze/psychoanalyze/commit/738b574256bc3a9bb7d7bc3684e0c72c9a077ba4))

### Unknown

* 0.4.0

Automatically generated by python-semantic-release ([`587910c`](https://github.com/psychoanalyze/psychoanalyze/commit/587910c98bba36b0d6b24e239d054923f21f699e))


## v0.3.0 (2023-06-07)

### Feature

* feat: dash table w fit data ([`35c2fcb`](https://github.com/psychoanalyze/psychoanalyze/commit/35c2fcb523c8cec669fdd4d09a39ca01dae08867))

### Unknown

* 0.3.0

Automatically generated by python-semantic-release ([`d68d52c`](https://github.com/psychoanalyze/psychoanalyze/commit/d68d52cff302df242987f87b75f33a547b84f70e))


## v0.2.2 (2023-06-07)

### Ci

* ci: remove dummy function ([`18b7a98`](https://github.com/psychoanalyze/psychoanalyze/commit/18b7a989f33c780b69c5e3fba2b147c71d726093))

* ci: dummy function added to test restore-cache on py file change ([`d5b3e2d`](https://github.com/psychoanalyze/psychoanalyze/commit/d5b3e2d5290ad713e06471986e6da2c4b2da976b))

* ci: docs adjustment to test cache ([`d338c7d`](https://github.com/psychoanalyze/psychoanalyze/commit/d338c7d93fa0275a81ce7784467e5468fedbbc6f))

* ci: try caching on hashed py files ([`b5d153c`](https://github.com/psychoanalyze/psychoanalyze/commit/b5d153c424d6923bb46db88c384dcb5b9b865015))

* ci: use constant var name for mypy cache ([`1eddd80`](https://github.com/psychoanalyze/psychoanalyze/commit/1eddd80494084246bd368214b936a5decf2a0ed4))

* ci: use github context for default env var ([`1d8eba9`](https://github.com/psychoanalyze/psychoanalyze/commit/1d8eba95fc7664d4e9463ded1c4d2d3f1dc6307b))

* ci: dont use env context for default env var ([`4c428f3`](https://github.com/psychoanalyze/psychoanalyze/commit/4c428f3c86999cf7ff9111add60518d20201279b))

* ci: use built in env var for latest sha ([`5dfa09d`](https://github.com/psychoanalyze/psychoanalyze/commit/5dfa09df39442ab09fe43de9e18c4307ef1c59a8))

* ci: escape tilde ([`d2dfdaf`](https://github.com/psychoanalyze/psychoanalyze/commit/d2dfdaf66c0d0325a7b46cfde37f02e19b863414))

* ci: download mypy cache via artifact ([`645076c`](https://github.com/psychoanalyze/psychoanalyze/commit/645076c779ad89e1b95993eead48bab80f45fa82))

* ci: fix mypy cache artifact syntax ([`e6bd287`](https://github.com/psychoanalyze/psychoanalyze/commit/e6bd2870c79fcf95491419876797319d21217606))

* ci: add mypy cache artifact ([`e9da843`](https://github.com/psychoanalyze/psychoanalyze/commit/e9da8430d95a636a852c295e0b6ca8d876ff6bde))

### Documentation

* docs: remove readthedocs badge ([`53b3793`](https://github.com/psychoanalyze/psychoanalyze/commit/53b379374459bcd27ad3cf24f8b149c82d6b2a76))

### Performance

* perf: calculate tab fig in callback ([`dbbd64f`](https://github.com/psychoanalyze/psychoanalyze/commit/dbbd64fab60a37a17fea31aeb3b65b5e3b59911e))

### Unknown

* 0.2.2

Automatically generated by python-semantic-release ([`3360ac1`](https://github.com/psychoanalyze/psychoanalyze/commit/3360ac1933aae654732dd0aee6135a3a3c204468))


## v0.2.1 (2023-06-07)

### Fix

* fix: add pypi secret to ci env ([`0543aa4`](https://github.com/psychoanalyze/psychoanalyze/commit/0543aa4d6ed89340f15f2c134cdf5a2fca52a95e))

### Unknown

* 0.2.1

Automatically generated by python-semantic-release ([`037b569`](https://github.com/psychoanalyze/psychoanalyze/commit/037b5699f9d1016f3f3b2badb5f0c9e1a2ad0ea6))


## v0.2.0 (2023-06-07)

### Feature

* feat: upload to pypi in ci ([`d5117d6`](https://github.com/psychoanalyze/psychoanalyze/commit/d5117d6f644f20f03a291a41b85d9d30ab914ba2))

### Unknown

* 0.2.0

Automatically generated by python-semantic-release ([`bab5e6e`](https://github.com/psychoanalyze/psychoanalyze/commit/bab5e6e61bbfb967d2715644060ace0bc5daea51))


## v0.1.0 (2023-06-07)

### Documentation

* docs: add CNAME file ([`cf07b43`](https://github.com/psychoanalyze/psychoanalyze/commit/cf07b43fa6dbe61f5c96e0f8990ce166d03ef51c))

### Feature

* feat: adjust docs; minor update to catch up to pypi ([`2c63d1e`](https://github.com/psychoanalyze/psychoanalyze/commit/2c63d1ecf4ce4dde8a6d14f1d3bfdf91b305c65e))

### Unknown

* 0.1.0

Automatically generated by python-semantic-release ([`119a053`](https://github.com/psychoanalyze/psychoanalyze/commit/119a053b55a7374f359843107b470aad5d017072))


## v0.0.2 (2023-06-07)

### Fix

* fix: pin to older version of semantic release ([`d30bd9b`](https://github.com/psychoanalyze/psychoanalyze/commit/d30bd9bdda0ca7b42593c3acd89094dedae3ec60))

* fix: use prerelease of semantic release to avoid bug ([`9eeb0b3`](https://github.com/psychoanalyze/psychoanalyze/commit/9eeb0b3b20bc608df343a8e24d5c6c753b56d693))

* fix: use built-in gh token ([`e37d984`](https://github.com/psychoanalyze/psychoanalyze/commit/e37d984d05f18f22bde5b8fbabe8605f3a139e2d))

### Unknown

* 0.0.2

Automatically generated by python-semantic-release ([`c797d89`](https://github.com/psychoanalyze/psychoanalyze/commit/c797d89ba11fd5e7cffb02cd006e43978aa49bc1))


## v0.0.1 (2023-06-07)

### Chore

* chore: reset version again ([`605e0c0`](https://github.com/psychoanalyze/psychoanalyze/commit/605e0c0ca6081e9aecff9ccc79916c0993f152c3))

* chore: upgrade dash to latest ([`0136cdd`](https://github.com/psychoanalyze/psychoanalyze/commit/0136cddcb89a8f8b0250d999e29b8f566866bf42))

* chore: update dependencies ([`ae383d8`](https://github.com/psychoanalyze/psychoanalyze/commit/ae383d87848ae02896afb8b4dba7ddf893c1f819))

* chore: remove gescheider test for now ([`02dceb5`](https://github.com/psychoanalyze/psychoanalyze/commit/02dceb504dda5aaa0b366111097c32de9d7148a7))

* chore: add luarc.json to gitignore ([`6a9af46`](https://github.com/psychoanalyze/psychoanalyze/commit/6a9af466985f01eeafc402f88614e750a0e3bd77))

* chore: minor file cleanup ([`7326fb5`](https://github.com/psychoanalyze/psychoanalyze/commit/7326fb583fed83e22681aed0d3d67165a753fc42))

* chore: remove init.py files from dashboard folder ([`55dc7f2`](https://github.com/psychoanalyze/psychoanalyze/commit/55dc7f21cb4c873d73cc119262b81f96c2f8e518))

* chore: remove unused model ([`8d6c1f0`](https://github.com/psychoanalyze/psychoanalyze/commit/8d6c1f01fc2409259309bd0f6a0f67ca47492ee6))

* chore: remove unused model ([`d3173e3`](https://github.com/psychoanalyze/psychoanalyze/commit/d3173e3c5da1ea2e6ec439fe47c5fced9980c9ce))

* chore: tidy dbt models ([`757f748`](https://github.com/psychoanalyze/psychoanalyze/commit/757f748fa500fa7fe58daf5d4482528f9d694cff))

* chore: more default vscode extensions ([`e4bb13d`](https://github.com/psychoanalyze/psychoanalyze/commit/e4bb13d63c635e4982ebdcc6e721819a3292107d))

* chore: remove commented callback ([`7f6ad6c`](https://github.com/psychoanalyze/psychoanalyze/commit/7f6ad6c8119ad535e535d7aee0db26d6415cacef))

* chore: remove commented tests ([`d01bfa5`](https://github.com/psychoanalyze/psychoanalyze/commit/d01bfa5eec822a58706dc63ab9821d0ac2ccfc2f))

* chore: upgrade python ([`3ead6c2`](https://github.com/psychoanalyze/psychoanalyze/commit/3ead6c25e9161595d88ccc1b22c2e464d488e300))

* chore: ignore duckdb file ([`4b8ad23`](https://github.com/psychoanalyze/psychoanalyze/commit/4b8ad23afe98de7e017ef4784513091cf98b74e6))

* chore: install node to devcontainer ([`4941cae`](https://github.com/psychoanalyze/psychoanalyze/commit/4941cae1b0d15fd3cbc7cd396b361cbc91d5a0d7))

* chore: update pandas-stubs ([`1122a87`](https://github.com/psychoanalyze/psychoanalyze/commit/1122a87941f8fa5cdb2a50a97d2fea9e050e4757))

* chore: update deps ([`699c1f7`](https://github.com/psychoanalyze/psychoanalyze/commit/699c1f7343acf068dc8835c55ddb728ce3a0a9a5))

* chore: pull CNAME from GH Pages ([`30613fc`](https://github.com/psychoanalyze/psychoanalyze/commit/30613fcf86239e1a596be887a7c21def30d095f6))

* chore: remove readthedocs config ([`3d7cc66`](https://github.com/psychoanalyze/psychoanalyze/commit/3d7cc66354fe50e6830a35ecbc5997a58caf14e6))

* chore: deploy docs in gh actions ([`e3aa41a`](https://github.com/psychoanalyze/psychoanalyze/commit/e3aa41a08b13d6f2b200245229846f988f8855de))

* chore: remove docs action ([`9f66f49`](https://github.com/psychoanalyze/psychoanalyze/commit/9f66f49dbe0c90bd839ab4b016d4bc7e58871c6a))

* chore: remove act; doesnt work ([`6e1025e`](https://github.com/psychoanalyze/psychoanalyze/commit/6e1025e7c5e28eebb36a9356cad35bc0a7b903cd))

* chore: add act to devcontainer ([`47d1bc3`](https://github.com/psychoanalyze/psychoanalyze/commit/47d1bc3b07c42b9141a30663c75a9a0c4411bf04))

* chore: update dependencies ([`07231aa`](https://github.com/psychoanalyze/psychoanalyze/commit/07231aa2b95d953b4483ba3c6dd9e5498a0d4b0f))

### Ci

* ci: sem release settings  major on zero and upload to repository ([`3138974`](https://github.com/psychoanalyze/psychoanalyze/commit/313897441ea3ddcbf16b395ad049ae31902125b0))

* ci: add python-semantic-release to dev deps for command line purposes ([`4bb3bd5`](https://github.com/psychoanalyze/psychoanalyze/commit/4bb3bd586cc9c6c37e0d3fe76f4179cbbd06f252))

* ci: use semantic release ([`aada017`](https://github.com/psychoanalyze/psychoanalyze/commit/aada0172ba5fcfd487e6b12c701bf9c6fadd4e13))

* ci: use 3rd-party action to publish package ([`73c0545`](https://github.com/psychoanalyze/psychoanalyze/commit/73c054516f3c13d45d6fd844b4203db1ce058212))

* ci: add build flag to poetry publish command ([`7ec092e`](https://github.com/psychoanalyze/psychoanalyze/commit/7ec092e25a35d18a1b111170d3b2b0e0b58ce9f3))

* ci: add action to publish to pypi using poetry ([`5f5a761`](https://github.com/psychoanalyze/psychoanalyze/commit/5f5a76152f8cc5133832e00eb7d084194bb4bc6b))

* ci: add generic pre commit hooks ([`417eee6`](https://github.com/psychoanalyze/psychoanalyze/commit/417eee643bd72639ba9b4ba8dbf5fc5918ac234c))

* ci: add semver release GH action ([`ccc6630`](https://github.com/psychoanalyze/psychoanalyze/commit/ccc663083f8f4012c8a012249f0474c665027bcf))

* ci: add semver release GH action ([`e1a1c03`](https://github.com/psychoanalyze/psychoanalyze/commit/e1a1c0379facfc727585b7f5d4ac4b1163759923))

* ci: add exception to ci config ([`7507118`](https://github.com/psychoanalyze/psychoanalyze/commit/75071185d93a680406b00a2224b5741f00c9300a))

* ci: try different date format for safety exception expiration ([`54a61e1`](https://github.com/psychoanalyze/psychoanalyze/commit/54a61e1f691e77d91fdb20d850778aff41105ca4))

* ci: add safety exception for pinned package ([`102e7f0`](https://github.com/psychoanalyze/psychoanalyze/commit/102e7f0d076e4bbaa041bb1d3653f7d57a91e7f8))

* ci: remove kaleido due to packaging error on install ([`b4c1c79`](https://github.com/psychoanalyze/psychoanalyze/commit/b4c1c79841a63a0bdba99115a822ff68c045c04b))

* ci: test pytest pre-commit hook ([`65cb0c0`](https://github.com/psychoanalyze/psychoanalyze/commit/65cb0c0b05db8bfeb645738f9675d67b26691464))

* ci: ignore sklearn types for mypi ([`ff0afc4`](https://github.com/psychoanalyze/psychoanalyze/commit/ff0afc474d58024690ec550e4691092e65d44955))

* ci: remove old test ([`3ce0fd7`](https://github.com/psychoanalyze/psychoanalyze/commit/3ce0fd70c51a23ad0c49d47ad7bd23c5fd4c54a7))

* ci: move dashboard component to dashboard folder ([`926cd0c`](https://github.com/psychoanalyze/psychoanalyze/commit/926cd0c130f422125e60372f4c104a697ab9e226))

* ci: add ruff to ci deps ([`adfabae`](https://github.com/psychoanalyze/psychoanalyze/commit/adfabae7b2938447a8cec06c2f4b24f0b90a8a3c))

* ci: run mkdocs gh-deploy with --no-history arg ([`d34b8ba`](https://github.com/psychoanalyze/psychoanalyze/commit/d34b8ba6ec8eac16c0e0b74d9de2e17201e7843e))

* ci: use ruff instead of flake8 to lint ([`52497d3`](https://github.com/psychoanalyze/psychoanalyze/commit/52497d3aeb2a323ad78a35833d14b2a59ce992e4))

* ci: build docs using GH actions ([`491693a`](https://github.com/psychoanalyze/psychoanalyze/commit/491693af9a1ccdc068611573edab853bbfd1ef1a))

### Documentation

* docs: add getting started section to docs index ([`694ec18`](https://github.com/psychoanalyze/psychoanalyze/commit/694ec18ef6d342bfb683c62203cbab7666eb2fab))

* docs: fix docs link on dash ([`3cff7b1`](https://github.com/psychoanalyze/psychoanalyze/commit/3cff7b163107b7f0852de5162bdfbae7db98bf0e))

* docs: add note on why mamba is included ([`f9c4e5b`](https://github.com/psychoanalyze/psychoanalyze/commit/f9c4e5b6264d78b3688bda8e07086fcf6a74ff1d))

### Feature

* feat: initialize version to 0 for sem release ([`7e780d8`](https://github.com/psychoanalyze/psychoanalyze/commit/7e780d8a0e2e47ecd041a0ecba81861331b5056b))

* feat: pymc basic logistic regression ([`423e280`](https://github.com/psychoanalyze/psychoanalyze/commit/423e2807a3deed1f1051651524409d029e7ced50))

* feat: test initial semver release ([`73ec2be`](https://github.com/psychoanalyze/psychoanalyze/commit/73ec2beccff6565ede7ecfa5cc669c54741abbdd))

* feat: testing semantic release ([`1b3dcf1`](https://github.com/psychoanalyze/psychoanalyze/commit/1b3dcf13ba19efcd2c02a5f857e32b407d7581ee))

* feat: start wireframe for historical data in dash ([`e9ca2cd`](https://github.com/psychoanalyze/psychoanalyze/commit/e9ca2cda8c36f4555ec6de3c9406525e3aa8d05f))

* feat: move upload &amp; data selector to main app ([`42d4bf3`](https://github.com/psychoanalyze/psychoanalyze/commit/42d4bf3c6eaafbfd46bf8f45da2323ef222182c2))

* feat: add guess rate and lapse rate to controls ([`f791088`](https://github.com/psychoanalyze/psychoanalyze/commit/f791088a52125ba5476ccd3d98fe3c481ef15415))

* feat: adjust range using slope param ([`ab3a313`](https://github.com/psychoanalyze/psychoanalyze/commit/ab3a313c12ef27d68dbd95cbef2e032b59acd071))

* feat: use n levels instead of x window ([`4b6fbfd`](https://github.com/psychoanalyze/psychoanalyze/commit/4b6fbfdc036f89aa3cdfe58cd63f246a23d63d0e))

* feat: add time dimensions ([`6af0f64`](https://github.com/psychoanalyze/psychoanalyze/commit/6af0f640e9fb9a2189af5c3f3c81e454d1ac1345))

* feat: use box plot for sd plot ([`1de9a75`](https://github.com/psychoanalyze/psychoanalyze/commit/1de9a75fcf18c019ec1215d050869eebd0c1bf87))

* feat: strength duration plot ([`5719e92`](https://github.com/psychoanalyze/psychoanalyze/commit/5719e929c27b4def4bf5b4938858e928e05553a7))

* feat: longitudinal plot ([`34cdb0b`](https://github.com/psychoanalyze/psychoanalyze/commit/34cdb0bdcd3bbbd8e1bc32aa48ee569d3cce869a))

* feat: add x_0 ([`0cb287b`](https://github.com/psychoanalyze/psychoanalyze/commit/0cb287b47ff63935953189a5e7b7d70dfa97b455))

* feat: turn psi plots into box plots ([`d46f7f2`](https://github.com/psychoanalyze/psychoanalyze/commit/d46f7f21b96733bb06ee3749c7301eaba0b7f080))

* feat: display ecdf of curve fits ([`c3ef049`](https://github.com/psychoanalyze/psychoanalyze/commit/c3ef0498fa31ba26446c27c16046ed0ef8ab392d))

* feat: add 2 blocks ([`d0d5a00`](https://github.com/psychoanalyze/psychoanalyze/commit/d0d5a007505d631a463e91baa672b190b96809cc))

* feat: manually calculate logistic function for variable params ([`a956435`](https://github.com/psychoanalyze/psychoanalyze/commit/a95643575df60705bde1fbbcb5e28716d924bbac))

* feat: add model param input ([`04437dc`](https://github.com/psychoanalyze/psychoanalyze/commit/04437dc232683451f2d6a1a2a409f1311d9c9126))

* feat: add posterior prediction ([`fe93e14`](https://github.com/psychoanalyze/psychoanalyze/commit/fe93e14045e24a399aa3fa5ac8fa499496349846))

* feat: show model prior predictions ([`e512da9`](https://github.com/psychoanalyze/psychoanalyze/commit/e512da9932fdc6490ef524308b27c01241bff870))

* feat: add blocks input to dash ([`99ce051`](https://github.com/psychoanalyze/psychoanalyze/commit/99ce0517bf3b8a523fa1079fc50b663897cea7f1))

* feat: install sqlformat package for dbt-vscode ([`63f681f`](https://github.com/psychoanalyze/psychoanalyze/commit/63f681f0e7b69063cd5ac8bb7c6175d5a8217507))

* feat: add range adjusters ([`e4498bb`](https://github.com/psychoanalyze/psychoanalyze/commit/e4498bbcd52fb774e6a696c8ca4650efd0cb021c))

* feat: use expit ([`be3d8ae`](https://github.com/psychoanalyze/psychoanalyze/commit/be3d8aee17262110e01f22575731746f62e5de5a))

* feat: split data into trials + points ([`3d7a7ae`](https://github.com/psychoanalyze/psychoanalyze/commit/3d7a7aea999878856cc92a54d8f4e876fdb78646))

* feat: simulate multiple intensities ([`d2e6bb2`](https://github.com/psychoanalyze/psychoanalyze/commit/d2e6bb2fbc55bf51d11882252d08e41ebe99da7d))

* feat: psychometric function animation ([`fa196c6`](https://github.com/psychoanalyze/psychoanalyze/commit/fa196c626147ec469e3140759aab98464c04ea82))

* feat: add some equations ([`c1828a7`](https://github.com/psychoanalyze/psychoanalyze/commit/c1828a705e0d070a7086c34c22baefe9b9b7cccc))

* feat: pa.simulate.run ([`7820246`](https://github.com/psychoanalyze/psychoanalyze/commit/78202469487056494caed1dcdf683452de8b5e91))

### Fix

* fix: read gh secret into ci env, reset version to 0 ([`10396aa`](https://github.com/psychoanalyze/psychoanalyze/commit/10396aafd86b4b8eb01d0266bd29d01e13f9c589))

* fix: reset version to 0 again ([`186b473`](https://github.com/psychoanalyze/psychoanalyze/commit/186b4736c9b9045a58ef02547f6eee8512db6d8f))

* fix: added GH_Token, testing tag release ([`f3ddbe7`](https://github.com/psychoanalyze/psychoanalyze/commit/f3ddbe7075013a1478442905913a287770ec691d))

* fix: deleted remote tags, retry ([`a897d49`](https://github.com/psychoanalyze/psychoanalyze/commit/a897d495a796f01fb18b2f1925c7ce18c7f4a587))

* fix: git config for ci ([`d0f6a8e`](https://github.com/psychoanalyze/psychoanalyze/commit/d0f6a8e10d3c22ef447144c01a59f9feb1e0005c))

* fix: manual python command instead of 3rd party action ([`74d2780`](https://github.com/psychoanalyze/psychoanalyze/commit/74d278025723c2a3bff354dd397d0d2e69df7941))

* fix: delete remote tags and retry ([`ff333e5`](https://github.com/psychoanalyze/psychoanalyze/commit/ff333e5ced608e26483bf8ae8788ecb5d8ab499e))

* fix: use pipx to install poetry in build command, retry release ([`94406fe`](https://github.com/psychoanalyze/psychoanalyze/commit/94406fe7a8dc34e48285e348801fa6ba0f424067))

* fix: deleted remote tags, resetting again ([`75494b5`](https://github.com/psychoanalyze/psychoanalyze/commit/75494b51977dc8e9631729a1d2f9a756e2316e2d))

* fix: reset changelog, testing patch bump ([`cf4d7ba`](https://github.com/psychoanalyze/psychoanalyze/commit/cf4d7ba8f0dae96a512d140fe16daed110978ea8))

* fix: reset version again ([`8d65c24`](https://github.com/psychoanalyze/psychoanalyze/commit/8d65c24660d29e9b4807bef4be1db35055a3f17e))

* fix: ci build command ([`c0bd6c0`](https://github.com/psychoanalyze/psychoanalyze/commit/c0bd6c000fa74105d9cb1b6808fe321d08fc0535))

* fix: merge upstream ([`1c0faae`](https://github.com/psychoanalyze/psychoanalyze/commit/1c0faae44da81e851dd341622b5f2ca51a157acd))

* fix: test sem release ([`8157a9c`](https://github.com/psychoanalyze/psychoanalyze/commit/8157a9c99991fc813090dec18be1ffc1487a120f))

* fix: test patch update ([`5721ecb`](https://github.com/psychoanalyze/psychoanalyze/commit/5721ecb8c44d737b20667764ec7e0570eae8c287))

* fix: dbt refs ([`39d7b97`](https://github.com/psychoanalyze/psychoanalyze/commit/39d7b97bfe5aabc99e57a654d1823005f7690716))

* fix: dbt config ([`d21b3c9`](https://github.com/psychoanalyze/psychoanalyze/commit/d21b3c9f135dcc4587b66b1ce162ac750447c728))

* fix: rearrange &amp; relabel dash ([`3042b36`](https://github.com/psychoanalyze/psychoanalyze/commit/3042b36bd24e873f8b36361e0c7f6abe6a278947))

* fix: switch to line plot ([`521d4fa`](https://github.com/psychoanalyze/psychoanalyze/commit/521d4fa6699783b8573883fd8c4d0ca2c1f06b86))

* fix: margin placement ([`613d7d6`](https://github.com/psychoanalyze/psychoanalyze/commit/613d7d62385c625f3249cb2871e9d1b0413e4c92))

* fix: cosmetic ([`6ebcecd`](https://github.com/psychoanalyze/psychoanalyze/commit/6ebcecd1ce7a4444f5a43e0ead82a37c75afb542))

* fix: use appropriate types for ranges ([`5c8ad22`](https://github.com/psychoanalyze/psychoanalyze/commit/5c8ad2204f7fd8f06ec0da8f32b554cec9028af9))

* fix: type errors ([`62d68e4`](https://github.com/psychoanalyze/psychoanalyze/commit/62d68e4c916c5d5432c40a54b4e76f09b276346a))

* fix: reorder dash ([`e2e2e7c`](https://github.com/psychoanalyze/psychoanalyze/commit/e2e2e7caa6f238ecb7f42f6de9aaba385b192392))

* fix: remove blocks input ([`a8ecdd7`](https://github.com/psychoanalyze/psychoanalyze/commit/a8ecdd73bb81cb670aea83875d81fc1d61c72ec9))

* fix: set sd-plot color param to subject ([`8712e4b`](https://github.com/psychoanalyze/psychoanalyze/commit/8712e4bbd7dfbbe78c2fa953edbf96b5dfd1c454))

* fix: k plot template ([`a08004d`](https://github.com/psychoanalyze/psychoanalyze/commit/a08004dbb2a4f5e806a476990f5a412487d237df))

* fix: points and trials labels/varnames ([`eefa02d`](https://github.com/psychoanalyze/psychoanalyze/commit/eefa02d0c4ac2c269f19cccb88afc2c7a9ccc365))

* fix: dashboard ([`469f091`](https://github.com/psychoanalyze/psychoanalyze/commit/469f0917713f6a7101caf317ffafff27c50102dd))

* fix: remove another old test ([`e94b811`](https://github.com/psychoanalyze/psychoanalyze/commit/e94b81192d0b2f56eb1c8111e92d18fef73051cd))

* fix: dashboard ([`7a1024d`](https://github.com/psychoanalyze/psychoanalyze/commit/7a1024d8f6ddb99fbf85a4b191a049a3154b0426))

* fix: tests ([`9e5918d`](https://github.com/psychoanalyze/psychoanalyze/commit/9e5918d6f1471784c23a57968a00e00c05a095fc))

* fix: add dt to integral ([`9d26b7f`](https://github.com/psychoanalyze/psychoanalyze/commit/9d26b7ff10e953494f699082fd363c4f6be2665b))

* fix: try export requirements in new step ([`fa6dd48`](https://github.com/psychoanalyze/psychoanalyze/commit/fa6dd485e959b4e5d8946bc6104054ff20cc4a88))

* fix: correct python version; metadata tweaks ([`dc2fc72`](https://github.com/psychoanalyze/psychoanalyze/commit/dc2fc7228983d830456cda21d5c6c9e2471f6d60))

* fix: typo ([`d78a5bc`](https://github.com/psychoanalyze/psychoanalyze/commit/d78a5bc08aed609a37c8888a65d006410507cd71))

* fix: specify python version for docs Action ([`84f0541`](https://github.com/psychoanalyze/psychoanalyze/commit/84f05417a8c193a186efbbe27cc15b020054c8b5))

* fix: revert requirements setting to requirements.txt ([`95d1a4d`](https://github.com/psychoanalyze/psychoanalyze/commit/95d1a4dd17a7540a9fdc430423949885060367c7))

* fix: export requirements.txt w/poetry for docs deploy ([`c3ffbc3`](https://github.com/psychoanalyze/psychoanalyze/commit/c3ffbc33c2717f72ddfe9be68a0ac77820d80dac))

* fix: try pyproject.toml for action requirements ([`3502640`](https://github.com/psychoanalyze/psychoanalyze/commit/3502640db739fe48542651165c08685d613f896a))

* fix: remove breaking page in dashboard ([`7491ace`](https://github.com/psychoanalyze/psychoanalyze/commit/7491ace61157acd81c5fcc41c4555342819d9526))

### Refactor

* refactor: unnest tabs ([`5827929`](https://github.com/psychoanalyze/psychoanalyze/commit/58279299a4c698f1f6960c5aa4c9ad313d6a1fcb))

* refactor: unnest components ([`4914c25`](https://github.com/psychoanalyze/psychoanalyze/commit/4914c25f6418b6899d44c719ffa7b51e30ad1ecb))

* refactor: rest of simulation param components ([`9ecdf1c`](https://github.com/psychoanalyze/psychoanalyze/commit/9ecdf1c142c47e61652b74d61cf9f68041c98966))

* refactor: experiment params components ([`4c55dc5`](https://github.com/psychoanalyze/psychoanalyze/commit/4c55dc55e62de2a45ee0dbae11ff9596f7887a9e))

* refactor: move sub pages to main app ([`c417ca9`](https://github.com/psychoanalyze/psychoanalyze/commit/c417ca9c49feb84553da1dc2a918f0122096dabe))

* refactor: use dict for fixed_range ([`9cead16`](https://github.com/psychoanalyze/psychoanalyze/commit/9cead168b54c3da5a3a4e3fad67a5c4b014947ec))

* refactor: pass model params in dict ([`e1e41ee`](https://github.com/psychoanalyze/psychoanalyze/commit/e1e41eee436e7905ae039a990e6c3dc818bffb16))

* refactor: send nested concats out to their respective modules ([`139d5ae`](https://github.com/psychoanalyze/psychoanalyze/commit/139d5ae18d40e7cdb9c7eac080ea77052e16e482))

* refactor: remove extra column index level ([`4544360`](https://github.com/psychoanalyze/psychoanalyze/commit/45443601235ce46174b7fb8700c316479a701915))

* refactor: clean up nested looping ([`72863ee`](https://github.com/psychoanalyze/psychoanalyze/commit/72863ee8ae382c1b0673bf08600afa339660503d))

* refactor: now thats what i call hierarchy ([`aff1723`](https://github.com/psychoanalyze/psychoanalyze/commit/aff1723afd13546d68a2d4739e6782080614f604))

* refactor: keep breaking down hierarchy ([`b7dec69`](https://github.com/psychoanalyze/psychoanalyze/commit/b7dec69ff335fdd9076c4eeb449fa691ff297b63))

* refactor: move make_predictions subject level fn ([`bb511c2`](https://github.com/psychoanalyze/psychoanalyze/commit/bb511c2397445fd1f07056efbebe84a1e4e7dca3))

* refactor: start condensing hierarchy ([`be57b64`](https://github.com/psychoanalyze/psychoanalyze/commit/be57b64ad6dc0a19ad7145561551b4d15efeaa59))

* refactor: move get_fit to pa.blocks ([`8e079ef`](https://github.com/psychoanalyze/psychoanalyze/commit/8e079ef0593bca21223278b2589e53d9c5b090ff))

* refactor: start moving functions to block module ([`35477db`](https://github.com/psychoanalyze/psychoanalyze/commit/35477db97d0ec1b11aa315b024b41ae2d6ffb28b))

* refactor: move pre-commit install to config ([`ad0ec87`](https://github.com/psychoanalyze/psychoanalyze/commit/ad0ec8706935134c7c8c2dd98831f4c1f8a9a4ce))

* refactor: move poetry virtualenvs config to poetry.toml ([`c372e40`](https://github.com/psychoanalyze/psychoanalyze/commit/c372e408b583590579e6ec4305218d436f2c73aa))

* refactor: start building points history table ([`964ffdc`](https://github.com/psychoanalyze/psychoanalyze/commit/964ffdc3530b42b9e7aeb2c8046db6fbf8c23a6d))

* refactor: simple schemas ([`d712d29`](https://github.com/psychoanalyze/psychoanalyze/commit/d712d29efeedba7f37fed67a7eb166262e5e8b14))

* refactor: simple points ([`f090bbe`](https://github.com/psychoanalyze/psychoanalyze/commit/f090bbe17732060c2cfde4256895b68ad70f0739))

* refactor: explicitly pass args to fig1 generator ([`f13740b`](https://github.com/psychoanalyze/psychoanalyze/commit/f13740bb2acacfccdc1bde5a3bf0c984629e4967))

* refactor: separate data from layout for dash page ([`25d60c6`](https://github.com/psychoanalyze/psychoanalyze/commit/25d60c6a4f535ab9c6716ebf74b5dae7fadcb97e))

### Style

* style: shorten &#34;documentation&#34; to &#34;docs&#34; ([`c40fdf2`](https://github.com/psychoanalyze/psychoanalyze/commit/c40fdf2b8198ddf839baee8fd5976b05341466f5))

### Test

* test: remove hard-coded test for package version ([`5a2b2f5`](https://github.com/psychoanalyze/psychoanalyze/commit/5a2b2f59f0600f9b7f8bb8d65cb07749239faffd))

* test: rename both labels ([`5bd8685`](https://github.com/psychoanalyze/psychoanalyze/commit/5bd8685c3fff9cedfe3e5f88be2cb4d7c112bbfc))

* test: relabel y axis ([`1ae7782`](https://github.com/psychoanalyze/psychoanalyze/commit/1ae7782db2674b2215b0d8c0dca902c8cdd44afd))

* test: start tests from gescheider book ([`174ec58`](https://github.com/psychoanalyze/psychoanalyze/commit/174ec58d42cb513674ef0c70ab8e438652f5a066))

* test: delete old test ([`914e9aa`](https://github.com/psychoanalyze/psychoanalyze/commit/914e9aa27fd6123796aa4d2883d07cbc77c7ffe1))

### Unknown

* 0.0.1

Automatically generated by python-semantic-release ([`06921a0`](https://github.com/psychoanalyze/psychoanalyze/commit/06921a0ae29b4844400430acb1776302369c2dee))

* 0.0.1

Automatically generated by python-semantic-release ([`39ba921`](https://github.com/psychoanalyze/psychoanalyze/commit/39ba921ef55bf1088b679cca4ea720fd6f1a75d7))

* 0.0.1

Automatically generated by python-semantic-release ([`d0c489f`](https://github.com/psychoanalyze/psychoanalyze/commit/d0c489f73f1debd8956d369a1bb05559f8628843))

* 0.0.1

Automatically generated by python-semantic-release ([`fb3cfa3`](https://github.com/psychoanalyze/psychoanalyze/commit/fb3cfa30eb3cfc73084a150d1d42144d63ebcdac))

* 0.0.1

Automatically generated by python-semantic-release ([`79ef258`](https://github.com/psychoanalyze/psychoanalyze/commit/79ef258f151f5f107a9c46b77ea2acb52154204f))

* 0.0.1

Automatically generated by python-semantic-release ([`bbf964d`](https://github.com/psychoanalyze/psychoanalyze/commit/bbf964d91585a77b7d6b417f6efb1a2a2df7d269))

* 0.0.1

Automatically generated by python-semantic-release ([`77437a0`](https://github.com/psychoanalyze/psychoanalyze/commit/77437a066b405e870b21a3379da585fe9cfa82cf))

* 0.0.1

Automatically generated by python-semantic-release ([`1a3fe6f`](https://github.com/psychoanalyze/psychoanalyze/commit/1a3fe6f049c079d2cd5e88269b32f9eb17508b14))

* build: use global python install for build command ([`1b2b711`](https://github.com/psychoanalyze/psychoanalyze/commit/1b2b711374014f79c3bea9f72a0ae7c0a090bb82))

* 0.0.1

Automatically generated by python-semantic-release ([`634b9d2`](https://github.com/psychoanalyze/psychoanalyze/commit/634b9d21ba94d867c6a3b40309481b7da671d9a4))

* build: merge upstream ([`05bfa75`](https://github.com/psychoanalyze/psychoanalyze/commit/05bfa753bd178225379bc788932d8ba685634f2d))

* 0.1.0

Automatically generated by python-semantic-release ([`044e7e1`](https://github.com/psychoanalyze/psychoanalyze/commit/044e7e16185d4248a0820610ac2565489886b994))

* 0.1.0

Automatically generated by python-semantic-release ([`139bdf0`](https://github.com/psychoanalyze/psychoanalyze/commit/139bdf0b04b29128a15a9410852751e9ace54780))

* build: add semantic release to pyproject.toml ([`884c516`](https://github.com/psychoanalyze/psychoanalyze/commit/884c516d9944e0b75004c0933ae78a0432e7efd4))

* build: manually change version in init.py ([`6b246be`](https://github.com/psychoanalyze/psychoanalyze/commit/6b246bebfd3017071b963276c3fb2743797d0730))

* build: add conda path to devcontainer config ([`673b577`](https://github.com/psychoanalyze/psychoanalyze/commit/673b5776a0a197c3eef7f7c9fb901403449d959f))

* build: integrate conda for pymc ([`eef75af`](https://github.com/psychoanalyze/psychoanalyze/commit/eef75af785a87866860f898be58fb110adcd498a))

* build: strength duration dbt model ([`09d0928`](https://github.com/psychoanalyze/psychoanalyze/commit/09d0928d1b096dd99ad8d20e65c36e267083276b))

* build: add ruff to devcontainer ([`433803c`](https://github.com/psychoanalyze/psychoanalyze/commit/433803c5a5c019d693e6720194c2aa78fb7122c8))

* build: prune models ([`eab2d04`](https://github.com/psychoanalyze/psychoanalyze/commit/eab2d04cab080f6ad2ea2f7f31f3980137067c57))

* build: add copilot to devcontainer ([`5b15794`](https://github.com/psychoanalyze/psychoanalyze/commit/5b15794d635e0c95d7be3e75519a6adf0e2a06df))

* build: add gunicorn to deps ([`d0469dd`](https://github.com/psychoanalyze/psychoanalyze/commit/d0469ddd87cdf88b8b5a2b645a17f90f20eea87f))

* build: dbt config ([`4249173`](https://github.com/psychoanalyze/psychoanalyze/commit/4249173ee5670c4a2f0624e8bd9cc787f8f7944b))

* Create CNAME ([`c91933c`](https://github.com/psychoanalyze/psychoanalyze/commit/c91933c3d144716c8b630205c019eda504a7d71c))

* build: adbt models for long. thresh. plot ([`7143ad5`](https://github.com/psychoanalyze/psychoanalyze/commit/7143ad504b6017afcf0abca8e1ed15a30b9ea7f0))

* build: stage sessions table ([`874373b`](https://github.com/psychoanalyze/psychoanalyze/commit/874373bf3a512ce93bbea43125294170da8fccd7))

* build: conventional pre-commits ([`9c11811`](https://github.com/psychoanalyze/psychoanalyze/commit/9c11811f6a41362bc006fc468794ebc7b79a7d99))

* add exposure for longitudinal threshold plot ([`2ec5e6a`](https://github.com/psychoanalyze/psychoanalyze/commit/2ec5e6ada4cb0d60ab6e6ccb4302004c829ec19e))

* initialize project-level dbt docs ([`69ad714`](https://github.com/psychoanalyze/psychoanalyze/commit/69ad7147e9c4006f4314a2b3302c56d9e70746ee))

* configure dbt-duckdb ([`bbe0ce9`](https://github.com/psychoanalyze/psychoanalyze/commit/bbe0ce920d8c5fe3d7e3bd2b376efab4472bb536))

* use yml instead of yaml suffix ([`27172eb`](https://github.com/psychoanalyze/psychoanalyze/commit/27172ebdbf1f6471aa5f270f24b4bacce555e765))

* remove secondary navbar ([`2e5d90f`](https://github.com/psychoanalyze/psychoanalyze/commit/2e5d90f3326322ee919a4b9527d2b31379e79caf))

* remove badges from docs ([`3d15a4b`](https://github.com/psychoanalyze/psychoanalyze/commit/3d15a4baae4f1d850e14f47cbbc538798f526343))

* change subtitle in docs ([`556b7ba`](https://github.com/psychoanalyze/psychoanalyze/commit/556b7ba69616bec4008e86848e210a14705b1e3b))

* redo subtitle ([`0c9c383`](https://github.com/psychoanalyze/psychoanalyze/commit/0c9c383e8417677dfa5378117877b7c0a5cde6ca))

* clean up presentation ([`58a8bab`](https://github.com/psychoanalyze/psychoanalyze/commit/58a8bab70b150bb5d8932e7351e537fc3cc8ae60))

* merge upstream ([`b6a8600`](https://github.com/psychoanalyze/psychoanalyze/commit/b6a8600a764f5b5acac1b45eb13e3352c4bd8a02))

* initial dbt config ([`9d944d7`](https://github.com/psychoanalyze/psychoanalyze/commit/9d944d714809a51f255f7dd603cfc848868f34d6))

* update dependencies ([`5209163`](https://github.com/psychoanalyze/psychoanalyze/commit/5209163207925a2fd92491f3fad21678960cb0c2))

* add simulate module ([`40da180`](https://github.com/psychoanalyze/psychoanalyze/commit/40da180ead9baf04b92e5078ddffd21de7759ec5))

* update docs ([`634ec35`](https://github.com/psychoanalyze/psychoanalyze/commit/634ec3536ee6e656a5a4f94526b7c93de39c8196))

* update devcontainer settings ([`25c0da8`](https://github.com/psychoanalyze/psychoanalyze/commit/25c0da8f27acacc06de6d6608089f007b5734481))

* move notebooks ([`9a6d8bd`](https://github.com/psychoanalyze/psychoanalyze/commit/9a6d8bd1382717e1a782ce9947e7bccddfca7de4))

* update lockfile ([`b970d6f`](https://github.com/psychoanalyze/psychoanalyze/commit/b970d6ff93a241e7bafc399771caea1419437ded))

* replace flake8 with ruff ([`eac5d43`](https://github.com/psychoanalyze/psychoanalyze/commit/eac5d4342cb06b6a2d5f654282296907e26494c0))

* spruce up simulation tab, move sim from upload page ([`74328e5`](https://github.com/psychoanalyze/psychoanalyze/commit/74328e5da6a57599db0223a7dd865ca3c52e25fe))

* count hit rate &amp; gen data table ([`9deea99`](https://github.com/psychoanalyze/psychoanalyze/commit/9deea9959abbbb17279d79e9b0f0a3c74755eb83))

* add n trial caluclation method ([`64bcbac`](https://github.com/psychoanalyze/psychoanalyze/commit/64bcbac631795a8adc55092241fba53c8e99caaf))

* update link to prod app ([`839ced0`](https://github.com/psychoanalyze/psychoanalyze/commit/839ced0dbc37fc721ad38a95cd3f1cb3cf55f67b))

* release 0.1.2 ([`a59a0d5`](https://github.com/psychoanalyze/psychoanalyze/commit/a59a0d52636cf1d60bd90c1609b79cd4f164207e))

* remove mknotebooks from docs ([`f227a08`](https://github.com/psychoanalyze/psychoanalyze/commit/f227a08a5c954d36923e86a82c12586613929d36))

* remove nbclient package ([`a6dcd25`](https://github.com/psychoanalyze/psychoanalyze/commit/a6dcd250f071de336dfda555639b8211b580d9df))

* remove ipywidgets ([`e16bdb8`](https://github.com/psychoanalyze/psychoanalyze/commit/e16bdb88b4eaa8b6106c2bb3eef6b9cc090a2934))

* update python to 3.11 in ci ([`7b75769`](https://github.com/psychoanalyze/psychoanalyze/commit/7b7576972c631f61414a4bccbd70663ee377b922))

* add github link to navbar ([`c04173e`](https://github.com/psychoanalyze/psychoanalyze/commit/c04173e5b38bc2bd8d0cbf2ab796081dd65c6ad7))

* release 0.1.1 ([`d96b356`](https://github.com/psychoanalyze/psychoanalyze/commit/d96b3569df66264ed84bc2dccc7025e50674f81a))

* update email ([`74cb74e`](https://github.com/psychoanalyze/psychoanalyze/commit/74cb74e2dac1092a50025489f4a0e1010e1243a1))

* remove disclaimer ([`30c023d`](https://github.com/psychoanalyze/psychoanalyze/commit/30c023dcb9b415f7e2b49f673c7e3ebefb9872a4))

* expose flask server for heroku ([`0f1cb51`](https://github.com/psychoanalyze/psychoanalyze/commit/0f1cb5182134e0a119c4cc3222bbfc9b69ecf4eb))

* cleanup comment ([`d9083d5`](https://github.com/psychoanalyze/psychoanalyze/commit/d9083d5ee630fb28ced784a34fbf8eade3004df1))

* fix broken tests ([`208df83`](https://github.com/psychoanalyze/psychoanalyze/commit/208df833f56ba68c1eff8a470e0fe08fd48f837f))

* wrap call to psignifit in pa.fit wrapper ([`69da675`](https://github.com/psychoanalyze/psychoanalyze/commit/69da6753170fb2e78ec90c43ab6fa468fc141e2b))

* re-add cmdstanpy ([`b7ce83f`](https://github.com/psychoanalyze/psychoanalyze/commit/b7ce83fef0b5ab3c29324e302571304bd0ff3821))

* trim dependencies ([`85f02f1`](https://github.com/psychoanalyze/psychoanalyze/commit/85f02f1247bdab16d3f4ddf85faaa8f8bd65e337))

* update to python3.11 ([`c8b0236`](https://github.com/psychoanalyze/psychoanalyze/commit/c8b02361aae2e074af12e0ab932f26b35d9ba744))

* upgrade to python 3.11 ([`843c1fc`](https://github.com/psychoanalyze/psychoanalyze/commit/843c1fcedb716132237cbe80e24e9524ddb9aabf))

* add heroku cli to devcontainer ([`2c4a3fa`](https://github.com/psychoanalyze/psychoanalyze/commit/2c4a3fab0d80c85f16c436f6c089c500d8b276ad))

* redeploy ([`ed3c55f`](https://github.com/psychoanalyze/psychoanalyze/commit/ed3c55fb020b04511d2975ecd19d10418b7c9a84))

* change link to new heroku app ([`cd0a326`](https://github.com/psychoanalyze/psychoanalyze/commit/cd0a3262ef05a5bf3afa3ea7fc3ed17e5a17a800))

* fix test to allow multiple uploads ([`81d3142`](https://github.com/psychoanalyze/psychoanalyze/commit/81d31428b32d4738ffedd654b0e618af4343e933))

* fix test ([`62b113e`](https://github.com/psychoanalyze/psychoanalyze/commit/62b113e20385a7e7b339dbe3dd364bdf8405d9fe))

* add summary plot to upload ([`6397c05`](https://github.com/psychoanalyze/psychoanalyze/commit/6397c0532d87e0cd3827aa79e5f6fddc888b0e89))

* remove postattachcommand for now ([`28af252`](https://github.com/psychoanalyze/psychoanalyze/commit/28af252df05ef193483cd87aff1898aba42adf1d))

* refactor test to use module-established index levels ([`c3ccfa8`](https://github.com/psychoanalyze/psychoanalyze/commit/c3ccfa825675d1e3c6debcda5ef6a790afb4484e))

* use module-defined constants for index levels ([`45bce85`](https://github.com/psychoanalyze/psychoanalyze/commit/45bce85a0af6e59d5fb2e0c8c932e8ed9648e0b9))

* fix dashboard display of subject block counts ([`ec07c15`](https://github.com/psychoanalyze/psychoanalyze/commit/ec07c15fb2bcb0d9ce1d89991ae5514fa7e85164))

* remove pandera checks implemented incorrectly ([`d6e1414`](https://github.com/psychoanalyze/psychoanalyze/commit/d6e141461ad9434d0bcbcaa9ea56b82fd99cf00f))

* move some git hooks to commit only ([`e477d3e`](https://github.com/psychoanalyze/psychoanalyze/commit/e477d3e3be7ceb1ebee53147392c73194736b046))

* move dashboard start to postattach ([`04c5ec1`](https://github.com/psychoanalyze/psychoanalyze/commit/04c5ec10c819106b7ce7cebb69f3345097352ac5))

* install pre-push hook in devcontainer ([`63688dc`](https://github.com/psychoanalyze/psychoanalyze/commit/63688dc0b3d700d481d9cda1a89ff404e928a623))

* add blocks.csv to repo ([`334bcb1`](https://github.com/psychoanalyze/psychoanalyze/commit/334bcb1b2ccc678b44490d0240fba38697de91c7))

* remove stray print statement ([`ca936f1`](https://github.com/psychoanalyze/psychoanalyze/commit/ca936f19df8aea259c48a1fc883af5f5fc5fc48d))

* adjust pre-commit config to run pytest before push ([`358b8ff`](https://github.com/psychoanalyze/psychoanalyze/commit/358b8ff5fbcf9814617166056fc915be0f66bb2d))

* fix typo ([`84058ac`](https://github.com/psychoanalyze/psychoanalyze/commit/84058ac66809d4eaca1d1c80493b179b369fcfcf))

* Merge pull request #8 from psychoanalyze/dev

Dev ([`b88dce7`](https://github.com/psychoanalyze/psychoanalyze/commit/b88dce794b40ec6d812fc0141b2ab7d20e4e1d26))

* update dashboard in prod ([`cb05432`](https://github.com/psychoanalyze/psychoanalyze/commit/cb05432c0e50ba350fd25408eb4dbcb4de789cad))

* add isvalid test for blocks ([`b4988f6`](https://github.com/psychoanalyze/psychoanalyze/commit/b4988f673252edd6f5530d03d8346be6088fd246))

* Merge pull request #7 from psychoanalyze/dev

Dev ([`db0d3c2`](https://github.com/psychoanalyze/psychoanalyze/commit/db0d3c23efda1dc1cf415cb12967764c1f8ea5e4))

* pandas stubs ([`110fb45`](https://github.com/psychoanalyze/psychoanalyze/commit/110fb45c686aac24e1bd5b3448522088a03f2521))

* show block counts on upload ([`f08b87e`](https://github.com/psychoanalyze/psychoanalyze/commit/f08b87ec21aaf7bde6272e536528a155bd85e2e4))

* revert python &amp; deps ([`7b6f9ba`](https://github.com/psychoanalyze/psychoanalyze/commit/7b6f9ba303f81555754e7c4e9789e5c5fde0a8c7))

* upgrade python ([`7514ee6`](https://github.com/psychoanalyze/psychoanalyze/commit/7514ee6b336338a2d29e1b846f525c465a10faa8))

* simplify devcontainer setup ([`2c0077b`](https://github.com/psychoanalyze/psychoanalyze/commit/2c0077bcdf3f9de169d4befcb538271b9fc07269))

* lint ([`f45965c`](https://github.com/psychoanalyze/psychoanalyze/commit/f45965cf031ad308f46d02be0d379298ffdf1f0f))

* add simulate file ([`81cc776`](https://github.com/psychoanalyze/psychoanalyze/commit/81cc776283fcf6e377910bc79033d017c8fe695e))

* rename index due to duplicate error ([`26c92ab`](https://github.com/psychoanalyze/psychoanalyze/commit/26c92ab9dde68f433a484afd0acbe4b8f55ee99e))

* app layout--navbar, simulate/paper/upload ([`0b86d5f`](https://github.com/psychoanalyze/psychoanalyze/commit/0b86d5f263f599e40f07ccf8d9c50b0ea141f21e))

* lint ([`17235fa`](https://github.com/psychoanalyze/psychoanalyze/commit/17235fab47125207500c70feca8affc610a91516))

* Merge pull request #6 from psychoanalyze/dev

Dev ([`2894231`](https://github.com/psychoanalyze/psychoanalyze/commit/289423132ba545c5dcbbbf7675954985167b260a))

* bayes dashboard ([`bb35d48`](https://github.com/psychoanalyze/psychoanalyze/commit/bb35d48d2ce00b4ae8e2f4c982726293b5dcfe61))

* refactor ([`4fa7540`](https://github.com/psychoanalyze/psychoanalyze/commit/4fa75409df8c88fb05f6921fc3a640076bf4d371))

* more realistic example values ([`1a72a9f`](https://github.com/psychoanalyze/psychoanalyze/commit/1a72a9f827d4cfbc0a1746905c266ad40cca9996))

* sd dash ([`a340db0`](https://github.com/psychoanalyze/psychoanalyze/commit/a340db0c17c51e243b8896ee5c74012b887c7801))

* add channels and err bars to threshold dash ([`669b6db`](https://github.com/psychoanalyze/psychoanalyze/commit/669b6dbecf2a055c07373c791a0288767174f27c))

* Merge pull request #5 from psychoanalyze/dev

refactor ([`3e07681`](https://github.com/psychoanalyze/psychoanalyze/commit/3e076811edbfd04af1347302594a7f59548d763d))

* syntax error ([`b0e31c6`](https://github.com/psychoanalyze/psychoanalyze/commit/b0e31c6d2b9491c2a08f2dfd8a302b3ac912a93e))

* cache poetry deps in ci ([`f760d4c`](https://github.com/psychoanalyze/psychoanalyze/commit/f760d4c0d84d42f950710bbbd798772ce803af14))

* refactor ([`9435d4e`](https://github.com/psychoanalyze/psychoanalyze/commit/9435d4e4e6a535404f49316c13d324d6606d4bbd))

* Merge pull request #4 from psychoanalyze/dev

Dev ([`53e8dfc`](https://github.com/psychoanalyze/psychoanalyze/commit/53e8dfce68f03ef61dcd141a79bd6cc0211c8d5d))

* remove unused module ([`7eb822b`](https://github.com/psychoanalyze/psychoanalyze/commit/7eb822bf0efa3a20275ebc3d20e88b87b9115f8b))

* add pre commit hooks ([`2bbbbdc`](https://github.com/psychoanalyze/psychoanalyze/commit/2bbbbdc12f62b4ced546faf04b215ea8246ec74f))

* add ecdf simulation ([`d6e01bf`](https://github.com/psychoanalyze/psychoanalyze/commit/d6e01bfae98bbb40af9bd8a3823ac87c3deb874a))

* refactor + ecdf tweaks ([`997f166`](https://github.com/psychoanalyze/psychoanalyze/commit/997f16620b9d5374212cda6b0dd1dac06d762221))

* Merge pull request #3 from psychoanalyze/dev

Dev ([`b123cf7`](https://github.com/psychoanalyze/psychoanalyze/commit/b123cf7d6397d38b8f0904c7608fec50ee009a29))

* add tolerance to expit in psi test ([`07f9a03`](https://github.com/psychoanalyze/psychoanalyze/commit/07f9a035e59ed070fae86f490e160ac69d6f3e5a))

* add psignifit via git ([`361c268`](https://github.com/psychoanalyze/psychoanalyze/commit/361c268b67318b2daa149a0727d0cae90af05e44))

* update ipywidgets ([`eadeb92`](https://github.com/psychoanalyze/psychoanalyze/commit/eadeb922ca200b4f3c9d0ed2a7db07cc7814f3fb))

* ignore type errors for imports ([`f77ff2c`](https://github.com/psychoanalyze/psychoanalyze/commit/f77ff2c4f565039f709df4512ce0e06fb54d291e))

* fix linting ([`32ae483`](https://github.com/psychoanalyze/psychoanalyze/commit/32ae483e3e74c4b0d56a4e5bda836731948f30d3))

* update python to 3.10 in ci ([`107db12`](https://github.com/psychoanalyze/psychoanalyze/commit/107db124a650ccc954a91aecdad85843963f34c7))

* remove old colab link ([`df36b99`](https://github.com/psychoanalyze/psychoanalyze/commit/df36b999c3ee0888f5919c427784e5a8cd7e5a4c))

* add main back to ci on push ([`b9f8d4e`](https://github.com/psychoanalyze/psychoanalyze/commit/b9f8d4edfc13593e01eb1e365fc286f9b4f72fae))

* Merge pull request #2 from psychoanalyze/dev

Dev ([`d14a3dc`](https://github.com/psychoanalyze/psychoanalyze/commit/d14a3dc352b9ef1a04c81d9254dae307a0a7dd4f))

* run checks on dev in ci ([`f1804e3`](https://github.com/psychoanalyze/psychoanalyze/commit/f1804e3245ff837e10834a0c9789c17a02be7056))

* change default port dashboard c ([`c82859d`](https://github.com/psychoanalyze/psychoanalyze/commit/c82859dc82a1634e8a7bf4059580d474b9fa51a5))

* update devcontainer ([`4c8f52b`](https://github.com/psychoanalyze/psychoanalyze/commit/4c8f52b9767dea91f8234611c9b6b6bc93db1284))

* reorganize imports ([`b2f8065`](https://github.com/psychoanalyze/psychoanalyze/commit/b2f80650906d99f054eeecdd91722c02dc3da6f8))

* Merge pull request #1 from psychoanalyze/dev

new dashboard ([`08a7563`](https://github.com/psychoanalyze/psychoanalyze/commit/08a756386f626abf25f5bb35fb1940404f289241))

* deploy dashboard ([`571ba4a`](https://github.com/psychoanalyze/psychoanalyze/commit/571ba4aaa07e7a629e7d6484e8f904a99b4239cf))

* adding dim filter ([`90703d3`](https://github.com/psychoanalyze/psychoanalyze/commit/90703d3364d47b8289531ba245730650f9fb3558))

* dont fetch fit info if its not in the csv ([`2525f1f`](https://github.com/psychoanalyze/psychoanalyze/commit/2525f1f0344c378f1cb546c2d4defe0660c00c82))

* refactor ([`eee60f3`](https://github.com/psychoanalyze/psychoanalyze/commit/eee60f3ffd4993d88727ed086166091f12e451e9))

* break up column list ([`251616a`](https://github.com/psychoanalyze/psychoanalyze/commit/251616aa9bbfb5b6004aea9dde3a0ea5f613e8ca))

* load from ind. tables ([`a5bbb76`](https://github.com/psychoanalyze/psychoanalyze/commit/a5bbb76d61f1a244d9941f72075096fd40ef8b5a))

* format refactor ([`b6bff5f`](https://github.com/psychoanalyze/psychoanalyze/commit/b6bff5f6d54958358683b6b86233b92872a5c0c5))

* default data load gets data from cache ([`3670664`](https://github.com/psychoanalyze/psychoanalyze/commit/367066429ad3105658a24622628bae44d6e1b4c9))

* load cached sessions ([`7c922a5`](https://github.com/psychoanalyze/psychoanalyze/commit/7c922a56aea391505984835ce0a9da94ed66e668))

* caching fit values ([`ad81192`](https://github.com/psychoanalyze/psychoanalyze/commit/ad81192fec004e550b1d88ecd55aee072cf00a35))

* query existing fits by individual block ([`feaca2b`](https://github.com/psychoanalyze/psychoanalyze/commit/feaca2b14cb75a11fa978aa0e2afe0bd477e1ff1))

* merge fit and point figs ([`bf5a384`](https://github.com/psychoanalyze/psychoanalyze/commit/bf5a384c86f8c3c98d7c021278c884694027ab18))

* plotting improvement ([`0ade44f`](https://github.com/psychoanalyze/psychoanalyze/commit/0ade44fc0e496a7b7678ac47350e268a246435e7))

* more modularization ([`f5cbd37`](https://github.com/psychoanalyze/psychoanalyze/commit/f5cbd377a359565fc94cca47dc8c8897a4807a66))

* move dash module to psychoanalyze module ([`7a09db2`](https://github.com/psychoanalyze/psychoanalyze/commit/7a09db20ba0ecf473bf1add408c2b7e6bd8ed281))

* move dashboards to their own folder ([`77c201a`](https://github.com/psychoanalyze/psychoanalyze/commit/77c201a4278a517c0d93841e268357f2fc7b37e3))

* add params table ([`98c973b`](https://github.com/psychoanalyze/psychoanalyze/commit/98c973b09fcd8ec0355c86585e406d4b4a4905cd))

* use points.plot in dash ([`8d92f43`](https://github.com/psychoanalyze/psychoanalyze/commit/8d92f439f9e97f767a6c0499709470b89c948613))

* add size to points plot ([`c5acb96`](https://github.com/psychoanalyze/psychoanalyze/commit/c5acb9618612ce1346cc47e32234da83399b4098))

* add radio for dim ([`5e19cea`](https://github.com/psychoanalyze/psychoanalyze/commit/5e19ceadfc3df3a3515ca38f5d420b70444f2bec))

* generalize points plot ([`dc2a5cc`](https://github.com/psychoanalyze/psychoanalyze/commit/dc2a5cca21f03472f0540abc02ffb04a073c6b97))

* pass tests ([`100b34b`](https://github.com/psychoanalyze/psychoanalyze/commit/100b34b76b473d7b2174251b4633735261503815))

* play with fits ([`841688d`](https://github.com/psychoanalyze/psychoanalyze/commit/841688d2967ab3b39e7f16320761f1cd8e86c2f0))

* move hit rate calc into points load ([`eb7fec2`](https://github.com/psychoanalyze/psychoanalyze/commit/eb7fec2da9298451c50a742101278254f2b4d08c))

* fully flexible data directory ([`8491adc`](https://github.com/psychoanalyze/psychoanalyze/commit/8491adc6623a232b398aefe780c0ec4add650d1e))

* refactor for tmp path everywhere ([`b9c6fd6`](https://github.com/psychoanalyze/psychoanalyze/commit/b9c6fd601a0599887d2618120aae3fc9bd5a038e))

* monkey filter on sessions load ([`2d249e7`](https://github.com/psychoanalyze/psychoanalyze/commit/2d249e7abb18dac785fade64cacb5b66f1196b31))

* filter monkey in sessions load ([`a9f3044`](https://github.com/psychoanalyze/psychoanalyze/commit/a9f30444bb0aab1e2339cca6410988f1e88f82ab))

* marker size n ([`f8fe4ee`](https://github.com/psychoanalyze/psychoanalyze/commit/f8fe4eee2f12182c7c731e231fa6d6547c4517e0))

* move filter to blocks.load ([`d099f01`](https://github.com/psychoanalyze/psychoanalyze/commit/d099f013bf4bd88bc9af1226f867a78dd1ee3819))

* finish merge ([`2c8e295`](https://github.com/psychoanalyze/psychoanalyze/commit/2c8e2954867967b897ae7ccc663ee42bade888a6))

* create path and blocks fixtures ([`e8fba35`](https://github.com/psychoanalyze/psychoanalyze/commit/e8fba35527450d80e782b413a5682d908b47f18a))

* formatting ([`95aabbe`](https://github.com/psychoanalyze/psychoanalyze/commit/95aabbe86c4f4478d6881ff983c861c3eacaad37))

* select first block by default ([`a82b496`](https://github.com/psychoanalyze/psychoanalyze/commit/a82b496edb7c109ee78007091ab0c4b5f027d381))

* implement default day selection based on most trials ([`c14d193`](https://github.com/psychoanalyze/psychoanalyze/commit/c14d193f05da4ece2c561e1f163af61bba933bc5))

* add blocks.days ([`4d74420`](https://github.com/psychoanalyze/psychoanalyze/commit/4d74420dcd53d46409fdc4dd4f32fe4f5c9af7b4))

* normalize function ([`a0794a8`](https://github.com/psychoanalyze/psychoanalyze/commit/a0794a87120fddced6f15273641e786c5a3de200))

* handle empty data ([`0e481f6`](https://github.com/psychoanalyze/psychoanalyze/commit/0e481f615d5a4174db0a0c8a2d346a51ae96e79a))

* single-curve dash ([`94a60db`](https://github.com/psychoanalyze/psychoanalyze/commit/94a60db0c18e530c98035806f90dfa4576e540ca))

* get marks from sessions ([`d35c214`](https://github.com/psychoanalyze/psychoanalyze/commit/d35c214e19819d8b53070da98d837975a3472269))

* stub day_marks from monkey fn ([`f9e0b3c`](https://github.com/psychoanalyze/psychoanalyze/commit/f9e0b3ca0438036f8c72f67778dc23ae31feb16a))

* pass tests ([`d8cd65b`](https://github.com/psychoanalyze/psychoanalyze/commit/d8cd65b931bfb2d4c1401117e873c92263ae331a))

* update deps ([`6e23210`](https://github.com/psychoanalyze/psychoanalyze/commit/6e23210fefee7d77b8d8cb3a7460c9b5d0e688fe))

* more refactoring ([`ffc0590`](https://github.com/psychoanalyze/psychoanalyze/commit/ffc0590b4d25feb1ebd8e61f5cba9b2c53c10020))

* restructure curve fitting pipeline ([`dc6bff5`](https://github.com/psychoanalyze/psychoanalyze/commit/dc6bff52f844710e4c157ef883d97a9ac44ee070))

* enforce threshold in from_blocks input to sd ([`570be50`](https://github.com/psychoanalyze/psychoanalyze/commit/570be5083f829d1b6e3368346da02e6b387dbac1))

* test improvements ([`650082d`](https://github.com/psychoanalyze/psychoanalyze/commit/650082dec0823f81405dc2705a438020d9f72195))

* fit structure ([`7aaa800`](https://github.com/psychoanalyze/psychoanalyze/commit/7aaa800a21f6b29a4401bd019414f5929bd44ca0))

* cleaning up pipeline ([`e9017b8`](https://github.com/psychoanalyze/psychoanalyze/commit/e9017b85e98efccf279aadd4cf08ef23992eba4c))

* frame for sd plots ([`557c61e`](https://github.com/psychoanalyze/psychoanalyze/commit/557c61eb9672b54b9b03a5b454ff73c90c7fb3c7))

* updates ([`91d873e`](https://github.com/psychoanalyze/psychoanalyze/commit/91d873ef11708f7474d9097c67ff61d0a7cf4671))

* refactor for session counts ([`f24913d`](https://github.com/psychoanalyze/psychoanalyze/commit/f24913d0e2c6203982b981b8fad989bb4b4a7ece))

* add data point ([`b17a4ae`](https://github.com/psychoanalyze/psychoanalyze/commit/b17a4aea5e63725530e558cdb3c23ccedf7d199b))

* add data inputs to sd plot ([`bb5da98`](https://github.com/psychoanalyze/psychoanalyze/commit/bb5da986c3d7314a649398b4a264a08fec767abc))

* split strength_duration module ([`cb2dc2d`](https://github.com/psychoanalyze/psychoanalyze/commit/cb2dc2d908f8b8cd499d2114980e5eee88bc5329))

* connect dashboard to plots ([`116e02f`](https://github.com/psychoanalyze/psychoanalyze/commit/116e02f2794911fed7d01d44f45f32e6541e66e4))

* strength duration plots ([`e5ffc20`](https://github.com/psychoanalyze/psychoanalyze/commit/e5ffc20eddcf1fcf97a7771a393b0cd8c4f5d60e))

* wireframe sd figures ([`32143d1`](https://github.com/psychoanalyze/psychoanalyze/commit/32143d13beb2508527ad165dbccfc0aeab4ca4f6))

* trailing comma ([`f31f0b3`](https://github.com/psychoanalyze/psychoanalyze/commit/f31f0b32f31e1141ff9c6ce0936427e6eaf1b0b9))

* lint ([`4c7f67c`](https://github.com/psychoanalyze/psychoanalyze/commit/4c7f67cbfe7d31a83046f98d75fa316600ed72cb))

* add strength_duration stub ([`fda96c9`](https://github.com/psychoanalyze/psychoanalyze/commit/fda96c9322d882af9cab0385a899af9a5ae7ced6))

* stray file ([`f82f388`](https://github.com/psychoanalyze/psychoanalyze/commit/f82f3883fc1651c440da66b47207e91d8957d1e3))

* in-project virtualenvs ([`2923e0f`](https://github.com/psychoanalyze/psychoanalyze/commit/2923e0fe3d839ca831e930a2a98d13ce213f1a80))

* update env ([`af7a1f8`](https://github.com/psychoanalyze/psychoanalyze/commit/af7a1f8ab9e9e301133be264819bf99811f0ae99))

* add devcontainer badge ([`5a22778`](https://github.com/psychoanalyze/psychoanalyze/commit/5a22778081c6e51dd7b9b48ed687e392bf9c2ba5))

* vscode provided config devcontainer ([`40acdac`](https://github.com/psychoanalyze/psychoanalyze/commit/40acdacb3eea3222c6bffeb00ca458dd892b4324))

* add devcontainer ([`45ad353`](https://github.com/psychoanalyze/psychoanalyze/commit/45ad353c9344810d50d7c1aeb3aefde0cee36ce0))

* Update README.md ([`974724d`](https://github.com/psychoanalyze/psychoanalyze/commit/974724d640bf05c175b9ddc493cbe5ab69085829))

* Update README.md ([`37ca5ad`](https://github.com/psychoanalyze/psychoanalyze/commit/37ca5adb55fcd5be881d3bc39f2053afea555ba2))

* link to dashboard in docs and readme ([`bcc3d3a`](https://github.com/psychoanalyze/psychoanalyze/commit/bcc3d3ac160e5541ecde7a5629a5c1d6d05fa7f3))

* clean up dashboard &amp; styling ([`0f22897`](https://github.com/psychoanalyze/psychoanalyze/commit/0f22897115c022210a408dd562d35b4783af6712))

* push weber data too ([`93c737a`](https://github.com/psychoanalyze/psychoanalyze/commit/93c737ace98aab195e38bcb9cc41419b1ed1e6d5))

* force push data for prod ([`54b1731`](https://github.com/psychoanalyze/psychoanalyze/commit/54b17318d65b2b27489c8171538591376cb43885))

* remove api docs for now ([`95db79c`](https://github.com/psychoanalyze/psychoanalyze/commit/95db79c06c1507a2778fc28dc5f3c70399902dc8))

* use points schema for load test ([`00efc30`](https://github.com/psychoanalyze/psychoanalyze/commit/00efc300fa38900b46a1afcece743f56f5ee2ede))

* reorg docs ([`3c1ef55`](https://github.com/psychoanalyze/psychoanalyze/commit/3c1ef55745d22aba2be8579373887a5a18eca01c))

* use tmp path for points csv ([`b7fbd79`](https://github.com/psychoanalyze/psychoanalyze/commit/b7fbd79f5a7b1c0f955345ce34f845238354bb40))

* add bandit skip to github yaml ([`79fb8f3`](https://github.com/psychoanalyze/psychoanalyze/commit/79fb8f38535e49bc4bb125a2f706885580cc9afc))

* remove stray dir ([`3b3ede3`](https://github.com/psychoanalyze/psychoanalyze/commit/3b3ede3af8a80d2008de36e11c007ce2edf12796))

* add bandit to pre commit hooks ([`48429db`](https://github.com/psychoanalyze/psychoanalyze/commit/48429db9a9d0c8773573aebe09e94105432572f7))

* skip bandit test so we can use random module ([`b1647bd`](https://github.com/psychoanalyze/psychoanalyze/commit/b1647bdf6d3de6ceb9f201133086ceddfc098913))

* remove stopgap abs() ([`962470c`](https://github.com/psychoanalyze/psychoanalyze/commit/962470c663cd824367537378a7f5e906baeaaf58))

* move err calcs into weber load ([`77b924a`](https://github.com/psychoanalyze/psychoanalyze/commit/77b924a1684a1934734cfb3218dfb4ead1151478))

* add mypy to precommit hooks ([`f6468ce`](https://github.com/psychoanalyze/psychoanalyze/commit/f6468ce6add04bfe30b85fe009c8957f4a8d1ff8))

* implement weber.load ([`7b0ab44`](https://github.com/psychoanalyze/psychoanalyze/commit/7b0ab445c44d0e96871980ec3b2937ecd4c7d3f4))

* refactor schemas ([`80293ed`](https://github.com/psychoanalyze/psychoanalyze/commit/80293edb9aaec65c3e2f207b7af98365a317dfae))

* remove unused imports ([`e281623`](https://github.com/psychoanalyze/psychoanalyze/commit/e28162332a88b9130d4e08317bb69628183d5e24))

* use correct name for precommitconfig yaml ([`7203a64`](https://github.com/psychoanalyze/psychoanalyze/commit/7203a647809443c90c5974020c1ef1b3a11d41be))

* add pre commit config ([`34f3b48`](https://github.com/psychoanalyze/psychoanalyze/commit/34f3b48b4eb4881abe8dcc395bd07f0a8b02ef7e))

* add pre commit hooks ([`7cff71a`](https://github.com/psychoanalyze/psychoanalyze/commit/7cff71a28c6614755e07c89bfa3b93797e81f81a))

* take out notebooks in docs ([`a60e2db`](https://github.com/psychoanalyze/psychoanalyze/commit/a60e2dbd9c0100c009fcd88e269956ee0f743e31))

* add figures dir to gitignore ([`f4ef3e7`](https://github.com/psychoanalyze/psychoanalyze/commit/f4ef3e79a0b3a2d19a165b8f20bfabbf1760842f))

* tests + dash passing ([`4a7ebe0`](https://github.com/psychoanalyze/psychoanalyze/commit/4a7ebe059ad92d0da89f9fc07a4c452070c7e6d9))

* add kaleido for svg export ([`06b3a15`](https://github.com/psychoanalyze/psychoanalyze/commit/06b3a157291112d9ac3f6fad5b53bae88399099c))

* wip ([`f138e3a`](https://github.com/psychoanalyze/psychoanalyze/commit/f138e3a930716aebb52ac20771df0b63ae58542b))

* add notebooks folder to .gitignore ([`beac69f`](https://github.com/psychoanalyze/psychoanalyze/commit/beac69fb3e2cff4588b5d631211110ec009c0ae6))

* add notebook placeholder folder ([`3343b9b`](https://github.com/psychoanalyze/psychoanalyze/commit/3343b9be42ca50370f2af7296a76ed1ef7f22cd1))

* add json storing logic &amp; testing ([`3d440a1`](https://github.com/psychoanalyze/psychoanalyze/commit/3d440a17f06b2c6bae33a2b5f9d8527a549a8b77))

* add json storing logic &amp; testing ([`86916f3`](https://github.com/psychoanalyze/psychoanalyze/commit/86916f36901a9e143a776974750f84d58773f5b4))

* show experimental points figure ([`6d71ed0`](https://github.com/psychoanalyze/psychoanalyze/commit/6d71ed0b24c398caddf9b86f63e72bbd6dda8ecd))

* hide weber for deploy ([`57a83d4`](https://github.com/psychoanalyze/psychoanalyze/commit/57a83d453edac6209e851cab65a0beebad7f9709))

* lint and type check ([`8e4a456`](https://github.com/psychoanalyze/psychoanalyze/commit/8e4a4560580b445b69851a57b1a83653e48ee10a))

* add callbacks for simulator for n trials ([`da71c03`](https://github.com/psychoanalyze/psychoanalyze/commit/da71c030f92dc9b690bc29a49faa6eefa2e05b8d))

* more frame parsing ([`8786eec`](https://github.com/psychoanalyze/psychoanalyze/commit/8786eecdf6aae12fa3b16719db4478320a8766f4))

* break out df initialization w/tests ([`be87ee2`](https://github.com/psychoanalyze/psychoanalyze/commit/be87ee2f91523ce5e87d6c905d59d7db0cb5ab90))

* add jupyterlite db to gitignore ([`b4796cc`](https://github.com/psychoanalyze/psychoanalyze/commit/b4796cc39560ca9876021c470f659938f9ecf594))

* delete jupyterlite db ([`3da81d5`](https://github.com/psychoanalyze/psychoanalyze/commit/3da81d5414555e25816d88c4eac1e373b0fbf4cc))

* generalize block load ([`121cbd3`](https://github.com/psychoanalyze/psychoanalyze/commit/121cbd3a5453428f6a426bdd919889efe845d341))

* add gunicorn ([`24b5e45`](https://github.com/psychoanalyze/psychoanalyze/commit/24b5e45c3c6a3a31f75d592e78249c52e5538397))

* lock file ([`d7b75df`](https://github.com/psychoanalyze/psychoanalyze/commit/d7b75df0133b505f0070346bb87ea33f3e738466))

* take out cache ([`ed2ba96`](https://github.com/psychoanalyze/psychoanalyze/commit/ed2ba96fe182a761e8f8c94542b735170134e50a))

* move cache back to top ([`9739656`](https://github.com/psychoanalyze/psychoanalyze/commit/9739656fe92fb371445c4998cf279a1d94669733))

* try python 3.9.13 ([`52e3da3`](https://github.com/psychoanalyze/psychoanalyze/commit/52e3da3e96c02fae1c4ed09e3a54a0b8c9ab7fa7))

* try &#34;python3&#34; instead of specific version ([`8684651`](https://github.com/psychoanalyze/psychoanalyze/commit/868465128effba0c0e62942b808fb2b41f42198a))

* install python before poetry ([`b7d12ea`](https://github.com/psychoanalyze/psychoanalyze/commit/b7d12ea96afa3266a47c1b1fd7e7a0af83b461c1))

* typo ([`248c744`](https://github.com/psychoanalyze/psychoanalyze/commit/248c744f6990705d183488e340cd0b59578a3259))

* try delaying poetry cache ([`9f7f8ea`](https://github.com/psychoanalyze/psychoanalyze/commit/9f7f8ea9e3928bb1bb4917bd409cab7e616b16f0))

* lock down python version ([`3d9c529`](https://github.com/psychoanalyze/psychoanalyze/commit/3d9c5292c5a76fddd45abf8a89fcd94a4d8fcff5))

* deploy commit ([`f3bf4be`](https://github.com/psychoanalyze/psychoanalyze/commit/f3bf4beb350a341076fd3f76101fe4da54049ca0))

* no need for runtime.txt ([`ece665d`](https://github.com/psychoanalyze/psychoanalyze/commit/ece665d25df7088b2da69262a23f8b04875d62a6))

* deployment stuff ([`df2a559`](https://github.com/psychoanalyze/psychoanalyze/commit/df2a559489aff8a4adcfbe59cb6ee38b95384d7a))

* fix mypy errors ([`d806283`](https://github.com/psychoanalyze/psychoanalyze/commit/d806283f87faa6054218c1cbc6bdadb520ca8424))

* remove unused variable ([`f53b039`](https://github.com/psychoanalyze/psychoanalyze/commit/f53b0392c54b98c56bf4a88495dc977daeae71fa))

* relax python version ([`5937511`](https://github.com/psychoanalyze/psychoanalyze/commit/593751153f7288d9198f76155d57cb467fe93450))

* first pass at fixing python version for ci ([`66ae3ea`](https://github.com/psychoanalyze/psychoanalyze/commit/66ae3ea73eed203191d1c7398d0ccad13ecc8238))

* fix notebook ([`9c20d88`](https://github.com/psychoanalyze/psychoanalyze/commit/9c20d8809ef33d95156142e320db075e7709468c))

* revert to python 3.10.4 for RTD ([`3eed38f`](https://github.com/psychoanalyze/psychoanalyze/commit/3eed38fe6769eede321d02a8b19cbd26477daccf))

* update lock file? hoping to fix docs build ([`718c624`](https://github.com/psychoanalyze/psychoanalyze/commit/718c624f150d916ecd6f76ec7bdd99fe477013e4))

* remove duplicate python install ([`ac2dc95`](https://github.com/psychoanalyze/psychoanalyze/commit/ac2dc9525e05239408312616d25e66d10767c530))

* update readthedocs for poetry ([`c21e80d`](https://github.com/psychoanalyze/psychoanalyze/commit/c21e80d8fc3e2ed48df14efdc055a99b4314b785))

* refactor ([`e7446c9`](https://github.com/psychoanalyze/psychoanalyze/commit/e7446c928db546233881f6decd5d97c4b9edcdd9))

* add detection filter ([`ba6f560`](https://github.com/psychoanalyze/psychoanalyze/commit/ba6f5608234b908d62f41588954ffaf8b7f0d14a))

* add folder for stan model output ([`33c6cdf`](https://github.com/psychoanalyze/psychoanalyze/commit/33c6cdf5ed9ff1aad1d4b1c0edadc5980e16fab0))

* fix notebook ([`331a074`](https://github.com/psychoanalyze/psychoanalyze/commit/331a0749ab781ab839e419624ba4e341d74fca28))

* fix ci typo ([`486edc6`](https://github.com/psychoanalyze/psychoanalyze/commit/486edc6553125ff54b598d61a0245619e760c406))

* switch poetry installer method for ci ([`1daaa1f`](https://github.com/psychoanalyze/psychoanalyze/commit/1daaa1fcafe8fab69953151ce6d6f319e302038e))

* fix security misconfiguration ([`87a36b4`](https://github.com/psychoanalyze/psychoanalyze/commit/87a36b43285fc64c7cf78b8fbd1958a7d150c918))

* fix safety checks ([`ba9a5f1`](https://github.com/psychoanalyze/psychoanalyze/commit/ba9a5f19d79d7caa2bc1db2cf650805b6abc5922))

* fix bandit syntax in ci ([`3557940`](https://github.com/psychoanalyze/psychoanalyze/commit/3557940d57d7b8a060f9a18c7b413c02c6e557a7))

* specify mypy directory in ci ([`2991f19`](https://github.com/psychoanalyze/psychoanalyze/commit/2991f193ab22cf2f575cb105b5a5344bee1e9bf6))

* add import-resources for backwards compatibility in CI ([`c59a2ac`](https://github.com/psychoanalyze/psychoanalyze/commit/c59a2acf6aa71f1e2f36a06d9652e24b40d9090a))

* fix typo ([`7e6b8f8`](https://github.com/psychoanalyze/psychoanalyze/commit/7e6b8f806e5384124f15bb7227eb8a91edf7139a))

* install poetry before python ([`d514255`](https://github.com/psychoanalyze/psychoanalyze/commit/d5142553621ee38ff82ef3a994b96a7fd4b0dbe0))

* use str quotes for poetry cache specification in ci.yaml ([`468af70`](https://github.com/psychoanalyze/psychoanalyze/commit/468af70b1f26c5dd59d243653e979ef0d9e2c98f))

* use str quotes for python version in ci.yaml ([`f7b158d`](https://github.com/psychoanalyze/psychoanalyze/commit/f7b158d55f7f2c704a7225f766131f884c8ce5c8))

* fix ci config ([`e8441a9`](https://github.com/psychoanalyze/psychoanalyze/commit/e8441a960abda8c0d3fedf46d5f944fbbde04451))

* add ci and linting/typechecking ([`7a219fe`](https://github.com/psychoanalyze/psychoanalyze/commit/7a219fe458f0cd03aca7c0cf66b1ce712be5ba1d))

* add curves to weber transformation ([`2e51465`](https://github.com/psychoanalyze/psychoanalyze/commit/2e514656fa677043b101359e1b05a4c359485fab))

* refactor out subjects ([`b47fabd`](https://github.com/psychoanalyze/psychoanalyze/commit/b47fabd7124ca76d0ce309cb40d28561ca1e0cdb))

* clean up tests to address logging error (mock cmdstanpy) ([`9901630`](https://github.com/psychoanalyze/psychoanalyze/commit/990163008d8cab4d85c6e8624d46a704e95a43d8))

* poetry update ([`5a385e9`](https://github.com/psychoanalyze/psychoanalyze/commit/5a385e99f9a90e3df60909d3efe2b1ae75357299))

* add aggregate weber method and test ([`0975188`](https://github.com/psychoanalyze/psychoanalyze/commit/09751888c4153b69a816d4a8fc7d9ace5bf36431))

* add weber plot ([`9898b01`](https://github.com/psychoanalyze/psychoanalyze/commit/9898b013a96eb17115836a0e2e56f209422c6a3a))

* add data folder and gitkeep ([`54386fc`](https://github.com/psychoanalyze/psychoanalyze/commit/54386fc6601cb28f6e27a79407b7e37568c288dc))

* refactor ([`248c7fa`](https://github.com/psychoanalyze/psychoanalyze/commit/248c7fa22ef8ed4cf897fb3dfbb4bd179f6ea6ae))

* refactor? ([`27036ad`](https://github.com/psychoanalyze/psychoanalyze/commit/27036addcd0ae1038618644c85f8ae94c11c1c65))

* add difference threshold plot with placeholder values ([`f5906ea`](https://github.com/psychoanalyze/psychoanalyze/commit/f5906ead8a598ae38a41a97c9f7d0f66836014d6))

* Merge branch &#39;main&#39; of https://github.com/schlich/psychoanalyze into main ([`34aa40f`](https://github.com/psychoanalyze/psychoanalyze/commit/34aa40f42ab93c938731fe74a7d5f4b89de6613d))

* major refactor woot woot ([`0d834b6`](https://github.com/psychoanalyze/psychoanalyze/commit/0d834b667e94ea0428858a0dfa58ff980e73cd45))

* remove unused function ([`b25e813`](https://github.com/psychoanalyze/psychoanalyze/commit/b25e81321d0428d83c93ece236e90904a1c5f207))

* move curve fit to module ([`e9a1fee`](https://github.com/psychoanalyze/psychoanalyze/commit/e9a1fee8f665bb47876f0056f5477ccff962af74))

* remove helper test function ([`a2ff7bd`](https://github.com/psychoanalyze/psychoanalyze/commit/a2ff7bddab9324177051e5dd37704d81f6f873ee))

* add test for prep_psych_curve ([`f0c1502`](https://github.com/psychoanalyze/psychoanalyze/commit/f0c1502b04ff03bd8b6f5a39dbbeac43a54b857f))

* minor cleanup ([`097e48c`](https://github.com/psychoanalyze/psychoanalyze/commit/097e48c5cc1359272f90ec8d3eda5c592685ff3e))

* remove test for generate again ([`ae5a01d`](https://github.com/psychoanalyze/psychoanalyze/commit/ae5a01d928e84190ebedf875d85e929c4d36deb6))

* remove test for generate_curve ([`c2d9b1e`](https://github.com/psychoanalyze/psychoanalyze/commit/c2d9b1ee25a3922f88ee198feabd11e1aacd0ffc))

* add mocker for cmdstanpy to fit_curve test ([`dc05fa4`](https://github.com/psychoanalyze/psychoanalyze/commit/dc05fa41de199f5b19e24983dd58db09b0e277a4))

* remove unnecessary fixture ([`487c1d4`](https://github.com/psychoanalyze/psychoanalyze/commit/487c1d498f4e096b7a7511a102313f6a1e27aa99))

* refactor generate test ([`95c0974`](https://github.com/psychoanalyze/psychoanalyze/commit/95c097482e50d5eb62c883d85d4cf0b45267aaf6))

* refactor via modularization ([`3c6c595`](https://github.com/psychoanalyze/psychoanalyze/commit/3c6c595160fc0f39f32805ea62d54e9d3f9230c2))

* move curve data prep to curve module from dashboard ([`2063d05`](https://github.com/psychoanalyze/psychoanalyze/commit/2063d054364a2a17eb93023881cb3555c209f76e))

* refactor construct index ([`5e2d9f4`](https://github.com/psychoanalyze/psychoanalyze/commit/5e2d9f4a86927e5d829994fcc221ee5e9ac2451c))

* move index generation to curves module ([`278ab8f`](https://github.com/psychoanalyze/psychoanalyze/commit/278ab8fe5b30d23f13a967546cbcaa6e3c9ed872))

* refactor another hit rate ([`85b1eb5`](https://github.com/psychoanalyze/psychoanalyze/commit/85b1eb59e02b9c44bca175af34e5d8f56d7b7e71))

* refactor to use hit_rate function ([`e0ea84c`](https://github.com/psychoanalyze/psychoanalyze/commit/e0ea84c600797b914a5d263bf987e722f053a949))

* stronger assertions for generate_index method ([`ebd1d50`](https://github.com/psychoanalyze/psychoanalyze/commit/ebd1d5059c0d52e8f69ca1bd78bbfc3ad46c86a9))

* remove extraneous comment ([`0cf8a4e`](https://github.com/psychoanalyze/psychoanalyze/commit/0cf8a4e94f638b825615cf7429e6fe06955aa755))

* add type-only test for constructing index for trial generation ([`2d786b8`](https://github.com/psychoanalyze/psychoanalyze/commit/2d786b80edfc18031aca0892eeb5720ff9464a16))

* rehome stubbed methods ([`3d51183`](https://github.com/psychoanalyze/psychoanalyze/commit/3d51183ea1de39bc5f45531cc544bda70fe980ff))

* lazy dashboard refactors ([`172b8c5`](https://github.com/psychoanalyze/psychoanalyze/commit/172b8c5b23ba63460aa324a860c178c2ae6e8272))

* add hit rate test + method for curves ([`e1f3a50`](https://github.com/psychoanalyze/psychoanalyze/commit/e1f3a500945c48e75d581e1d1eafad4404d4ae5b))

* stub psychometric df generator ([`ecdfc83`](https://github.com/psychoanalyze/psychoanalyze/commit/ecdfc83cd15385f94852bf5f6ecf24df865c1a9e))

* remove stray function call that was slowing down tests - yay ([`d6bacfb`](https://github.com/psychoanalyze/psychoanalyze/commit/d6bacfb516487eca6406a0e918ed09e41d106e96))

* factor out some stub functions ([`3780ee0`](https://github.com/psychoanalyze/psychoanalyze/commit/3780ee0a84b4c7b985e37210bb7c6010b00047b0))

* move sessions and trials test to their own modules ([`40a031a`](https://github.com/psychoanalyze/psychoanalyze/commit/40a031af81628ee923d2905b7f1a5646e70f5b2a))

* major update? ([`fbe2e2d`](https://github.com/psychoanalyze/psychoanalyze/commit/fbe2e2d1c17f838acf6993d91a288d12ca8995e3))

* modularize generators ([`dac9538`](https://github.com/psychoanalyze/psychoanalyze/commit/dac953856934267ea0675abb6c3158c51e69fbda))

* add gamma ([`5452606`](https://github.com/psychoanalyze/psychoanalyze/commit/5452606e1e168d295ea0e031d458ca387e50b8ba))

* remove redundant test ([`7b327ed`](https://github.com/psychoanalyze/psychoanalyze/commit/7b327ede463007271c73e1eae3f89603348a4021))

* refactor test ([`fae72fc`](https://github.com/psychoanalyze/psychoanalyze/commit/fae72fcd92141b6d2f01e9013f8f31f60bfb7dc0))

* refactor test ([`14c9186`](https://github.com/psychoanalyze/psychoanalyze/commit/14c91862ef3a9d1616d3a43e73d1342cd3bc21a3))

* cleanup ([`20ca94f`](https://github.com/psychoanalyze/psychoanalyze/commit/20ca94f8f8880bc36e1da5c2d8b66e6669d453d2))

* add error bars to estimates ([`4e6e886`](https://github.com/psychoanalyze/psychoanalyze/commit/4e6e886e102fb5db5bd35f27e6631a67b157a9eb))

* use real mu value ([`0f1a552`](https://github.com/psychoanalyze/psychoanalyze/commit/0f1a552b7cb53eab439f09e2719c48d60855bd28))

* use real agg values ([`278f998`](https://github.com/psychoanalyze/psychoanalyze/commit/278f998f55a76257f1ce5021b047be51db3c63d2))

* add posterior estimates ([`112cfc6`](https://github.com/psychoanalyze/psychoanalyze/commit/112cfc62faa7c10bb038438c065b19d6f8a61518))

* use stan to generate estimates ([`8ade32b`](https://github.com/psychoanalyze/psychoanalyze/commit/8ade32bc222eae0a189020b8908c804480dd137d))

* compare mock fitted curve in curve fig ([`bd6eecb`](https://github.com/psychoanalyze/psychoanalyze/commit/bd6eecb5c85b9ab76b20be22d0411204d04177b3))

* format sigmoid plot ([`d7db0c0`](https://github.com/psychoanalyze/psychoanalyze/commit/d7db0c089e6a5cf64ece3b5c2f38dfa0f876455b))

* add logistic generator ([`2f8fbd3`](https://github.com/psychoanalyze/psychoanalyze/commit/2f8fbd3360e8b287dcc890015aeb63f723cf09a0))

* layout refactor ([`d4a6ff7`](https://github.com/psychoanalyze/psychoanalyze/commit/d4a6ff71eeea5214fbed492b06784265cbee584f))

* add n_trial input ([`e2330ba`](https://github.com/psychoanalyze/psychoanalyze/commit/e2330ba5022c1de1fd6a0ddb1285e86ccdaba854))

* fix generator ([`00eb782`](https://github.com/psychoanalyze/psychoanalyze/commit/00eb782b8b270ca7957077bcd696ce5790c36f78))

* correct granularity for figs ([`599a1b9`](https://github.com/psychoanalyze/psychoanalyze/commit/599a1b976fa7dc6bb6ab9759f3530960fdf2244b))

* refactor data module ([`f6eb150`](https://github.com/psychoanalyze/psychoanalyze/commit/f6eb150e07ba157300937c75af708962131d76b1))

* refactor generate methods ([`320bcac`](https://github.com/psychoanalyze/psychoanalyze/commit/320bcac366e00e45d031f45f79a55c5a06b81528))

* refactor generation ([`e3c8c1a`](https://github.com/psychoanalyze/psychoanalyze/commit/e3c8c1ab85207e32f662b35e73ab55cb13293196))

* add curves fig ([`295b7e6`](https://github.com/psychoanalyze/psychoanalyze/commit/295b7e66b16197bcf60041a8abb1eb61a4ffa7c9))

* finish threshold fig, start curve fig ([`5787da7`](https://github.com/psychoanalyze/psychoanalyze/commit/5787da76f9fa45a81ebca5f2fb8433b472d26c58))

* add n_subjects option to data generator ([`f541832`](https://github.com/psychoanalyze/psychoanalyze/commit/f541832282471ee5f7cb2319818739396f188a37))

* stub generate data ([`2f4a257`](https://github.com/psychoanalyze/psychoanalyze/commit/2f4a2574cfc716c85e6d01b40df0ffbdcf105072))

* fix dashboard ([`95b5a07`](https://github.com/psychoanalyze/psychoanalyze/commit/95b5a0784b60710926920dcb8384c452593a33bd))

* add label axes to threshold plot ([`32ffaab`](https://github.com/psychoanalyze/psychoanalyze/commit/32ffaab2ea6d13510511da4c8087b862428e786a))

* test fig for n subjects ([`03bbcd6`](https://github.com/psychoanalyze/psychoanalyze/commit/03bbcd61116bd3cf82f422cc42603fa2105f50da))

* add subject to plot as color option ([`7154fc2`](https://github.com/psychoanalyze/psychoanalyze/commit/7154fc27c7ce9baa2af5a12ba8a7481cc936fb35))

* add dashboard, reorg modules ([`cfa101f`](https://github.com/psychoanalyze/psychoanalyze/commit/cfa101fbc53cc33bfd2b9958e9a0b7cb6699de1b))

* reorganize module ([`e5a48ae`](https://github.com/psychoanalyze/psychoanalyze/commit/e5a48aea011238ff5bdb8ffdc0e66ac1bcaae29d))

* bad type hint ([`a7dfb4b`](https://github.com/psychoanalyze/psychoanalyze/commit/a7dfb4be9e378c2914bd07a8f33280b3569a9b50))

* use series for points ([`568c4a3`](https://github.com/psychoanalyze/psychoanalyze/commit/568c4a32e93cf2b27a2db329b3fba368e7ca3a1e))

* use index ([`9b912da`](https://github.com/psychoanalyze/psychoanalyze/commit/9b912daeb47c629fc6f1c72b727dbceb1f09e3da))

* stub fit dict ([`6e6376a`](https://github.com/psychoanalyze/psychoanalyze/commit/6e6376afe14fd1abc5438577ac9911fbd8942acc))

* plotting wrappers ([`f782c51`](https://github.com/psychoanalyze/psychoanalyze/commit/f782c5158ffc0ede015ee3e4e708f7f906b6bf9a))

* add dev notebook to gitignore ([`34edf44`](https://github.com/psychoanalyze/psychoanalyze/commit/34edf44c6f10cba219fa7e2065fc62ef6e7a0066))

* simplify file organization ([`1d427d4`](https://github.com/psychoanalyze/psychoanalyze/commit/1d427d40f3cdca4de876fb7457c9db9f7e584d93))

* update notebook ([`63695e3`](https://github.com/psychoanalyze/psychoanalyze/commit/63695e32d329a6a2e94ea9368253e68a2fa76968))

* plotly backend ([`5ed15dc`](https://github.com/psychoanalyze/psychoanalyze/commit/5ed15dc39f855dc70986a6dd7c07baaf4db0382e))

* faker uses monotonic means ([`c07d773`](https://github.com/psychoanalyze/psychoanalyze/commit/c07d7732ea7a4f3aa6e5bfca29f6636e6c407c1a))

* use plot in notebook ([`54ff736`](https://github.com/psychoanalyze/psychoanalyze/commit/54ff736b384ca7d6012e72c771fd1fd10a7da0fb))

* remove doc auto generator for now ([`50e17f4`](https://github.com/psychoanalyze/psychoanalyze/commit/50e17f44941f6f9034262d31c3f2f926f5213f18))

* reorganize docs ([`8a411d9`](https://github.com/psychoanalyze/psychoanalyze/commit/8a411d9fb4030026c4263ee74028910633f0f95f))

* adjust notebook ([`cbbeb5b`](https://github.com/psychoanalyze/psychoanalyze/commit/cbbeb5b2141e156ffd4c45bcc1aa83b1521f85c5))

* pass size to binomial ([`c2d5c74`](https://github.com/psychoanalyze/psychoanalyze/commit/c2d5c7434bdb9e28ceea3443406610a16a3a2333))

* x value options ([`a051393`](https://github.com/psychoanalyze/psychoanalyze/commit/a051393bf161b84df39098ed57c843165efca596))

* rename hit rate column ([`c70dd32`](https://github.com/psychoanalyze/psychoanalyze/commit/c70dd328e1cea9b8d3a54565e8c0f611483e80db))

* update notebook for n trials ([`67663e5`](https://github.com/psychoanalyze/psychoanalyze/commit/67663e54e72b90bf755a282da489b8449f846fe5))

* add n samples arg to faker ([`78a7b4c`](https://github.com/psychoanalyze/psychoanalyze/commit/78a7b4c0350e7658af406fee4435b44852012455))

* take out fixture ([`1648603`](https://github.com/psychoanalyze/psychoanalyze/commit/1648603c4ba98285957436fd9f98634eb773d52d))

* generalize faker test to accept any results in {0,1} ([`a09871b`](https://github.com/psychoanalyze/psychoanalyze/commit/a09871bd5f1154f10df99c1e0dcb01284aeec383))

* correct colab url ([`79f15d7`](https://github.com/psychoanalyze/psychoanalyze/commit/79f15d7fbddf92a4a27f4629f8f2cc14a5101e2d))

* hard code colab badge ([`b80ba53`](https://github.com/psychoanalyze/psychoanalyze/commit/b80ba5344f46a51b10d424dae559af8fece51d0e))

* github url
; ([`49edbf7`](https://github.com/psychoanalyze/psychoanalyze/commit/49edbf7a246f8451d89cc7457f8836d930a888a1))

* fix path to colab badge in readme ([`bcb33f9`](https://github.com/psychoanalyze/psychoanalyze/commit/bcb33f9d20a48d3e0cd01b433d9e4438a86f7e2d))

* specify edit uri ([`8f8cc1d`](https://github.com/psychoanalyze/psychoanalyze/commit/8f8cc1d824eecdf5cdd647b9c83bfc352c4c4ecf))

* add repo_name to mkdocs config ([`5f7d07d`](https://github.com/psychoanalyze/psychoanalyze/commit/5f7d07d9fbf412d8e226ea4785dbeba022fb24c7))

* fully qualified repo url ([`f564fea`](https://github.com/psychoanalyze/psychoanalyze/commit/f564fea08d8e6cb02934421179d36615323c6c66))

* fix syntax error ([`908e1b4`](https://github.com/psychoanalyze/psychoanalyze/commit/908e1b49a9cdd4b54b3aff758b0068b9190b55da))

* add colab badge to readme ([`9456ec2`](https://github.com/psychoanalyze/psychoanalyze/commit/9456ec203a92fdf61381284a2eabb42666dabf27))

* Merge branch &#39;main&#39; of https://github.com/schlich/psychoanalyze into main ([`a294a25`](https://github.com/psychoanalyze/psychoanalyze/commit/a294a25ccdfb01dcf7a5f5f5a835ea902abf3bda))

* add badge to notebook ([`65aa92e`](https://github.com/psychoanalyze/psychoanalyze/commit/65aa92eed3ad90f1b9fb04ad1bf3f6e0f58ade19))

* Create colab-badge.yml github action ([`de55c40`](https://github.com/psychoanalyze/psychoanalyze/commit/de55c40d7b0b71d2a941f632a91ae449781ecf37))

* correct repo this time ([`35c08c7`](https://github.com/psychoanalyze/psychoanalyze/commit/35c08c71d8572b05e7f059b908ab63684d780767))

* add repo url ([`0eeba81`](https://github.com/psychoanalyze/psychoanalyze/commit/0eeba8104ff4333a392414a9c6dc2695504bad00))

* executed notebook ([`87ec36a`](https://github.com/psychoanalyze/psychoanalyze/commit/87ec36a93aad30923f4749ee3f3802af4898b174))

* include source ([`835f090`](https://github.com/psychoanalyze/psychoanalyze/commit/835f090feb0b6825517ceeac25be63e8c3eda67f))

* add untracked files ([`8330938`](https://github.com/psychoanalyze/psychoanalyze/commit/833093871dba00644991f64f9c87a8ddcddb343a))

* add notebook to docs ([`650545a`](https://github.com/psychoanalyze/psychoanalyze/commit/650545ae512ad96519f78d7854178b45ed629113))

* take __init__.py out of tests folder ([`b8026e2`](https://github.com/psychoanalyze/psychoanalyze/commit/b8026e26345b4a279e57b518fe5d7bf5195b292a))

* add page generator ([`c1258ba`](https://github.com/psychoanalyze/psychoanalyze/commit/c1258ba44d93d9db79404b58b23fd69042359e7b))

* correct python version formatting ([`c3c41ca`](https://github.com/psychoanalyze/psychoanalyze/commit/c3c41ca3d26bdb4e01b1af6dda368f75429c2298))

* update python version in readthedocs ([`66042cf`](https://github.com/psychoanalyze/psychoanalyze/commit/66042cfe84e761f9d373f2f909fb468248e39ea5))

* auto generate docs ([`87ac25a`](https://github.com/psychoanalyze/psychoanalyze/commit/87ac25a4fe838b90e63ef2ee4361819b8dc9e405))

* add docstrings ([`4b79e3b`](https://github.com/psychoanalyze/psychoanalyze/commit/4b79e3bf0e026a18e9f2845740285a5788f667ab))

* add docstrings ([`6551af9`](https://github.com/psychoanalyze/psychoanalyze/commit/6551af93e89667dbfb1918dc3bfc07171fed7df9))

* implement basic psycometric function psi using expit ([`3791780`](https://github.com/psychoanalyze/psychoanalyze/commit/37917806ef5c84b99a06e8f762f78d784be57a5d))

* add curve transformation ([`172ca2c`](https://github.com/psychoanalyze/psychoanalyze/commit/172ca2cb987791e99845651612cbccacb3649a33))

* docs badge ([`e4b102f`](https://github.com/psychoanalyze/psychoanalyze/commit/e4b102f53b372e4f6f4d692e524d876adb1354dd))

* typo ([`11bd5ef`](https://github.com/psychoanalyze/psychoanalyze/commit/11bd5ef991c1a4c5c980cfce10f36b48af406453))

* add python dependencies to readthedocs.yml ([`917a8aa`](https://github.com/psychoanalyze/psychoanalyze/commit/917a8aa6e4f2a6225261b02cf5b6c6a8f41c0a9e))

* readthedocs config ([`2819366`](https://github.com/psychoanalyze/psychoanalyze/commit/281936660646e6dee95b751ff63687761a060cfc))

* readthedocs theme in mkdocs config ([`bf4e65d`](https://github.com/psychoanalyze/psychoanalyze/commit/bf4e65d4baebd0441ec974a1923837f0b78e3924))

* add docs index ([`647ded2`](https://github.com/psychoanalyze/psychoanalyze/commit/647ded26bd9208622f7c3c23ccde076c588879ff))

* add mkdocs config ([`5e0701d`](https://github.com/psychoanalyze/psychoanalyze/commit/5e0701d1f3da0e29c53f1be8e5bb30edad0f35f2))

* initial files/dirs ([`2eefb0b`](https://github.com/psychoanalyze/psychoanalyze/commit/2eefb0bcc4a352a09a5ea5e8ac5b638f5369bac1))

* Initial commit ([`003b2a6`](https://github.com/psychoanalyze/psychoanalyze/commit/003b2a61de136a34e9c8fd285cbff0dc5eec7416))
