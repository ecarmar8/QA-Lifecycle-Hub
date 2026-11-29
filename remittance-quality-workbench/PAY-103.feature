Feature: Recover when the simulated service is unavailable

  @AC7
  Scenario: Recover from a simulated unavailable service
    Given the first browser request receives a simulated HTTP 503
    When the customer retries after service recovery
    Then the form confirms acceptance and the service stores the correct USD amount
