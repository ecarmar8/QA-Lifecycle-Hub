# Remittance sample story set

Add this file and the linked Gherkin specifications to your agent context. The story IDs and acceptance criteria appear in the automated results.

| Story | Business need | Acceptance criteria | Dependency |
| --- | --- | --- | --- |
| [PAY-101](PAY-101.feature) | As a customer, I want a safe retry after an uncertain response so I send money only once. | AC1–AC4: acceptance, duplicate replay, conflicting amount, invalid API inputs. | The transfer API returns a stable transfer ID. |
| [PAY-102](PAY-102.feature) | As a customer, I want independent transfers to stay separate and a rejected input to leave my reference usable. | AC5–AC6: concurrent reference isolation and correction after rejection. | PAY-101 replay behavior and the stored transfer record. |
| [PAY-103](PAY-103.feature) | As a customer, I want the form to recover after a temporary service failure so I can submit successfully. | AC7: visible failure feedback, enabled controls, successful retry, stored USD amount. | A browser-scoped response stub for the outage. A real partner sandbox would be separate test coverage. |
| [PAY-104](PAY-104.feature) | As a customer, I want to know how to correct an invalid USD amount before the request is sent. | AC8: English validation, no request for excess precision, successful corrected request. | The UI and API agree that the API receives integer USD cents. |

Send **“Use skills 5, 9, 14, 13, and 28 on all stories in STORIES.md”**, or **“Use skills 26, 28, and 19 on PAY-103.”** Run the suite with `npm test` and compare the output by story and criterion. To run a single story, use `npx playwright test -g PAY-103`.
