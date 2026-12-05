Feature: Dashboard
  As a researcher
  I want to load, simulate, or record trials in the dashboard and export results
  So that I can analyse experiments without writing code

  Scenario: The dashboard starts with a simulated experiment
    When the dashboard runs with its default settings
    Then it should show a simulated dataset with 3 blocks
    And every block should be fitted
    And the psychometric plot should be drawn

  Scenario: Upload trials data in a supported format
    Given I have trial data with columns "Subject", "Block", "Intensity", "Result"
    When I upload the dataset in "csv" format
    Then the dataset should be accepted
    And trials should be available for analysis

  Scenario: Reject trials data with a missing column
    Given I have trial data missing the "Intensity" column
    When I upload the dataset in "parquet" format
    Then I should see a schema validation error
    And the error should list "Intensity" as required

  Scenario: Upload several files at once
    Given two files of trials with blocks numbered from 0
    When I upload both files
    Then their blocks should be kept apart
    And each block should name the file it came from

  Scenario: Decode response codes from a behavioral rig
    Given trials coded 0 to 3 for misses, hits, false alarms, and correct rejections
    When I upload the dataset in "csv" format
    Then false alarms should count as yes responses at intensity 0
    And I should be told how the codes were read

  Scenario: Simulate trials from model parameters
    Given the "Two-alternative forced choice" preset
    When I simulate 5 blocks with 140 trials each
    Then I should get trial data with columns "Intensity", "Result", "Block"
    And the guess rate should be held fixed at 0.5 in the fit

  Scenario: Toggle the link function equation
    Given the link function is "Weibull"
    When I show F(x)
    Then the equation should include the Weibull function
    When I hide F(x)
    Then the equation should show only psi(x)

  Scenario: Lock a parameter while applying a preset
    Given the "gamma" parameter is locked at 0.3
    When I apply the "Standard (yes–no)" preset
    Then the "gamma" value should remain 0.3
    And the "x0" value should take the preset's value

  Scenario: Filter outputs by selected blocks
    Given I have fitted psychometric curves for 4 blocks
    When I select 2 blocks in the output panel
    Then only the selected blocks should be in the plot
    And only the selected blocks should be in the downloads

  Scenario Outline: Export data
    Given I have fitted psychometric curves for 4 blocks
    When I export the data as "<format>"
    Then I should get a "<extension>" file holding the trials, points, and blocks

    Examples:
      | format    | extension |
      | CSV (zip) | zip       |
      | JSON      | zip       |
      | Parquet   | zip       |
      | DuckDB    | duckdb    |

  Scenario Outline: Export the plot
    Given I have fitted psychometric curves for 4 blocks
    When I export the plot as "<format>"
    Then I should get a "<extension>" file

    Examples:
      | format | extension |
      | SVG    | svg       |
      | PNG    | png       |
      | PDF    | pdf       |

  Scenario: Show a credible band around the fitted curve
    Given I have fitted psychometric curves for 4 blocks with the Bayesian grid
    When I render the psychometric plot
    Then a credible band should appear around each fitted curve
    And the credible band should represent a 90% interval

  Scenario: Enable interactive exploration
    Given I have fitted psychometric curves for 4 blocks
    When I render the psychometric plot
    Then I should be able to zoom and pan the plot
    And hovering a point should show its values

  @slow @bayes
  Scenario: Reuse cached Bayesian fit artifacts
    Given I have a dataset and sampler settings
    When I run a Bayesian fit
    Then fit artifacts should be cached locally
    When I run the same Bayesian fit again
    Then cached artifacts should be reused
