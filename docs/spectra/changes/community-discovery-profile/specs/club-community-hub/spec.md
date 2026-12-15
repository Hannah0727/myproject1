## Purpose

The club community hub gives approved members a single page for club activity and existing social interactions.

## ADDED Requirements

### Requirement: Present club community summary
The system SHALL display member count, upcoming club activities, monthly leaderboard, and pending membership count to approved members.

#### Scenario: Member views club home
- **WHEN** an approved member opens a club page
- **THEN** the member sees the club summary, upcoming activities, and leaderboard.

### Requirement: Protect member-only club content
The system SHALL keep club-only activities and interactions unavailable to non-members.

#### Scenario: Non-member opens club-only activity
- **WHEN** a non-member requests a club-only activity
- **THEN** the system denies access.
