Feature: Psychometric function
  As a researcher
  I want to model and visualize psychometric functions from trial data
  So that I can estimate thresholds and sensitivities with uncertainty

  Background:
    Given the default link function is "logit"

  Scenario: Fit a psychometric curve per block
    Given I have points data with "Intensity", "Hits", "n trials", "Block"
    When I fit a psychometric function per block
    Then every block should have a "threshold", "slope", and "intercept"
    And each threshold should equal minus its intercept over its slope

  Scenario: Include guess and lapse rates in the psychometric function
    Given block parameters x0 2, k 3, gamma 0.5, and lambda 0.05
    When I generate the psychometric curve
    Then the curve should follow "psi(x) = gamma + (1 - gamma - lambda) * F(x; x0, k)"
    And the curve should be bounded between gamma and 1 - lambda

  Scenario: Compute a credible band for the psychometric curve
    Given I have a Bayesian grid fit of a block
    When I compute a 90% credible band for the curve
    Then I should get lower and upper bounds for each intensity
    And the bounds should be ordered with lower below upper
    And the band should contain the posterior mean curve

  Scenario Outline: Fit with each sigmoid family
    Given trials simulated from a "<family>" observer at threshold <x0>
    When I fit them with the "<family>" family
    Then the estimated threshold should be within <tolerance> of <x0>

    Examples:
      | family         | x0  | tolerance |
      | logistic       | 1.0 | 0.25      |
      | normal         | 1.0 | 0.25      |
      | gumbel         | 1.0 | 0.25      |
      | reverse_gumbel | 1.0 | 0.25      |
      | weibull        | 2.0 | 0.4       |
      | quick          | 2.0 | 0.4       |

  Scenario: Compare sigmoid families by information criteria
    Given trials simulated from a "normal" observer at threshold 0.0
    When I compare the logistic, normal, and Gumbel families
    Then each family should have an AIC and a BIC
    And the Akaike weights should sum to 1

  Scenario: Restrict the plot to selected blocks
    Given I have points and fits for multiple blocks
    When I restrict the plot to blocks "0" and "2"
    Then only those blocks should be rendered in the plot
    And their colors should match the unfiltered plot

  Scenario: Generate simulated trials from model parameters
    Given simulation parameters x0 0, k 1, gamma 0, and lambda 0.02
    And simulation settings of 4 blocks and 9 intensity levels
    When I generate simulated trials
    Then I should get trial data with columns "Intensity", "Result", "Block"
    And the number of blocks should be 4
    And the number of intensity levels should be 9
