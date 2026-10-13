Feature: Online sessions and adaptive procedures
  As an experimenter
  I want an adaptive procedure to choose each stimulus while I record responses
  So that thresholds are estimated efficiently, live

  Scenario Outline: An adaptive procedure homes in on the threshold
    Given a simulated observer with threshold 1.0 and slope 3
    When the "<procedure>" procedure runs for 150 trials
    Then its threshold estimate should be within <tolerance> of 1.0

    Examples:
      | procedure | tolerance |
      | psi       | 0.3       |
      | staircase | 0.6       |
      | weighted  | 0.6       |

  Scenario: The fitted curve updates after each recorded response
    Given an online session using the "psi" procedure
    When I record 12 responses from the observer
    Then the session should hold 12 trials
    And each response should be at the intensity the procedure suggested

  Scenario: The threshold estimate narrows as responses accumulate
    Given an online session using the "psi" procedure
    When I record 10 responses from the observer
    And I record 60 more responses from the observer
    Then the threshold uncertainty should be smaller than after 10 responses

  Scenario: Undo removes the last response exactly
    Given an online session using the "staircase" procedure
    When I record 5 responses from the observer
    And I undo the last response
    Then the session should hold 4 trials
    And the next suggestion should equal the one before the fifth response

  Scenario: The session stops when its stopping rule is met
    Given an online session using the "psi" procedure that stops after 8 trials
    When I record 12 responses from the observer
    Then the session should hold 8 trials
    And the session should be finished
