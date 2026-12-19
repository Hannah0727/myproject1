## Purpose

The homepage product story helps a first-time visitor understand what Chillme offers before navigating into the existing product flows.

## ADDED Requirements

### Requirement: Present the group-activity journey
The system SHALL present an animated but readable visual explanation of people forming and joining a group activity.

#### Scenario: Animation unavailable
- **WHEN** CSS animation is unavailable
- **THEN** the homepage retains readable text and visual structure describing the group activity.

### Requirement: Present core product functions
The system SHALL show summaries for calendar, club, notification, and activity-memory features.

#### Scenario: Visitor reads function summary
- **WHEN** a visitor scrolls through the homepage
- **THEN** the visitor can identify the named core functions without leaving the page.

### Requirement: Present an onboarding flow
The system SHALL describe account setup, finding or starting an activity, and joining an activity as three ordered steps.

#### Scenario: New visitor reads onboarding
- **WHEN** a visitor reaches the onboarding section
- **THEN** the visitor sees the three steps in order.
