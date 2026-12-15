## Purpose
Club membership provides a private space for established groups to coordinate activities and shared content.

## ADDED Requirements

### Requirement: Membership-gated club space
The system SHALL require an approved membership or club leadership before exposing club content or club-only event registration.

#### Scenario: Non-member requests a club activity
- **WHEN** a non-member submits registration for a club-only activity
- **THEN** the system SHALL reject the registration.

### Requirement: Leader reviews joining requests
The system SHALL allow a club leader to approve or reject pending membership requests.

#### Scenario: Leader approves a request
- **WHEN** a leader approves a pending request
- **THEN** the requester SHALL become an approved member.
