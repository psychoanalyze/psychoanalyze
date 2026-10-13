@slow @bayes
Feature: Gelman Bayesian workflow
  As a researcher
  I want to follow Gelman et al.'s Bayesian workflow
  So that I can build robust hierarchical models with proper diagnostics

  Background:
    Given trial data with "Intensity", "Result", "Block", "Subject" from 2 subjects

  # Step 1: model building and prior selection
  Scenario: Define prior distributions for psychometric parameters
    When I set the "x0" prior to "Normal(μ=100, σ=50)"
    And I set the "k" prior to "HalfNormal(σ=2)"
    And I set the "lambda" prior to "Beta(α=1, β=9)"
    And I set the "gamma" prior to "Beta(α=1, β=9)"
    Then the prior specification should list all four priors
    And priors I did not set should get defaults scaled to the data

  Scenario: Configure the hierarchical model structure
    When I build a model with partial pooling
    Then it should have population-level threshold parameters
    And it should have subject-level threshold parameters
    And the model description should name the pooling

  # Step 2: prior predictive checks
  Scenario: Run a prior predictive simulation
    When I draw 500 prior predictive samples
    Then the samples should include simulated hit counts for every point
    And prior psychometric curves should span the tested intensities

  # Step 3: model fitting
  Scenario: Execute PyMC inference
    When I sample the posterior with 2 chains of 300 draws
    Then posterior samples should be stored
    And the sampler settings should be recorded

  Scenario: Handle sampling problems with actionable advice
    Given a fit with too few draws to converge
    When I diagnose the fit
    Then problems should be reported with remedies

  # Step 4: convergence diagnostics
  Scenario: Check convergence statistics
    Given a sampled hierarchical model
    When I diagnose the fit
    Then I should see R-hat and effective sample sizes for every parameter
    And I should see the number of divergent transitions
    And trace plots should overlay every chain

  Scenario: Examine posterior distributions
    Given a sampled hierarchical model
    When I plot the posterior of "x0"
    Then each block's posterior density should be drawn
    And the prior should be overlaid as a dashed line

  # Step 5: posterior predictive checks
  Scenario: Compare observed and posterior predictive data
    Given a sampled hierarchical model
    When I compute posterior predictive intervals
    Then most observed hit rates should fall inside their 90% intervals

  Scenario: Check posterior predictive p-values
    Given a sampled hierarchical model
    When I compute posterior predictive p-values
    Then I should see p-values for the chi-square and deviance statistics
    And each check should be marked "PASS" exactly when its p-value is between 0.05 and 0.95

  # Step 6: model comparison
  Scenario: Compare models using LOO-CV and WAIC
    Given a sampled hierarchical model
    And the same data fitted without pooling
    When I compare the models with "loo"
    Then models should be ranked by expected log predictive density
    And each model should report its share of high Pareto k values
    When I compare the models with "waic"
    Then models should be ranked by expected log predictive density

  # Step 7: sensitivity analysis
  Scenario: Vary the threshold prior to test robustness
    When I refit with the threshold prior's spread scaled by 0.5, 1, and 2
    Then posterior means should be reported for every scale
    And every estimate should be judged "Robust" or "Sensitive"

  # Step 8: export and report
  Scenario: Generate a Bayesian workflow report
    Given a sampled hierarchical model
    When I generate the report
    Then the report should cover priors, sampling, estimates, and posterior predictive checks

  Scenario: Export posterior samples
    Given a sampled hierarchical model
    When I export the samples to NetCDF
    Then the file should hold the posterior, log likelihood, and posterior predictive groups

  # Step 9: interactive exploration
  Scenario: Explore subject-level parameters and shrinkage
    Given a sampled hierarchical model
    Then I should see a threshold estimate for each subject
    And partial pooling should pull block thresholds toward the population mean

  # Error handling
  Scenario: Warn about insufficient data
    Given fewer than 50 trials
    When I build the model
    Then I should see a warning about insufficient data
    And I should still be able to sample

  Scenario: Offer the centered parameterization
    When I build a model with the centered parameterization
    Then the model should sample block thresholds directly
