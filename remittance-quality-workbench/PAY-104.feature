Feature: Validate USD precision in the browser

  @AC8
  Scenario: Reject extra decimal places before submission
    Given the customer enters 19.999 USD
    When the customer submits and then corrects the amount to 19.99 USD
    Then the form shows an English error and sends only the corrected request
