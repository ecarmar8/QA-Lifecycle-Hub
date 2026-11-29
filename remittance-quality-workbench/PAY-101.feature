Feature: Prevent duplicate remittances

  @AC1
  Scenario: Display the newly accepted remittance
    Given a valid transfer amount of $250.00 USD
    When I submit the transfer through the browser
    Then the API returns HTTP 201
    And the browser displays the transfer ID returned by the API
    And the stored record shows $250.00 USD and an accepted status

  @AC2
  Scenario: Return the same transfer ID for concurrent retries
    Given a valid transfer amount and a new idempotency key
    When two requests are sent concurrently with the same key and amount
    Then one response returns HTTP 201 and the other returns HTTP 200
    And both responses contain the same transfer details

  @AC3
  Scenario: Reject a different amount for an existing key
    Given an accepted transfer for $250.00 USD
    When I reuse its key with an amount of $500.00 USD
    Then the API returns HTTP 409
    And the original transfer amount stays at $250.00 USD

  @AC4
  Scenario Outline: Reject invalid transfer amounts
    Given a new request key and an amount of <amount>
    When I submit the transfer to the API
    Then the API returns HTTP 400

    Examples:
      | amount  |
      | 0       |
      | -1      |
      | 1.5     |
      | "25000" |
      | null    |
