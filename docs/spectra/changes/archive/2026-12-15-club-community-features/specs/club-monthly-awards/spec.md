## Purpose
Monthly awards preserve the top three club contributors as durable profile medals.

## ADDED Requirements

### Requirement: Monthly podium awards
The system SHALL calculate the previous month and persist gold, silver, and bronze awards for the top three contributors.

#### Scenario: Monthly finalization
- **WHEN** the monthly award job runs
- **THEN** it SHALL create at most three ranked awards per club and month.

##### Example: podium ranks
- **GIVEN** three ranked contributors
- **WHEN** awards are finalized
- **THEN** ranks 1, 2, and 3 SHALL receive gold, silver, and bronze records.
