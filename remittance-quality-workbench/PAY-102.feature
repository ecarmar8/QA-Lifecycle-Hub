Feature: Keep payment references isolated and recover from validation errors

  @AC5
  Scenario: Keep simultaneous payment groups isolated
    Given two payments share the same amount and use different references
    When each payment is submitted twice concurrently
    Then each group returns one transfer ID and the IDs are distinct between groups

  @AC6
  Scenario: Correct invalid input without losing the reference
    Given an invalid amount has been rejected
    When the customer retries with the same reference and a corrected amount
    Then the corrected payment is created once and later replays reuse its ID
