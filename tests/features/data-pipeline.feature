Feature: Psychometric data pipeline
  As a researcher
  I want to transform trial data through the analysis pipeline
  So that I can produce accurate psychometric plots

  Background:
    Given the psychoanalyze data contract is valid

  Scenario: Transform trials to points
    Given I have trial data with columns "Intensity", "Result", "Block"
    When I aggregate trials by "Intensity"
    Then I should get points with "Hits", "n trials", "Hit Rate"
    And "Hit Rate" should equal "Hits / n trials"
    And binomial confidence intervals should be calculated

  Scenario: Fit a psychometric function to points
    Given I have points data with "Intensity" and "Hit Rate"
    When I fit a psychometric function per block
    Then I should get block parameters with "threshold", "slope", "intercept"
    And "threshold" should equal "-intercept / slope"
    And the fitted curve should pass the goodness-of-fit test

  Scenario: Generate intensity views
    Given I have raw "Intensity" values
    When I derive intensity views
    Then I should get the views "Intensity_raw", "Intensity_log", "Intensity_z"
    And "Intensity_log" should equal "log(Intensity_raw)"
    And "Intensity_z" should be standardized with mean 0 and std 1

  Scenario: Join blocks to sessions for longitudinal analysis
    Given I have fitted blocks from several sessions of one subject
    When I summarize thresholds over time
    Then I should get longitudinal data with "Days", "threshold_mean", "Subject"
    And confidence intervals should be calculated per day

  Scenario: Compute Weber parameters from JND estimates
    Given I have JND estimates with "Standard", "threshold"
    When I fit a power law "log(ΔI) ~ β·log(I)"
    Then I should get Weber parameters with "k", "β", "R²"
    And "β" should be in the range [0.5, 1.5]

  Scenario: Compute strength-duration parameters
    Given I have pulse-width thresholds with "Pulse Width", "threshold"
    When I fit the Weiss equation "I = Irh·(1 + τ / PW)"
    Then I should get strength-duration parameters with "Irh", "τ", "charge_threshold"
    And "Irh" should be positive
    And "τ" should be positive

  @slow @bayes
  Scenario: Run a Bayesian hierarchical model
    Given I have trials with "Intensity", "Result", "Block", "Subject"
    When I run PyMC inference
    Then I should get posterior draws with "chain", "draw", "x0", "k"
    And I should get a posterior summary with "mean", "sd", "2.5%", "97.5%", "ess_bulk", "r_hat"
    And I should get hierarchical parameters "x0_subject", "mu_x0", "sigma_x0"

  Scenario: Generate the psychometric function plot
    Given I have points with "Intensity", "Hit Rate", "ci_low", "ci_high"
    And I have fitted blocks for them
    When I generate the psychometric function plot
    Then the y-axis should display "Hit Rate" from 0 to 1
    And observed points should be rendered as scatter markers
    And the fitted curve should be rendered as a continuous line
    And a vertical threshold marker should appear at each threshold
    And error bars should use the binomial confidence intervals

  Scenario Outline: Toggle plot scale controls
    Given I have points with "Intensity", "Hit Rate", "ci_low", "ci_high"
    When I plot them with a "<scale>" axis in "<units>" units
    Then the x-axis should use a "<scale>" scale
    And the x-axis title should mention "<title>"

    Examples:
      | scale  | units | title     |
      | linear | raw   | Intensity |
      | log    | raw   | Intensity |
      | linear | z     | z-score   |

  Scenario: Validate data contract compliance
    Given simulated trials, points, and block fits
    When I validate every table against the contract
    Then "trials" should match the trials schema
    And "points" should match the points schema
    And "blocks" should match the blocks schema
    And the contract file should list every schema
