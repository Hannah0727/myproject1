## Purpose

Club events use the existing event flow while limiting visibility and registration to approved club members.

## ADDED Requirements

### Requirement: Club-only event access
The system SHALL show and accept registration for a club-only event only when the requester is the club leader or an approved member.

#### Scenario: Approved member opens a club event
- **WHEN** an approved member opens a club-only event
- **THEN** the system SHALL display the event and allow the existing registration flow.

#### Scenario: Non-member opens a club event
- **WHEN** a non-member requests a club-only event
- **THEN** the system SHALL deny access.
