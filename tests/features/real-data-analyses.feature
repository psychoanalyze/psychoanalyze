Feature: Analyses of the nerve cuff stimulation data
  As a researcher
  I want Weber, strength-duration, and longitudinal analyses of real data
  So that I can understand discrimination, temporal integration, and stability

  Background:
    Given the bundled nerve cuff datasets

  Scenario: Render the Weber plot with a fitted trend
    Given the amplitude-discrimination thresholds of subject "Y"
    When I fit Weber's law and render the Weber plot
    Then the reference charge should be on the x-axis
    And the difference threshold should be on the y-axis
    And points should be rendered as scatter markers
    And the fitted trend should be drawn as a line
    And points should be colored by "Subject"

  Scenario: Compute the Weber fraction
    Given the amplitude-discrimination thresholds of subject "Y"
    When I fit the proportional Weber model
    Then the Weber fraction "k" should equal the slope of the fit through the origin
    And it should lie between 0 and 1

  Scenario: Plot amplitude-modulated strength-duration data
    Given the best strength-duration session of subject "U"
    When I fit the Weiss model and render the strength-duration plot
    Then the x-axis should display pulse width
    And the y-axis should display threshold current
    And a chronaxie marker should appear at τ
    And a rheobase line should appear at Irh

  Scenario: Thresholds drift over months of implantation
    Given the amplitude blocks of subject "U" at 200 μs
    When I fit every session and summarize thresholds over time
    Then the threshold trend for "U" should be negative
    And the trend should be significant at the 0.001 level
