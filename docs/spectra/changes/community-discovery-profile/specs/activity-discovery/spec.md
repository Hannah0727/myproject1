## Purpose

Activity discovery lets people find relevant group activities without scanning every listing. It preserves filters in the URL so the same result set can be revisited.

## ADDED Requirements

### Requirement: Filter activities by area and type
The system SHALL filter current or past activities by a selected Taiwan area group, overseas, or online type.

#### Scenario: Overseas filter
- **WHEN** a visitor selects overseas activities
- **THEN** activities whose region type is overseas are returned.

### Requirement: Filter and order activities by interest
The system SHALL filter activities by tag and order results by newest, nearest start, or active registration count.

#### Scenario: Popular activities
- **WHEN** a visitor selects the popular sort
- **THEN** activities are ordered by active registration count descending.

### Requirement: Separate ended activities
The system SHALL exclude ended activities from the default list and SHALL provide a past-activities view.

#### Scenario: Past activities view
- **WHEN** a visitor opens the past view
- **THEN** only activities with a start time before the current time are returned.
